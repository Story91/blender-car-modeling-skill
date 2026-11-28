"""Render a metric vehicle turntable with a single orthographic scale in Blender."""
import argparse
import base64
import html
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector


VIEWS = (
    ('left', 'Left', (1, 0, 0)), ('right', 'Right', (-1, 0, 0)),
    ('front', 'Front', (0, -1, 0)), ('rear', 'Rear', (0, 1, 0)),
    ('top', 'Top', (0, 0, 1)), ('bottom', 'Underbody', (0, 0, -1)),
    ('front34', 'Front three-quarter', (.80, -1, .37)),
    ('rear34', 'Rear three-quarter', (-.80, 1, .37)),
)


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--span', type=float, help='Horizontal field width in metres, shared by all eight views')
    parser.add_argument('--center', type=float, nargs=3, metavar=('X','Y','Z'), help='Fix the same look-at point across stages')
    parser.add_argument('--view', choices=[v[0] for v in VIEWS], help='Render one named view instead of the eight-view board')
    parser.add_argument('--clay-material', action='append', default=[], help='Exact material name to display in light gray in these inspection frames')
    parser.add_argument('--pixels', type=int, default=800, help='Pixel width of each view')
    parser.add_argument('--title', default='Vehicle study')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.pixels < 128 or (args.span is not None and args.span <= 0):
        parser.error('Use a positive span and a width of at least 128 pixels.')
    return args


def camera_axes(direction):
    back = Vector(direction).normalized()
    # Lay the length horizontally in plan and underbody views, nose to the left.
    up = Vector((-back.z, 0, 0)) if abs(back.z) > .99 else Vector((0, 0, 1))
    right = up.cross(back).normalized()
    up = back.cross(right).normalized()
    return Matrix((right, up, back)).transposed()


def board(args, frames, span):
    cell = 480
    frame_height = 318
    row_height = frame_height+37
    height = 88 + 2*row_height
    elements = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{4*cell}" height="{height}" viewBox="0 0 {4*cell} {height}">',
                '<rect width="100%" height="100%" fill="#edf0ed"/>',
                '<g font-family="Arial, sans-serif" fill="#1e282a">',
                f'<text x="19" y="37" font-size="29">{html.escape(args.title)}</text>',
                f'<text x="19" y="66" font-size="17">Orthographic views · {span:.3f} m frame width · front −Y · up +Z</text>']
    for i, (label, file) in enumerate(frames):
        x, y = i%4*cell, 83+i//4*row_height
        payload = base64.b64encode(file.read_bytes()).decode('ascii')
        elements.extend([f'<image x="{x+4}" y="{y}" width="{cell-8}" height="{frame_height}" href="data:image/png;base64,{payload}"/>',
                         f'<text x="{x+15}" y="{y+frame_height+24}" font-size="19">{label}</text>'])
    elements.extend(['</g>', '</svg>'])
    (args.output/'views.svg').write_text('\n'.join(elements), encoding='utf8')


def main():
    args = options()
    args.output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.model.resolve()))
    for name in args.clay_material:
        bpy.data.materials[name].diffuse_color=(.62,.64,.65,1)
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    corners = []
    for obj in scene.objects:
        if obj.type == 'MESH':
            mesh_obj = obj.evaluated_get(deps)
            corners.extend(mesh_obj.matrix_world @ Vector(p) for p in mesh_obj.bound_box)
    if not corners:
        raise ValueError('The GLB has no visible mesh bounds.')
    low = Vector([min(p[i] for p in corners) for i in range(3)])
    high = Vector([max(p[i] for p in corners) for i in range(3)])
    center = Vector(args.center) if args.center else (low + high) / 2
    # Use the largest projected extent to keep a single scale in all eight views.
    aspect = 1.5
    required_span = 0
    views = [v for v in VIEWS if args.view is None or v[0] == args.view]
    for _, _, direction in views:
        axes = camera_axes(direction).transposed()
        proj = [axes @ (p-center) for p in corners]
        required_span = max(required_span,2*max(abs(p.x) for p in proj),
                            2*aspect*max(abs(p.y) for p in proj))
    span = args.span or required_span*1.08
    if span < required_span*.99:
        raise ValueError(f'The selected span clips the vehicle. Use at least {required_span:.3f} m.')
    camera = bpy.data.cameras.new('Review lens')
    cam_obj = bpy.data.objects.new('Review camera',camera)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    camera.type = 'ORTHO'
    camera.ortho_scale = span
    camera.clip_end = max(100,span*8)
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light = 'STUDIO'
    shading.color_type = 'MATERIAL'
    shading.background_type = 'WORLD'
    world=bpy.data.worlds.new('Review background')
    world.color=(.50,.52,.53)
    scene.world=world
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_specular_highlight = True
    scene.render.resolution_x = args.pixels
    scene.render.resolution_y = round(args.pixels/aspect)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    frames=[]
    for index,(name,label,dir_xyz) in enumerate(views,1):
        direction = Vector(dir_xyz).normalized()
        cam_obj.location = center+direction*max(span*2,10)
        cam_obj.rotation_euler = camera_axes(dir_xyz).to_euler()
        target = args.output/f'{index:02d}-{name}.png'
        scene.render.filepath=str(target.resolve())
        bpy.ops.render.render(write_still=True)
        frames.append((label,target))
    if not args.view:
        board(args,frames,span)
    print(f'Wrote {len(frames)} views to {args.output}')


if __name__=='__main__':
    main()

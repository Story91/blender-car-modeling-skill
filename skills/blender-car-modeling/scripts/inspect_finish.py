"""Inspect a re-imported GLB under strip lights, then lift out its three panels."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, position, target, energy, width, height):
    data=bpy.data.lights.new(name, 'AREA')
    data.shape='RECTANGLE'
    data.energy=energy
    data.size=width
    data.size_y=height
    obj=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=position
    aim(obj, target)


def bounds(objects):
    pts=[obj.matrix_world @ Vector(p) for obj in objects for p in obj.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


def accelerate(scene):
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX','METAL','HIP','ONEAPI','CUDA'):
        try:
            prefs.compute_device_type=backend
            prefs.refresh_devices()
            if any(d.type==backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use=(d.type==backend)
                scene.cycles.device='GPU'
                return
        except (TypeError,RuntimeError):
            continue


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path)
    p.add_argument('spec',type=Path,help='The same panel-name mapping as audit_vehicle.py')
    p.add_argument('output',type=Path)
    p.add_argument('--material',required=True,help='Exact name of the primary exterior paint')
    p.add_argument('--pixels',type=int,default=1000)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output.mkdir(exist_ok=True,parents=True)
    spec=json.loads(args.spec.read_text(encoding='utf-8'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.model.resolve()))
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    roles=['hood','left_fender','right_fender']
    panels=[bpy.data.objects[spec['panels'][role]] for role in roles]
    if len(set(panels))!=3 or any(o.type!='MESH' for o in panels):
        raise ValueError('Three independent panel meshes are required.')
    paint=bpy.data.materials[args.material]
    if not paint.use_nodes or paint.node_tree is None:
        raise ValueError('Select a node-based exterior paint.')
    shader=next(n for n in paint.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    accelerate(scene)
    scene.cycles.samples=20
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    world=bpy.data.worlds.new('Soft studio environment')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.55
    scene.world=world
    scene.render.resolution_x=args.pixels
    scene.render.resolution_y=round(args.pixels*.64)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX'
    lo,hi=bounds(meshes)
    length=hi.y-lo.y
    center=(lo+hi)*.5
    target=Vector((center.x,lo.y+length*.3,lo.z+(hi.z-lo.z)*.47))
    light('Long overhead strip',target+Vector((-1,-.35,1.4))*length,target,80*length**2,.28*length,2*length)
    light('Side strip',target+Vector((.9,.25,.8))*length,target,55*length**2,.17*length,1.5*length)
    light('Front fill',target+Vector((.1,-1.1,.7))*length,target,30*length**2,.9*length,.65*length)
    camera=bpy.data.cameras.new('Inspection camera')
    cam=bpy.data.objects.new('Inspection camera',camera)
    scene.collection.objects.link(cam)
    scene.camera=cam
    camera.type='ORTHO'
    camera.ortho_scale=length*.94
    cam.location=target+Vector((.80,-1.1,.53))*length*1.7
    aim(cam,target)
    def render(name):
        scene.render.filepath=str((args.output/(name+'.png')).resolve())
        bpy.ops.render.render(write_still=True)
    render('01-delivered-material')
    # Temporary overrides only affect this review process. The source GLB stays intact.
    settings={'Base Color':(.085,.13,.18,1),'Metallic':.55,'Roughness':.27,
              'Coat Weight':.75,'Coat Roughness':.15}
    for name,value in settings.items():
        socket=shader.inputs[name]
        for link in list(socket.links):
            paint.node_tree.links.remove(link)
        socket.default_value=value
    render('02-gloss-diagnostic')
    for obj in meshes:
        obj.hide_render=obj not in panels
    # Apply review offsets in world space so transformed parents are supported.
    left_sign=spec.get('left_x_sign',1)
    for obj,offset in zip(panels,((0,0,.09),(.065*left_sign,0,0),(-.065*left_sign,0,0))):
        mat=obj.matrix_world.copy()
        mat.translation+=Vector(offset)*length
        obj.matrix_world=mat
    bpy.context.view_layer.update()
    low,high=bounds(panels)
    focus=(low+high)*.5
    cam.location=focus+Vector((.75,-1,.78))*length*1.7
    aim(cam,focus)
    # Fit every exploded panel into the oblique view including its depth.
    axes=cam.rotation_euler.to_matrix().transposed()
    silhouette=[axes @ (o.matrix_world @ Vector(pt)-focus) for o in panels for pt in o.bound_box]
    ratio=scene.render.resolution_x/scene.render.resolution_y
    camera.ortho_scale=2.15*max(max(abs(v.x),ratio*abs(v.y)) for v in silhouette)
    render('03-exploded-panels')


if __name__=='__main__':
    main()

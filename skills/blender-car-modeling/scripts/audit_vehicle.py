"""Audit a self-contained vehicle GLB in Blender. The input files are read-only.

blender -b --python-exit-code 1 -P audit_vehicle.py -- --input car.glb --spec spec.json --output report.json

Example spec (metres; node names are exact, unique names in the exported GLB):
{
  "panels": {"hood":"Hood","left_fender":"Fender.L","right_fender":"Fender.R"},
  "wheels": {"front_left":"Wheel.FL","front_right":"Wheel.FR","rear_left":"Wheel.RL","rear_right":"Wheel.RR"},
  "dimensions_m": {"length":4.0,"width":1.80,"height":1.30,"wheelbase":2.50,
                   "front_track":1.50,"rear_track":1.50,"wheel_radius":0.32},
  "wheel_axis_local": [1,0,0], "left_x_sign": 1, "tolerance_m": 0.002,
  "axis_tolerance_deg": 1.0
}

All dimensions above are required. The remaining settings have the illustrated
defaults. Each wheel may instead be {"node":"Wheel.FL","axis_local":[0,0,1],
"radius_m":0.33,"tyre_material":"Rubber"} to override the global axis and
radius and select only tyre vertices. A wheel pivot is its imported node
origin. Panel and wheel roles must identify seven distinct mesh nodes.
The ground plane is Blender Z=0, the length axis is -Y and the width axis is X.
Use a fresh background Blender process; the script clears its current scene.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

PANELS = ('hood', 'left_fender', 'right_fender')
WHEELS = ('front_left', 'front_right', 'rear_left', 'rear_right')
DIMENSIONS = ('length', 'width', 'height', 'wheelbase', 'front_track', 'rear_track', 'wheel_radius')


def finite_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite number')
    return float(value)


def parsed_glb(path):
    raw = path.read_bytes()
    if len(raw) < 20 or struct.unpack_from('<4sII', raw) != (b'glTF', 2, len(raw)):
        raise ValueError('Invalid GLB 2.0 header or length')
    chunks = {}
    offset = 12
    while offset < len(raw):
        size, label = struct.unpack_from('<I4s', raw, offset)
        end = offset + 8 + size
        if end > len(raw):
            raise ValueError('GLB chunk exceeds the declared file length')
        chunks[label] = memoryview(raw)[offset+8:end]
        offset = end
    doc = json.loads(bytes(chunks[b'JSON']))
    def check_json(node):
        if isinstance(node, float) and not math.isfinite(node):
            raise ValueError('JSON contains a non-finite number')
        if isinstance(node, dict):
            for v in node.values(): check_json(v)
        if isinstance(node, list):
            for v in node: check_json(v)
    check_json(doc)
    packed = chunks.get(b'BIN\x00', memoryview(b''))
    verified, decoded_only = 0, 0
    def check_floats(view_index, count, width, byte_offset):
        view = doc['bufferViews'][view_index]
        if view.get('extensions', {}).get('EXT_meshopt_compression'):
            return False
        if view['buffer'] != 0 or doc['buffers'][0].get('uri'):
            raise ValueError('Expected self-contained geometry buffers')
        stride = view.get('byteStride', 4*width)
        if count and byte_offset + (count-1)*stride + 4*width > view['byteLength']:
            raise ValueError('Float accessor exceeds its buffer view')
        data = np.ndarray((count, width), dtype='<f4', buffer=packed,
                          offset=view.get('byteOffset', 0)+byte_offset, strides=(stride, 4))
        if not np.isfinite(data).all():
            raise ValueError(f'Non-finite float in buffer view {view_index}')
        return True
    for accessor in doc.get('accessors', []):
        if accessor['componentType'] != 5126:
            continue
        width = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}[accessor['type']]
        if 'bufferView' in accessor:
            checked = check_floats(accessor['bufferView'], accessor['count'], width, accessor.get('byteOffset', 0))
            verified += int(checked)
            decoded_only += int(not checked)
        else:
            decoded_only += 1
        if 'sparse' in accessor:
            sparse = accessor['sparse']
            values = sparse['values']
            check_floats(values['bufferView'], sparse['count'], width, values.get('byteOffset', 0))
    return doc, {'sha256':hashlib.sha256(raw).hexdigest(), 'bytes':len(raw),
                 'raw_float_accessors_checked':verified, 'implicit_or_compressed_accessors':decoded_only}


def node_roles(spec):
    panel_names = {role:spec['panels'][role] for role in PANELS}
    wheel_specs = {}
    for role in WHEELS:
        declaration = spec['wheels'][role]
        wheel_specs[role] = {'node':declaration} if isinstance(declaration, str) else declaration
    names = [*panel_names.values(), *(w['node'] for w in wheel_specs.values())]
    if any(not isinstance(n,str) or not n for n in names) or len(set(names)) != len(names):
        raise ValueError('Panel and wheel roles must have seven distinct nonempty node names')
    return panel_names, wheel_specs


def audit(path, spec, report):
    doc, info = parsed_glb(path)
    report['source'] = info
    dims = {k:finite_number(spec['dimensions_m'][k], k) for k in DIMENSIONS}
    tol = finite_number(spec.get('tolerance_m', .002), 'tolerance_m')
    deg = finite_number(spec.get('axis_tolerance_deg', 1.0), 'axis_tolerance_deg')
    left = spec.get('left_x_sign', 1)
    if min(dims.values()) <= 0 or tol < 0 or not 0 <= deg < 90 or left not in (-1,1):
        raise ValueError('Dimensions must be positive; tolerances and left_x_sign must be valid')
    panels, wheels = node_roles(spec)
    names = list(panels.values()) + [w['node'] for w in wheels.values()]
    declared = doc.get('nodes', [])
    for name in names:
        matches = [n for n in declared if n.get('name') == name]
        if len(matches) != 1 or 'mesh' not in matches[0]:
            raise ValueError(f'{name}: expected one named GLB mesh node')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(path)):
        raise ValueError('Blender GLB import did not finish')
    objects = {o.name:o for o in bpy.context.scene.objects}
    for name in names:
        if name not in objects or objects[name].type != 'MESH':
            raise ValueError(f'{name}: expected a mesh object in the imported scene')

    limits = []
    role_vertices = {}
    vertex_count = 0
    for obj in objects.values():
        transform = np.asarray(obj.matrix_world, dtype=float)
        if not np.isfinite(transform).all():
            raise ValueError(f'{obj.name}: non-finite world transform')
        if obj.type != 'MESH' or not len(obj.data.vertices):
            continue
        local = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
        obj.data.vertices.foreach_get('co',local)
        points = local.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]
        if not np.isfinite(points).all():
            raise ValueError(f'{obj.name}: non-finite world vertex')
        limits.append([points.min(axis=0),points.max(axis=0)])
        vertex_count += len(points)
        if obj.name in names:
            role_vertices[obj.name] = points
    if not limits:
        raise ValueError('The imported scene has no mesh vertices')
    report['finite_world_vertices_checked'] = vertex_count
    report['coordinate_system'] = {'width':'X', 'front':'-Y', 'up':'+Z', 'units':'m'}
    report['panels'] = {}
    for role,name in panels.items():
        if name not in role_vertices or not len(objects[name].data.polygons):
            raise ValueError(f'{name}: panel mesh is empty')
        report['panels'][role] = {'node':name, 'vertices':len(role_vertices[name]), 'faces':len(objects[name].data.polygons)}
    low = np.min([p[0] for p in limits],axis=0)
    high = np.max([p[1] for p in limits],axis=0)
    report['bounds_m'] = {'min':low.tolist(), 'max':high.tolist()}
    report['checks'] = []
    def check(name, observed, expected, tolerance=tol, unit='m'):
        passed = abs(float(observed)-expected) <= tolerance
        report['checks'].append({'name':name, 'observed':float(observed),'expected':expected,
                                 'tolerance':tolerance, 'unit':unit, 'passed':bool(passed)})
        if not passed: report['errors'].append(name)
    for name,index in (('length',1),('width',0),('height',2)):
        check(name,high[index]-low[index],dims[name])
    check('ground_plane',low[2],0)

    pivots = {}
    report['wheels'] = {}
    for role,wheel in wheels.items():
        name = wheel['node']
        obj = objects[name]
        points = role_vertices.get(name)
        if points is None or not len(obj.data.polygons):
            raise ValueError(f'{name}: wheel mesh is empty')
        if 'tyre_material' in wheel:
            material = wheel['tyre_material']
            indices = {i for i,m in enumerate(obj.data.materials) if m and m.name == material}
            ids = list({v for p in obj.data.polygons if p.material_index in indices for v in p.vertices})
            if not ids: raise ValueError(f'{name}: tyre material {material} has no faces')
            points = points[ids]
        transform = np.asarray(obj.matrix_world)
        pivot = transform[:3,3]
        local_axis = np.asarray(wheel.get('axis_local',spec.get('wheel_axis_local',[1,0,0])), dtype=float)
        if local_axis.shape != (3,) or not np.isfinite(local_axis).all():
            raise ValueError(f'{name}: invalid local axle')
        axis = transform[:3,:3] @ local_axis
        if np.linalg.norm(axis) < 1e-10: raise ValueError(f'{name}: collapsed axle')
        axis /= np.linalg.norm(axis)
        delta = points-pivot
        radial = delta-(delta@axis)[:,None]*axis
        radius = float(np.linalg.norm(radial,axis=1).max())
        expected_radius = finite_number(wheel.get('radius_m',dims['wheel_radius']),name+'.radius_m')
        if expected_radius <= 0: raise ValueError(f'{name}: radius must be positive')
        pivots[role] = pivot
        report['wheels'][role] = {'node':name,'pivot_world_m':pivot.tolist(),'axle_unit_world':axis.tolist(),'measured_radius_m':radius}
        check(role+'.axle_angle',math.degrees(math.acos(min(1,abs(float(axis[0]))))),0,deg,'deg')
        check(role+'.radius',radius,expected_radius)
        check(role+'.pivot_height',pivot[2],expected_radius)
        for index in (1,2):
            check(role+'.radial_center_'+'YZ'[index-1],(radial[:,index].max()+radial[:,index].min())/2,0)
    for end in ('front','rear'):
        delta = pivots[end+'_left']-pivots[end+'_right']
        check(end+'_track',left*delta[0],dims[end+'_track'])
        check(end+'_axle_longitudinal_offset',delta[1],0)
    for side in ('left','right'):
        check(side+'_wheelbase',pivots['rear_'+side][1]-pivots['front_'+side][1],dims['wheelbase'])


def main():
    parser = argparse.ArgumentParser(description='Audit an exported vehicle GLB in a fresh Blender scene.')
    for name in ('input','spec','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.output.resolve() in (args.input.resolve(),args.spec.resolve()):
        raise ValueError('The report must have its own output path')
    report = {'ok':False, 'errors':[]}
    try:
        audit(args.input.resolve(),json.loads(args.spec.read_text(encoding='utf8')),report)
    except Exception as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
    report['ok'] = not report['errors']
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print('Vehicle audit:', 'PASS' if report['ok'] else 'FAIL', str(args.output),flush=True)
    if not report['ok']:
        raise RuntimeError('Vehicle audit failed: '+'; '.join(report['errors']))


if __name__=='__main__':
    main()

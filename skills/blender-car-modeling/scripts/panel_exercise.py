"""Build one stage of an original, metre-scale compact coupe in Blender.

blender -b --factory-startup --python-exit-code 1 -P panel_exercise.py -- OUTPUT --stage panels

Stages: layout (wheel pivots and axles), surfaces (continuous reference body),
panels (separate hood and arched fenders with a nominal 3.5 mm gap). Each run
writes <stage>.blend and <stage>.glb. The final stage fits exercise-spec.json.
Run in a fresh background Blender process. Wheels rotate around their local X.
"""
import argparse
from functools import lru_cache
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector


FRONT, REAR, COWL = -2.085, 2.165, -.62
AXLE, TRACK, RADIUS = 1.280, .770, .325
GAP = .0035
# Each design section gives longitudinal position, maximum half-width and deck height.
SECTIONS = [
    (FRONT,.723,.541),(-1.96,.819,.587),(-1.68,.901,.710),
    (-AXLE,.920,.755),(-.89,.904,.776),(COWL,.894,.787),
    (0,.884,.788),(.73,.899,.780),(AXLE,.920,.764),
    (1.74,.898,.747),(2.03,.838,.722),(REAR,.758,.690)
]


def material(name, color, metal=0, roughness=.4, coat=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',roughness),('Coat Weight',coat)]:
        shader.inputs[key].default_value=value
    return mat


class SurfaceMesh:
    def __init__(self):
        self.vertices=[];self.faces=[];self.material_ids=[]
        self.index={}

    def vertex(self,point):
        key=tuple(round(axis,8) for axis in point)
        index=self.index.get(key)
        if index is None:
            index=len(self.vertices);self.vertices.append(tuple(point));self.index[key]=index
        return index

    def face(self,points,material_id=0):
        ids=list(dict.fromkeys(self.vertex(point) for point in points))
        if len(ids)>=3:
            self.faces.append(ids);self.material_ids.append(material_id)

    def strip(self,rows,material_id=0):
        for a,b in zip(rows,rows[1:]):
            for j in range(len(a)-1):
                self.face([a[j],a[j+1],b[j+1],b[j]],material_id)

    def object(self,name,materials,smooth=True):
        data=bpy.data.meshes.new(name);data.from_pydata(self.vertices,[],self.faces);data.update()
        obj=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(obj)
        for mat in materials:data.materials.append(mat)
        for poly,idx in zip(data.polygons,self.material_ids):
            poly.material_index=idx;poly.use_smooth=smooth
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
        data.update();data.set_sharp_from_angle(angle=math.radians(38))
        return obj


def samples(a,b,n):
    return [a+(b-a)*i/n for i in range(n+1)]


@lru_cache(maxsize=4096)
def section(y,column):
    ys=[v[0] for v in SECTIONS];values=[v[column] for v in SECTIONS]
    if y<=ys[0]:return values[0]
    if y>=ys[-1]:return values[-1]
    i=next(j for j in range(len(ys)-1) if ys[j]<=y<=ys[j+1])
    slopes=[(values[j+1]-values[j])/(ys[j+1]-ys[j]) for j in range(len(ys)-1)]
    def tangent(j):
        if j==0:return slopes[0]
        if j==len(ys)-1:return slopes[-1]
        a,b=slopes[j-1:j+1]
        return 2*a*b/(a+b) if a*b>0 else 0
    span=ys[i+1]-ys[i];t=(y-ys[i])/span
    return ((2*t**3-3*t*t+1)*values[i]+(t**3-2*t*t+t)*span*tangent(i)
            +(-2*t**3+3*t*t)*values[i+1]+(t**3-t*t)*span*tangent(i+1))


def top_z(x,y):
    w=section(y,1);u=min(1,abs(x)/w)
    t=max(0,min(1,(y-FRONT)/(COWL-FRONT)))
    ridge=math.exp(-((u-(.64+.11*t))/.135)**2)
    return section(y,2)+.028*(1-u*u)-.018*u**10+.021*(math.sin(math.pi*t)**2)*ridge


def seam_x(y):
    t=max(0,min(1,(y-FRONT)/(COWL-FRONT)))
    return section(y,1)*(.62+.12*t*t*(3-2*t))


@lru_cache(maxsize=2048)
def edges(y):
    # Offset in the surface tangent plane perpendicular to the seam. Both
    # samples use the same y-station; compensate for the angle of the seam.
    eps=.0001;x=seam_x(y)
    dx=(top_z(x+eps,y)-top_z(x-eps,y))/(2*eps)
    dy=(seam_x(y+eps)-seam_x(y-eps))/(2*eps)
    dz=(top_z(seam_x(y+eps),y+eps)-top_z(seam_x(y-eps),y-eps))/(2*eps)
    tangent=Vector((dy,1,dz));across=Vector((1,0,dx))
    half=.5*GAP*tangent.length/across.cross(tangent).length
    return x-half,x+half


def arch_height(y):
    d=min(abs(y-AXLE),abs(y+AXLE))
    if d<=.348:return RADIUS+math.sqrt(.357**2-d*d)
    if d>=.384:return .148
    t=(d-.348)/.036
    h=RADIUS+math.sqrt(.357**2-.348**2)
    return (2*t**3-3*t*t+1)*h+(t**3-2*t*t+t)*.036*(-.348/math.sqrt(.357**2-.348**2))+(-2*t**3+3*t*t)*.148


def side(y,v,sign):
    w=section(y,1)
    between_axles=max(0,1-(y/1.08)**4)
    side_scallop=.040*between_axles*math.sin(math.pi*v)**2
    return (sign*(w-.042*v*v-side_scallop),y,(1-v)*top_z(w,y)+v*arch_height(y))


def stations():
    knots={v[0] for v in SECTIONS}|set(samples(FRONT,REAR,120))|{COWL}
    for a in (-AXLE,AXLE):
        knots.update(a+.348*math.sin(-math.pi/2+math.pi*i/60) for i in range(61))
        for k in (.348,.358,.368,.378,.384):knots.update((a-k,a+k))
    return sorted({round(y,8) for y in knots})


def wheel(name,sign,y):
    model=SurfaceMesh();circ=80
    def ring(depth,r):
        return [(sign*depth,r*math.cos(math.tau*i/circ),r*math.sin(math.tau*i/circ)) for i in range(circ+1)]
    def revolve(profile,idx):
        rows=[ring(x,r) for x,r in profile]
        model.strip(rows+[rows[0]],idx)
    revolve([(-.095,.248),(-.106,.268),(-.106,.295),(-.086,.317),(-.058,RADIUS),
             (.058,RADIUS),(.086,.317),(.106,.295),(.106,.268),(.095,.248)],0)
    revolve([(-.082,.241),(-.082,.252),(.098,.252),(.101,.246),(.095,.238),(.073,.232)],1)
    revolve([(.051,.0001),(.051,.058),(.073,.061),(.082,.052),(.082,.0001)],1)
    revolve([(.017,.045),(.017,.193),(.030,.193),(.030,.045)],2)
    for i in range(6):
        a=math.tau*i/6
        def p(r,t,x):
            return (sign*x,r*math.cos(a)-t*math.sin(a),r*math.sin(a)+t*math.cos(a))
        rows=[]
        for r,t,h,x in [(.048,0,.028,.075),(.150,.008,.019,.073),(.240,.027,.033,.087)]:
            rows.append([p(r,t-h,x-.018),p(r,t+h,x-.018),p(r,t+h,x),p(r,t-h,x),p(r,t-h,x-.018)])
        model.strip(rows,1);model.face(rows[0][:-1],1);model.face(rows[-1][:-1],1)
    obj=model.object(name,[tyre,alloy,trim]);obj.location=(sign*TRACK,y,RADIUS)
    obj['spin_axis_local']=[1.,0.,0.]


def layout():
    root=bpy.data.objects.new('Vehicle origin',None);bpy.context.scene.collection.objects.link(root)
    root.empty_display_type='PLAIN_AXES';root.empty_display_size=.22
    for letter,y in [('f',-AXLE),('r',AXLE)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.016,depth=2*TRACK,location=(0,y,RADIUS),rotation=(0,math.pi/2,0))
        obj=bpy.context.object;obj.name='Axle.Front' if letter=='f' else 'Axle.Rear';obj.data.materials.append(trim)
        for sign,side_name in [(1,'l'),(-1,'r')]:wheel('wheel_'+letter+side_name,sign,y)


def sheet(model,ys,span):
    rows=[]
    for y in ys:
        a,b=span(y)
        rows.append([(x,y,top_z(x,y)) for x in samples(a,b,24)])
    model.strip(rows)


def flanks(model,ys,sign):
    model.strip([[side(y,v,sign) for v in (0,.15,.46,.77,1)] for y in ys])
    # The actual wheel opening turns under into an inboard flange.
    rim=[side(y,1,sign) for y in ys]
    model.strip([[p,(p[0]-.027*sign,p[1],p[2]+.002)] for p in rim],1)


def underbody():
    model=SurfaceMesh()
    model.face([(-.62,FRONT+.045,.146),(.62,FRONT+.045,.146),(.62,REAR-.045,.146),(-.62,REAR-.045,.146)])
    for sign in (-1,1):
        for axle_y in (-AXLE,AXLE):
            inner=[];outer=[]
            for y in samples(axle_y-.384,axle_y+.384,80):
                z=arch_height(y)+.001
                inner.append((sign*.635,y,z))
                p=side(y,1,sign);outer.append((p[0]-sign*.026,y,z))
            model.strip([[a,b] for a,b in zip(inner,outer)])
            model.face([*inner,(sign*.635,inner[-1][1],.146),(sign*.635,inner[0][1],.146)])
    model.object('Wheelhouse liners and floor',[trim])


def surface_body(split):
    ys=stations();nose=[y for y in ys if y<=COWL];rear=[y for y in ys if y>=COWL]
    if not split:
        shell=SurfaceMesh();sheet(shell,ys,lambda y:(-section(y,1),section(y,1)))
        for sign in (-1,1):flanks(shell,ys,sign)
        shell.object('Reference shell',[paint,trim])
        return
    hood=SurfaceMesh()
    sheet(hood,nose,lambda y:(-edges(y)[0],edges(y)[0]))
    for sign in (-1,1):
        seam=[(sign*edges(y)[0],y,top_z(edges(y)[0],y)) for y in nose]
        hood.strip([[p,(p[0]-.0007*sign,p[1],p[2]-.0045)] for p in seam],1)
    for y in (FRONT,COWL):
        x=edges(y)[0];direction=1 if y==FRONT else -1
        line=[(u,y,top_z(u,y)) for u in samples(-x,x,24)]
        hood.strip([[p,(p[0],y+.0012*direction,p[2]-.0055)] for p in line],1)
    hood.object('Hood',[paint,trim])
    rear_body=SurfaceMesh();sheet(rear_body,rear,lambda y:(-section(y,1),section(y,1)))
    for sign in (-1,1):
        flanks(rear_body,rear,sign)
        fender=SurfaceMesh()
        sheet(fender,nose,lambda y:(sign*edges(y)[1],sign*section(y,1)))
        flanks(fender,nose,sign)
        lip=[(sign*edges(y)[1],y,top_z(edges(y)[1],y)) for y in nose]
        fender.strip([[p,(p[0]+.0007*sign,p[1],p[2]-.0045)] for p in lip],1)
        fender.object('Fender.L' if sign==1 else 'Fender.R',[paint,trim])
        backing=SurfaceMesh()
        backing.strip([[(sign*x,y,top_z(x,y)-.007) for x in (edges(y)[0]-.001,edges(y)[1]+.001)] for y in nose])
        backing.object('Hood seal.L' if sign==1 else 'Hood seal.R',[trim])
    rear_body.object('Rear body and sills',[paint,trim])


def end_face(y,front):
    model=SurfaceMesh();w=section(y,1)
    us=(-1,-.90,-.55,-.47,0,.47,.55,.90,1);qs=(0,.14,.25,.48,.84,1)
    inward=1 if front else -1
    def point(u,v,depth=0):
        x=u*(w-.042*v*v)
        z=(1-v)*top_z(abs(u)*w,y)+v*.148
        return (x,y+inward*(.035*v*(1-v)*(1-u*u)+depth),z)
    for a,b in zip(us,us[1:]):
        for q,r in zip(qs,qs[1:]):
            mid=abs((a+b)/2)
            corners=[(a,q),(b,q),(b,r),(a,r)]
            light=.55<mid<.90 and q==.14
            grille=front and mid<.47 and q==.48
            if light or grille:
                depth=.016 if light else .054
                outer=[point(u,v) for u,v in corners]
                inner=[point(u,v,depth) for u,v in corners]
                for j in range(4):model.face([outer[j],outer[(j+1)%4],inner[(j+1)%4],inner[j]],1)
                model.face(inner,2 if light else 1)
            else:model.face([point(u,v) for u,v in corners],0)
    model.object('Front valance' if front else 'Rear valance',[paint,trim,headlamp if front else taillamp],False)


def cabin():
    # Top rails and pillars share exact boundary coordinates with the glazing.
    rows=[(-.65,.686,.806),(-.61,.679,.842),(-.24,.605,1.191),(-.19,.596,1.226),
          (-.04,.589,1.257),(.27,.589,1.270),(.50,.597,1.263),(.62,.611,1.232),
          (.67,.619,1.205),(1.20,.704,.881),(1.27,.714,.837)]
    us=(-1,-.91,-.64,0,.64,.91,1);levels=(0,.12,.90,1)
    shell=SurfaceMesh()
    def roof(r,u):
        y,w,z=r;return (w*u,y,z-.035*u*u)
    def wall(r,v,sign):
        y,w,z=r;belt_x=.748-.017*abs(y-.2);belt_z=top_z(belt_x,y)+.002
        return (sign*((1-v)*belt_x+v*w),y,belt_z*(1-v)+v*(z-.035))
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        for u,t in zip(us,us[1:]):
            glass=(i in (1,8) and abs((u+t)/2)<.91)
            shell.face([roof(a,u),roof(a,t),roof(b,t),roof(b,u)],int(glass))
        for sign in (-1,1):
            for v,t in zip(levels,levels[1:]):
                glass=(1<=i<=8 and i!=5 and v==.12)
                shell.face([wall(a,v,sign),wall(a,t,sign),wall(b,t,sign),wall(b,v,sign)],int(glass))
    for r in (rows[0],rows[-1]):
        shell.face([wall(r,0,-1),wall(r,0,1),*reversed([roof(r,u) for u in us])])
    shell.object('Cabin and glazing',[paint,glazing])


parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path);parser.add_argument('--stage',choices=('layout','surfaces','panels'),required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
args.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
bpy.context.preferences.filepaths.save_version=0
paint=material('Satin mineral blue',(.177,.248,.274),.62,.31,.38)
tyre=material('Tyre',(.016,.018,.019),0,.78)
alloy=material('Wheel alloy',(.29,.31,.32),.83,.30)
trim=material('Dark trim',(.025,.030,.032),.10,.50)
glazing=material('Smoked glazing',(.030,.053,.061),.25,.17,.28)
headlamp=material('Front optics',(.53,.60,.62),.48,.21,.12)
taillamp=material('Rear optics',(.29,.020,.026),.28,.25,.16)
layout()
if args.stage!='layout':
    surface_body(args.stage=='panels');underbody();end_face(FRONT,True);end_face(REAR,False);cabin()
scene['exercise_stage']=args.stage
scene['nominal_panel_gap_m']=GAP
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str((args.output/(args.stage+'.blend')).resolve()))
bpy.ops.export_scene.gltf(filepath=str((args.output/(args.stage+'.glb')).resolve()),
                         export_format='GLB',export_yup=True,export_extras=True,
                         export_cameras=False,export_lights=False)

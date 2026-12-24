"""Studio renders of the STEP models in Blender (Cycles). Copyright (c) 2026 Alen Mammen Varghese. SPDX-License-Identifier: MIT
blender -b -P tools/render/render_model.py -- MESHES.pkl OUT_DIR VIEW THEME [--samples N] [--scale PERCENT] [--frames A:B]
MESHES.pkl: tessellated STEP assembly, a list of dict(name, V [mm], F), the layout used by paper/cad-renders/load_step.py.
VIEW: hero card anatomy drive bench bench-mount strokes motion.   THEME: light dark.
Geometry is used as exported. Colours and finishes are display choices, not material specifications.
Moving parts follow paper/model/inputs/body-motion-map.json and the exact four-bar closure. Torsion bars and wiring are hidden in moved poses,
because no deformed shape is available for them."""
import bpy,sys,re,json,math,pickle,argparse,os
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser(); [ap.add_argument(x) for x in ('meshes','out','view','theme')]
ap.add_argument('--samples',type=int,default=256); ap.add_argument('--scale',type=int,default=100); ap.add_argument('--frames',default='')
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]); DARK=a.theme=='dark'; U=.01   # 1 Blender unit = 100 mm
norm=lambda s:re.sub(r'[^\x20-\x7e]+','.',s); clean=lambda s:re.sub(r'^WM1 \| (PC35 \. )?','',norm(s))

def kind(n):
    n=n.lower()
    if n.startswith('ge '):
        if re.search(r'panel|retainer|_retain|bedding|seam closure|door|jamb|latch|interlock|flag|hinge|lockout|lock |guard|deadbolt|gland|baffle|transfer|console|cable|crush sleeve|illumination|lightmount|saddle|actuator|isolator',n): return None
        if 'lens' in n: return 'glass'
        if 'camera envelope' in n: return 'black'
        if re.search(r'screw|nut|washer|pin',n): return 'steel'
        return 'alu'
    if n.startswith('fx_'):
        if 'cable' in n: return 'black'
        if '_sensor' in n: return 'sensor'
        if 'adapter' in n: return 'plum'
        if 'pad' in n: return 'peek'
        if re.search(r'm\d+(_|x| )|dowel|nut|tie',n) and 'keeper |' not in n: return 'steel'
        return 'alu'
    if 'membrane' in n: return 'film'
    if 'torsion bar' in n: return 'bar'
    if 'regulator' in n or 'aio' in n and 'shelf' not in n: return 'pcb'
    if re.search(r'phase[lr]$|phasesleeve|servo(signal)?[lr]$|reginput|regoutput|batterylead|bus(insulation)?\d',n): return 'wire'
    if 'bonded' in n: return 'steel'
    if re.search(r'population|\bbt\d$|plug[lr]$|mate',n): return 'black'
    if 'antenna' in n or 'lead' in n and 'leading' not in n or 'reginput' in n: return 'black'
    if 'motor' in n and not re.search('yoke|screw|bond',n): return 'motor'
    if 'servo envelope' in n: return 'black'
    if 'battery reserved' in n or re.search(r'battery$',n): return 'battery'
    if re.search(r'strap\d|strapbacker|pad|liner|lace',n): return 'fabric'
    if re.search(r'film|bond|annulus',n): return 'glue'
    if 'peek' in n or 'carrier' in n and not re.search('nut|screw|pin|pushrod|socket',n): return 'peek'
    if 'steel' in n: return 'steel'
    if re.search(r'pom|horn$',n): return 'pom'
    if 'bronze' in n or 'bushing' in n or 'bearing sleeve' in n: return 'bronze'
    if re.search(r'tower|sideplate|crossbeam|leadingedge|preform|fork|tray|shelf|seat|ledge|lap|hanger|gusset|bracket|cage|comb|lip|cradle|anchor|coupler|spacer|adapter|bridge|web|lid|clampcover|clampsaddle',n) and not re.search('nut|screw',n): return 'carbon'
    return 'steel'

# ---- rigid motion of every moving part
A=.004; G=.005; C=.0035; CR=.001626373275885983; PH=.404826735716171; MEAN=-2.366540495797631
def linkage(th):
    c=np.array([-G+CR*math.cos(th),CR*math.sin(th)]); d=np.hypot(*c); x=(A*A-C*C+d*d)/(2*d); r=(x*c+math.sqrt(A*A-x*x)*np.array([-c[1],c[0]]))/d
    return math.atan2(r[1],r[0]),c+[.025,-.003],math.atan2(r[1]-c[1],r[0]-c[0])
K0=linkage(PH)
bodies=json.loads((R/'paper/model/inputs/body-motion-map.json').read_text(encoding='utf-8'))['bodies']
labels={norm(x['label']):x['id'] for x in json.loads((R/'paper/model/inputs/mass-properties.json').read_text(encoding='utf-8'))}
def group(name):
    b=bodies.get(labels.get(norm(name)))
    if not b or b['phase']=='fixed_neutral_steering' or b['classification'].startswith('stationary'): return 'fixed'
    if b['phase'].startswith('coupler'): return 'coupler'+b['hand']
    kindof='drive' if 'rotor' in b['phase'] else 'root'
    return json.dumps([kindof,b['axis_m'][0]*1e3,b['axis_m'][1]*1e3,b['angle_multiplier']])
def pose(g,th):
    if g=='fixed': return Matrix()
    beta,c,gam=linkage(th)
    if g.startswith('coupler'):
        s=1 if g[-1]=='R' else -1; T=lambda p:Matrix.Translation((s*p[0]*1e3*U,p[1]*1e3*U,0)); return T(c)@Matrix.Rotation(s*(gam-K0[2]),4,'Z')@T(-K0[1])
    k,x,y,m=json.loads(g); ang=m*((beta-MEAN) if k=='root' else th-PH); T=Matrix.Translation((x*U,y*U,0)); return T@Matrix.Rotation(ang,4,'Z')@T.inverted()

# ---- scene
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(name,col,rough,metal=0,coat=0,alpha=1,bevel=.04,noise=0,ior=1.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; b=n.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.12; I['Alpha'].default_value=alpha; I['IOR'].default_value=ior
    if bevel:
        v=n.nodes.new('ShaderNodeBevel'); v.samples=4; v.inputs['Radius'].default_value=bevel*U; n.links.new(v.outputs[0],I['Normal'])
    if noise:
        t=n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=noise; t.inputs['Detail'].default_value=4; g=n.nodes.new('ShaderNodeTexCoord'); n.links.new(g.outputs['Object'],t.inputs['Vector'])
        q=n.nodes.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value=rough-.09; q.inputs['To Max'].default_value=rough+.09; n.links.new(t.outputs[0],q.inputs['Value']); n.links.new(q.outputs[0],I['Roughness'])
    return m
lift=1.9 if DARK else 1.
c3=lambda r,g,b,k=lift:(r*k,g*k,b*k); big=a.view.startswith('bench'); bv=.25 if a.view=='bench' else .06
MATS=dict(carbon=mat('carbon',c3(.017,.018,.020),.36,0,.35,noise=60),steel=mat('steel',(.50,.51,.53),.24,1),alu=mat('alu',(.36,.37,.385),.38,1,bevel=bv,noise=9),
 sensor=mat('sensor',(.45,.46,.48),.2,1),bar=mat('bar',(.24,.022,.055) if not DARK else (.55,.07,.14),.24,.55,.5),motor=mat('motor',c3(.03,.031,.034),.3,.6,.2),black=mat('black',c3(.022,.022,.024),.45),
 pcb=mat('pcb',(.012,.085,.045) if not DARK else (.02,.14,.075),.38,0,.5),battery=mat('battery',c3(.035,.042,.055),.42,0,.25),peek=mat('peek',(.44,.30,.15),.42),pom=mat('pom',(.72,.70,.65),.36),
 bronze=mat('bronze',(.62,.36,.13),.3,1),fabric=mat('fabric',(.20,.17,.12),.8),glue=mat('glue',c3(.05,.045,.035),.35),wire=mat('wire',c3(.03,.03,.033),.4),plum=mat('plum',(.105,.022,.036) if not DARK else (.17,.04,.06),.3,.45,.3,bevel=bv),glass=mat('glass',(.02,.02,.03),.05,0,1))
f=bpy.data.materials.new('film'); f.use_nodes=True; n=f.node_tree; o=n.nodes['Material Output']; n.nodes.remove(n.nodes['Principled BSDF'])
def nd(t,**k):
    x=n.nodes.new(t); [setattr(x.inputs[i],'default_value',v) for i,v in k.items()]; return x
tr=nd('ShaderNodeBsdfTransparent',Color=(.97,.94,.89,1) if not DARK else (.9,.88,.84,1)); body=nd('ShaderNodeBsdfTranslucent',Color=(.90,.76,.58,1)); df=nd('ShaderNodeBsdfDiffuse',Color=(.90,.78,.61,1)); gl=nd('ShaderNodeBsdfGlossy',Color=(1,1,1,1),Roughness=.42)
m1=nd('ShaderNodeMixShader',Fac=.5); n.links.new(df.outputs[0],m1.inputs[1]); n.links.new(body.outputs[0],m1.inputs[2])
m2=nd('ShaderNodeMixShader',Fac=.27 if not DARK else .24); n.links.new(tr.outputs[0],m2.inputs[1]); n.links.new(m1.outputs[0],m2.inputs[2])
fr=nd('ShaderNodeFresnel',IOR=1.45); m3=nd('ShaderNodeMixShader'); n.links.new(fr.outputs[0],m3.inputs[0]); n.links.new(m2.outputs[0],m3.inputs[1]); n.links.new(gl.outputs[0],m3.inputs[2]); n.links.new(m3.outputs[0],o.inputs['Surface']); MATS['film']=f

moving=a.view in('motion','strokes'); G_={}
for p in pickle.load(open(a.meshes,'rb')):
    nm=clean(p['name']); k=kind(nm); c0=p['V'].mean(0)
    if k is None or (moving and k in('bar','wire')): continue
    if a.view=='drive' and not (c0[0]>2 and ('PC35' in p['name'] or 'MotorR' in nm or re.search(r'R (Front|Rear) |R TowerPreform',nm)) and not nm.startswith('SI2 . L') and 'Left' not in nm): continue
    if a.view=='bench-mount' and (nm.startswith('GE') or not np.all(np.abs(c0-[20,10,-60])<[170,120,260])): continue
    G_.setdefault((k,group(p['name']) if moving else 'fixed'),[]).append(p)
objs=[]
for (k,g),ps in G_.items():
    V=[];F=[];q=0
    for p in ps: V.append(p['V']*U); F.append(p['F']+q); q+=len(p['V'])
    V=np.vstack(V).astype(np.float32); F=np.vstack(F).astype(np.int32); me=bpy.data.meshes.new(k)
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype=np.int32)); me.update(calc_edges=True); me.validate()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(28)); me.materials.append(MATS[k]); ob=bpy.data.objects.new(k,me); sc.collection.objects.link(ob); objs.append((ob,g,V))
def set_pose(th):
    for ob,g,_ in objs: ob.matrix_world=pose(g,th)
def points(th=None):
    out=[]
    for ob,g,V in objs:
        v=V[::7] if len(V)>4000 else V
        if th is not None and g!='fixed': M=np.array(pose(g,th)); v=v@M[:3,:3].T+M[:3,3]
        out.append(v)
    return np.vstack(out)

VIEWS=dict(hero=((.62,-1.25,.62),(1600,1200),.90),card=((.62,-1.25,.62),(1200,900),.93),anatomy=((0,-1,0),(1600,1200),.84),drive=((-.75,-1.5,.62),(1600,1200),None),
 bench=((1.05,-1.35,.80),(1600,1200),.84),strokes=((.45,-1.25,.75),(600,600),.90),motion=((.62,-1.25,.62),(1280,960),.86)); VIEWS['bench-mount']=((-.70,-1.4,.55),(1600,1200),.86)
d,(W,H),fill=VIEWS[a.view]; d=Vector(d).normalized(); cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
co.rotation_euler=d.to_track_quat('Z','Y').to_euler(); Rm=np.array(d.to_track_quat('Z','Y').to_matrix()); cam.sensor_width=36; cam.lens=85; cam.clip_end=500
P=np.vstack([points(PH+2*math.pi*i/12) for i in range(12)]) if moving else points()
if a.view=='drive':
    P=P[P[:,0]<34*U]; P=P[P[:,2]>-20*U]; fill=.93   # frame the drive; the wings run out of the picture
if a.view=='bench-mount': P=P[P[:,2]>-115*U]   # frame the sensor and article; the column runs out of the picture
lo=P[:,2].min(); q=P@Rm; ctr=(q.max(0)+q.min(0))/2; size=(q.max(0)-q.min(0))
if a.view=='anatomy': cam.type='ORTHO'; cam.ortho_scale=max(size[0],size[1]*W/H)/fill; co.location=Vector(Rm@ctr)+d*20
else:
    tx=18/cam.lens; ty=tx*H/W; dist=20.
    for _ in range(40):   # centre the projected outline and fill the frame
        z=dist-(q[:,2]-ctr[2]); x=(q[:,0]-ctr[0])/z/tx; y=(q[:,1]-ctr[1])/z/ty
        ctr[0]+=(x.max()+x.min())/2*tx*dist; ctr[1]+=(y.max()+y.min())/2*ty*dist; dist*=max((x.max()-x.min())/2,(y.max()-y.min())/2)/fill
    co.location=Vector(Rm@ctr)+d*dist
span=float(size[:2].max()); tgt=Vector(Rm@ctr)
def area(dirc,dist,size,power,col=(1,1,1),sy=None):
    l=bpy.data.lights.new('a','AREA'); l.energy=power*span*span; l.size=size*span; l.color=col
    if sy: l.shape='RECTANGLE'; l.size_y=sy*span
    o=bpy.data.objects.new('a',l); v=Vector(dirc).normalized(); o.location=tgt+v*dist*span; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.visible_camera=False; sc.collection.objects.link(o)
Rc=Matrix([[*r] for r in Rm]); cv=lambda x,y,z:Rc@Vector((x,y,z))
area(cv(-.8,1.1,.75),1.7,1.1,34,(1,.97,.93)); area(cv(1.2,.25,.5),1.8,.5,13,(.92,.96,1),1.6); area(cv(.7,.7,-1.1),1.8,.35,30 if DARK else 20,(1,1,1),1.6); area(cv(-1.1,.1,-.8),1.8,.3,26 if DARK else 12,(.9,.95,1),1.6)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.985,.96,1); w.node_tree.nodes['Background'].inputs[1].default_value=.22 if DARK else .62
if a.view not in('anatomy','drive','bench-mount') and not DARK:
    bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,lo-(.002 if big else .45))); pl=bpy.context.object; pl.is_shadow_catcher=True; pl.visible_glossy=False
sc.render.engine='CYCLES'; cy=sc.cycles; cy.samples=a.samples; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.012; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=10; cy.transparent_max_bounces=24; cy.sample_clamp_indirect=6
pr=bpy.context.preferences.addons['cycles'].preferences
for t in('OPTIX','CUDA'):
    try:
        pr.compute_device_type=t; pr.get_devices(); on=[x for x in pr.devices if x.type==t]
        if on:
            for x in pr.devices: x.use=x.type==t
            cy.device='GPU'; print('device',t,on[0].name); break
    except Exception as e: print(t,e)
sc.render.film_transparent=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.25 if DARK else .35
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=a.scale; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.use_persistent_data=True
os.makedirs(a.out,exist_ok=True)
def shot(name): sc.render.filepath=f'{a.out}/{name}-{a.theme}.png'; bpy.ops.render.render(write_still=True)
if a.view=='strokes':
    th=np.linspace(0,2*math.pi,7201); b=np.array([linkage(t)[0]-MEAN for t in th]); k=[int(b.argmax()),None,int(b.argmin())]; k[1]=min(range(len(b)),key=lambda i:abs(b[i]))
    for i,j in enumerate(k): print('stroke',i,'right front root angle deg',math.degrees(b[j])); set_pose(th[j]); shot(f'strokes{i}')
elif a.view=='motion':
    i0,i1=map(int,(a.frames or '0:60').split(':'))
    for i in range(i0,i1): set_pose(PH+2*math.pi*i/60); shot(f'motion{i:03d}')
else: shot(a.view)

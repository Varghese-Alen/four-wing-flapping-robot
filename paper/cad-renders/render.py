"""Offscreen technical renders of the STEP models on a white background (pyrender + EGL)."""
import os, re, pickle, numpy as np
os.environ.setdefault('PYOPENGL_PLATFORM', 'egl')
import pyrender, trimesh
from PIL import Image, ImageFilter

CARBON=(0.17,0.17,0.18); STEEL=(0.66,0.68,0.71); BAR=(0.70,0.12,0.18); PEEK=(0.80,0.68,0.50)
POM=(0.90,0.89,0.85); MOTOR=(0.25,0.27,0.30); SERVO=(0.30,0.42,0.55); PCB=(0.16,0.42,0.24)
BATT=(0.45,0.50,0.56); MEMB=(0.62,0.74,0.86); BRONZE=(0.72,0.52,0.25); GREY=(0.55,0.57,0.60)

def classify(name):
    n=name.lower()
    if 'membrane' in n: return 'memb'
    if 'torsion bar' in n: return 'bar'
    if re.search(r'coupler 3_5mm|integral crank|integral root gear shaft and arms',n): return 'fourbar'
    if re.search(r'film|lace|bond|liner|annulus',n): return 'skip'
    if 'motor' in n and 'yoke' not in n and 'screw' not in n: return 'motor'
    if 'servo envelope' in n or re.search(r'\bservo[lr]\b',n): return 'servo'
    if re.search(r'aio|population|regulator|antenna|\bbt\d',n): return 'pcb'
    if 'battery reserved' in n: return 'batt'
    if 'peek' in n or 'carrier with' in n: return 'peek'
    if 'pom' in n or 'horn' in n: return 'pom'
    if 'bronze' in n: return 'bronze'
    if re.search(r'tower|sideplate|crossbeam|leadingedge|ribpreform|preform|fork|tray|shelf|seat|ledge|lap|hanger|gusset|bracket|cage|loopcomb|lip|plug|loopshelf|anchor|cradle|aioshelf|regshelf',n): return 'carbon'
    return 'steel'

COL=dict(fourbar=(0.93,0.55,0.13),memb=MEMB,bar=BAR,motor=MOTOR,servo=SERVO,pcb=PCB,batt=BATT,peek=PEEK,pom=POM,bronze=BRONZE,carbon=CARBON,steel=STEEL,grey=GREY)

def load(pkl, classify_fn=classify, keep=None):
    P=pickle.load(open(pkl,'rb')); groups={}
    for p in P:
        if keep is not None and not keep(p): continue
        c=classify_fn(p['name'])
        if c=='skip': continue
        groups.setdefault(c,[]).append(p)
    meshes={}
    for c,ps in groups.items():
        V=[];F=[];o=0
        for p in ps: V.append(p['V']); F.append(p['F']+o); o+=len(p['V'])
        meshes[c]=trimesh.Trimesh(np.vstack(V),np.vstack(F),process=False)
    return meshes

def look_at(eye,target,up=(0,0,1)):
    eye=np.array(eye,float); target=np.array(target,float); f=target-eye; f/=np.linalg.norm(f)
    r=np.cross(f,up); r/=np.linalg.norm(r); u=np.cross(r,f)
    M=np.eye(4); M[:3,0]=r; M[:3,1]=u; M[:3,2]=-f; M[:3,3]=eye; return M

def render(meshes, direction, target, size=(1600,1200), mag=None, fov=None, dist=1000, up=(0,0,1),
           ss=2, edge=True, KEY=2.6, memb_alpha=0.35, out=None, crop=True, pad=40):
    W,H=size[0]*ss,size[1]*ss
    sc=pyrender.Scene(bg_color=[1.0,1.0,1.0,1.0],ambient_light=[0.18,0.18,0.18])
    for c,m in meshes.items():
        col=COL.get(c,GREY)
        if c=='memb':
            mat=pyrender.MetallicRoughnessMaterial(baseColorFactor=[*col,memb_alpha],alphaMode='BLEND',metallicFactor=0,roughnessFactor=1,doubleSided=True)
        else:
            met=0.35 if c in('steel','bronze') else 0.05
            mat=pyrender.MetallicRoughnessMaterial(baseColorFactor=[*col,1],metallicFactor=met,roughnessFactor=0.55,doubleSided=True)
        sc.add(pyrender.Mesh.from_trimesh(m,material=mat,smooth=False))
    d=np.array(direction,float); d/=np.linalg.norm(d); eye=np.array(target)+d*dist
    pose=look_at(eye,target,up)
    if fov: cam=pyrender.PerspectiveCamera(yfov=np.deg2rad(fov),aspectRatio=W/H,znear=1,zfar=dist*4)
    else: cam=pyrender.OrthographicCamera(xmag=mag*W/H,ymag=mag,znear=1,zfar=dist*4)
    sc.add(cam,pose=pose)
    # key, fill, rim lights in camera frame
    for dirc,I in [((-0.5,0.8,1.0),KEY),((0.9,-0.2,0.6),KEY*0.4),((0.0,-0.9,-0.4),KEY*0.25)]:
        v=pose[:3,:3]@np.array(dirc); lp=look_at(np.array(target)+v*dist,target,up if abs(np.dot(v/np.linalg.norm(v),up))<0.95 else (0,1,0))
        sc.add(pyrender.DirectionalLight(color=[1.0,1.0,1.0],intensity=I),pose=lp)
    r=pyrender.OffscreenRenderer(W,H)
    col,depth=r.render(sc)
    # opaque-only depth for outlines
    for n in list(sc.mesh_nodes):
        if n.mesh.primitives[0].material.alphaMode=='BLEND': sc.remove_node(n)
    _,dop=r.render(sc); r.delete()
    img=col[...,:3].astype(float)/255
    if edge:
        dd=dop.copy(); bg=dd==0; dd[bg]=dd[~bg].max()*1.5 if (~bg).any() else 1
        gx=np.abs(np.diff(dd,axis=1,append=dd[:,-1:])); gy=np.abs(np.diff(dd,axis=0,append=dd[-1:]))
        rel=np.maximum(gx,gy)/np.maximum(dd,1e-6)
        e=(rel>0.02)|(np.abs(np.diff(bg.astype(int),axis=1,append=0))>0)|(np.abs(np.diff(bg.astype(int),axis=0,append=0))>0)
        e[:2,:]=e[-2:,:]=False; e[:,:2]=e[:,-2:]=False
        E=Image.fromarray((e*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
        e=np.asarray(E).astype(float)/255*0.75
        img=img*(1-e[...,None])+0.08*e[...,None]
    im=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).resize(size,Image.LANCZOS)
    off=(0,0)
    if crop:
        a=np.asarray(im).astype(int).sum(2)<760; ys,xs=np.where(a)
        if len(xs):
            off=(max(xs.min()-pad,0),max(ys.min()-pad,0))
            im=im.crop((off[0],off[1],min(xs.max()+pad,size[0]),min(ys.max()+pad,size[1])))
    if out: im.save(out)
    def proj(p):
        v=np.asarray(p,float)-pose[:3,3]; xm=mag*W/H
        return (size[0]/2*(1+(pose[:3,0]@v)/xm)-off[0], size[1]/2*(1-(pose[:3,1]@v)/mag)-off[1])
    return im, proj

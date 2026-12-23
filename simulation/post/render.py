"""pvpython render.py CASE OUT_DIR t0 t1 STEP view theme  -> PNG frames (1280x960), straight from the OpenFOAM fields
view: wake  = iso-surfaces of Q (vortex cores) coloured by air speed, wing coloured by film pressure
      slice = vorticity on a plane through the wing at 65 % span that travels with the wing"""
from common_pv import *
import paraview.simple
case,out,t0,t1,step,view,theme=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),sys.argv[6],sys.argv[7]
os.makedirs(out,exist_ok=True); BG,INK=THEME[theme]
r=open_case(case); times=[t for t in r.TimestepValues if t0-1e-9<=t<=t1+1e-9][::step]
paraview.simple._DisableFirstRenderCameraReset()
v=CreateView('RenderView'); v.ViewSize=[1280,960]; v.UseColorPaletteForBackground=0; v.BackgroundColorMode='Single Color'; v.Background=BG; v.OrientationAxesVisibility=0; v.EnableRayTracing=0; v.CameraParallelProjection=1
T24=Transform(Input=r); T24.TransformAllInputVectors=1; T24.Transform.Rotate=[0,0,24]
wing=ExtractBlock(Input=T24,Selectors=['//wing']); vol=ExtractBlock(Input=T24,Selectors=['//internalMesh'])
def bar(lut,title,pos):
    b=GetScalarBar(lut,v); b.Title=title; b.ComponentTitle=''; b.TitleColor=INK; b.LabelColor=INK; b.TitleFontSize=18; b.LabelFontSize=16; b.ScalarBarLength=.3; b.ScalarBarThickness=14; b.WindowLocation='Any Location'; b.Orientation='Horizontal'; b.Position=pos; b.AutomaticLabelFormat=0; b.LabelFormat='{:.0f}' ; b.AddRangeLabels=0; b.Visibility=1
if view=='wake':
    c=Contour(Input=vol,ContourBy=['POINTS','Q'],Isosurfaces=[float(os.environ.get('QISO','60000'))]); sp=Calculator(Input=c,ResultArrayName='speed',Function='mag(U)')
    cl=Clip(Input=sp,ClipType='Box'); cl.ClipType.Position=[-.05,-.16,-.2]; cl.ClipType.Length=[.28,.32,.3]; cl.Invert=1
    d=Show(cl,v,'UnstructuredGridRepresentation'); ColorBy(d,('POINTS','speed')); L=GetColorTransferFunction('speed'); L.ApplyPreset('Viridis',True); L.RescaleTransferFunction(0,12); d.Opacity=.55; d.Specular=.2
    pc=Calculator(Input=wing,ResultArrayName='pressure',Function='p*1.225',AttributeType='Cell Data'); w=Show(pc,v); w.BackfaceRepresentation='Cull Frontface'; ColorBy(w,('CELLS','pressure')); M=GetColorTransferFunction('pressure'); M.ApplyPreset('Cool to Warm',True); M.RescaleTransferFunction(-120,120)
    bar(L,'Air speed (m/s)',[.08,.04]); bar(M,'Pressure on wing (Pa)',[.6,.04])
    v.CameraFocalPoint=[.075,-.005,-.055]; v.CameraPosition=[.755,-.955,.49]; v.CameraViewUp=[0,0,1]; v.CameraParallelScale=.125
else:
    s=Slice(Input=vol,SliceType='Plane'); s.SliceType.Origin=[0,0,0]; w=Show(wing,v); ColorBy(w,None); w.AmbientColor=w.DiffuseColor=INK
    wl=Slice(Input=wing,SliceType='Plane'); Hide(wing,v); wd=Show(wl,v); ColorBy(wd,None); wd.AmbientColor=wd.DiffuseColor=INK; wd.LineWidth=6; wd.Ambient=1; wd.Diffuse=0
    cc=Calculator(Input=s,ResultArrayName='spin',Function='0'); d=Show(cc,v); ColorBy(d,('POINTS','spin')); L=GetColorTransferFunction('spin'); lo,hi=((.10,.30,.52),(.55,.10,.16)) if theme=='light' else ((.36,.68,.98),(.98,.48,.34)); L.ColorSpace='RGB'; L.RGBPoints=[-2000,*lo,0,*BG,2000,*hi]; d.Ambient=1; d.Diffuse=0; d.Specular=0
    bar(L,'Spanwise vorticity (1/s)',[.35,.04]); v.CameraParallelScale=.095
ps=v.CameraParallelScale
for i,t in enumerate(times):
    v.ViewTime=t; v.CameraParallelScale=ps
    if view=='slice':
        a=math.radians(rel_angle(t)+24); n=[math.cos(a),math.sin(a),0]; o=[.091*n[0],.091*n[1],0]
        for q in (s,wl): q.SliceType.Origin=o; q.SliceType.Normal=n
        cc.Function=f'vorticity_X*{n[0]:.8f}+vorticity_Y*{n[1]:.8f}'
        # camera holds a fixed centre in the direction of the wing's sweep so the wing visibly travels
        f=[.091*n[0],0,-.036]; v.CameraFocalPoint=f; v.CameraPosition=[f[0]+1,0,-.036]; v.CameraViewUp=[0,0,1]
    Render(v); SaveScreenshot(f'{out}/{i:04d}.png',v,ImageResolution=[1280,960])
print(len(times),'frames',times[0],times[-1])

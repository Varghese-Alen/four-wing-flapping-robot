"""pvpython map_pressure.py CASE TIME OUT_PREFIX : film pressure difference from the OpenFOAM wing patch -> ANSYS table + csv"""
from common_pv import *
from paraview import servermanager as sm
case,t,out=sys.argv[1],float(sys.argv[2]),sys.argv[3]
r=open_case(case,('patch/wing',)); t=min(r.TimestepValues,key=lambda q:abs(q-t)); UpdatePipeline(t,r)
g=CellSize(Input=MergeBlocks(Input=r))
UpdatePipeline(t,g); d=sm.Fetch(g); n=d.GetNumberOfCells()
P=vtk_to_numpy(d.GetPoints().GetData()); p=vtk_to_numpy(d.GetCellData().GetArray('p')); C=np.zeros((n,3)); N=np.zeros((n,3)); A=np.zeros(n)
for i in range(n):
    c=d.GetCell(i); q=P[[c.GetPointId(k) for k in range(c.GetNumberOfPoints())]]; v=.5*sum(np.cross(q[k]-q[0],q[k+1]-q[0]) for k in range(1,len(q)-1)); A[i]=np.linalg.norm(v); N[i]=v/A[i]; C[i]=q.mean(0)
a=math.radians(-rel_angle(t)); R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); C=C@R.T; N=N@R.T; p=p*1.225
# outward-from-fluid normal points INTO the wing: force on wing = sum p n A
F=(p*A)[:,None]*N; print('time',t,'pressure force in wing frame N',F.sum(0),'moment about hinge',(C[:,0]*F[:,1]-C[:,1]*F[:,0]).sum(),'area both sides',A.sum())
xs=np.linspace(.0025,.1375,28); zs=np.linspace(-.0865,-.0015,18); H=np.zeros((28,18)); 
for i,x in enumerate(xs):
    for j,z in enumerate(zs):
        v=0
        for sg in (1,-1):
            m=np.where(N[:,1]*sg>.5)[0]; dd=(C[m,0]-x)**2+(C[m,2]-z)**2; k=np.argsort(dd)[:4]; ww=1/(dd[k]+1e-8); v+=sg*(p[m][k]*ww).sum()/ww.sum()
        H[i,j]=v   # points past the trailing edge keep the nearest wing value; ANSYS only samples inside the planform
np.savetxt(out+'.csv',np.c_[np.repeat(xs,18),np.tile(zs,28),H.ravel()],delimiter=',',header='x_m,z_m,dp_Pa',comments='',fmt='%.6g')
# ANSYS film normal is -y of the CFD wing frame, hence the sign
D,V,ACC=kinematics(np.array([t]),20.)
with open(out+'.inp','w',newline='\n') as f:
    f.write('*DIM,PT,TABLE,28,18,1,X,Y\n'); [f.write(f'PT({i+1},0)={x:.6g}\n') for i,x in enumerate(xs)]; [f.write(f'PT(0,{j+1})={z:.6g}\n') for j,z in enumerate(zs)]
    [f.write(f'PT({i+1},{j+1})={-H[i,j]:.6g}\n') for i in range(28) for j in range(18)]
    f.write(f'OMG={V[0]:.8g}\nALF={ACC[0]:.8g}\n')

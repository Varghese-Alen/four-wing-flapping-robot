"""Fit the CFD hinge torque:  T_air = -(I_a*accel + G*rate|rate|), and compare with the paper's assumed values.
usage: fit_torque.py CASE_DIR FREQ OUT.csv  (kinematics: exact four-bar, zero time at a stroke reversal)"""
import sys,glob,re,json,math; import numpy as np
RHO=1.225; Q3=6.62276e-6; AM=4.55876e-6; G0=7.76737043e-6; IA0=5.627052237572e-6/2
R,GG,L,A=.001626373275885983,.005,.0035,.004; MEAN=-2.366540495797631
def beta(th):
    c=np.stack([-GG+R*np.cos(th),R*np.sin(th)],-1); d=np.linalg.norm(c,axis=-1); x=(A*A-L*L+d*d)/(2*d); h=np.sqrt(A*A-x*x)
    return np.arctan2((x*c[:,1]+h*c[:,0])/d,(x*c[:,0]-h*c[:,1])/d)-MEAN
def load(case):
    t=[];M=[]
    for f in sorted(glob.glob(case+'/postProcessing/forces/*/forces.dat')):
        for l in open(f):
            if l[0]=='#':continue
            v=[float(q) for q in re.findall(r'[-+]?\d[\d.]*(?:[eE][-+]?\d+)?',l)]
            if len(v)>=13: t.append(v[0]);M.append(v[1:13])
    return np.array(t),np.array(M)
def kinematics(t,f):
    g=2*np.pi*np.arange(200000)/200000; th0=g[np.argmax(beta(g))]; w=2*np.pi*f; h=1e-4
    th=th0+w*t; b,p,m=beta(th),beta(th+h),beta(th-h); return b,(p-m)/(2*h)*w,(p-2*b+m)/h**2*w*w
if __name__=='__main__':
    case,f,out=sys.argv[1],float(sys.argv[2]),sys.argv[3]
    t,M=load(case); T=M[:,8]+M[:,11]; d,v,a=kinematics(t,f); per=1/f; res=[]
    np.savetxt(out,np.c_[t*f,np.degrees(d),v,a,T*1e3,M[:,0]+M[:,3],M[:,1]+M[:,4],M[:,2]+M[:,5]],delimiter=',',header='cycle,angle_deg,rate_rad_s,accel_rad_s2,air_torque_mNm,Fx_N,Fy_N,Fz_N',comments='',fmt='%.7g')
    for h in range(int(round(t[-1]*f*2-1e-6))):
        s=(t*f*2>h+1e-9)&(t*f*2<=h+1+1e-9)&(t*f>.02)
        X=np.c_[a[s],v[s]*abs(v[s])]; q,*_=np.linalg.lstsq(X,-T[s],rcond=None); r=-T[s]-X@q
        W=-np.trapezoid(T[s]*v[s],t[s]) if hasattr(np,'trapezoid') else -np.trapz(T[s]*v[s],t[s])
        res.append(dict(half_stroke=h+1,CN=q[1]/(.5*RHO*Q3),added_mass_factor=q[0]/AM,R2=1-r.var()/T[s].var(),peak_mNm=1e3*abs(T[s]).max(),work_mJ=1e3*W,assumed_work_mJ=1e3*np.sum(G0*abs(v[s])**3)*(t[1]-t[0])))
    for r in res: print({k:round(float(x),4) for k,x in r.items()})
    json.dump([{k:float(x) for k,x in r.items()} for r in res],open(out.replace('.csv','.json'),'w'),indent=1)

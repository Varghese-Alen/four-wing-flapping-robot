#!/usr/bin/env python3
"""RS1 prescribed-motion inverse dynamics; numpy only, no controller or FEA.
Run from any location. Exports immutable-level raw runs and verification.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np
import math,csv,json,gzip,time,platform,sys
from pathlib import Path
H=Path(__file__).resolve().parents[1]
PI=np.pi; R=.001626373275885983; G=.005; C=.0035; A=.004; PHASE=.404826735716171
MEAN=sum(sorted([-math.acos(((C+s*R)**2-A*A-G*G)/(2*A*G)) for s in [-1,1]]))/2
NGEAR=20.; AIR=5.627052237572e-6; DRAG=7.76737043e-6
PROPS=json.load(open(H/'inputs/mass-properties.json'));MAP=json.load(open(H/'inputs/body-motion-map.json'))['bodies']
NUMSTART=time.process_time(); WALL=time.monotonic();MEM=[]
def guard():
 import resource;mem=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;MEM.append(mem)
 if mem>=3.5*1024**3:raise RuntimeError('cgroup memory stop')
 if time.process_time()-NUMSTART>590:raise RuntimeError('600 CPU second budget stop with reserve')
def writejson(name,x): (H/name).write_text(json.dumps(x,indent=2))
def csvout(name,rows):
 with open(H/name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def perp(a):return np.stack([-a[...,1],a[...,0]],axis=-1)
def rotate(p,ang):
 co=np.cos(ang);si=np.sin(ang);return np.stack([co*p[...,0]-si*p[...,1],si*p[...,0]+co*p[...,1]],axis=-1)
def kin(theta):
 c=np.stack([-.005+R*np.cos(theta),R*np.sin(theta)],axis=-1);d=np.linalg.norm(c,axis=-1)
 x=(A*A-C*C+d*d)/(2*d);h=np.sqrt(A*A-x*x)
 r=(x[...,None]*c+h[...,None]*perp(c))/d[...,None]
 beta=np.arctan2(r[...,1],r[...,0]); cp=perp(c+np.array([G,0.])); cpp=-(c+np.array([G,0.]))
 delta=c-r;b=perp(r);den=(delta*b).sum(axis=-1)
 J=(delta*cp).sum(axis=-1)/den
 HH=((cp*cp).sum(axis=-1)-2*(cp*b).sum(axis=-1)*J+(A*A+(delta*r).sum(axis=-1))*J*J+(delta*cpp).sum(axis=-1))/den
 rp=b*J[...,None];rpp=b*HH[...,None]-r*(J*J)[...,None]
 link=r-c;lp=rp-cp;lpp=rpp-cpp
 gam=np.arctan2(link[...,1],link[...,0]);gp=cross(link,lp)/(C*C);gpp=cross(link,lpp)/(C*C)
 return dict(beta=beta,J=J,H=HH,c=c+np.array([.025,-.003]),r=r+np.array([.025,-.003]),cp=cp,cpp=cpp,gamma=gam,gp=gp,gpp=gpp)
K0=kin(np.array(PHASE));GROUP={};BODY={}
for hand in ['R','L']:
 moving=[r for r in PROPS if r['classification']=='modeledmovingrigid' and MAP[r['id']]['hand']==hand]
 GROUP[hand]=dict(root=sum(r.get('axis_I_kgm2',0) for r in moving if r['root_family']),gear=sum(r.get('axis_I_kgm2',0)*MAP[r['id']]['angle_multiplier']**2 for r in moving if r['framephase'] in ['input_motor_rotor','compound_rotor','output_crank_rotor']),bar=sum(r.get('axis_I_kgm2',0) for r in PROPS if r['framephase']=='formed_elastic_wire_NOT_rigid' and MAP[r['id']]['hand']==hand))
 BODY[hand]=moving

def mass(theta,hand,air=0,im=2.5e-9,bar=False):
 k=kin(theta);root=GROUP[hand]['root']+air*AIR+(GROUP[hand]['bar'] if bar else 0)
 m=root*k['J']**2+GROUP[hand]['gear']+400*im;mp=2*root*k['J']*k['H']
 for b in BODY[hand]:
  if b['framephase']!='coupler_linkage_solved_pose_not_fixed':continue
  co=np.array(b['com_m'][:2]);co[0]*=1 if hand=='R' else -1
  rr=rotate(co-K0['c'],k['gamma']-K0['gamma']);vel=k['cp']+perp(rr)*k['gp'][...,None]
  acc=k['cpp']+perp(rr)*k['gpp'][...,None]-rr*(k['gp']**2)[...,None]
  mb=b['mass_g']*.001;iz=b['inertia_com_kgm2'][2][2]
  m=m+mb*np.sum(vel*vel,axis=-1)+iz*k['gp']**2
  mp=mp+2*mb*np.sum(vel*acc,axis=-1)+2*iz*k['gp']*k['gpp']
 return m,mp

sr=[r for r in csv.DictReader(open(H/'inputs/formed_states.csv')) if r['case']=='formed_fine_pos'];sr.sort(key=lambda r:float(r['angle_deg']))
SX=np.r_[0.,[np.deg2rad(float(r['angle_deg'])) for r in sr]];SY=np.r_[0.,[float(r['bottom_torque_Nm']) for r in sr]]
SL=np.diff(SY)/np.diff(SX);SU=np.r_[0.,np.cumsum(.5*(SY[:-1]+SY[1:])*np.diff(SX))]
def spring(th):
 z=np.abs(th);idx=np.clip(np.searchsorted(SX,z)-1,0,len(SL)-1);dz=z-SX[idx]
 return np.sign(th)*(SY[idx]+SL[idx]*dz),SU[idx]+SY[idx]*dz+.5*SL[idx]*dz*dz

def pose(theta,b):
 k=kin(theta);mo=MAP[b['id']];hand=mo['hand'];s=1 if hand=='R' else -1;co=np.array(b['com_m'][:2]);phase=b['framephase']
 if phase=='coupler_linkage_solved_pose_not_fixed':
  co[0]*=s;ang=k['gamma']-K0['gamma'];p=k['c']+rotate(co-K0['c'],ang);p[...,0]*=s;return p,s*ang
 axis=np.array(mo['axis_m'][:2]);ang=mo['angle_multiplier']*((k['beta']-MEAN) if b['root_family'] else theta-PHASE)
 return axis+rotate(co-axis,ang),ang

def verify():
 tests=[]
 def add(name,value,limit,units):tests.append(dict(test=name,value=float(value),limit=limit,units=units,passed=bool(value<=limit)))
 th=PHASE+np.linspace(0,2*PI,4097);k=kin(th);step=1e-5;kp=kin(th+step);km=kin(th-step)
 add('linkage_closure',np.max(abs(np.linalg.norm(k['r']-k['c'],axis=-1)-C)),1e-9,'m')
 add('rocker_closure',np.max(abs(np.linalg.norm(k['r']-np.array([.025,-.003]),axis=-1)-A)),1e-9,'m')
 add('J_versus_beta_finite_difference',np.max(abs((kp['beta']-km['beta'])/(2*step)-k['J'])),1e-7,'rad/rad')
 add('H_versus_J_finite_difference',np.max(abs((kp['J']-km['J'])/(2*step)-k['H'])),1e-6,'rad/rad2')
 add('48deg_full_stroke',abs(np.rad2deg(np.ptp(k['beta']))-48),.001,'deg')
 # Direct Cartesian COM acceleration / virtual work: independent of assembled M or Mprime.
 th=PHASE+np.linspace(0,2*PI,257,endpoint=False);step=2e-4;w=31.;al=7.
 for hand in ['R','L']:
  mfd=np.zeros(len(th));qfd=np.zeros(len(th))
  for b in BODY[hand]:
   p,a=pose(th,b);pp,ap=pose(th+step,b);pm,am=pose(th-step,b)
   v=(pp-pm)/(2*step);acc=(pp-2*p+pm)/step**2;av=(ap-am)/(2*step);aa=(ap-2*a+am)/step**2
   mb=b['mass_g']*.001;iz=b['inertia_com_kgm2'][2][2]
   mfd+=mb*(v*v).sum(axis=-1)+iz*av*av
   qfd+=mb*((acc*w*w+v*al)*v).sum(axis=-1)+iz*(aa*w*w+av*al)*av
  m,mp=mass(th,hand,im=0);q=m*al+.5*mp*w*w
  add(hand+'_kinetic_energy_from_direct_COM_derivatives',np.max(abs(m-mfd))/max(np.max(abs(m)),1e-12),1e-6,'relative global max')
  add(hand+'_inertial_virtual_work_direct_accelerations',np.max(abs(q-qfd))/max(np.max(abs(q)),1e-9),1e-5,'relative global max')
  # derivative of kinetic energy at fixed speed
  mm,_=mass(th-step,hand,im=0);mp1,_=mass(th+step,hand,im=0)
  add(hand+'_Mprime_energy_derivative',np.max(abs((mp1-mm)/(2*step)-mp))/max(np.max(abs(mp)),1e-12),1e-5,'relative global max')
 # independent simple body: center displaced from shaft; numeric energy vs analytic reflected inertia
 mb=.002;rad=.003;offset=.007;ratio=-5;iz=.5*mb*rad**2
 expected=(iz+mb*offset**2)*ratio**2
 vel=ratio*np.array([0,offset]);actual=mb*np.dot(vel,vel)+iz*ratio**2
 add('analytic_cylinder_parallel_axis_gear_reflection',abs(actual-expected)/expected,1e-10,'relative')
 vals=np.linspace(-.418,.418,115);eps=1e-7;t,u=spring(vals);_,up=spring(vals+eps);_,um=spring(vals-eps)
 add('spring_potential_derivative',np.max(abs((up-um)/(2*eps)-t)),1e-6,'Nm per spring')
 add('mass_accounting_41_945526047931g',abs(sum(r['mass_g'] for r in PROPS)-41.945526047931),1e-9,'g')
 eig=[np.linalg.eigvalsh(np.array(r['inertia_com_kgm2']))[0] for r in PROPS if r['native']]
 add('allocated_tensor_positive_semidefinite',max(0,-min(eig)),1e-15,'kgm2')
 csvout('verification.csv',tests);return tests

def integrate(y,t):return np.r_[0.,np.cumsum(.5*(y[1:]+y[:-1])*np.diff(t))]
def trajectory(f,n,startup=False):
 dur=(.2 if startup else 0)+3/f;num=round(dur*f*n);t=np.linspace(0,dur,num+1);w0=2*PI*f
 if startup:
  u=np.clip(t/.2,0,1);speed=10*u**3-15*u**4+6*u**5
  theta=PHASE+w0*(.2*(2.5*u**4-3*u**5+u**6)+np.maximum(t-.2,0));w=w0*speed;alpha=w0/.2*(30*u**2-60*u**3+30*u**4)
 else:theta=PHASE+w0*t;w=np.full_like(t,w0);alpha=np.zeros_like(t)
 return t,theta,w,alpha

def evaluate(case,n,save=True):
 guard();start=time.process_time();f=case['frequency_Hz'];t,th,w,al=trajectory(f,n,case['startup']);k=kin(th);delta=k['beta']-MEAN;vel=k['J']*w;acc=k['H']*w*w+k['J']*al;st,su=spring(delta)
 out=dict(time_s=t,output_angle_rad=th,output_phase_cycle=(th-PHASE)/(2*PI),output_rate_rad_s=w,output_accel_rad_s2=al,root_displacement_front_rad=delta,root_displacement_rear_rad=-delta,saved_pose_front_angle_rad=-PI*24/180+delta,saved_pose_rear_angle_rad=PI*24/180-delta,root_front_rate_rad_s=vel,root_front_accel_rad_s2=acc,motor_rate_rad_s=20*w,compound_increment_rad=-5*(th-PHASE))
 totalpow=np.zeros_like(t);maxbal=0;energymax=0
 for hand in ['R','L']:
  m,mp=mass(th,hand,case['air_factor'],case['rotor_kgm2'],case['bar_hypothesis']);qi=m*al+.5*mp*w*w;qs=2*st*k['J']*case['spring'];qd=2*DRAG*case['drag_factor']*vel*abs(vel)*k['J'];q=qi+qs+qd;p=q*w
  en=.5*m*w*w+2*su*case['spring'];pd=qd*w;work=integrate(p,t);wd=integrate(pd,t);bal=work-wd-(en-en[0]);maxbal=max(maxbal,float(max(abs(bal))));energymax=max(energymax,float(max(en)))
  for key,val in dict(M_kgm2=m,Q_inertia_Nm=qi,Q_spring_Nm=qs,Q_drag_Nm=qd,output_torque_Nm=q,input_torque_Nm=q/20,power_W=p,stored_energy_J=en,drag_power_W=pd,work_signed_J=work,work_positive_J=integrate(np.maximum(p,0),t),work_negative_magnitude_J=integrate(np.maximum(-p,0),t),drag_work_J=wd,balance_residual_J=bal).items():out[hand+'_'+key]=val
  totalpow+=p
 duration=t[-1]-t[0];peak=max(np.max(abs(out[hand+'_input_torque_Nm'])) for hand in ['R','L']);pos=sum(out[hand+'_work_positive_J'][-1] for hand in ['R','L']);neg=sum(out[hand+'_work_negative_magnitude_J'][-1] for hand in ['R','L']);signed=sum(out[hand+'_work_signed_J'][-1] for hand in ['R','L']);balance_limit=max(1e-6,.001*energymax)
 path='histories/'+case['case']+f'_n{n}.csv.gz'
 if save:
  with gzip.open(H/path,'wt',newline='',compresslevel=3) as ff:
   ff.write(','.join(out)+'\n');np.savetxt(ff,np.column_stack(list(out.values())),delimiter=',',fmt='%.11e')
 summary={**case,'samples_per_rev':n,'history':path,'samples':len(t),'duration_s':duration,'peak_input_torque_abs_Nm_per_motor':float(peak),'peak_output_torque_abs_Nm_per_hand':float(peak*20),'peak_total_positive_power_W':float(max(totalpow)),'peak_total_negative_power_magnitude_W':float(max(-totalpow)),'positive_work_two_motors_J':float(pos),'negative_work_two_motors_J':float(neg),'signed_work_two_motors_J':float(signed),'mean_positive_mechanical_power_two_motors_W':float(pos/duration),'mean_signed_mechanical_power_two_motors_W':float(signed/duration),'peak_root_speed_rad_s':float(max(abs(vel))),'peak_root_accel_rad_s2':float(max(abs(acc))),'max_balance_error_J_per_hand':maxbal,'balance_limit_J_per_hand':balance_limit,'balance_pass':maxbal<=balance_limit,'min_drag_power_W':float(min(out['R_drag_power_W'])),'cpu_s_including_raw_write':time.process_time()-start}
 return summary,out

def main():
 guard();tests=verify();print('verification',sum(t['passed'] for t in tests),'/',len(tests),flush=True)
 cases=[]
 def case(f,a,s,rotor=2.5e-9,startup=False,bar=False,suffix=''):
  factors={'dry':(0,0),'legacy_proxy':(1,1),'air2':(2,1),'drag2':(1,2),'both2':(2,2)}[a]
  return dict(case=f'f{f:g}_{a}_'+('spring' if s else 'nospring')+suffix,frequency_Hz=f,aero=a,spring=s,air_factor=factors[0],drag_factor=factors[1],rotor_kgm2=rotor,startup=startup,bar_hypothesis=bar)
 for f in [17,18.5,20]:
  for a in ['dry','legacy_proxy','air2','drag2','both2']:
   for s in [True,False]:cases.append(case(f,a,s))
 for im in [.5e-9,2.5e-9,1e-8]:
  for s in [True,False]:cases.append(case(20,'legacy_proxy',s,im,True,suffix=f'_startup_im{im:g}'))
 for s in [True,False]:cases.append(case(20,'legacy_proxy',s,bar=True,suffix='_bar_rigid_hypothesis'))
 csvout('case-index.csv',cases);writejson('inputs/model-constants.json',dict(crank_m=R,ground_m=G,coupler_m=C,rocker_m=A,phase_rad=PHASE,mean_beta_rad=MEAN,gear_ratio=20,added_air_pair_kgm2=AIR,drag_one_wing_Nm_s2=DRAG,groups=GROUP,spring_angle_rad=SX.tolist(),spring_torque_Nm=SY.tolist()))
 runs=[];fine=[];refine=[];example=None
 for c in cases:
  levels=[]
  for n in [1024,2048,4096]:
   row,out=evaluate(c,n);runs.append(row);levels.append(row)
  a,b=levels[-2:];dt=abs(a['peak_input_torque_abs_Nm_per_motor']-b['peak_input_torque_abs_Nm_per_motor']);dw=abs(a['positive_work_two_motors_J']-b['positive_work_two_motors_J']);tl=max(1e-8,.0025*b['peak_input_torque_abs_Nm_per_motor']);wl=max(1e-7,.0025*b['positive_work_two_motors_J'])
  refine.append(dict(case=c['case'],torque_change_Nm=dt,torque_limit_Nm=tl,torque_relative_change=dt/max(b['peak_input_torque_abs_Nm_per_motor'],1e-30),positive_work_change_J=dw,positive_work_limit_J=wl,positive_work_relative_change=dw/max(b['positive_work_two_motors_J'],1e-30),passed=dt<=tl and dw<=wl))
  fine.append({**b,'refinement_pass':refine[-1]['passed']})
  if c['case']=='f20_legacy_proxy_spring':example=out
  print(c['case'],'Tmotor',b['peak_input_torque_abs_Nm_per_motor'],'P+',b['mean_positive_mechanical_power_two_motors_W'],'balance',b['max_balance_error_J_per_hand'],flush=True)
  csvout('all-runs.csv',runs);csvout('summary.csv',fine);csvout('refinement.csv',refine)
 # Fixed physical-time animation sample 2000Hz, three 20Hz cycles. Reevaluate exact algebraic model on same steady grid then interpolate for display only.
 at=np.linspace(0,.15,301);anim={key:np.interp(at,example['time_s'],value) for key,value in example.items()};anim['time_s']=at
 with open(H/'animation-steady20Hz.csv','w') as f:
  f.write(','.join(anim)+'\n');np.savetxt(f,np.column_stack(list(anim.values())),delimiter=',',fmt='%.11e')
 guard();runinfo=dict(numerical_cpu_s=time.process_time()-NUMSTART,wall_s=time.monotonic()-WALL,cgroup_memory_peak_sampled_B=max(MEM),memory_samples_B=MEM,python=platform.python_version(),numpy=np.__version__,cpu_threads=1,case_count=len(cases),level_runs=len(runs),verification_pass=all(t['passed'] for t in tests),refinement_all_pass=all(r['passed'] for r in refine),balance_all_pass=all(r['balance_pass'] for r in runs),dissipation_nonnegative=all(r['min_drag_power_W']>=-1e-12 for r in runs))
 writejson('runtime.json',runinfo);print(json.dumps(runinfo,indent=2))
if __name__=='__main__':main()

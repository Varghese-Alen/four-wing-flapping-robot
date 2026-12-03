#!/usr/bin/env python3
"""PS1 prescribed aircraft inverse dynamics; no CFD, controller or electrical model."""
from pathlib import Path
import sys,json,csv,hashlib,time
import numpy as np
import engine as E
R=Path(__file__).resolve().parents[1];D=R/'results';D.mkdir(exist_ok=True)
C=json.loads((R/'inputs/experiment-config.json').read_text());K=np.arange(241)*.025
KB=E.SY[-1]/E.SX[-1];IE=E.GROUP['R']['root']+E.AIR

def dump(name,x): (D/name).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(name,rows):
 with (D/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def grid(n):
 phase=np.linspace(0,1,n+1);theta=E.PHASE+2*np.pi*phase;k=E.kin(theta);delta=k['beta']-E.MEAN;st,su=E.spring(delta)
 mp=np.array([E.mass(theta,h,0,0,False)[1]for h in ['R','L']])
 return dict(phase=phase,k=k,delta=delta,st=st,su=su,mp=mp)
G=grid(4096)
def evals(f,lam,g=G,air=1.,drag=1.,inertia=1.,cal=1.,zeta=0.,history=False):
 lam=np.atleast_1d(lam);w=2*np.pi*f;k=g['k'];v=k['J']*w
 qi=.5*(inertia*g['mp']+2*air*E.AIR*k['J']*k['H'])*w*w
 qd=2*E.DRAG*drag*v*abs(v)*k['J'];qs=2*lam[:,None]*cal*g['st']*k['J']
 c=2*zeta*np.sqrt(2*KB*lam*cal*(inertia*E.GROUP['R']['root']+air*E.AIR));ql=c[:,None]*v*k['J']
 q=qi[:,None,:]+qd+qs+ql;p=q*w;integ=lambda a:np.trapezoid(a,g['phase'],axis=-1)/f
 wp=integ(np.maximum(p,0)).sum(axis=0);wn=integ(np.maximum(-p,0)).sum(axis=0)
 signed=integ(p).sum(axis=0);wd=np.full(len(lam),2*integ(qd*w));wl=2*integ(ql*w)
 peak=np.max(abs(q),axis=(0,2))/20;qrms=np.sqrt(np.trapezoid(q[0]**2,g['phase'],axis=-1))/20
 out=dict(Wpositive_J=wp,Wnegative_J=wn,Wsigned_J=signed,Waero_J=wd,Wspringloss_J=wl,Ppositive_W=wp*f,Pnegative_W=wn*f,Psigned_W=signed*f,peak_motor_Nm=peak,rms_motor_Nm=qrms,elastic_peak_J=4*lam*cal*max(g['su']),elastic_return_J=2*integ(np.maximum(-qs*w,0)),elastic_signed_J=2*integ(qs*w),balance_J=abs(signed-wd-wl))
 if history:out['history']=dict(phase=g['phase'],root_angle_rad=g['delta'],root_rate_rad_s=v,root_accel_rad_s2=k['H']*w*w,torque_R_Nm=q[0,0]/20,torque_L_Nm=q[1,0]/20,total_power_W=p[:,0].sum(axis=0),inertia_power_W=qi.sum(axis=0)*w,aero_power_W=2*qd*w,spring_power_W=2*qs[0]*w,springloss_power_W=2*ql[0]*w,elastic_energy_J=4*lam[0]*cal*g['su'])
 return out

def row(f,l,o,i=0,**extra):return dict(frequency_Hz=float(f),multiplier=float(l),**extra,**{k:float(v[i])for k,v in o.items()if k!='history'})
def argmin(v):return int(np.flatnonzero(v<=np.min(v)+1e-12)[0])
def main():
 t=time.process_time();tests=E.verify();dump('equation-verification.json',tests)
 freq=sorted(set(C['frequency_Hz']+C['mission_Hz']));grids={f:evals(f,K)for f in freq};mission=C['mission_Hz']
 objective=sum(grids[f]['Ppositive_W']for f in mission)/3;fixed=float(K[argmin(objective)]);menu=sorted(set(float(K[argmin(grids[f]['Ppositive_W'])])for f in mission))
 for l in K:
  if len(menu)>=3:break
  if float(l)not in menu:menu.append(float(l))
 menu=sorted(menu);prescribed=C['prescribed_menu']
 policies={};rows=[];gridrows=[]
 for f in freq:
  o=grids[f];gridrows +=[row(f,l,o,i)for i,l in enumerate(K)]
  choose=lambda m:float(m[argmin(evals(f,m)['Ppositive_W'])])
  policies[f]={'no spring':0.,'best fixed':fixed,'selectable optimized':choose(menu),'selectable prescribed':choose(prescribed),'grid oracle':float(K[argmin(o['Ppositive_W'])])}
  for method,l in policies[f].items():
   v=evals(f,l);r=row(f,l,v,method=method);r['saving_positive_percent']=100*(1-r['Ppositive_W']/o['Ppositive_W'][0]);rows.append(r)
   if f in mission and method in ['no spring','best fixed','selectable optimized','selectable prescribed']:
    h=evals(f,l,history=True)['history'];np.savez_compressed(D/f'history-f{f:g}-{method.replace(" ","_")}.npz',**h)
 table('stiffness-frequency-grid.csv',gridrows);table('comparison.csv',rows);table('fixed-objective.csv',[{'multiplier':float(l),'mission_Ppositive_W':float(v)}for l,v in zip(K,objective)])
 # Every primary envelope/menu method: independent quadrature and conservative cycle balance.
 refine=[];raw=[]
 for f in mission:
  for method,l in policies[f].items():
   levels=[]
   for n in C['quadrature_steps']:
    o=evals(f,l,g=grid(n));r=row(f,l,o,method=method,steps=n);levels.append(r);raw.append(r)
   a,b=levels[-2:];checks={}
   for key,floor in [('Wpositive_J',1e-7),('peak_motor_Nm',1e-8),('rms_motor_Nm',1e-8)]:checks[key+'_pass']=abs(a[key]-b[key])<=max(floor,.0025*abs(b[key]));checks[key+'_relative_change']=abs(a[key]-b[key])/max(abs(b[key]),floor)
   checks['balance_pass']=b['balance_J']<=max(1e-7,.001*b['Waero_J']);checks['spring_conservative_pass']=abs(b['elastic_signed_J'])<=1e-7
   refine.append({'frequency_Hz':f,'method':method,**checks,'passed':all(v for k,v in checks.items()if k.endswith('_pass'))})
 table('quadrature-all.csv',raw);table('quadrature-checks.csv',refine)
 # Independent exact repeated-cycle phase checks, not a dynamic attraction test.
 th=E.PHASE+2*np.pi*G['phase'];k2=E.kin(th+2*np.pi);period={'root_angle_rad':float(max(abs(k2['beta']-G['k']['beta']))),'root_J':float(max(abs(k2['J']-G['k']['J']))),'root_H':float(max(abs(k2['H']-G['k']['H'])))};period['passed']=max(period.values())<=1e-8;dump('prescribed-periodicity.json',period)
 env=[]
 for name,air,drag in [('dry',0,0),('legacy',1,1),('added air double',2,1),('drag double',1,2),('both double',2,2)]:
  # Also give each environmental hypothesis its own fair best fixed and own per-point grid oracle.
  oo=[evals(f,K,air=air,drag=drag)for f in mission];ll=float(K[argmin(sum(o['Ppositive_W']for o in oo)/3)])
  for f,o in zip(mission,oo):
   for method,l in {**policies[f],'scenario best fixed':ll}.items():env.append(row(f,l,evals(f,l,air=air,drag=drag),method=method,scenario=name))
 table('environment-scenarios.csv',env)
 def mission_result(air=1,drag=1,inertia=1,cal=1,zeta=0):
  result={}
  for method in ['no spring','best fixed','selectable optimized','selectable prescribed']:
   result[method]=sum(evals(f,policies[f][method],air=air,drag=drag,inertia=inertia,cal=cal,zeta=zeta)['Ppositive_W'][0]for f in mission)/3
  return result
 nominal=mission_result();rng=np.random.default_rng(C['uncertainty']['seed']);mc=[]
 # Reuse finest periodic quadrature; policy stays frozen. Correlations and every negative outcome retained.
 for i in range(1000):
  z=rng.normal(size=4);air=float(np.exp(.15*z[0]-.15**2/2));drag=float(np.exp(.15*(.7*z[0]+np.sqrt(.51)*z[1])-.15**2/2));inertia=float(np.exp(.1*z[2]-.005));cal=float(np.exp(.1*z[3]-.005));damp=float(rng.uniform(0,.05));p=mission_result(air,drag,inertia,cal,damp)
  mc.append(dict(sample=i,air_factor=air,drag_factor=drag,inertia_factor=inertia,spring_factor=cal,damping_ratio=damp,**{k.replace(' ','_')+'_W':float(v)for k,v in p.items()},modular_advantage_W=float(p['best fixed']-p['selectable optimized']),modular_advantage_percent=float(100*(p['best fixed']-p['selectable optimized'])/p['best fixed'])))
 table('conditional-samples.csv',mc)
 oat=[]
 for param,center in [('air',1),('drag',1),('inertia',1),('cal',1),('zeta',.025)]:
  base=mission_result(**{param:center});baseadv=100*(base['best fixed']-base['selectable optimized'])/base['best fixed']
  for factor in [.8,1.2]:
   p=mission_result(**{param:center*factor});oat.append(dict(parameter=param,factor=factor,center=center,baseline_modular_advantage_percent=baseadv,modular_advantage_percent=100*(p['best fixed']-p['selectable optimized'])/p['best fixed'],**{k.replace(' ','_')+'_W':float(v)for k,v in p.items()}))
 table('sensitivity.csv',oat)
 # Separate harmonic detuning model: no claimed fourbar transformation or source-valid lift.
 xx=np.linspace(0,1,4097);ang=np.deg2rad(24)*np.sin(2*np.pi*xx);fn=np.sqrt(2*KB/IE)/(2*np.pi);det=[];harmerr=[]
 for ratio in np.linspace(.6,1.4,81):
  f=ratio*fn;w=2*np.pi*f;vel=np.deg2rad(24)*w*np.cos(2*np.pi*xx);acc=-w*w*ang;aero=2*E.DRAG*vel*abs(vel)
  vals={}
  for l in sorted(set([0.,fixed]+menu)):
   power=2*(IE*acc+2*KB*l*ang+aero)*vel;pos=np.trapezoid(np.maximum(power,0),xx);signed=np.trapezoid(power,xx);vals[l]=pos
   if l==0:analytic=4*E.DRAG*(np.deg2rad(24)*w)**3*4/(3*np.pi);harmerr.append(abs(signed-analytic)/analytic)
  for method,l in [('best fixed',fixed)]+[(f'Module {i+1}',l)for i,l in enumerate(menu)]:det.append(dict(frequency_ratio=float(ratio),frequency_Hz=float(f),method=method,multiplier=l,saving_percent=float(100*(1-vals[l]/vals[0]))))
 table('harmonic-detuning.csv',det)
 reynolds=[]
 for f in mission:
  rate=abs(G['k']['J']*2*np.pi*f);reynolds.append({'frequency_Hz':f,'peak_root_rate_rad_s':float(max(rate)),'mean_abs_root_rate_rad_s':float(np.trapezoid(rate,G['phase'])),'tip_peak_Re':float(max(rate)*.14*(.011195/.14)/1.5e-5),'tip_mean_abs_Re':float(np.trapezoid(rate,G['phase'])*.011195/1.5e-5),'mean_chord_m':.011195/.14})
 table('reynolds.csv',reynolds)
 i1=int(np.argmax(G['delta']));i2=int(np.argmin(G['delta']));duration=abs(G['phase'][i1]-G['phase'][i2]);kin={'max_deg':float(np.rad2deg(max(G['delta']))),'min_deg':float(np.rad2deg(min(G['delta']))),'reversal_cycle_phases':[float(G['phase'][i1]),float(G['phase'][i2])],'half_stroke_fraction':[float(duration),float(1-duration)],'prescribed_front_rear':'Opposite signed departures; not a computed clap/flow interaction','root_secant_k_pair_Nm_per_rad':2*KB,'storage_fn_dry_Hz':float(np.sqrt(2*KB/E.GROUP['R']['root'])/(2*np.pi)),'storage_fn_added_air_hypothesis_Hz':float(fn),'selected_drive_Hz':20,'target_fn_Hz':[16,18]};dump('kinematics.json',kin)
 v=np.array([r['modular_advantage_percent']for r in mc]);summary={'scope':'Prescribed mechanical screening ONLY','fixed_multiplier':fixed,'optimized_menu':menu,'prescribed_menu':prescribed,'mission_nominal_Ppositive_W':{k:float(v)for k,v in nominal.items()},'nominal_modular_advantage_W':float(nominal['best fixed']-nominal['selectable optimized']),'nominal_modular_advantage_percent':float(100*(nominal['best fixed']-nominal['selectable optimized'])/nominal['best fixed']),'prescribed_menu_advantage_W':float(nominal['best fixed']-nominal['selectable prescribed']),'conditional_modular_advantage_percent_quantiles':np.quantile(v,[.025,.5,.975]).tolist(),'conditional_negative_count':int(sum(v<0)),'conditional_count':len(v),'grid_cases':len(gridrows),'quadrature_runs':len(raw),'all_equation_checks_pass':all(r['passed']for r in tests),'all_quadrature_checks_pass':all(r['passed']for r in refine),'prescribed_periodicity_pass':period['passed'],'harmonic_analytic_max_relative_error':float(max(harmerr)),'cpu_s':time.process_time()-t,'config_sha256':hashlib.sha256((R/'inputs/experiment-config.json').read_bytes()).hexdigest()};dump('summary.json',summary);dump('policies.json',policies);print(json.dumps(summary,indent=2))
 assert summary['all_equation_checks_pass']and summary['all_quadrature_checks_pass']and period['passed']and max(harmerr)<1e-6
if __name__=='__main__':main()

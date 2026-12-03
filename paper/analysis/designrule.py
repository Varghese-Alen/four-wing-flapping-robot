"""Design-rule map: menu (per-frequency optimal) vs best fixed spring, on the actual four-bar engine.
Parameters: Weis-Fogh number N = I_hand/(2 G A) and mission half-spread s (3 points f0(1-s), f0, f0(1+s))."""
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; RES=ROOT/'results'
import sys,json,numpy as np
from scipy.optimize import minimize_scalar
sys.path.insert(0,str(ROOT/'model'/'scripts')); sys.path.insert(0,str(HERE))
import engine as E, study as S, planform as P
A=np.deg2rad(24); E.AIR=2*(2/np.pi)*P.RHO*np.pi/4*P.QAM   # 3-D corrected added mass, per hand
I=E.GROUP['R']['root']+E.AIR
LAM=np.arange(0,12.0001,0.05)
def Pw(f,lam): return S.evals(f,np.atleast_1d(lam))['Ppositive_W']
def best(fun):
  v=fun(LAM); i=int(np.argmin(v)); lo,hi=LAM[max(i-2,0)],LAM[min(i+2,len(LAM)-1)]
  r=minimize_scalar(lambda x:float(fun(np.array([x]))[0]),bounds=(lo,hi),method='bounded',options=dict(xatol=1e-7))
  assert i<len(LAM)-3,'stiffness search hit upper bound'
  return r.x,r.fun
def advantage(N,s,f0=18.5):
  E.DRAG=I/(2*N*A); fs=[f0*(1-s),f0,f0*(1+s)]
  kf,pf=best(lambda L:sum(Pw(f,L) for f in fs)/3)
  per=[best(lambda L,f=f:Pw(f,L)) for f in fs]; pm=np.mean([p for _,p in per])
  p0=np.mean([Pw(f,[0.])[0] for f in fs])
  return dict(N=N,s=s,k_fixed=kf,k_menu=[k for k,_ in per],P_none=p0,P_fixed=pf,P_menu=pm,
              fixed_saving_pct=100*(p0-pf)/p0,menu_adv_pct=100*(pf-pm)/pf)
if __name__=='__main__':
  Ns=[0.5,0.75,1.0,1.33,1.75,2.25,3.0,4.0]; ss=[0.02,0.04,0.0811,0.12,0.16,0.20]
  rows=[advantage(N,s) for N in Ns for s in ss]
  json.dump(rows,open(RES/'map.json','w'),indent=1)
  print('menu advantage % (rows N, cols s)'); print('N\\s   '+' '.join(f'{s:7.3f}' for s in ss))
  for N in Ns: print(f'{N:5.2f} '+' '.join(f"{r['menu_adv_pct']:7.3f}" for r in rows if r['N']==N))
  print('theory N^2 s^2/2 (%)')
  for N in Ns: print(f'{N:5.2f} '+' '.join(f"{100*N*N*s*s/2:7.3f}" for s in ss))

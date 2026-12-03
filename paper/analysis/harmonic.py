"""Pure harmonic check of the closed form: P+/P_aero = 1 + 3 rho^2/16 (small rho), menu advantage ~ N^2 s^2/2."""
import numpy as np
from scipy.optimize import minimize_scalar
th=np.linspace(0,2*np.pi,200001)
def Ppos(N,kap,eps):  # normalized by D'A^3 w0^3 ; w=w0(1+eps); torque = D' phidot|phidot| + (k - I w^2) phi
  w=1+eps; c=np.cos(th); s=np.sin(th)
  p=(c*abs(c)*w**2*w*c*w) + (kap - N*w**2)*s*c*w      # phi=sin, phidot=w cos ; in units A=1,D'=1,w0=1, I=N
  return np.trapezoid(np.maximum(p,0),th)/(2*np.pi)
def adv(N,s):
  eps=[-s,0,s]
  f=lambda k:np.mean([Ppos(N,k,e) for e in eps])
  rf=minimize_scalar(f,bounds=(0,3*N+3),method='bounded',options=dict(xatol=1e-9))
  pm=np.mean([minimize_scalar(lambda k,e=e:Ppos(N,k,e),bounds=(0,3*N+3),method='bounded',options=dict(xatol=1e-9)).fun for e in eps])
  return 100*(rf.fun-pm)/rf.fun
if __name__=='__main__':
 for N in (0.5,1,2,4):
  print(N,[f'{adv(N,s):.3f}/{100*N*N*s*s/2:.3f}' for s in (0.02,0.0811,0.2)])

"""Blade-element integrals for the DC1/WM1 wing planform (source: wing-aerodynamics/report.md,
load-basis/analysis/report.md): c=0.088 m for 0<=r<=0.065, c=0.114-0.4r for 0.065<=r<=0.14."""
import numpy as np
from scipy.integrate import quad
RHO=1.225; NU=1.5e-5; R=0.14
def c(r): return 0.088 if r<=0.065 else 0.114-0.4*r
def I(n): return quad(lambda r:c(r)*r**n,0,R,points=[0.065])[0]
def I2(n): return quad(lambda r:c(r)**2*r**n,0,R,points=[0.065])[0]
S=I(0); Q2=I(2); Q3=I(3); QAM=I2(2)
G_legacy=7.76737043e-6; AIR_legacy_pair=5.627052237572e-6
CN_implied=G_legacy/(0.5*RHO*Q3)
am_theory_wing=RHO*np.pi/4*QAM          # Sane & Dickinson 2001 / Wang et al. 2016 strip added mass, normal acceleration
A=np.deg2rad(24)
out=dict(area_m2=S,Q2=Q2,Q3=Q3,Q_addedmass=QAM,
 CN_implied_by_legacy_drag=CN_implied,
 added_mass_theory_per_wing=am_theory_wing, added_mass_theory_per_pair=2*am_theory_wing,
 legacy_pair=AIR_legacy_pair, legacy_over_theory=AIR_legacy_pair/(2*am_theory_wing))
for f in (17,18.5,20):
  w=2*np.pi*f; r2=np.sqrt(Q2/S)   # radius of second moment of area
  U=A*w*r2; cbar=S/R
  out[f'Re_mean_{f}Hz']=U*cbar/NU  # Re from peak speed at r2, mean chord
  out[f'Re_peak_tip_{f}Hz']=A*w*R*cbar/NU
if __name__=="__main__":
  for k,v in out.items(): print(f'{k:34s} {v:.6g}')

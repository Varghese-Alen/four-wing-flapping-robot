from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; RES=ROOT/'results'
import sys;sys.path.insert(0,str(HERE))
import numpy as np, designrule as D
fs=[18.5*(1-0.0811),18.5,18.5*(1+0.0811)]
for N in (1.75,1.9,2.0,2.1,2.25):
  D.E.DRAG=D.I/(2*N*D.A)
  L=np.arange(1.3,2.3,0.0025); v=sum(D.Pw(f,L) for f in fs)/3
  mins=[i for i in range(1,len(v)-1) if v[i]<=v[i-1] and v[i]<=v[i+1]]
  print(N,'local minima at λ=',[round(L[i],4) for i in mins],'P=',[round(v[i],6) for i in mins])

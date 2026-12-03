"""Exact harmonic-model benefit of adjustable stiffness for the 25 open circles of Figure 5 (writes results/harmB.json)."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; RES=HERE.parent/'results'; sys.path.insert(0,str(HERE))
from harmonic import adv
rows=[dict(N=N,s=s,bound=round(100*N*N*s*s/2,6),exact=round(adv(N,s),5)) for N in (0.5,1,2,4,8) for s in (0.02,0.04,0.0811,0.12,0.2)]
json.dump(rows,open(RES/'harmB.json','w'),indent=1)
print('ratio exact/bound: min %.3f max %.3f'%(min(r['exact']/r['bound'] for r in rows),max(r['exact']/r['bound'] for r in rows)))

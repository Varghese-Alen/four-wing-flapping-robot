from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; RES=ROOT/'results'
import sys,json;sys.path.insert(0,str(HERE))
import numpy as np, designrule as D
ss=[0.02,0.04,0.0811,0.12,0.16,0.20]
rows=[D.advantage(float(N),s) for N in (5.0,6.5,8.0,10.0) for s in ss]
for r in rows: r['bound_pct']=100*r['N']**2*r['s']**2/2; r['ratio_to_bound']=r['menu_adv_pct']/r['bound_pct']
json.dump(rows,open(RES/'insectmap.json','w'),indent=1)
for N in (5.0,6.5,8.0,10.0): print(N,[f"{r['menu_adv_pct']:.2f}/{r['bound_pct']:.2f}" for r in rows if r['N']==N])
print('max ratio',max(r['ratio_to_bound'] for r in rows))

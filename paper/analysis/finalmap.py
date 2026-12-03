from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; RES=ROOT/'results'
import sys,json;sys.path.insert(0,str(HERE))
import numpy as np, designrule as D
Ns=list(np.round(np.geomspace(0.5,4,15),3)); ss=[0.02,0.04,0.0811,0.12,0.16,0.20]
rows=[D.advantage(float(N),s) for N in Ns for s in ss]
for r in rows: r['bound_pct']=100*r['N']**2*r['s']**2/2; r['ratio_to_bound']=r['menu_adv_pct']/r['bound_pct']
json.dump(rows,open(RES/'finalmap.json','w'),indent=1)
rat=[r['ratio_to_bound'] for r in rows]
print('points',len(rows),' max ratio to bound',round(max(rat),3),' min',round(min(rat),3), ' all below bound:',all(x<1 for x in rat))

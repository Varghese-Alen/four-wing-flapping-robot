from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; RES=ROOT/'results'
import sys,shutil,subprocess,json,itertools,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(HERE)); import planform as P
BASE=ROOT/'model'; OUT=ROOT/'work'/'sweep-runs'; OUT.mkdir(parents=True,exist_ok=True)
RUNNER='''
import sys,runpy;sys.path.insert(0,"scripts");import engine as E
E.DRAG={drag!r};E.AIR={air!r}
sys.argv=["study.py"];runpy.run_path("scripts/study.py",run_name="__main__")
'''
cases=[('legacy',None,None)]+[(f'CN{cn}_am{am:.3f}',cn,am) for cn in (1.2,1.6,2.0,2.6,3.4) for am in (2/np.pi,1.0)]
rows=[]
for name,cn,am in cases:
  d=OUT/name
  if d.exists(): shutil.rmtree(d)
  shutil.copytree(BASE/'scripts',d/'scripts'); shutil.copytree(BASE/'inputs',d/'inputs')
  drag=7.76737043e-6 if cn is None else 0.5*P.RHO*cn*P.Q3
  air=5.627052237572e-6 if am is None else 2*am*P.RHO*np.pi/4*P.QAM
  (d/'run.py').write_text(RUNNER.format(drag=drag,air=air))
  r=subprocess.run([sys.executable,'run.py'],cwd=d,capture_output=True,text=True,timeout=900)
  if r.returncode: print(name,'FAILED',r.stderr[-800:]);continue
  s=json.loads((d/"results"/"summary.json").read_text())
  p=s['mission_nominal_Ppositive_W']
  rows.append(dict(case=name,CN=cn,am_factor=am,drag=drag,air_pair=air,fixed=s['fixed_multiplier'],menu=s['optimized_menu'],
    P_none=p['no spring'],P_fixed=p['best fixed'],P_menu=p['selectable optimized'],
    spring_saving_pct=100*(p['no spring']-p['best fixed'])/p['no spring'],
    menu_adv_pct=s['nominal_modular_advantage_percent'],menu_adv_mW=1e3*s['nominal_modular_advantage_W'],
    cond_q=s['conditional_modular_advantage_percent_quantiles'],neg=s['conditional_negative_count'],checks=s['all_equation_checks_pass'] and s['all_quadrature_checks_pass'] and s['prescribed_periodicity_pass']))
  print(name,'done',flush=True)
json.dump(rows,open(RES/'sweep.json','w'),indent=1)
for r in rows: print(f"{r['case']:16s} Pnone={r['P_none']:.4f} Pfix={r['P_fixed']:.4f} save={r['spring_saving_pct']:5.1f}% menuAdv={r['menu_adv_pct']:.3f}% ({r['menu_adv_mW']:.2f} mW) fixed={r['fixed']} menu={[round(x,3) for x in r['menu']]} q95={[round(x,3) for x in r['cond_q']]} neg={r['neg']} ok={r['checks']}")

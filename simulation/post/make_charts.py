#!/usr/bin/env python3
"""Draw the simulation charts from simulation/results; no values are typed in here except the paper's two air-law constants.
Copyright (c) 2026 Alen Mammen Varghese. SPDX-License-Identifier: MIT
Run from the repository root: python3 simulation/post/make_charts.py (NumPy, Matplotlib, Pillow)."""
from pathlib import Path
import io,json,re
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
R=Path(__file__).resolve().parents[2]; OUT=R/'media'; D=R/'simulation/results'
font_manager.fontManager.addfont(str(OUT/'fonts/Lato-Regular.ttf'))
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Lato','DejaVu Sans'],'font.size':24,'svg.fonttype':'path','lines.solid_capstyle':'round'})
c=json.loads((R/'paper/model/inputs/model-constants.json').read_text()); IA=c['added_air_pair_kgm2']/2; G=c['drag_one_wing_Nm_s2']
air=lambda n:np.genfromtxt(D/f'airflow/{n}.csv',delimiter=',',names=True)
def cycle(a,k):
    s=a[(a['cycle']>k-1+1e-9)&(a['cycle']<=k+1e-9)]; return s['cycle']-(k-1),s
def save(fig,name,title,desc,theme,BG):
    name=f'{name}-{theme}'; svg=OUT/(name+'.svg'); fig.savefig(svg,facecolor=BG,metadata={'Title':title,'Description':desc,'Creator':'Portfolio display script','Date':None})
    t=svg.read_text(); e=t.index('>',t.index('<svg ')); svg.write_text(t[:e]+f' role="img" aria-label="{title}"'+t[e:],newline='\n')
    b=io.BytesIO(); fig.savefig(b,format='png',dpi=100,facecolor=BG); b.seek(0); im=Image.open(b).convert('RGB')
    im.save(OUT/(name+'-1600.webp'),lossless=True,method=4); im.resize((800,round(im.height/2)),Image.Resampling.LANCZOS).save(OUT/(name+'-800.webp'),lossless=True,method=4); plt.close(fig)
def axes(fig,box,BG,GRID,grid='y'):
    ax=fig.add_axes(box); ax.set_facecolor(BG); ax.grid(axis=grid,color=GRID,lw=1); ax.set_axisbelow(True); ax.tick_params(length=0,pad=10)
    for s in ax.spines.values(): s.set_visible(False)
    return ax
for theme,BG,INK,GRID,CFD,OLD,TRI in [('light','#F2EADC','#101211','#D5C6B0','#8A2F4A','#857861',['#C98B9B','#A9536C','#5E1B31']),('dark','#101211','#F2EADC','#3C3E39','#E58BA3','#7A6F58',['#7C3B4C','#B85A74','#F0A3B7'])]:
    plt.rcParams.update({'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK})
    # 1 air torque through the last computed cycle
    f=air('fine'); u,s=cycle(f,3); old=-(IA*s['accel_rad_s2']+G*s['rate_rad_s']*abs(s['rate_rad_s']))*1e3
    fig=plt.figure(figsize=(16,9),dpi=100); ax=axes(fig,[.1,.16,.85,.7],BG,GRID); ax.axhline(0,color=INK,lw=1)
    ax.plot(u*100,s['air_torque_mNm'],color=CFD,lw=3.5,label='Airflow simulation (OpenFOAM)'); ax.plot(u*100,old,color=OLD,lw=3.5,ls=(0,(4,2)),label='Original formula')
    ax.set_xlim(0,100); ax.set_xlabel('Part of one flap cycle (%)',labelpad=12); ax.set_ylabel('Air torque on one wing (mN·m)',labelpad=10); ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=2,frameon=False,borderaxespad=0)
    save(fig,'cfd-torque','Air torque on one wing through a flap cycle',f"Fine mesh, cycle 3, 20 Hz. Peak {abs(s['air_torque_mNm']).max():.1f} mN m simulated, {abs(old).max():.1f} mN m from the original formula.",theme,BG)
    # 2 mesh comparison, same cycle
    fig=plt.figure(figsize=(16,9),dpi=100); ax=axes(fig,[.1,.16,.85,.7],BG,GRID); ax.axhline(0,color=INK,lw=1)
    for n,col,w,cells in zip(('coarse-half-step','medium','fine'),TRI,(6,4,2.5),('120,308','388,018','530,396')):
        u,s=cycle(air(n),2); ax.plot(u*100,s['air_torque_mNm'],color=col,lw=w,label=f"{n.split('-')[0].capitalize()}, {cells} cells")
    ax.set_xlim(0,100); ax.set_xlabel('Part of flap cycle 2 (%)',labelpad=12); ax.set_ylabel('Air torque on one wing (mN·m)',labelpad=10); ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=3,frameon=False,borderaxespad=0,columnspacing=1.2)
    save(fig,'cfd-mesh-check','Air torque on three meshes','Cycle 2 at 20 Hz and the same time step on three meshes.',theme,BG)
    # 3 spring comparison
    j=json.loads((D/'spring/spring_study.json').read_text()); K=('P_no_spring_W','P_best_fixed_W','P_three_settings_W'); y=np.array([2,1,0.])
    fig=plt.figure(figsize=(16,9),dpi=100); ax=axes(fig,[.19,.17,.76,.69],BG,GRID,'x')
    for m,off,col,lab in (('paper_quasi_steady',.2,OLD,'Original formula'),('openfoam_cfd',-.2,CFD,'Airflow simulation loads')):
        v=[j[m][k] for k in K]; ax.barh(y+off,v,height=.36,color=col,label=lab)
        for a,b in zip(y,v): ax.text(b+.06,a+off,f'{b:.2f} W',va='center',bbox={'facecolor':BG,'edgecolor':'none','pad':3})
    ax.set_yticks(y,['No spring','Fixed spring','Three settings']); ax.set_xlim(0,5.6); ax.set_xlabel('Calculated mechanical input power (W)',labelpad=12); ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=2,frameon=False,borderaxespad=0)
    save(fig,'cfd-spring','Spring comparison with original and simulated air loads',f"Fixed spring saves {j['paper_quasi_steady']['fixed_saving_percent']:.1f}% with the original formula and {j['openfoam_cfd']['fixed_saving_percent']:.1f}% with simulated loads.",theme,BG)
    # 4 bending of the leading edge as the peak load is applied
    fig=plt.figure(figsize=(16,9),dpi=100); ax=axes(fig,[.1,.16,.85,.7],BG,GRID)
    for E,ls in ((50,(0,(4,2))),(120,'-')):
        b=np.genfromtxt(D/f'structure/bending-E{E}.csv',delimiter=',',names=True); x=np.r_[0,b['load_fraction']]*100; t=-np.r_[0,b['tip_z_m']]*1e3; ax.plot(x,t,color=CFD,lw=3.5,ls=ls,label=f'Carbon stiffness {E} GPa')
        ax.plot(x[-1],t[-1],'o',ms=11,color=CFD,clip_on=False); ax.text(98,t[-1]+(4 if E==50 else 4),f'{t[-1]:.0f} mm',ha='right')
    ax.set_xlim(0,100); ax.set_ylim(0,110); ax.set_xlabel('Share of the simulated peak air load applied (%)',labelpad=12); ax.set_ylabel('Leading edge tip deflection (mm)',labelpad=10); ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=2,frameon=False,borderaxespad=0)
    save(fig,'wing-bending','Leading edge deflection under the simulated peak load','ANSYS nonlinear static result for the 140 mm leading edge at two assumed carbon stiffness values.',theme,BG)

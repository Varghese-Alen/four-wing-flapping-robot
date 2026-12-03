from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; RES=ROOT/'results'
import json, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Circle, Arc
plt.rcParams.update({'font.size':8,'axes.labelsize':8,'axes.titlesize':8,'legend.fontsize':7,'xtick.labelsize':7,'ytick.labelsize':7,
  'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'savefig.dpi':400,'lines.linewidth':1.2,'font.family':'DejaVu Sans'})
W=6.3; BLUE='#1f5fa8'; GREY='#7a7a7a'; LGREY='#b9b9b9'; RED='#c0392b'
def panel(ax,l): ax.text(-0.2,1.05,l,transform=ax.transAxes,fontsize=9,fontweight='bold',va='bottom')
def save(fig,name):
    name=str(ROOT/'figures'/name); fig.savefig(name+'.pdf',bbox_inches='tight'); fig.savefig(name+'.png',bbox_inches='tight',dpi=300); plt.close(fig)

# ---------- Figure 2: theory ----------
th=np.linspace(0,2*np.pi,20001)
def phat(rho): return np.abs(np.cos(th))**3+rho*np.sin(th)*np.cos(th)
def pen(rho):
    p=phat(rho); return np.trapezoid(np.maximum(p,0),th)/np.trapezoid(np.abs(np.cos(th))**3,th)-1
fig=plt.figure(figsize=(W,2.35)); gs=fig.add_gridspec(1,3,width_ratios=[0.95,1.2,1],wspace=0.55)
ax=fig.add_subplot(gs[0]); ax.set_aspect('equal'); ax.axis('off'); axA=ax
ax.set_xlim(-1.3,1.75); ax.set_ylim(-1.2,1.6)
phi=np.deg2rad(28)
ax.plot([0,1.35*np.cos(phi)],[0,1.35*np.sin(phi)],color='k',lw=2.4,solid_capstyle='round')
ax.plot([0,1.35],[0,0],color=LGREY,lw=0.8,ls='--')
ax.add_patch(Arc((0,0),1.5,1.5,theta1=0,theta2=np.rad2deg(phi),color=GREY,lw=0.8)); ax.text(0.8,0.16,r'$\varphi$',fontsize=9)
s=np.linspace(0,4.2*np.pi,300); r=0.08+0.035*s; ax.plot(r*np.cos(s+np.pi),r*np.sin(s+np.pi)*0.9,color=BLUE,lw=1)
ax.add_patch(Circle((0,0),0.07,color='k'))
ax.text(-1.2,-0.75,r'spring $k$',color=BLUE,fontsize=8)
ax.text(0.95,0.95,r'inertia $I$',fontsize=8)
tip=np.array([1.15*np.cos(phi),1.15*np.sin(phi)]); n=np.array([-np.sin(phi),np.cos(phi)])
ax.add_patch(FancyArrowPatch(tip+0.05*n,tip-0.42*n,arrowstyle='-|>',mutation_scale=8,color=RED,lw=1))
ax.text(0.15,-0.95,r'drag $D\,\dot\varphi|\dot\varphi|$',color=RED,fontsize=7.5)
ax.add_patch(FancyArrowPatch((-0.55,0.72),(0.35,0.80),connectionstyle='arc3,rad=-0.45',arrowstyle='-|>',mutation_scale=8,color='k',lw=0.9))
ax.text(-1.25,1.25,r'actuator $Q$',fontsize=8)
ax=fig.add_subplot(gs[1]); panel(ax,'(b)')
x=th/(2*np.pi)
ax.plot(x,phat(0),color=GREY,label=r'$\rho=0$ (tuned)')
p=phat(0.6); ax.plot(x,p,color=BLUE,label=r'$\rho=0.6$')
ax.fill_between(x,p,0,where=p<0,color=RED,alpha=0.35,lw=0,label='negative work')
ax.axhline(0,color='k',lw=0.5)
for xr in (0.25,0.75): ax.axvline(xr,color=LGREY,lw=0.6,ls=':')
ax.text(0.25,1.08,'reversal',ha='center',fontsize=6.5,color=GREY); ax.text(0.75,1.08,'reversal',ha='center',fontsize=6.5,color=GREY)
ax.set_xlim(0,1); ax.set_ylim(-0.35,1.25); ax.set_xlabel('cycle phase'); ax.set_ylabel(r'normalised power $\hat p$')
ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(0.5,-0.24),ncol=3,handlelength=1.2,columnspacing=0.8,fontsize=6.5)
ax=fig.add_subplot(gs[2]); panel(ax,'(c)')
rr=np.linspace(-1.5,1.5,61); ex=np.array([pen(r) for r in rr])
ax.plot(rr,100*ex,color=BLUE,label='exact')
ax.plot(rr,100*3*rr**2/16,color='k',ls='--',lw=1,label=r'$3\rho^2/16$')
ax.set_xlabel(r'mistuning $\rho$'); ax.set_ylabel('positive-power penalty (%)'); ax.set_xlim(-1.5,1.5); ax.set_ylim(0,45)
ax.legend(frameon=False,loc='upper center')
pb=fig.axes[1].get_position(); pa=axA.get_position()
fig.text(pa.x0,pb.y0+1.05*pb.height,'(a)',fontsize=9,fontweight='bold',va='bottom')
save(fig,'figure2_theory')

# ---------- Figure 3: case study cycle at 20 Hz ----------
R=str(ROOT/'model'/'results')+'/'
H={m:np.load(R+f'history-f20-{m}.npz') for m in ['no_spring','best_fixed','selectable_optimized']}
lab={'no_spring':r'no spring','best_fixed':r'fixed spring, $\lambda=1.625$','selectable_optimized':r'menu setting, $\lambda=1.90$'}
col={'no_spring':LGREY,'best_fixed':GREY,'selectable_optimized':BLUE}
fig,axs=plt.subplots(1,3,figsize=(W,2.45)); plt.subplots_adjust(wspace=0.55,top=0.82)
d=H['no_spring']; ph=d['phase']; ang=np.rad2deg(d['root_angle_rad'])
ax=axs[0]; panel(ax,'(a)')
ax.plot(ph,ang,color='k',label='four-bar')
c1=2*np.trapezoid(ang*np.cos(2*np.pi*ph),ph); s1=2*np.trapezoid(ang*np.sin(2*np.pi*ph),ph); ax.plot(ph,c1*np.cos(2*np.pi*ph)+s1*np.sin(2*np.pi*ph),color=BLUE,ls='--',lw=0.9,label='first harmonic')
ax.set_xlabel('crank cycle phase'); ax.set_ylabel(r'root stroke angle $\delta$ (deg)'); ax.set_xlim(0,1); ax.set_ylim(-30,38); ax.legend(frameon=False,loc='upper left',fontsize=6.2,ncol=1,handlelength=1.4)
ax=axs[1]; panel(ax,'(b)')
for m,dd in H.items(): ax.plot(dd['phase'],1e3*dd['torque_R_Nm'],color=col[m],label=lab[m],lw=1.4 if m!='no_spring' else 1.1)
ax.axhline(0,color='k',lw=0.5); ax.set_xlabel('crank cycle phase'); ax.set_ylabel('ideal motor torque (mN m)'); ax.set_xlim(0,1)
h,l=ax.get_legend_handles_labels(); fig.legend(h,l,frameon=False,fontsize=6.5,loc='lower center',bbox_to_anchor=(0.62,0.93),ncol=3)
ax=axs[2]; panel(ax,'(c)')
for m,dd in H.items():
    p=dd['total_power_W']; ax.plot(dd['phase'],p,color=col[m],lw=1.4 if m!='no_spring' else 1.1)
    if m=='best_fixed': ax.fill_between(dd['phase'],p,0,where=p<0,color=RED,alpha=0.35,lw=0)
ax.axhline(0,color='k',lw=0.5); ax.set_xlabel('crank cycle phase'); ax.set_ylabel('input power, both drives (W)'); ax.set_xlim(0,1)
save(fig,'figure3_cycle')

# ---------- Figure 4: robustness across coefficients ----------
sw=[r for r in json.load(open(RES/'sweep.json')) if r['CN'] is not None]
fig,axs=plt.subplots(1,2,figsize=(W,2.4)); plt.subplots_adjust(wspace=0.35)
for am,c,ls,lb in [(2/np.pi,GREY,'-',r'$\kappa_{am}=2/\pi$'),(1.0,'k','-',r'$\kappa_{am}=1$')]:
    rows=sorted([r for r in sw if abs(r['am_factor']-am)<1e-6],key=lambda r:r['CN'])
    cn=[r['CN'] for r in rows]
    axs[0].plot(cn,[r['spring_saving_pct'] for r in rows],'o-',color=c,ms=3,label=lb)
    axs[1].plot(cn,[r['menu_adv_pct'] for r in rows],'o-',color=BLUE if am==1 else '#7fa6d6',ms=3,label=lb)
axs[0].plot([1.91],[16.0],'s',mfc='none',mec='k',ms=6,label='nominal model'); axs[1].plot([1.91],[0.199],'s',mfc='none',mec='k',ms=6,label='nominal model')
for ax,l,yl,ylim in [(axs[0],'(a)','saving vs no spring (%)',(0,40)),(axs[1],'(b)','saving vs best fixed spring (%)',(0,1.2))]:
    panel(ax,l); ax.set_xlabel(r'normal-force coefficient $C_N$'); ax.set_ylabel(yl); ax.set_ylim(*ylim); ax.legend(frameon=False,fontsize=6.5)
save(fig,'figure4_robustness')

# ---------- Figure 5: bound validation ----------
fb=[dict(N=r['N'],s=r['s'],bound=r['bound_pct'],sim=r['menu_adv_pct']) for r in json.load(open(RES/'finalmap.json'))+json.load(open(RES/'insectmap.json'))]; hx=json.load(open(RES/'harmB.json'))
fig,ax=plt.subplots(figsize=(3.6,3.2))
lo,hi=1e-3,1e3; ax.plot([lo,hi],[lo,hi],'k--',lw=0.9); ax.fill_between([lo,hi],[lo,hi],[hi,hi],color='0.93',lw=0)
sc=ax.scatter([r['bound'] for r in fb],[r['sim'] for r in fb],c=[r['N'] for r in fb],cmap='viridis',norm=matplotlib.colors.LogNorm(0.5,10),s=11,lw=0,label='four-bar transmission')
ax.scatter([h['bound'] for h in hx],[h['exact'] for h in hx],facecolors='none',edgecolors='k',s=16,lw=0.7,label='harmonic model, exact')
ax.plot([0.6055],[0.199],marker='s',mfc=RED,mec='k',mew=0.6,ms=6,ls='none',label='case-study vehicle (nominal)')
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(2e-3,500); ax.set_ylim(1e-3,500); ax.set_aspect('equal')
ax.set_xlabel(r'leading-order estimate $\frac{1}{2}N^2s^2$ (%)'); ax.set_ylabel(r'saving from adjustable stiffness $\Delta$ (%)')
ax.text(0.5,6,r'$\Delta=\frac{1}{2}N^2s^2$',rotation=45,fontsize=7,ha='center',va='center'); ax.text(0.004,60,'no case enters\nthis region',fontsize=6.5,color='0.35'); ax.legend(frameon=False,loc='lower right',fontsize=6.5)
cb=fig.colorbar(sc,ax=ax,shrink=0.78,pad=0.03); cb.set_label(r'Weis-Fogh number $N$',fontsize=7); cb.ax.tick_params(labelsize=6)
save(fig,'figure5_bound')
print('ok')

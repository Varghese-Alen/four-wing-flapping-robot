import render as R, numpy as np, re, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'pdf.fonttype':42})
M=R.load('aircraft.pkl')
iso,_=R.render(M,(1.1,-1.5,0.9),(0,0,-15),mag=140,size=(2400,1800),pad=20)
fr,pf=R.render(M,(0,-1,0.0001),(0,0,-15),mag=125,size=(2400,1800),pad=20)
def keep(p):
    n=p['name']; c=p['V'].mean(0)
    if c[0]<2: return False
    return ('PC35' in n) or ('MotorR' in n) or re.search(r'WM1 R (Front|Rear) (LeadingEdge|RibPreform|Clamp|Saddle|Cover|lower|upper)',n) or 'R TowerPreform' in n
MR=R.load('aircraft.pkl',keep=keep)
dr,pd=R.render(MR,(-0.6,-1.7,0.9),(18,2,22),mag=42,size=(1800,2100),pad=20)
fig=plt.figure(figsize=(6.3,5.1))
gs=fig.add_gridspec(2,2,width_ratios=[1,1],height_ratios=[0.78,1.22],wspace=0.03,hspace=0.03,left=0.01,right=0.99,top=0.99,bottom=0.01)
axa=fig.add_subplot(gs[0,0]); axb=fig.add_subplot(gs[0,1]); axc=fig.add_subplot(gs[1,:])
for ax,im,l in [(axa,iso,'(a)'),(axb,fr,'(b)'),(axc,dr,'(c)')]:
    ax.imshow(np.asarray(im)); ax.axis('off'); ax.text(0.0,1.0,l,transform=ax.transAxes,fontsize=9,fontweight='bold',va='top')
# scale bar on front view (50 mm)
x0,y0=pf((-150,0,-95)); x1,_=pf((-100,0,-95))
axb.plot([x0,x1],[y0,y0],color='k',lw=1.5,solid_capstyle='butt'); axb.text((x0+x1)/2,y0+25,'50 mm',ha='center',va='top',fontsize=6.5)
# labels on drive module
L=[('motor',(9,-7.8,-11),(0.18,0.10)),
   ('20:1 gear stage',(14,-7.0,-4.2),(0.18,0.24)),
   ('steering servo',(5.5,20,2),(0.18,0.42)),
   ('steering pushrod',(15.6,17.5,10.5),(0.18,0.58)),
   ('four-bar linkage (orange)',(21.8,-4.1,9.6),(0.72,0.36)),
   ('wing root and spars',(33,-3,-1),(0.72,0.18)),
   ('formed torsion bars (red)',(26.2,-3.7,45),(0.72,0.72)),
   ('spring tower',(20,-11,30),(0.72,0.56))]
H,W=np.asarray(dr).shape[:2]
for txt,p,(tx,ty) in L:
    px,py=pd(p)
    axc.annotate(txt,xy=(px,py),xycoords='data',xytext=(tx,ty),textcoords='axes fraction',fontsize=6.5,
        ha='right' if tx<0.5 else 'left',va='center',arrowprops=dict(arrowstyle='-',lw=0.5,color='0.25',shrinkA=1,shrinkB=0),
        bbox=dict(boxstyle='square,pad=0.1',fc='white',ec='none',alpha=0.8))
    axc.plot(px,py,'o',ms=1.5,color='0.15')
axc.set_xlim(-0.9*W,1.9*W)
fig.savefig('figure1_vehicle.png',dpi=400); fig.savefig('figure1_vehicle.pdf',dpi=400)
print('ok')

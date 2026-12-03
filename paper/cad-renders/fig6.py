import render as R, numpy as np, re, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'pdf.fonttype':42})
R.COL.update(alu=(0.80,0.82,0.85),sensor=(0.20,0.45,0.52),cam=(0.30,0.31,0.33),floor=(0.90,0.90,0.90))
def cls(name):
    n=name.lower()
    if n.startswith('ge ') or ' ge ' in n[:6]:
        if re.search(r'panel|retainer|bedding|seam closure|door|latch|interlock|hinge|lockout|gland|baffle|transfer|console|cable',n): return 'skip'
        if re.search(r'camera (optical|envelope)|camera envelope|lens',n): return 'cam'
        if re.search(r'foundation',n): return 'floor'
        return 'alu'
    if 'nano17' in n: return 'sensor'
    if re.search(r'solid column|base;|adapter;|tool adapter|mount adapter',n): return 'alu'
    if 'reserved lead' in n: return 'cam'
    return R.classify(name)
Mfull=R.load('bench.pkl',classify_fn=cls)
ov,po=R.render(Mfull,(1.2,-1.5,0.9),(80,0,40),mag=520,size=(2000,1800),pad=20,memb_alpha=0.5)
close=R.load('bench.pkl',classify_fn=cls,keep=lambda p: np.all(np.abs(p['V'].mean(0)-np.array([20,10,-60]))<np.array([170,120,260])) and not p['name'].startswith('GE'))
cl,pc=R.render(close,(-0.35,-1.6,0.35),(-10,15,-50),mag=120,size=(1800,2000),pad=20,memb_alpha=0.5)
fig=plt.figure(figsize=(6.3,3.4))
gs=fig.add_gridspec(1,2,width_ratios=[1,1],wspace=0.02,left=0.01,right=0.99,top=0.99,bottom=0.01)
axa=fig.add_subplot(gs[0]); axb=fig.add_subplot(gs[1])
for ax,im,l in [(axa,ov,'(a)'),(axb,cl,'(b)')]:
    ax.imshow(np.asarray(im)); ax.axis('off'); ax.text(0,1,l,transform=ax.transAxes,fontsize=9,fontweight='bold',va='top')
L=[('six-axis force/torque\nsensor (ATI Nano17)',(-47,15,-38),(0.45,0.22)),
   ('support column',(-72,10,-150),(0.25,0.08)),
   ('test article: one drive\nmodule and wing pair',(15,-3,5),(0.02,0.90))]
for txt,p,(tx,ty) in [('enclosure frame\n(panels hidden)',(-262,-312,200),(0.02,0.84)),('camera',(485,-330,72),(0.80,0.40)),('test article\non sensor',(-20,15,-30),(0.30,0.80))]:
    px,py=po(p)
    axa.annotate(txt,xy=(px,py),xytext=(tx,ty),textcoords='axes fraction',fontsize=6.5,ha='left',va='center',
        arrowprops=dict(arrowstyle='-',lw=0.5,color='0.25'),bbox=dict(boxstyle='square,pad=0.1',fc='white',ec='none',alpha=0.8))
    axa.plot(px,py,'o',ms=1.5,color='0.15')
for txt,p,(tx,ty) in L:
    px,py=pc(p)
    axb.annotate(txt,xy=(px,py),xytext=(tx,ty),textcoords='axes fraction',fontsize=6.5,ha='left',va='center',
        arrowprops=dict(arrowstyle='-',lw=0.5,color='0.25'),bbox=dict(boxstyle='square,pad=0.1',fc='white',ec='none',alpha=0.8))
    axb.plot(px,py,'o',ms=1.5,color='0.15')
fig.savefig('figure6_bench.png',dpi=400); fig.savefig('figure6_bench.pdf',dpi=400); print('ok')

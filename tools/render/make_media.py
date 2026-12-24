"""Turn the Blender frames into the published images and videos. Copyright (c) 2026 Alen Mammen Varghese. SPDX-License-Identifier: MIT
python tools/render/make_media.py RENDER_DIR [stills] [motion]     Needs Pillow, NumPy and FFmpeg."""
import sys,subprocess,json,hashlib
import numpy as np
from pathlib import Path
from PIL import Image
src=Path(sys.argv[1]); what=sys.argv[2:] or ['stills','motion']; media=Path(__file__).resolve().parents[2]/'media'
BG=dict(light=(242,234,220),dark=(16,18,17))
def flat(name,theme,fade=True):
    im=Image.open(src/f'{name}-{theme}.png').convert('RGBA'); a=np.asarray(im).astype(float)
    if fade and theme=='light':   # let the soft floor shadow run out before the edge of the picture
        h,w=a.shape[:2]; r=np.hypot.outer((np.arange(h)+.5)/h*2-1,(np.arange(w)+.5)/w*2-1); k=np.clip((1-r)/.55,0,1); k=k*k*(3-2*k)
        shadow=(a[...,:3].max(-1)<8)&(a[...,3]<200); a[...,3]=np.where(shadow,np.clip(a[...,3]-14,0,None)*k,a[...,3])   # drop the even grey haze, keep the shape
    al=a[...,3:]/255; return Image.fromarray(np.round(a[...,:3]*al+np.array(BG[theme])*(1-al)).astype(np.uint8))
def save(im,name): im.save(media/name,quality=90,method=6)
for t in BG:
    if 'stills' in what:
        for n in ('hero','anatomy','drive','bench','bench-mount'):
            im=flat(n,t,n in('hero','bench')); assert im.size==(1600,1200); save(im,f'{n}-{t}-1600.webp'); save(im.resize((800,600),Image.LANCZOS),f'{n}-{t}-800.webp')
            if n=='hero': save(im.resize((1200,900),Image.LANCZOS),f'card-{t}.webp')
        s=Image.new('RGB',(1800,600),BG[t]); [s.paste(flat(f'strokes{i}',t),(600*i,0)) for i in range(3)]; save(s,f'strokes-{t}-1800.webp'); save(s.resize((900,300),Image.LANCZOS),f'strokes-{t}-900.webp')
    if 'motion' in what:   # 60 states per cycle, each held for 3 frames, two cycles: 6 s at 60 frames per second
        fr=[flat(f'motion{i:03d}',t) for i in range(60)]; save(fr[0],f'motion-poster-{t}.webp')
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x960','-r','60','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(media/f'motion-{t}.mp4')],stdin=subprocess.PIPE)
        for _ in range(2):
            for im in fr:
                for _ in range(3): p.stdin.write(im.tobytes())
        p.stdin.close(); assert p.wait()==0
mf=media/'asset-manifest.json'; M=json.loads(mf.read_text(encoding='utf-8'))
for x in M: b=(media/x['path']).read_bytes(); x.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
mf.write_text(json.dumps(M,indent=2)+'\n',encoding='utf-8',newline='\n')

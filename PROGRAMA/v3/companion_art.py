"""Lightweight, transparent glass infographic for the native BIM companion."""
import os,pathlib,math
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageChops
from companion_model import COLORS
from companion_metrics import Snapshot,short_count,phase_kind

def _rgba(hex_color,alpha=255):
    return tuple(int(hex_color[i:i+2],16) for i in (1,3,5))+(alpha,)

@lru_cache(maxsize=32)
def _font(px,bold):
    try:return ImageFont.truetype(str(pathlib.Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'/('segoeuib.ttf' if bold else 'segoeui.ttf')),px)
    except Exception:
        try:return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',px)
        except Exception:return ImageFont.load_default()

def make_art(size,s='processing',pulse=0):
    if isinstance(s,str):s=Snapshot(s)
    n=size*3; img=Image.new('RGBA',(n,n),(0,0,0,0));d=ImageDraw.Draw(img)
    ink=_rgba(COLORS.get(s.state,COLORS['error']))
    def box(p):return tuple(round(x*n) for x in p)
    def circle(p,fill,outline=None,width=1):d.ellipse(box(p),fill=fill,outline=outline,width=max(1,round(width*n)))
    def arc(p,a,b,fill,width):
        # All drawing uses the same ring bounds; full circles use an ellipse
        # to eliminate the start/end seam visible at 12 o'clock.
        w=max(1,round(width*n));delta=b-a
        if delta>=359:
            d.ellipse(box(p),outline=fill,width=w);return
        if delta<=0:return
        start=a%360;end=start+delta
        if end<=360:d.arc(box(p),start,end,fill=fill,width=w)
        else:
            d.arc(box(p),start,360,fill=fill,width=w)
            d.arc(box(p),0,end-360,fill=fill,width=w)
    def txt(x,y,t,sz,color,bold=False):d.text((round(x*n),round(y*n)),t,font=_font(max(9,round(sz*n)),bold),fill=color,anchor='mm')
    # Black glass core and reflected cyan/violet light, no rectangular backdrop.
    circle((.035,.035,.965,.965),(8,15,27,255),(33,62,88,255),.012)
    for i in range(64,0,-1):
        k=i/64; r=.40*k
        x=.46;y=.40
        col=(round(12+15*(1-k)),round(22+25*(1-k)),round(39+30*(1-k)),255)
        circle((x-r,y-r,x+r,y+r),col)
    arc((.09,.09,.91,.91),190,316,(94,179,216,215),.012)
    arc((.09,.09,.91,.91),10,118,(102,78,162,190),.009)
    # Independent activity rings. The outer track is LOTE50 (E); the inner
    # track is the currently observed MOTRIZ round, not the entire library.
    
    phase=(pulse%12)*30
    colors={'processing':(68,219,248,255),'waiting_resources':(245,186,90,255),
            'completed':(89,219,176,255),'paused':(182,166,208,255),
            'error':(239,114,124,255),'idle':(85,111,137,255)}
    def pulsing_green():
        # Pulse luminosity gently; do not change arc length or invent progress.
        strength=.72+.28*(1+math.cos(2*math.pi*(pulse%12)/12))/2
        return tuple(round(v*strength) for v in colors['completed'][:3])+(255,)
    def phase_color(p):return colors[phase_kind(p)]
    def job_ring(bounds,p,frac=None,hold=None,width=.044):
        kind=phase_kind(p);col=colors[kind]
        arc(bounds,-90,269,(36,56,76,255),width)
        if kind=='completed':
            arc(bounds,-90,269,pulsing_green(),width);return
        if frac is not None:
            done=360*frac;held=360*(hold or 0)
            if done>0:arc(bounds,-90,-90+done,col,width)
            if held>0:arc(bounds,-90+done,-90+done+held,(245,186,90,255),width)
            if kind=='processing':
                # A short highlight circles the exact track, distinct from measured fill.
                arc(bounds,phase-16,phase+16,(255,255,255,255),width)
            elif kind in ('error','waiting_resources','paused') and done==0:
                arc(bounds,25,105,col,width)
        elif kind=='processing':
            # Indeterminate round, no fabricated completion denominator.
            for i in range(3):
                a=phase+i*120;arc(bounds,a,a+35,col if i==0 else (*col[:3],195),width)
            arc(bounds,phase-16,phase+16,(255,255,255,255),width)
        elif kind!='idle':
            arc(bounds,-90,269,col,width)
    # The registry drives the concentric ring count. No fabricated job.
    jobs=s.rings
    spacing=min(.071,.145/max(1,len(jobs)-1))
    for idx,job in enumerate(jobs):
        inset=.052+idx*spacing; bounds=(inset,inset,1-inset,1-inset)
        job_ring(bounds,job.phase,job.fraction,job.hold_fraction,.032 if idx==0 else .027)
    # Central label, two metrics, compact states. Letter scales for the tray.
    if size<48:
        txt(.50,.50,'B',.47,(241,251,255,255),True)
        circle((.69,.69,.79,.79),ink,(11,24,42,255),.01)
    else:
        txt(.50,.34,'BIM',.153,ink if s.state=='error' else (239,251,255,255),True)
        txt(.50,.47,short_count(s.dirs_done)+' E',.131,(88,223,250,255),True)
        cpu='CPU —' if s.cpu_pct is None else f'CPU {round(s.cpu_pct):d}%'
        txt(.50,.585,cpu,.086,(190,211,230,255))
        # The same registry identifies the rings and which activity they encode.
        for i,job in enumerate(jobs):
            center=.50+(i-(len(jobs)-1)/2)*.14
            circle((center-.047,.665,center-.009,.703),phase_color(job.phase))
            txt(center+.024,.684,job.short,.075,(200,220,237,255),True)
    # Tk transparentcolor is binary chroma-key, not alpha composition. Semi-
    # transparent pixels blend into the magenta canvas on Windows. Antialias
    # the art internally at 3x, then force exactly opaque/transparent pixels
    # and clip against a final geometric circle. No magenta fringe possible.
    smooth=img.resize((size,size),Image.Resampling.LANCZOS)
    binary=smooth.getchannel('A').point(lambda v:255 if v>=128 else 0)
    ring_mask=Image.new('L',(size,size),0)
    margin=max(1,round(size*.032))
    ImageDraw.Draw(ring_mask).ellipse((margin,margin,size-margin-1,size-margin-1),fill=255)
    mask=ImageChops.multiply(binary,ring_mask)
    out=Image.new('RGBA',(size,size),(0,0,0,0))
    out.paste(smooth.convert('RGB'),(0,0),mask)
    return out

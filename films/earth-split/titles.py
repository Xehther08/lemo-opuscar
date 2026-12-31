"""On-screen type: drawn at 1080x1920, returned as premultiplied RGBA float."""
import numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import timeline as T
from common import ss
W,H=1080,1920
@lru_cache(None)
def F(n,s): return ImageFont.truetype(f'fonts/{n}.ttf',s)
def tw(s,f,tr): return sum(f.getlength(c)+tr for c in s)-tr
@lru_cache(64)
def txt(s,font,size,tr=0.,align='c',lh=1.16):
    f=F(font,size);L=s.split('\n');w=int(max(tw(l,f,tr) for l in L))+40;h=int(size*lh*len(L))+40;im=Image.new('L',(w*2,h*2),0);f2=F(font,size*2);d=ImageDraw.Draw(im)
    for i,l in enumerate(L):
        x=20 if align=='l' else (w-tw(l,f,tr))/2
        for c in l: d.text((x*2,(20+i*size*lh)*2),c,font=f2,fill=255);x+=f.getlength(c)+tr
    return np.asarray(im.resize((w,h),Image.LANCZOS)).astype(np.float32)/255
def put(C,a,x,y,col=(1,1,1),op=1.,sh=.55):
    """alpha-composite a mask with a soft shadow; x,y = top-left, sub-pixel."""
    if op<=0: return
    h,w=a.shape;p=30;A=cv2.warpAffine(cv2.copyMakeBorder(a,p,p,p,p,cv2.BORDER_CONSTANT),np.float32([[1,0,x-math.floor(x)],[0,1,y-math.floor(y)]]),(w+2*p,h+2*p))
    x0,y0=int(math.floor(x))-p,int(math.floor(y))-p;xa,ya=max(0,x0),max(0,y0);xb,yb=min(W,x0+w+2*p),min(H,y0+h+2*p)
    if xb<=xa or yb<=ya: return
    s=np.clip(cv2.GaussianBlur(A,(0,0),9)*1.5,0,1)*sh*op;s=s[ya-y0:yb-y0,xa-x0:xb-x0];m=A[ya-y0:yb-y0,xa-x0:xb-x0]*op
    R=C[ya:yb,xa:xb]
    for al,c in ((s,(0,0,0)),(m,col)):
        R*=(1-al)[...,None];R[...,:3]+=al[...,None]*np.float32(c);R[...,3]+=al
def fade(t,a,b,i=.35,o=.35): return float(ss(a,a+i,t)*(1-ss(b-o,b,t)))
def ink(t): return float(ss(34.74,34.93,t)) if t<35.6 else 0.      # white-out at the 35.2 s cut: the subtitle turns dark instead of getting a shadow
LAY=[(21.6,27.5,'MANTLE','35 \u2013 2,890 km deep','Solid rock that slowly flows'),(27.95,30.9,'OUTER CORE','2,890 \u2013 5,150 km deep','Liquid iron, 4,000\u20135,000 \u00b0C'),(31.15,35.05,'INNER CORE','5,150 \u2013 6,371 km deep','Solid iron, about 5,200 \u00b0C')]
def draw(t):
    C=np.zeros((H,W,4),np.float32)
    if t<5.1:                                             # title, broken along a jagged diagonal on the word "split"
        op=fade(t,-.05,5.0,.3,.4);a=txt('WHAT IF','barlow-condensed-500',64,16.);b=txt('EARTH SPLIT\nIN HALF?','barlow-condensed-600',186,2.,lh=.98)
        put(C,a,(W-a.shape[1])/2,262,op=op*.92);h,w=b.shape;k=float(ss(1.45,1.75,t))*8+float(ss(1.6,5.0,t))*10
        xs=np.arange(w);rng=np.random.default_rng(3);jag=np.interp(xs,np.linspace(0,w,15),rng.normal(0,15,15));ln=h*.56-(xs-w/2)*.16+jag;m=np.clip(ln[None]-np.arange(h)[:,None]+.5,0,1).astype(np.float32)
        x=(W-w)/2;put(C,b*m,x+k*.35,338-k,op=op,sh=.35);put(C,b*(1-m),x-k*.35,338+k,op=op,sh=.35)
    e=fade(t,7.5,11.75)
    if e>0:
        n=txt('1 \u00d7 10','barlow-condensed-600',118,1.,'l');u=txt('32','barlow-condensed-600',62,0,'l');j=txt('joules','barlow-500',44,0,'l');s=txt('to pull the halves apart: about\nthree days of the Sun\u2019s total output','barlow-500',36,0,'l',1.28)
        y=205-14*(1-float(ss(7.5,8.1,t)));put(C,n,72,y,op=e);put(C,u,72+n.shape[1]-42,y-2,op=e);put(C,j,72+n.shape[1]+34,y+66,op=e*.85);put(C,s,72,y+138,op=e*.85)
    h=fade(t,12.6,18.4)
    if h>0: a=txt('HYPOTHETICAL SCENARIO','barlow-600',30,4.);b=txt('Crack width and glow exaggerated','barlow-500',30);put(C,a,(W-a.shape[1])/2,176,op=h*.95);put(C,b,(W-b.shape[1])/2,216,op=h*.75)
    for a,b,n,d1,d2 in LAY:
        o=fade(t,a,b)
        if o>0:
            y=196+16*(1-float(ss(a,a+.5,t)));A=txt(n,'barlow-condensed-600',104,3.,'l');put(C,A,64,y,op=o);put(C,txt(d1,'barlow-500',38,0,'l'),64,y+124,op=o*.95);put(C,txt(d2,'barlow-500',38,0,'l'),64,y+172,op=o*.95)
    for a,b,s in T.cues():
        o=fade(t,a,b,.12,.12)
        if o>0: A=txt(s,'barlow-600',50,.2,lh=1.2);k=ink(t);put(C,A,(W-A.shape[1])/2,1500-A.shape[0]/2,tuple(1-k*(1-c) for c in (.17,.07,.03)),o,.8*(1-k))
    return C

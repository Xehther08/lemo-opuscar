"""Bakes the static rock detail of the cut faces (R vein glow, G tone, B height) and a tiling flow map for the liquid core."""
import numpy as np, numba as nb, math, OpenEXR, sys
nj=nb.njit(fastmath=True,cache=True)
@nj
def g3(i,j,k,s,x,y,z):
    n=(i*374761393+j*668265263+k*1440662683+s*1274126177)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;h=(n^(n>>16))&15
    u=x if h<8 else y; v=y if h<4 else (x if h==12 or h==14 else z)
    return (u if h&1==0 else -u)+(v if h&2==0 else -v)
@nj
def pn(x,y,z,s,per=0):
    fi=math.floor(x);fj=math.floor(y);fk=math.floor(z);x-=fi;y-=fj;z-=fk;i=int(fi);j=int(fj);k=int(fk)
    u=x*x*x*(x*(x*6-15)+10);v=y*y*y*(y*(y*6-15)+10);w=z*z*z*(z*(z*6-15)+10);r=0.
    for a in range(2):
        for b in range(2):
            for c in range(2):
                I=i+a;J=j+b
                if per: I%=per;J%=per
                r+=g3(I,J,k+c,s,x-a,y-b,z-c)*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
    return r*.98
@nj
def fb(x,y,z,o,s):
    a=1.;r=0.
    for q in range(o): r+=a*pn(x,y,z,s+q);x=x*2.07+3.1;y=y*2.07+1.7;z=z*2.07+.9;a*=.5
    return r
@nj
def ve(x,y,z,k,s): return (1-abs(pn(x,y,z,s)))**k
@nj
def ss(a,b,x): t=min(1.,max(0.,(x-a)/(b-a)));return t*t*(3-2*t)
@nb.njit(parallel=True,fastmath=True,cache=True)
def rock(N):
    o=np.empty((N,N,3),np.float32)
    for iy in nb.prange(N):
        y=((iy+.5)/N*2-1)*1.06
        for ix in range(N):
            x=((ix+.5)/N*2-1)*1.06;r=math.sqrt(x*x+y*y)
            if r>1.055 or r<.53: o[iy,ix]=0;continue
            wx=fb(x*3.1,y*3.1,0.,3,1)*.16;wy=fb(x*3.1+7,y*3.1,0.,3,9)*.16
            n1=fb(x*7+wx*4,y*7+wy*4,.5,4,20);n2=fb(x*31+wx*9,y*31+wy*9,.5,5,30);n3=fb(x*150,y*150,.5,4,40)
            rj=r+.006*n1+.0025*n2;k=min(1.,max(0.,(.984-rj)/(.984-.5462)));up=1-ss(.883,.907,rj)
            cl=ss(-.45,.55,fb(x*2.9+21,y*2.9,.3,3,50));pool=ss(.10,.75,n1+.35*fb(x*2.4+4,y*2.4,.2,2,60)+.55*k-.18)
            v1=ve(x*5.5+wx*6,y*5.5+wy*6,.1,18,70);v2=ve(x*15+wx*8+5,y*15+wy*8,.1,16,80);v3=ve(x*44+wx*10,y*44+wy*10,.1,12,90);v4=ve(x*120+wx*14,y*120+wy*14,.1,10,95)
            gl=v1*1.5+v2*.80*(.35+pool)+v3*.42*(pool+.15*up)+v4*.22*(pool*.8+.12*up)*(v2+v3)+pool*pool*.50*(.55+.45*n2+.4*n3)
            gl*=(.12+.95*k+.45*up)*(.22+1.05*cl)
            if rj>.984: gl=ve(x*16+wx*3,y*16+wy*3,.1,26,100)*.9
            o[iy,ix,0]=max(0.,gl);o[iy,ix,1]=.5+.32*n2+.20*n3+.12*n1;o[iy,ix,2]=.0050*n2+.0022*n3-.0035*ss(.1,1.,gl)
    return o
@nb.njit(parallel=True,fastmath=True,cache=True)
def flow(N):
    o=np.empty((N,N,3),np.float32)
    for iy in nb.prange(N):
        for ix in range(N):
            x=ix/N*8;y=iy/N*8;wx=pn(x,y,.3,200,8)*.9+pn(2*x,2*y,.3,201,16)*.4;wy=pn(x,y,.7,210,8)*.9+pn(2*x,2*y,.7,211,16)*.4
            a=0.;am=1.
            for q in range(6): f=2**q;a+=am*pn((x+wx)*f,(y+wy)*f,.2,220+q,8*f);am*=.52
            b=(1-abs(pn((x+wx*1.6)*2,(y+wy*1.6)*2,.4,240,16)))**9;c=(1-abs(pn((x+wx*2)*6,(y+wy*2)*6,.4,250,48)))**7;d=(1-abs(pn((x+wx*2)*18,(y+wy*2)*18,.4,260,144)))**6
            o[iy,ix,0]=a;o[iy,ix,1]=b*.62+c*.26+d*.14*(b+c);o[iy,ix,2]=a*.5+c*.3+d*.2
    return o
def save(p,a): OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{'RGB':a.astype(np.float16)}).write(p)
rock(16);flow(16); save('tex/rock.exr',rock(8192)); save('tex/flow.exr',flow(4096))

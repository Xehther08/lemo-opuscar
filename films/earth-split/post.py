"""Finishing pass: volumetric gas and steam, embers, stars, Sun glare, motion blur, bloom, grade, type.
python post.py --frames 0:1068 --src out/exr --out out/png [--scale 1.0]"""
import numpy as np, numba as nb, math, cv2, os, argparse, sys
import common as K, titles
from prev import rd
from bake import pn
from PIL import Image
nj=nb.njit(fastmath=True,cache=True)
W0,H0=1080,1920
@nj
def ss(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)));return t*t*(3-2*t)
@nj
def fb3(x,y,z,s): return pn(x,y,z,s)+.5*pn(x*2.1,y*2.1,z*2.1,s+1)+.27*pn(x*4.3,y*4.3,z*4.3,s+2)
@nb.njit(parallel=True,fastmath=True,cache=True)
def march(o,D,Z,t,gp,til,rim,T,sun,ocean,M,seed,NS):
    """o: camera in the split frame, D: rays, Z: distance to the first surface. Returns premultiplied glow + transmittance."""
    h,w=Z.shape;out=np.zeros((h,w,4),np.float32);nt=len(rim);ep=(math.cos(.30),math.sin(.30))
    for iy in nb.prange(h):
        for ix in range(w):
            d=D[iy,ix];R=1.55 if t>=19 else 1.13
            b=o[0]*d[0]+o[1]*d[1]+o[2]*d[2];c=o[0]**2+o[1]**2+o[2]**2-R*R;q=b*b-c;tr=1.;r=g=bl=0.
            out[iy,ix,3]=1.
            if q<=0: continue
            q=math.sqrt(q);a=max(0.,-b-q);e=min(-b+q,Z[iy,ix])
            if e<=a: continue
            n=(ix*374761393+iy*668265263+seed*1274126177)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;j=((n^(n>>16))&0xffff)/65536.
            dt=(e-a)/NS
            for i in range(NS):
                s=a+(i+j)*dt;x=o[0]+d[0]*s;y=o[1]+d[1]*s;z=o[2]+d[2]*s;rr=math.sqrt(x*x+y*y)
                if t>=19:
                    zt=max(.004,gp*.5+x*math.sin(til));u=abs(z)/zt
                    if u<1.25 and rr<1.5:
                        wall=math.exp(-((zt-abs(z))/.075)**2);den=(.85*wall+.16*(1-ss(.35,1.05,u)))*(1-ss(.92,1.22,rr))
                        if den>.004:
                            nn=fb3(x*4.2+.05*t,y*4.2,z*4.2-t*.10*(1 if z<0 else -1),400);den*=max(0.,.42+1.25*nn)
                            hot=1.5*math.exp(-(rr/.30)**2)+.42*math.exp(-(rr/.75)**2);k=ss(.15,.95,rr)
                            em=den*dt*hot*1.25;r+=tr*em;g+=tr*em*(.42*(1-k)+.13*k);bl+=tr*em*(.12*(1-k)+.02*k)
                            tr*=math.exp(-den*dt*.75)
                    # steam and dust pouring off the broken rim
                    sd=math.exp(-((rr-1.03)/.05)**2-((abs(z)-zt)/.07)**2)
                    if sd>.01:
                        ks=ss(22.5,24.5,t)-ss(35.1,35.3,t);nn=.62*fb3(x*9,y*9,z*9-t*.35,430)+.38*fb3(x*27,y*27,z*27-t*.8,431);sd*=max(0.,.16+1.75*nn);lit=.10+.95*ss(-.1,.35,x*sun[0]+y*sun[1]+z*sun[2]);a_=1-math.exp(-sd*dt*22*(1-.72*ks))
                        r+=tr*a_*(lit*(.80-.2*ks)+.30);g+=tr*a_*(lit*(.82-.55*ks)+.11);bl+=tr*a_*(lit*(.88-.78*ks)+.04);tr*=1-a_
                else:
                    RR=math.sqrt(rr*rr+z*z);al=RR-1
                    if al<0 or al>.12: continue
                    th=(math.atan2(y,x)/(2*math.pi)%1.)*nt;ii=int(th)%nt;dm=abs(z/RR-rim[ii]);wd=.017+.42*al
                    den=math.exp(-(dm/wd)**2)
                    if den<.01: continue
                    arr=.5*math.acos(max(-1.,min(1.,(x*ep[0]+y*ep[1])/RR)))/math.pi;gr=ss(.05,.26,T-arr)
                    ex=(M[0,0]*x+M[0,1]*y+M[0,2]*z)/RR;ey=(M[1,0]*x+M[1,1]*y+M[1,2]*z)/RR;ez=(M[2,0]*x+M[2,1]*y+M[2,2]*z)/RR
                    oc=ocean[min(511,int(math.acos(max(-1.,min(1.,ez)))/math.pi*512)),int((math.atan2(ey,ex)/(2*math.pi)+.5)*1024)%1024]
                    nn=fb3(x*17,y*17,z*17-al*22-t*.5,460);top=.012+.060*gr*(.6+.8*pn(x*7,y*7,z*7,480))
                    den*=gr*(.12+.88*oc)*math.exp(-(al/max(.006,top))**2)*max(0.,.38+1.5*nn)
                    lit=.03+.95*ss(-.12,.30,(x*sun[0]+y*sun[1]+z*sun[2])/RR);wm=math.exp(-al/.012);a_=1-math.exp(-den*dt*58)
                    r+=tr*a_*(lit*.86+1.1*wm);g+=tr*a_*(lit*.89+.34*wm);bl+=tr*a_*(lit*.93+.07*wm);tr*=1-a_
                if tr<.02: break
            out[iy,ix,0]=r;out[iy,ix,1]=g;out[iy,ix,2]=bl;out[iy,ix,3]=tr
    return out
@nj
def splat(I,Zb,x0,y0,x1,y1,z,c,rad):
    h,w=Zb.shape
    for i in range(len(z)):
        if z[i]<=.02: continue
        L=math.hypot(x1[i]-x0[i],y1[i]-y0[i])
        if L>260: continue
        n=int(L/max(.7,rad[i]*.8))+1;s2=rad[i]**2;R=int(rad[i]*2.4)+1;f=1./(n*max(1.,s2)*3.14)
        for k in range(n):
            u=(k+.5)/n;X=x0[i]+(x1[i]-x0[i])*u;Y=y0[i]+(y1[i]-y0[i])*u;ix=int(X);iy=int(Y)
            if ix<0 or iy<0 or ix>=w or iy>=h or Zb[iy,ix]<z[i]: continue
            for yy in range(max(0,iy-R),min(h,iy+R+1)):
                for xx in range(max(0,ix-R),min(w,ix+R+1)):
                    g=math.exp(-((xx+.5-X)**2+(yy+.5-Y)**2)/s2)*f
                    I[yy,xx,0]+=c[i,0]*g;I[yy,xx,1]+=c[i,1]*g;I[yy,xx,2]+=c[i,2]*g
rim=np.load('out/rim.npy').astype(np.float64); OC=np.asarray(Image.open('tex/ocean.tif').resize((1024,512))).astype(np.float32)/255
rng=np.random.default_rng(11)
# stars: random field + a soft galactic band (procedural)
NSx=9000;sd=rng.normal(size=(NSx,3));band=K.norm([.35,-.25,.9]);k=rng.random(NSx)<.55;sd[k]-=band*(sd[k]@band)[:,None]*rng.uniform(.75,.99,k.sum())[:,None];sd/=np.linalg.norm(sd,axis=1)[:,None]
smag=np.clip(.05*rng.pareto(1.15,NSx)+.03,0,4.5);tc=rng.uniform(-1,1,NSx);scol=np.stack([1+.22*tc,np.ones(NSx),1-.28*tc],1)*smag[:,None]
def skyband(D):
    s=np.abs(D@band.astype(np.float32));return s
@nb.njit(parallel=True,fastmath=True,cache=True)
def neb(D,b):
    h,w=D.shape[:2];o=np.empty((h,w),np.float32)
    for i in nb.prange(h):
        for j in range(w):
            d=D[i,j];s=d[0]*b[0]+d[1]*b[1]+d[2]*b[2];n=fb3(d[0]*3,d[1]*3,d[2]*3,500);m=fb3(d[0]*7+n,d[1]*7,d[2]*7,520)
            o[i,j]=math.exp(-(s/.24)**2)*max(0.,.55+.8*n)*(1-.75*math.exp(-(s/.07)**2)*max(0.,.5+m))+.03
    return o
# embers: spawn on the two cut faces (or along the fissure before the split), closed form in time
NE=11000;eth=rng.uniform(0,2*np.pi,NE);er=np.sqrt(rng.uniform(.02,1.0,NE));eph=rng.random(NE);elife=rng.uniform(1.6,4.2,NE);esd=np.where(rng.random(NE)<.5,1.,-1.);ev=rng.gamma(2.,.045,NE);esz=.00055*(1+np.minimum(rng.pareto(2.1,NE),5.));ew=rng.normal(size=(NE,3));edv=rng.normal(size=(NE,3))
def embers(t):
    w=K.W(t);a=((t/elife+eph)%1.)*elife;cyc=np.floor(t/elife+eph);th=eth+cyc*2.399
    if t>=19:
        gp=K.gap(t);til=K.tilt(t);x=er*np.cos(th);y=er*np.sin(th);zt=np.maximum(0,gp/2+x*math.sin(til))
        z=esd*(zt-np.minimum(ev*a*1.4,zt*1.0));out=.035*a[:,None]*edv+.018*np.sin(a[:,None]*2.3*(1+np.abs(ew))+ew*5)
        P=np.stack([x,y,z],1)+out;age=a/elife;born=t-a;br=ss_np(18.95,19.6,born)*(1.15-er*.55)
    elif t>12:
        ang=.30+(rng_ang:=(eph*37.7%1.*2-1)*math.pi);i=(ang/(2*np.pi)%1*len(rim)).astype(int);h=rim[i];c=np.sqrt(1-h*h);n=np.stack([c*np.cos(ang),c*np.sin(ang),h],1)
        lf=.7+.5*(elife-1.6);a=((t/lf+eph)%1.)*lf;alt=.085*(ev/.09)*a*(1-.55*a/lf);P=n*(1+np.maximum(0,alt)[:,None])+.022*a[:,None]*edv+n*0
        age=a/lf;arr=.5*np.abs(rng_ang)/math.pi;br=1.15*(K.crackT(t-0.1)-arr>.02)
    else: return None
    return P@w.T, br*(1-age)**1.4*np.minimum(1,age*12)*(.6+.4*np.sin(t*23+eph*60)), age
def ss_np(a,b,x): u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def proj(P,cam,f,w,h):
    q=(P-cam[:3,3])@cam[:3,:3];z=-q[:,2];zz=np.maximum(z,1e-6);return w/2+q[:,0]/zz*f,h/2-q[:,1]/zz*f,z
def dirs(cam,f,w,h):
    x,y=np.meshgrid((np.arange(w)+.5-w/2)/f,-(np.arange(h)+.5-h/2)/f);d=np.stack([x,y,-np.ones_like(x)],-1)@cam[:3,:3].T;L=np.linalg.norm(d,axis=-1);return (d/L[...,None]).astype(np.float64),L.astype(np.float32)
def shot(t): return max(k for k in K.CUT.values() if k<=t+1e-6)
def aces(x):
    A=np.float32([[.59719,.35458,.04823],[.07600,.90834,.01566],[.02840,.13383,.83777]]);B=np.float32([[1.60475,-.53108,-.07367],[-.10208,1.10813,-.00605],[-.00327,-.07276,1.07602]])
    v=x@A.T;v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.4329510)+.238081);return np.clip(v@B.T,0,1)
def zoomblur(I,c,s,n=9):
    if s<=.002: return I
    h,w=I.shape[:2];o=np.zeros_like(I)
    for i in range(n): k=1+s*(i/(n-1));o+=cv2.warpAffine(I,np.float32([[k,0,c[0]*(1-k)],[0,k,c[1]*(1-k)]]),(w,h),borderMode=cv2.BORDER_REPLICATE)
    return o/n
def frame(n,src,scale=1.):
    t=n/K.FPS;I,Z=rd(f'{src}/f{n:04d}.exr')
    if I.shape[1]!=int(W0*scale): I=cv2.resize(I,(int(W0*scale),int(H0*scale)),interpolation=cv2.INTER_LANCZOS4);Z=cv2.resize(Z,(I.shape[1],I.shape[0]),interpolation=cv2.INTER_NEAREST)
    h,w=I.shape[:2];S=h/H0;cam,fov=K.camera(t);f=h/2/math.tan(math.radians(fov)/2);Z=np.where((Z>1e4)|~np.isfinite(Z),1e5,Z).astype(np.float32);I=np.nan_to_num(np.maximum(I,0))
    al=np.clip(I[...,3:4],0,1);rgb=I[...,:3].copy()
    # stars behind everything
    qh,qw=h//8,w//8;Dq,_=dirs(cam,f/8,qw,qh);nb_=cv2.resize(neb(Dq,band),(w,h),interpolation=cv2.INTER_CUBIC);sky=nb_[...,None]*np.float32([.0085,.0095,.0135])*1.5
    sx,sy,sz=proj(cam[:3,3]+sd*50,cam,f,w,h);dimp=.45 if 22<t<35.2 else 1.;m=(sz>0)&(sx>-2)&(sx<w+2)&(sy>-2)&(sy<h+2)
    sky=np.ascontiguousarray(sky.astype(np.float32));splat(sky,np.full((h,w),1e6,np.float32),sx[m],sy[m],sx[m],sy[m],np.full(m.sum(),10.),(scol[m]*4.2*dimp).astype(np.float64)*S*S,np.full(m.sum(),max(.6,.95*S)))
    rgb+=sky*(1-al)*(1-.0)
    # volumetrics at quarter resolution
    if t>=12.1:
        k=4 if scale==1 else 2;vh,vw=h//k,w//k;Dv,Lv=dirs(cam,f/k,vw,vh);wm=K.W(t);Zs=cv2.erode(Z,np.ones((3,3)))[k//2::k,k//2::k][:vh,:vw]*Lv
        V=march(wm.T@cam[:3,3],Dv@wm,Zs.astype(np.float64),t,K.gap(t),K.tilt(t),rim,K.crackT(t),wm.T@K.SUN,OC,K.S2E,n,54)
        V=cv2.GaussianBlur(V,(0,0),1.1);V=cv2.resize(V,(w,h),interpolation=cv2.INTER_CUBIC);rgb=rgb*np.clip(V[...,3:4],0,1)+np.maximum(V[...,:3],0)*1.0
    # camera motion blur (180-degree shutter) from depth
    t0=shot(t);t1=t+.5/K.FPS
    if shot(t1)==t0:
        c2,f2_=K.camera(t1);f2=h/2/math.tan(math.radians(f2_)/2);g=8;yy,xx=np.mgrid[0:h:g,0:w:g].astype(np.float64);z=Z[::g,::g].clip(0,60);P=np.stack([(xx+.5-w/2)/f*z,-(yy+.5-h/2)/f*z,-z],-1)@cam[:3,:3].T+cam[:3,3]
        if t>=19 and t<36: pass
        q=(P-c2[:3,3])@c2[:3,:3];zz=np.maximum(-q[...,2],1e-3);vx=(w/2+q[...,0]/zz*f2-xx-.5);vy=(h/2-q[...,1]/zz*f2-yy-.5);mg=np.hypot(vx,vy);lim=np.minimum(1,70*S/np.maximum(mg,1e-3));vx*=lim;vy*=lim
        if mg.max()>.8:
            vx=cv2.resize(cv2.GaussianBlur(vx.astype(np.float32),(0,0),1),(w,h));vy=cv2.resize(cv2.GaussianBlur(vy.astype(np.float32),(0,0),1),(w,h));gx,gy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32));ac=np.zeros_like(rgb);NT=7
            for i in range(NT): u=(i/(NT-1)-.5);ac+=cv2.remap(rgb,gx+vx*u,gy+vy*u,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            rgb=ac/NT
    # embers, streaked over the shutter
    if t>12.1:
        E=[embers(max(t+d,19.0001 if t>=19 else 0)) for d in (-.012,.012)];ca,fa=K.camera(max(t0,t-.012));cb,fb_=K.camera(t+.012) if shot(t+.012)==t0 else (cam,fov)
        x0,y0,z0=proj(E[0][0],ca,h/2/math.tan(math.radians(fa)/2),w,h);x1,y1,z1=proj(E[1][0],cb,h/2/math.tan(math.radians(fb_)/2),w,h);age=E[1][2]
        rad=np.clip(esz*f/np.maximum(z1,.03),.55*S,5.5*S);mk=(z1>.03)&(z0>.03)&(x1>-50)&(x1<w+50)&(y1>-50)&(y1<h+50)&(E[1][1]>.01)
        co=np.stack([np.ones(NE),.42-.27*age,.11-.09*age],1)*(E[1][1]*np.where(esz*f/np.maximum(z1,.03)<.55*S,(esz*f/np.maximum(z1,.03)/(.55*S))**1.2,1)*17*np.maximum(1,rad**2)**.80)[:,None]
        rgb=np.ascontiguousarray(rgb.astype(np.float32));splat(rgb,Z,x0[mk],y0[mk],x1[mk],y1[mk],z1[mk],co[mk],rad[mk])
    # the Sun and its glare
    px,py,pz=proj((cam[:3,3]+K.SUN*50)[None],cam,f,w,h);gl=0.
    if pz[0]>0 and -w<px[0]<2*w and -h<py[0]<2*h:
        yy,xx=np.mgrid[0:h,0:w].astype(np.float32);dx=(xx-px[0])/h;dy=(yy-py[0])/h;r2=dx*dx+dy*dy;disc=np.clip((.0072-np.sqrt(r2))*h/2,0,1)
        cl=1-al[...,0];m=np.exp(-r2/.0075**2);vis=float((cl*m).sum()/max(1e-6,2*math.pi*(.0075*h)**2/2));vis=min(1.,vis);rgb+=(disc*cl)[...,None]*np.float32([90,82,70])
        gl=vis;an=np.arctan2(dy,dx);ray=.55+.45*np.cos(an*6+.6)**10+.25*np.cos(an*14+1.7)**8
        G=(.055*np.exp(-np.sqrt(r2)/.022)*4+.020*ray*np.exp(-np.sqrt(r2)/.10)+.0045/(1+r2*60))*vis*9
        rgb+=G[...,None]*np.float32([1.,.83,.62]);rgb+=(np.exp(-np.abs(dy)/.0016)*np.exp(-np.abs(dx)/.20)*.32*vis)[...,None]*np.float32([.55,.75,1.])
        for q_,s_,c_ in ((-.35,.020,(.5,.8,.4)),(-.8,.042,(.25,.45,.9)),(-1.35,.012,(.9,.5,.3)),(.45,.010,(.6,.7,1.))):
            gx_=w/2+(px[0]-w/2)*q_;gy_=h/2+(py[0]-h/2)*q_;d_=np.hypot(xx-gx_,yy-gy_)/h;rgb+=(np.clip((s_-d_)/.006,0,1)*(.35+.65*np.clip(d_/s_,0,1)**4)*.020*vis)[...,None]*np.float32(c_)
    # bloom
    B=np.minimum(rgb,14.);acc=np.zeros_like(rgb);lv=B
    for i,wt in enumerate((.0,.030,.030,.026,.022,.018,.014)):
        if i: acc+=wt*cv2.resize(lv,(w,h),interpolation=cv2.INTER_LINEAR)
        lv=cv2.GaussianBlur(cv2.resize(lv,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),(0,0),1.6)
    hot_=1. if t>=12.1 else .7
    rgb=rgb*.90+acc*hot_
    # transitions and exposure
    ex=1.0
    if t<5.2: ex=1.25+1.6*K.ss(4.65,5.2,t)**2*2.2*max(.3,gl)
    elif t<6.1: ex=1+3.0*(1-K.ss(5.2,6.0,t))**2
    zb=.16*K.ss(11.78,12.1,t)**2 if t<12.1 else (.16*(1-K.ss(12.1,12.42,t))**2 if t<13 else 0)
    zb+=.13*K.ss(15.12,15.4,t)**2 if 15<t<15.4 else (.13*(1-K.ss(15.4,15.72,t))**2 if 15.4<=t<16 else 0)
    if zb: rgb=zoomblur(rgb,(w/2,h*.46),zb)
    if t>=19: ex*=1+2.6*math.exp(-(t-19)*6.5)
    if 34.3<t<35.2: ex*=1+7*K.ss(34.35,35.2,t)**2.2;rgb+=.55*K.ss(34.5,35.2,t)**3*np.float32([1,.72,.42])
    if 35.2<=t<37: k_=(1-K.ss(35.2,36.5,t))**2;ex*=1+3.0*k_;rgb+=.55*k_*np.float32([1,.72,.42])
    if t<.3: ex*=K.ss(-.15,.3,t)
    if t>43.9: ex*=1-K.ss(43.9,44.46,t)
    if 23<t<35.2: ex*=.92
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);v=((xx/w-.5)/.62)**2*.55+((yy/h-.5)/.62)**2;rgb*=(ex*(1-.30*np.clip(v,0,1)**1.4))[...,None]
    # faint chromatic aberration, tone map, grade, grain
    for c_,k in ((0,1.0011),(2,.9989)): rgb[...,c_]=cv2.warpAffine(np.ascontiguousarray(rgb[...,c_]),np.float32([[k,0,w/2*(1-k)],[0,k,h/2*(1-k)]]),(w,h),borderMode=cv2.BORDER_REPLICATE)
    y=aces(rgb.astype(np.float32)*1.42);y=np.where(y<=.0031308,12.92*y,1.055*np.maximum(y,1e-8)**(1/2.4)-.055)
    lu=y@np.float32([.2126,.7152,.0722]);y=y+(1-lu[...,None])**3*np.float32([-.004,.000,.007]);g=np.random.default_rng(n).normal(0,1,(h,w)).astype(np.float32);g=cv2.GaussianBlur(g,(0,0),.7)*1.6
    y+=g[...,None]*(.011*(1-.55*lu)+.002)[...,None]
    lb=cv2.GaussianBlur(cv2.resize((y@np.float32([.2126,.7152,.0722])).astype(np.float32),(27,48),interpolation=cv2.INTER_AREA),(0,0),1.2);lb=cv2.resize(lb,(w,h),interpolation=cv2.INTER_CUBIC);C=titles.draw(t);sc=max([titles.fade(t,a,b) for a,b,*_ in titles.LAY]+[0]);dm=sc*np.clip(1-np.abs(yy/h-.155)/.13,0,1)*np.clip(1.25-xx/w*1.2,0,1)+max([titles.fade(t,a,b,.12,.12) for a,b,_ in titles.T.cues()]+[0])*(1-titles.ink(t))*np.exp(-((yy/h-.781)/.042)**2-((xx/w-.5)/.42)**4)*np.clip((lb-.25)/.35,0,1);y*=1-dm[...,None]*np.float32([.36,.46,.56])
    if scale!=1: C=cv2.resize(C,(w,h),interpolation=cv2.INTER_AREA)
    y=y*(1-C[...,3:4])+C[...,:3];return (np.clip(y,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--frames',default='0:1068');ap.add_argument('--src',default='out/exr');ap.add_argument('--out',default='out/png');ap.add_argument('--scale',type=float,default=1.);ap.add_argument('--threads',type=int,default=4);ap.add_argument('--watch',action='store_true');A=ap.parse_args()
    import time;nb.set_num_threads(A.threads);cv2.setNumThreads(A.threads);os.makedirs(A.out,exist_ok=True)
    fr=list(range(*map(int,A.frames.split(':')))) if ':' in A.frames else list(map(int,A.frames.split(',')))
    for n in fr:
        p=f'{A.out}/p{n:04d}.png'
        if os.path.exists(p): continue
        while A.watch and not os.path.exists(f'{A.src}/f{n:04d}.exr'): time.sleep(5)
        t0=time.time();cv2.imwrite(p[:-4]+'.tmp.png',frame(n,A.src,A.scale)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2]);os.replace(p[:-4]+'.tmp.png',p);print(n,'%.1fs'%(time.time()-t0),flush=True)

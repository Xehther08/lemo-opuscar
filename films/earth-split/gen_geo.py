"""Fracture geometry + crack-network map. Split frame S: z = fracture normal, x = towards the viewer. Unit = Earth radius."""
import numpy as np, numba as nb, math, sys
from common import S2E
nbp=nb.njit(parallel=True,fastmath=True,cache=True); nj=nb.njit(fastmath=True,cache=True)
@nj
def hsh(i,j,k,s):
    n=(i*374761393+j*668265263+k*2147483647+s*1274126177)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/16777215.
@nj
def vn(x,y,z,s):
    i=math.floor(x);j=math.floor(y);k=math.floor(z);fx=x-i;fy=y-j;fz=z-k
    u=fx*fx*fx*(fx*(fx*6-15)+10);v=fy*fy*fy*(fy*(fy*6-15)+10);w=fz*fz*fz*(fz*(fz*6-15)+10);r=0.
    i=int(i);j=int(j);k=int(k)
    for a in range(2):
        for b in range(2):
            for c in range(2):
                r+=hsh(i+a,j+b,k+c,s)*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
    return r*2-1
@nj
def fbm(x,y,z,o,s,g=.5):
    a=1.;r=0.
    for q in range(o): r+=a*vn(x,y,z,s+q);x*=2.03;y*=2.03;z*=2.03;a*=g
    return r
@nj
def ridged(x,y,z,o,s):
    a=1.;r=0.
    for q in range(o): n=1-abs(vn(x,y,z,s+q));r+=a*(n*n-.5);x*=2.1;y*=2.1;z*=2.1;a*=.5
    return r
RI,RO,RU=.1915,.5462,.895
@nj
def ss(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)));return t*t*(3-2*t)
@nj
def height(x,y):
    r=math.sqrt(x*x+y*y)
    big=.055*fbm(x*2.1+7,y*2.1,3.3,3,11)
    rough=.020*ridged(x*5+big*9,y*5,1.7,7,31)+.010*fbm(x*17,y*17,5.,5,51)
    # terraces: broken blocky shelves in the upper mantle and crust
    ter=(.010*(abs(vn(x*9,y*9,2.,71))-.3)+.006*ridged(x*26,y*26,4.,4,81))*ss(.80,.97,r)
    m=ss(RO-.02,RO+.05,r); edge=.018*math.exp(-((r-RO-.03)/.022)**2)*(1+.8*vn(x*14,y*14,0.,91))
    liq=.0022*fbm(x*16+2*vn(x*5,y*5,0.,5),y*16,2.,4,95)
    h=big*(.25+.75*m)+m*(rough+ter)+edge+(1-m)*(liq-.012)
    if r<RI: h=h*(1-ss(0.,.05,RI-r))-math.sqrt(RI*RI-r*r)+.0016*ridged(x*30,y*30,6.,4,97)
    return h
@nbp
def grid(R,T):
    H=np.empty((len(R),len(T)),np.float64)
    for i in nb.prange(len(R)):
        for j in range(len(T)): H[i,j]=height(R[i]*math.cos(T[j]),R[i]*math.sin(T[j]))
    return H
@nbp
def rimh(T):
    H=np.empty(len(T))
    for j in nb.prange(len(T)):
        h=0.
        for q in range(6): c=math.sqrt(1-h*h);h=height(c*math.cos(T[j]),c*math.sin(T[j]))
        H[j]=h
    return H
def quads(nr,nt):
    i=np.arange(nr-1)[:,None];j=np.arange(nt)[None];k=(j+1)%nt
    return np.stack([i*nt+j,(i+1)*nt+j,(i+1)*nt+k,i*nt+k],-1).reshape(-1,4).astype(np.int32)
def build(NT,NR,NS):
    T=np.arange(NT)/NT*2*np.pi; hr=rimh(T); rc=np.sqrt(1-hr**2)
    # radial samples, dense at the inner-core wall and the rim
    u=np.linspace(0,1,40000);dens=1+3*np.exp(-((u-RI)/.012)**2)+1.2*(u>RO)+1.5*np.exp(-((u-RO-.02)/.04)**2)+2*(u>.95)
    c=np.cumsum(dens);R=np.interp(np.linspace(c[0],c[-1],NR),c,u);R[0]=1e-4;R[-1]=1
    H=grid(R,T); rr=R[:,None]*np.where(R[:,None]>.9,1+(rc-1)[None]*((R[:,None]-.9)/.1),1.)
    b=ss_np(.9,1,R)[:,None]; X=rr*np.cos(T);Y=rr*np.sin(T); H=H*(1-b)+b*(H-H[-1:]+hr[None])
    face=np.stack([X,Y,H],-1).reshape(-1,3).astype(np.float32); f=quads(NR,NT)
    out=dict(face_v=face,face_fA=f[:,::-1],face_fB=f)
    s=np.linspace(0,1,NS)**1.5; a0=np.arcsin(hr)
    for nm,sg in (('A',1),('B',-1)):
        a=a0[None]+(sg*np.pi/2*.9999-a0[None])*s[:,None]
        v=np.stack([np.cos(a)*np.cos(T),np.cos(a)*np.sin(T),np.sin(a)],-1).reshape(-1,3).astype(np.float32)
        q=quads(NS,NT); out['shell_v'+nm]=v; out['shell_f'+nm]=q if sg<0 else q[:,::-1]
    return out
def ss_np(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
@nj
def worley(x,y,z,s):
    i=math.floor(x);j=math.floor(y);k=math.floor(z);bx=by=bz=0.;f1=1e9;P=np.empty((27,3));n=0
    for a in range(-1,2):
        for b in range(-1,2):
            for c in range(-1,2):
                I=int(i)+a;J=int(j)+b;K=int(k)+c
                px=I+hsh(I,J,K,s);py=J+hsh(I,J,K,s+1);pz=K+hsh(I,J,K,s+2);P[n]=(px,py,pz);n+=1
                d=(px-x)**2+(py-y)**2+(pz-z)**2
                if d<f1:f1=d;bx,by,bz=px,py,pz
    e=1e9
    for m in range(27):
        dx=P[m,0]-bx;dy=P[m,1]-by;dz=P[m,2]-bz;L=math.sqrt(dx*dx+dy*dy+dz*dz)
        if L>1e-6: e=min(e,((P[m,0]+bx)/2-x)*dx/L+((P[m,1]+by)/2-y)*dy/L+((P[m,2]+bz)/2-z)*dz/L)
    return e
@nbp
def cracks(W,H,M,rim,ep):
    """R: crack profile distance / local width (0 = centre line). G: arrival time 0..1. B: width class."""
    out=np.empty((H,W,3),np.float32);nt=len(rim)
    for iy in nb.prange(H):
        la=math.pi/2-(iy+.5)/H*math.pi
        for ix in range(W):
            lo=(ix+.5)/W*2*math.pi-math.pi
            e0=math.cos(la)*math.cos(lo);e1=math.cos(la)*math.sin(lo);e2=math.sin(la)
            x=M[0,0]*e0+M[1,0]*e1+M[2,0]*e2;y=M[0,1]*e0+M[1,1]*e1+M[2,1]*e2;z=M[0,2]*e0+M[1,2]*e1+M[2,2]*e2
            t=(math.atan2(y,x)/(2*math.pi)%1.)*nt;i=int(t)%nt;hr=rim[i]*(1-t+int(t))+rim[(i+1)%nt]*(t-int(t))
            dm=abs(z-hr); al=math.acos(max(-1.,min(1.,x*ep[0]+y*ep[1]+z*ep[2])))
            wx=.10*fbm(x*4,y*4,z*4,5,201);wy=.10*fbm(x*4+9,y*4,z*4,5,211);wz=.10*fbm(x*4,y*4+9,z*4,5,221)
            jx=.012*fbm(x*40,y*40,z*40,3,231);jy=.012*fbm(x*40,y*40+5,z*40,3,241)
            e1_=worley((x+wx+jx)*3.6,(y+wy+jy)*3.6,(z+wz)*3.6,301)/3.6
            e2_=worley((x+wx*.7+jx)*10,(y+wy*.7+jy)*10,(z+wz*.7)*10,321)/10
            n=fbm(x*2.6,y*2.6,z*2.6,3,341)
            reach1=ss(.75+.3*n,.12,dm);reach2=ss(.26+.22*n,.02,dm)*.9
            k1=ss(-.30,.25,fbm(x*3.3,y*3.3+4,z*3.3,3,361));k2=ss(-.10,.35,fbm(x*8,y*8+4,z*8,3,381))
            w0=.0115;w1=.0056*reach1*k1;w2=.0021*reach2*k2
            q0=dm/w0;q1=e1_/w1 if w1>1e-5 else 99.;q2=e2_/w2 if w2>1e-5 else 99.
            arr=.50*al/math.pi; a0=arr;a1=arr+.42*dm+.10*(n+.5)+.04;a2=a1+.09
            if q0<=q1 and q0<=q2: q,a,w=q0,a0,1.
            elif q1<=q2: q,a,w=q1,a1,.6
            else: q,a,w=q2,a2,.28
            out[iy,ix,0]=min(q,20.);out[iy,ix,1]=a;out[iy,ix,2]=w
    return out
if __name__=='__main__':
    import OpenEXR
    np.savez('out/geo_lo.npz',**build(900,420,260)); np.savez('out/geo.npz',**build(3000,1100,620))
    rim=rimh(np.arange(6000)/6000*2*np.pi); ep=np.array([np.cos(.30),np.sin(.30),0.]);ep/=np.linalg.norm(ep)
    for nm,W in (('lo',2048),('hi',8192)):
        c=cracks(W,W//2,S2E,rim,ep).astype(np.float16)
        OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{'RGB':c}).write(f'tex/cracks_{nm}.exr')
    np.save('out/rim.npy',rim)

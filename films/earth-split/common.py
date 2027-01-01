"""Shared timeline and transforms: Blender render, volumetrics, particles and labels all read this file."""
import numpy as np, math
FPS,DUR=24,44.5; NF=int(FPS*DUR)
CUT=dict(orbit=0.,globe=5.2,chase=12.1,laced=15.4,boom=19.0,wide=35.2)
def ll(la,lo): la,lo=math.radians(la),math.radians(lo);return np.array([math.cos(la)*math.cos(lo),math.cos(la)*math.sin(lo),math.sin(la)])
C=ll(8,22); _E=np.cross([0,0,1],C);_E/=np.linalg.norm(_E);_N=np.cross(C,_E);_a=math.radians(24)
_n=-math.sin(_a)*_E+math.cos(_a)*_N
S2E=np.stack([C,np.cross(_n,C),_n],1)          # columns: S axes in Earth coordinates
def rot(ax,a):
    ax=np.asarray(ax,float);ax=ax/np.linalg.norm(ax);x,y,z=ax;c,s=math.cos(a),math.sin(a);K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+s*K+(1-c)*K@K
def norm(v): v=np.asarray(v,float);return v/np.linalg.norm(v)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def ease(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t**3*(t*(6*t-15)+10)
SUN=norm([-.78,-.50,.36])                      # towards the Sun, world
# Earth reference pose in the world: C faces the camera side (-Y), north up, axis leaned 8 degrees
_R0=np.stack([_E,-C,_N],1).T                   # Earth -> world (x right, y away, z up)
def spin(t):
    if t<CUT['globe']: return math.radians(118+1.3*t)           # Europe/Africa lights under the camera at night
    if t<CUT['chase']: return math.radians(-46+38*(t-5.2)/6.9*1.0)
    if t<CUT['boom']:  return math.radians(1.1*(t-19.))
    return math.radians(.55*(t-19.))
def W(t):
    """S frame -> world rotation."""
    ax=_R0@np.array([0,0,1.]);return rot([0,1,0],math.radians(-8))@rot(ax,spin(t))@_R0@S2E
def gap(t):
    if t<19: return 0.
    g=max(.004,.10*(1-math.exp(-(t-19)*5))+.92*ease(19.0,25.5,t)**.8+.06*ss(25,35,t))   # never exactly 0: coincident atmosphere shells flicker
    if t>=35.2: u=(t-35.2)/9.3; g=1.12-.30*u**2.2
    return g
def tilt(t): return min(.30,.27*gap(t))
def halves(t):
    """4x4 world matrices of half A (north) and B."""
    w=W(t);out=[]
    for s in (1,-1):
        R=rot([0,1,0],-s*tilt(t)) @ rot([0,0,1],s*.10*gap(t)); m=np.eye(4);m[:3,:3]=w@R;m[:3,3]=w@np.array([0,0,s*gap(t)/2]);out.append(m)
    return out
def crackT(t):
    return .02+ .40*ss(12.0,15.3,t)+.42*ss(15.3,18.3,t)+.35*ss(18.9,19.6,t)
def look(p,q,up,roll=0.):
    f=norm(q-p);r=norm(np.cross(f,up));u=np.cross(r,f)
    if roll: c,s=math.cos(roll),math.sin(roll);r,u=c*r+s*u,-s*r+c*u
    m=np.eye(4);m[:3,0]=r;m[:3,1]=u;m[:3,2]=-f;m[:3,3]=p;return m
def key(ts,vs,t):
    """Smooth interpolation through keyframes (Catmull-Rom tangents, C1)."""
    ts=np.asarray(ts,float);v=np.asarray(vs,float);t=min(max(t,ts[0]),ts[-1]);i=min(int(np.searchsorted(ts,t,'right'))-1,len(ts)-2)
    m=lambda k:(v[min(k+1,len(ts)-1)]-v[max(k-1,0)])/(ts[min(k+1,len(ts)-1)]-ts[max(k-1,0)])
    h=ts[i+1]-ts[i];u=(t-ts[i])/h
    return (2*u**3-3*u*u+1)*v[i]+(u**3-2*u*u+u)*h*m(i)+(3*u*u-2*u**3)*v[i+1]+(u**3-u*u)*h*m(i+1)
def _vn(t,s):
    i=math.floor(t);f=t-i;f=f*f*(3-2*f);h=lambda n:(math.sin(n*127.1+s*311.7)*43758.5453)%1*2-1
    return h(i)*(1-f)+h(i+1)*f
def shake(t):
    a=.0010+.0035*ss(12.1,15,t)*(t<15.4)+.003*ss(15.4,18.3,t)*(t<18.4)
    if t>=19 and t<35.2: a+=.055*math.exp(-(t-19)*1.7)+.0035
    return a
def camera(t):
    """(4x4 camera-to-world, vertical fov in degrees)."""
    w=W(t)
    if t<CUT['globe']:
        u=t/5.2; ax=norm(np.cross(SUN,[.25,-.35,.9])); ang=138.4-8.6*u**.9          # angle from the Sun; horizon dip 46.4 deg
        d=rot(ax,math.radians(ang))@SUN; f=rot(ax,math.radians(ang-134.0-1.5*u))@SUN; p=d*1.45
        m=look(p,p+f,d,math.radians(-16+5*u));fov=50
    elif t<CUT['chase']:
        u=ease(4.2,13.5,t);a=math.radians(-20+24*u);D=6.4-1.1*u
        p=rot([0,0,1],a)@np.array([0,-D,.55*u+.1]);m=look(p,np.array([.10-.1*u,0,.12-.08*u]),[0,0,1]);fov=40
    elif t<CUT['laced']:
        u=(t-12.1)/3.3; th=key([0,.5,1],[-.52,-.30,-.02],u);v=.14-.13*u
        e=lambda th,z,r:r*np.array([math.cos(z)*math.cos(th),math.cos(z)*math.sin(th),math.sin(z)])
        p=w@e(th-.36,-.20+.05*u,1.40+.05*u);q=w@e(th+.34,.03,1.0);m=look(p,q,p,math.radians(8-14*u));fov=46
    elif t<CUT['boom']:
        u=ease(14.6,18.6,t);p=rot([0,0,1],math.radians(16-13*u))@np.array([0,-(3.25+1.75*u),-.35+.25*u]);m=look(p,np.zeros(3),[0,0,1],math.radians(-7+5*u));fov=40
    elif t<CUT['wide']:
        ts=[19,20.4,21.8,23.2,24.6,26.2,27.8,29.4,31.0,32.6,34.0,35.2]
        P=[[4.95,-.25,-.05],[5.35,-.55,.02],[4.4,-.95,.10],[2.75,-.95,.12],[1.72,-.70,.02],[1.18,-.42,-.12],[.90,-.18,-.17],[.70,.10,-.15],[.585,.27,-.09],[.47,.30,-.03],[.36,.235,.03],[.285,.15,.075]]
        Q=[[0,0,0],[0,0,0],[0,.02,0],[.1,.05,-.06],[.2,.12,-.16],[.2,.18,-.18],[.12,.16,-.10],[.05,.08,.02],[0,.02,.14],[0,0,.22],[0,0,.25],[0,0,.27]]
        p=w@key(ts,P,t);q=w@key(ts,Q,t);fov=float(key([19,21.8,24.6,27.8,35.2],[40,41,58,66,56],t))
        m=look(p,q,w@norm([.0,.10,1]),math.radians(float(key([19,22,25,28,31,35.2],[-2,-6,7,-7,5,-4],t))))
    else:
        u=1-(1-(t-35.2)/9.3)**2.4;a=math.radians(-34+30*u);D=2.3+3.5*u
        p=rot([0,0,1],a)@np.array([0,-D,.15+.62*u]);m=look(p,np.array([.0,0,.02]),[0,0,1],math.radians(9-9*u));fov=43
    s=shake(t);f=9 if t>18.9 and t<21 else 1.6
    J=rot([1,0,0],s*_vn(t*f,1))@rot([0,1,0],s*_vn(t*f,2))@rot([0,0,1],s*.6*_vn(t*f,3));m=m.copy();m[:3,:3]=m[:3,:3]@J
    return m,fov

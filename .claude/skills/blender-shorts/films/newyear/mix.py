from snd import *
from render import cuts
C={n:a/24 for n,a,_,_ in cuts()};E_=[a/24 for _,a,_,_ in cuts()];rn=np.random.default_rng(11)
def swell(d,a,b): t=T(d);return norm(bp(nz(d),a,b))*np.sin(np.pi*t/d)**2
def crowd(d,n=18):
    t=T(d);x=np.zeros(len(t))
    for i in range(n): f0=rn.uniform(150,330);w=np.sin(2*np.pi*rn.uniform(2,5)*t+rn.uniform(0,6));p=2*np.pi*np.cumsum(f0*(1+.05*w))/SR;x+=sum(np.sin(k*p+i*k)/k for k in range(1,9))*(.6+.4*np.sin(2*np.pi*rn.uniform(.6,1.8)*t+i))
    x=norm(bp(x,500,2600))+.5*norm(bp(nz(d),800,3600));return norm(x)*np.minimum(1,t/.2)*np.clip((d-t)/.3,0,1)
def land(n=26,sp=.02):  # many feet, nearly together
    x=np.zeros(int(.5*SR))
    for i in range(n): a=int(abs(rn.normal(0,sp))*SR);c=step(.4+.6*rn.random());x[a:a+len(c)]+=c[:max(0,len(x)-a)]
    return norm(x)
def rumble(d): t=T(d);return norm(lp(nz(d),130))*np.minimum(1,t/.2)*np.clip((d-t)/.4,0,1)*.6
def scrape(d): t=T(d);return norm(bp(nz(d),250,1500)*(.5+.5*np.abs(np.sin(2*np.pi*23*t))))*np.minimum(1,t/.05)*np.clip((d-t)/.06,0,1)
def space(d,ks=(38,45,50,57)): t=T(d);return sum(np.sin(2*np.pi*hz(k)*t*(1+.001*np.sin(t+k))+k) for k in ks)*np.sin(np.pi*t/d)**.6
def bell(f0,d=2.5): t=T(d);return norm(sum(np.sin(2*np.pi*f0*q*t)*np.exp(-t/w)*g for q,w,g in((.5,1.6,.7),(1,1.2,1),(1.19,.8,.6),(1.5,.6,.5),(2,.5,.5),(2.74,.3,.3))))*np.minimum(1,t/.003)
def stone(g=1): x=thud(150,.05,.25);c=click(900,4200,.09,.018);x[:len(c)]+=.7*c;return norm(x)*g
def ding(k): t=T(.9);return (np.sin(2*np.pi*hz(k)*t)+.4*np.sin(4.01*np.pi*hz(k)*t))*np.exp(-t/.22)*np.minimum(1,t/.002)
def fire(t,g=1,p=0):  # a firework: bang, then crackle
    put(f,bo(46,1.1,.28),t,.42*g,p);put(f,norm(lp(nz(.8),900)*np.exp(-T(.8)/.16)),t,.20*g,p);[put(f,click(2500,8000,.03,.006),t+.35+1.0*rn.random(),.05*g*rn.random(),p+rn.uniform(-.3,.3)) for _ in range(22)]
music([(0,2.9,(48,55,60,64),(72,76,79,84),1),(2.9,9.08,(45,52,57,60),(69,72,76,72),0),(9.08,13.8,(38,45,50,53),(62,65,69,74),1),(13.8,16.9,(41,48,53,57),(65,69,72,77),0),(16.9,20,(40,47,52,56),None,0),(20,22.8,(45,52,57,60),(69,72,76,81),0),(22.8,27.8,(43,50,55,59),(67,71,74,79),0),(27.8,30,(41,48,53,57),(65,69,72,77),0),(30,34.9,(38,45,50,53),(62,65,69,74),1),(34.9,40.7,(43,50,55,58),(67,70,74,79),1),(40.7,45.25,(45,52,57,60),None,0),(45.25,48,(41,48,53,57),(65,69,72,76),0),(48,56.33,(43,50,55,59),(67,71,74,71),1),(56.33,61.5,(45,52,57,60),(69,72,76,72),0),(61.5,64.4,(41,48,53,57),(65,69,72,77),0),(64.4,68.9,(43,50,55,59),(67,71,74,79),1),(68.9,D,(48,55,60,64),(72,76,79,84),1)])
for i,t in enumerate(E_[1:]): put(f,wh(.36,280+i%3*90,2300+i%4*260),t-.20,.11 if i%2 else .14,.3*(-1)**i)
put(f,crowd(2.9),C['A'],.11);fire(C['A']+.02,.8,-.4);fire(C['A']+.45,.9,.4);fire(C['A']+1.15,.8);fire(C['A']+1.9,.8,.5)
put(f,space(6.0),C['B1'],.018);put(f,swell(1.3,250,2600),C['B2']+1.3,.16);put(f,ding(84),C['B2']+1.95,.08);put(f,ding(88),C['B2']+2.07,.08)
[put(f,step(),C['C1']+i*.07,.06+.04*rn.random(),rn.uniform(-.7,.7)) for i in range(34)];put(f,crowd(4.6),C['C1'],.06);put(f,crowd(2.2),C['C2'],.09)
put(f,swell(3.0,300,1800),C['D1'],.07);[put(f,swell(.35,2500,7000),C['D1']+s,.05,p) for s,p in((.3,-.4),(1.0,.3),(1.7,-.2),(2.4,.3))]
# the slap, then the same slap slowed down
put(f,rumble(2.0),C['E1'],.10);put(f,wh(.22,500,3500),C['E1']+.96,.20);S=click(900,6500,.16,.022);put(f,S,C['E1']+1.12,.75);put(f,thud(130,.05,.3),C['E1']+1.12,.45)
put(f,wh(.45,120,900),C['E2']-.05,.20);put(f,norm(lp(S,2400)),C['E2']+.27,.45);put(f,bo(44,1.1,.35),C['E2']+.27,.6)
for s in(.35,.95,1.45): put(f,swell(.14,1500,4200),C['F1']+s,.035)   # sniffs
put(f,crowd(1.2),C['F2'],.15)
put(f,ding(79),C['G1']+1.1,.05)
for n,q,w in(('H1',7,1),('H2',10,.7)): [put(f,ding((72,74,76,77,79,81,83,84,86,88)[i]),C[n]+.36+.095*i*w,.045,rn.uniform(-.4,.4)) for i in range(q)];put(f,stone(),C[n]+1.25,.35)
for i in range(9): put(f,land(30),C['I1']+.05+i/3.1,.50);put(f,thud(70,.07,.25),C['I1']+.05+i/3.1,.28)
[put(f,click(2500,7000,.05,.012),C['I1']+2.6*rn.random(),.05,rn.uniform(-.6,.6)) for _ in range(18)]
put(f,ding(76),C['I2']+.1,.07,.4);put(f,swell(.9,300,2200),C['I2']+.7,.13);put(f,ding(69),C['I2']+1.15,.08,-.4);put(f,thud(90,.07),C['I2']+1.12,.25)
for i in range(8): put(f,step(),C['J1']+.06+i/3.5,.22,.2*(-1)**i);put(f,step(.8),C['J1']+.18+i/3.5,.15,-.3*(-1)**i)
put(f,scrape(.50),C['J2']+.76,.14);put(f,stone(),C['J2']+1.25,.55);put(f,thud(80,.09),C['J2']+1.92,.40);put(f,ding(84),C['J2']+1.94,.06)
put(f,rumble(4.5),C['K1'],.16);put(f,scrape(1.25),C['K1']+2.3,.07);put(f,bo(40,1.5,.5),C['K1']+3.5,.30)
put(f,swell(1.5,300,1200),C['K2'],.11,-.4);put(f,swell(.7,400,3000),C['K2']+1.1,.14);[put(f,ding(k),C['K2']+1.45+i*.12,.035,.4) for i,k in enumerate((79,84,88,91))]
[put(f,stone(.4+.6*rn.random()),C['L1']+.1+i*.21,.14,rn.uniform(-.4,.4)) for i in range(8)];put(f,stone(),C['L1']+1.52,.45,.5);[put(f,click(1500,6000,.06,.015),C['L1']+1.55+.3*rn.random(),.12,.5) for _ in range(9)]
for q in np.linspace(0,1,46): put(f,stone(.5),C['L2']+.05+2.35*q**.62,.05+.05*q,rn.uniform(-.3,.3))
put(f,rumble(2.6),C['L2'],.16);put(f,bo(40,1.6,.5),C['L2']+2.40,.60);put(f,stone(),C['L2']+2.40,.40)
for i in range(6): put(f,click(1800,5200,.05,.007),C['M1']+.1+i*.47,.10 if i%2 else .14,.3)
for s in(.20,.62,1.05): put(f,wh(.22,600,4000),C['M2']+s,.13);put(f,click(700,3800,.08,.015),C['M2']+s+.24,.22)
put(f,bo(44,1.2,.35),C['M2']+1.31,.45)
put(f,norm(bp(nz(.28),1800,8000)*(.3+.7*rn.random(int(.28*SR)))),C['N1']+.42,.10);put(f,swell(.6,900,5000),C['N1']+.65,.09)
put(f,click(1500,4800,.06,.009),C['O1']+.3,.22);put(f,click(1300,4200,.06,.009),C['O1']+.8,.22);put(f,stone(),C['O1']+1.34,.35);put(f,bell(262,3.2),C['O1']+1.36,.20);put(f,crowd(3.2),C['O1']+1.45,.12)
for s,p in((1.62,-.4),(1.78,.4),(2.0,0)): fire(C['O1']+s,.7,p)
put(f,crowd(2.2),C['O2'],.05);fire(C['O2']+.5,.7,.4);fire(C['O2']+1.2,.6,-.3)
put(f,crowd(3.3),C['P1'],.15);[fire(C['P1']+max(0,s),g,p) for s,g,p in((-.35,.7,-.4),(.05,1,.4),(.45,1,0),(.85,.9,-.5),(1.15,.9,.5),(1.5,.9,-.2),(1.85,1,.3),(2.2,1,-.3))]
f*=.50;save()

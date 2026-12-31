from snd import *
def swell(d,a,b): t=T(d);return norm(bp(nz(d),a,b))*np.sin(np.pi*t/d)**2
def bub(f0=500,d=.09): t=T(d);return np.sin(2*np.pi*np.cumsum(f0*(1+2.2*t/d))/SR)*np.sin(np.pi*t/d)
def space(d,ks=(57,64,69,76)): t=T(d);return sum(np.sin(2*np.pi*hz(k)*t*(1+.001*np.sin(t+k))+k) for k in ks)*np.sin(np.pi*t/d)**.6
def chime(ks,t0,g=.05,s=.06): [put(f,tone(hz(k),.9,.28),t0+i*s,g,(-1)**i*.4) for i,k in enumerate(ks)]
def fizz(t0,d,g=.05): put(f,norm(bp(nz(d),3500,9000))*np.linspace(1,0,int(d*SR))**1.5*np.minimum(1,T(d)/.05),t0,g); [put(f,tone(rn.uniform(1800,4200),.2,.05),t0+rn.random()*d*.7,.03,rn.uniform(-.7,.7)) for _ in range(22)]
def snore(d,g): t=T(d);return norm(bp(nz(d),90,420)*(.5+.5*np.sign(np.sin(2*np.pi*31*t))))*np.sin(np.pi*t/d)**2*g
def buzz(d,f0): t=T(d);return norm(lp(np.sign(np.sin(2*np.pi*f0*t)),1500))*np.minimum(1,t/.01)*np.clip((d-t)/.04,0,1)
CUT=[2.88,4.6,7.34,9.6,12.5,18.3,22.44,26.04,28.1,32.5,38.44,41.3,43.02]
# chord bed: dreamy, a wind-up on the twist, minor for the quiet brain, warm at the end
music([(0,4.6,(48,55,60,64),(72,76,79,83),1),(4.6,7.34,(45,52,57,60),(69,72,76,72),0),(7.34,9.55,(41,48,53,57),(65,69,72,69),1),(9.75,12.5,(38,45,50,57),(69,74,77,81),1),
(12.5,18.3,(43,50,55,59),(67,71,74,79),1),(18.3,22.44,(45,52,57,60),None,0),(22.44,26.04,(41,48,53,57),(65,69,72,77),0),(26.04,32.5,(38,45,50,53),(62,65,69,74),1),(32.5,38.44,(48,55,60,64),(72,76,79,76),1),(38.44,43.02,(43,50,55,59),(67,71,74,79),1),(43.02,46.4,(48,55,60,67),(72,76,79,84),0)])
for i,t in enumerate(CUT): put(f,wh(.34,300+i%3*90,2400+i%4*260),t-.19,.11 if i%2 else .14,.3*(-1)**i)
put(f,swell(3.2,250,1700),0,.22); chime((84,88,91),.1); [put(f,swell(.7,500,2600),t,.10,p) for t,p in((.7,-.7),(1.5,.7),(2.2,-.6))]
put(f,snore(1.2,1),3.1,.10); [put(f,bub(420+90*i),3.05+i*.17,.07) for i in range(4)]
put(f,click(2500,7000,.05,.02),4.95,.08); fizz(5.3,1.1,.07); put(f,tone(2100,.25,.06),6.6,.05); t=T(.5); put(f,np.sin(2*np.pi*np.cumsum(520*np.exp(-t*1.6))/SR)*np.exp(-t/.25),5.95,.09)
put(f,swell(.35,400,1600),7.5,.08); put(f,bo(44,1.0,.3),9.62,.5)
for i,q in enumerate((.75,1.35,1.95)): put(f,bub(300,.13),9.6+q-.02,.22); put(f,swell(.5,600,2400),9.6+q,.08); put(f,norm(sum(np.sin(2*np.pi*a*T(.5))*np.exp(-T(.5)/w) for a,w in((410,.12),(1130,.08),(1870,.05))))+0,9.6+q+.55,.15); put(f,thud(150,.05,.2),9.6+q+.55,.3)
[put(f,swell(.3,500,2500),12.6+i*.28,.07) for i in range(3)]; put(f,swell(1.2,300,3000),13.5,.10); put(f,bo(60,.9,.3),13.9,.3); put(f,space(4.2,(62,67,74,79)),13.9,.014); [put(f,bub(700+rn.random()*500,.05),14+i*.13,.025,rn.uniform(-.6,.6)) for i in range(24)]
for i,q in enumerate((4.3,4.6,4.9)): put(f,click(1500,6000,.06,.012),12.5+q,.35); put(f,thud(200,.05,.2),12.5+q,.35); chime((79+i*3,86+i*3),12.5+q,.06,.05)
put(f,space(4,(45,52,57)),18.3,.022); t=T(1.5); put(f,np.sin(2*np.pi*np.cumsum(330*np.exp(-t*1.1))/SR)*np.exp(-t/.8),19.7,.10); [put(f,click(2000,7000,.03,.006),19.7+q,.14) for q in(0,.17,.31,.62,.7,1.1,1.4)]; fizz(21.1,1.3,.05)
put(f,snore(1.1,1),23.0,.11); put(f,snore(1.1,1),24.9,.13); [put(f,bub(380+60*i),22.7+i*.3,.05) for i in range(5)]; [put(f,click(900,2600,.05,.01),25.2+i*.12,.16) for i in range(2)]
[put(f,tone(2600+300*(i%2),.12,.03),26.4+i*.11,.03) for i in range(3)]; [put(f,tone(hz(76+i),.18,.05),28.55+i*.07,.07) for i in range(9)]; put(f,swell(3.3,120,700),28.9,.10); fizz(30.8,1.5,.07)
put(f,tone(hz(79),.5,.15),32.7,.05); [put(f,tone(rn.uniform(1500,2400),.15,.03),34.1+q,.05) for q in(0,.35,.9)]; put(f,swell(.5,400,1800),35.6,.07); [put(f,bub(520+80*i,.07),36.4+i*.21,.09) for i in range(5)]; [put(f,tone(hz(k),.3,.09),36.75+i*.23,.07) for i,k in enumerate((67,66,65))]
t=T(.5); put(f,norm(np.sign(np.sin(2*np.pi*22*t))*(np.sin(2*np.pi*2300*t)+np.sin(2*np.pi*3100*t)))*np.clip((.5-t)/.03,0,1),38.5,.055); put(f,swell(.35,300,2000),38.95,.20); put(f,thud(90,.09,.3),39.05,.4); put(f,swell(.3,900,4000),39.85,.10)
for i in range(17): d=.14+.05*rn.random(); put(f,norm(bp(nz(d),2400,7000))*np.sin(np.pi*T(d)/d),40.4+i*.15,.045,.2)
put(f,space(3.2,(60,67,72,79)),43.0,.018); fizz(43.6,2.1,.09); chime((96,91,88,84,79),44.5,.05,.11); put(f,bo(48,1.2,.4),44.5,.3)
f*=.55; save()

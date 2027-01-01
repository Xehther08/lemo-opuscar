# Why do we celebrate New Year's?
from crowd import *
from town import *
from shop import *
from kit import _nm
import re
import space as SP_, land as LD
from PIL import Image,ImageDraw,ImageFont,ImageFilter
TX_='/usr/share/fonts/truetype/dejavu/'
def hero(n,x,y,rz=0,z=0,**k): h=make(n,**k);h.rig.location=(x,y,z);h.rig.rotation_euler=(0,0,rad(rz));return h
TUN='wdg_mycenaean_tunic'
def old(c,**k): return dict(outfit=(TUN,tuple(.42*q for q in c)),shoes=[],tex={},**k)
def onhead(h,P):  # things worn on the head, given where they sit when the person stands straight
    b=h.rig.data.bones['head']
    for o in P: bpy.context.view_layer.update();o.parent=h.rig;o.parent_type='BONE';o.parent_bone='head';o.matrix_parent_inverse=(b.matrix_local@Matrix.Translation((0,b.length,0))).inverted()
    return P
def one(P): return joined(par(P,empty()))  # several parts as one mesh
def furbeard(h,c=(.012,.009,.007),n=9000,l=.085):  # a long waved beard of real hairs, grown from the skin
    E_=h.eyeh;r=np.random.default_rng(3);bpy.context.view_layer.update();o=h.body.evaluated_get(bpy.context.evaluated_depsgraph_get());M=o.matrix_world;I=M.inverted();hr=h.rig.matrix_world;K=hr.inverted();G=12;Q=[]
    for i in range(n):
        s=1 if i%2 else -1
        if i<n*.90: q=r.random()**.8;w=r.random();p=V((s*lr(.072,.0,q**1.35),E_.y+lr(.072,-.030,q),E_.z+lr(-.012,-.116,q**.72)+w*lr(.040,.022,q)));L=lr(.014,l,sm((q-.35)/.6))*r.uniform(.8,1.08);d=V((0,-.30,-1))
        else: w=r.random();p=V((s*w*.026,E_.y-.035,E_.z-.054-.010*w**2+r.uniform(-.004,.003)));L=.020*r.uniform(.7,1.1);d=V((s*.9,-.25,-.6))
        ok,c_,nn,_=o.closest_point_on_mesh(I@(hr@p))
        if not ok: continue
        c_=K@(M@c_);nn=(K.to_3x3()@(M.to_3x3()@nn)).normalized();ph=c_.x*55;t=np.linspace(0,1,G)
        for k in t: a=k*L;v=c_+nn*(.010*(1-math.exp(-a/.012)))+d.normalized()*a;v.x+=-s*.10*a*(c_.x*s>.02)+.0022*math.sin(a*260+ph)*min(1,a/.02);v.y+=.0022*math.cos(a*260+ph)*min(1,a/.02);Q.append(tuple(v))
    N_=len(Q)//G;cu=bpy.data.hair_curves.new('brd');cu.add_curves([G]*N_);cu.attributes['position'].data.foreach_set('vector',np.array(Q,np.float32).ravel());ra=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT');ra.data.foreach_set('value',np.tile(np.linspace(.00042,.00022,G),N_).astype(np.float32));m=plain(c,.42);cu.materials.append(m);return link(bpy.data.objects.new('brd',cu))
def beard(h,c=(.02,.014,.01),l=.13,mat=None,r=.0085):  # rows of curls, as on the old stone pictures
    E_=h.eyeh;P=[];m=mat or plain(c,.5);n=int(l/.0125)
    for j in range(n):
        w=(.046 if j<3 else .040-.0008*j);z=E_.z-.100-j*.0125;k=9
        for i in range(k):
            x=(i-(k-1)/2)/((k-1)/2);P.append(((x*w+.002*(j%2),E_.y-.012+.040*x*x-(.006 if j>1 else 0)+.0015*j*.2,z+.030*x*x*(1 if j<4 else .3))))
    bpy.context.view_layer.update();o=h.body.evaluated_get(bpy.context.evaluated_depsgraph_get());M=o.matrix_world;I=M.inverted();R_=V(h.rig.location);hr=h.rig.matrix_world
    for s in(-1,1):  # curls lying on the jaw, from the ear to the chin
        for w in range(5):
            for j in range(15):
                q=(j+.5*(w%2))/14.5;p=V((s*lr(.072,.006,q**1.5),E_.y+lr(.072,-.030,q),E_.z+lr(-.012,-.112,q**.72)+w*.0105*(1-.25*q)));ok,c_,nn,_=o.closest_point_on_mesh(I@(hr@p))
                if ok and not(w>2 and q>.72): P.append(tuple(hr.inverted()@(M@c_)))
    o=one([ball(r,m,p,(1,1,1),12) for p in P]);return o
@once
def marble(c=(.62,.59,.53),d=(.40,.37,.33),s=3.0,r=.42):
    m,t,b=newmat('mar');N=t.nodes;L=t.links;tc=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=s;n.inputs['Detail'].default_value=8;n.inputs['Distortion'].default_value=1.6;L.new(tc.outputs['Object'],n.inputs['Vector']);q=N.new('ShaderNodeValToRGB');q.color_ramp.elements[0].position=.36;q.color_ramp.elements[1].position=.56;q.color_ramp.elements[0].color=(*d,1);q.color_ramp.elements[1].color=(*c,1);L.new(n.outputs[0],q.inputs[0]);L.new(q.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=r;_nm(b,L,n.outputs[0],.15,.004);return m
GOLD=lambda:plain((.80,.50,.14),.24,1)
def carve(name,rows,w=1000,h=1400,c=(206,198,180),size=92,top=90,gap=None,hot=(),font='DejaVuSerif-Bold'):  # letters cut into stone; rows in `hot` are filled with gold
    f=MY+'ny_%s.png'%name;r=np.random.default_rng(len(name));a=np.asarray(Image.fromarray((r.random((h//40+1,w//40+1))*255).astype('uint8')).resize((w,h),3)).astype(float)/255-.5;im=Image.fromarray((np.array(c)+a[...,None]*26+r.normal(0,5,(h,w,1))).clip(0,255).astype('uint8'));ft=ImageFont.truetype(TX_+font+'.ttf',size);gap=gap or (h-2*top)/max(1,len(rows))
    for i,s in enumerate(rows):
        m=Image.new('L',(w,h));ImageDraw.Draw(m).text((w/2,top+gap*(i+.5)),s,font=ft,fill=255,anchor='mm');u=Image.new('L',(w,h));u.paste(m,(4,5));im.paste((246,240,226),(0,0),u);im.paste((158,22,12) if i in hot else (84,74,60),(0,0),m)
    im.save(f);return f
def slab(f,w,h,loc=(0,0,0),rot=(0,0,0),d=.10,em=0): return par([box(w+.10,d,h+.10,marble(),(0,d/2+.003,0),bev=.02),pic(w,h,f,(0,0,0),em=em,r=.6)],empty(loc,rot))
MON=('IANVARIVS','FEBRVARIVS','MARTIVS','APRILIS','MAIVS','IVNIVS','QVINTILIS','SEXTILIS','SEPTEMBER','OCTOBER','NOVEMBER','DECEMBER')
def column(x,y,h=5,r=.30):
    m=marble();pr=[]
    me=bpy.data.meshes.new('col');n=80;v=[];F=[]
    for j,(z,k) in enumerate(((0.3,1.0),(h*.5,.95),(h-.3,.84))):
        for i in range(n): a=2*math.pi*i/n;q=r*k*(1-.055*abs(math.cos(a*10)));v.append((q*math.cos(a),q*math.sin(a),z))
    for j in range(2):
        for i in range(n): F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    me.from_pydata(v,[],F);o=obj(me,m,smooth=True);return par([o,cyl(r*1.25,r*1.1,.22,m,(0,0,.19)),box(r*2.9,r*2.9,.10,m,(0,0,.05)),cyl(r*.88,r*1.35,.20,m,(0,0,h-.20)),box(r*3.0,r*3.0,.12,m,(0,0,h-.05))],empty((x,y,0)))
def forum(far=1):  # a sunny roman colonnade
    sky(40,-140,sun=4.4,clouds=.4,col=(1,.86,.66));box(60,60,.1,marble((.50,.47,.41),(.38,.35,.30),.6,.55),(0,0,-.05),bev=0);[column(x,5.5) for x in(-6.4,-4.8,-3.2,-1.6,0,1.6,3.2,4.8,6.4)];box(16,1.3,.55,marble(),(0,5.5,5.27),bev=.02);box(16.6,1.6,.16,marble(),(0,5.5,5.62),bev=.02);box(18,.3,7,paint((.46,.17,.08)),(0,9.5,3.5),bev=0)
def wreath(h):
    E_=h.eyeh;P=[];m=plain((.10,.20,.05),.5);g=plain((.16,.27,.07),.5)
    for i in range(30):
        a=-math.pi/2+(.35+i/29*(2*math.pi-.70));
        for q in(0,1): o=ball(.5,m if q else g,(.088*math.cos(a),E_.y+.085+.108*math.sin(a),E_.z+.070+.012*(q-.5)+.008*math.sin(i*2.1)),(.014,.046,.010),10);o.rotation_euler=(rad(18*(q*2-1)),0,a+rad(28*(q*2-1)));P.append(o)
    return onhead(h,[one(P)])
def helmet(at=None,z=0,crest=(.55,.03,.02)):  # bronze helmet with a red crest, opening towards -y
    b=plain((.58,.36,.15),.30,1);P=[lathe([(.118*math.cos(a),.13*math.sin(a)) for a in np.linspace(0,math.pi/2,12)],b),cyl(.124,.121,.022,b,(0,0,.004),n=48)];n=plain(crest,.8)
    for i in range(22): a=rad(18+i*7);P.append(box(.022,.010,.075,n,(0,-.145*math.cos(a)*1.0,.145*math.sin(a)+.02),(-90+math.degrees(a),0,0),bev=0))
    for s in(-1,1): P.append(box(.012,.055,.10,b,(s*.104,-.045,-.055),bev=.004))
    nk=box(.19,.10,.010,b,(0,.15,-.01),(-20,0,0),bev=.004);P.append(nk);return one(P)
# ---- night, fireworks
def zto(d): d=np.asarray(d,float);d=d/np.linalg.norm(d,axis=1,keepdims=True);q=np.stack([1+d[:,2],-d[:,1],d[:,0],0*d[:,0]],-1);q[q[:,0]<1e-4]=(0,1,0,0);return q/np.linalg.norm(q,axis=1,keepdims=True)
FC=dict(g=(1,.62,.18),r=(1,.10,.08),b=(.20,.42,1),w=(1,.92,.78),v=(.80,.20,1),t=(.15,1,.62))
class Fire:
    def __init__(s,c,t0,R=16,col='g',n=240,seed=0,light=0,wd=.011):
        r=np.random.default_rng(seed);d=r.normal(size=(n,3));s.d=d/np.linalg.norm(d,axis=1,keepdims=True);s.k=r.uniform(.90,1.06,n)*np.where(r.random(n)<.2,.55,1);s.c=np.array(c,float);s.t0=t0;s.R=R;s.fl=r.random(n);s.col=FC[col];o=stash(cyl(wd*.2,wd,1,glow(FC[col],26),n=5));s.o=instances(np.zeros((n,3)),np.tile([1.,0,0,0],(n,1)),o,np.ones(n));s.o.visible_diffuse=s.o.visible_glossy=s.o.visible_shadow=False;s.l=None
        if light: l=bpy.data.lights.new('fw','POINT');l.color=s.col;l.shadow_soft_size=3;s.l=link(bpy.data.objects.new('fw',l));s.l.location=c;s.e=light
    def __call__(s,t):
        a=t-s.t0;s.o.hide_render=bool(a<=0 or a>3.4)
        if s.l: s.l.data.energy=0 if a<=0 else s.e*math.exp(-a*1.7)*min(1,a/.04)
        if a<=0 or a>3.4: return
        e=math.exp(-2.3*a);r=s.R*(1-e)*s.k;v=s.d*(s.R*2.3*e*s.k)[:,None];v[:,2]-=1.9*a;P=s.c+s.d*r[:,None];P[:,2]-=.95*a*a;L=s.R*(.10+.20*math.exp(-3*a))*np.clip((3.0-a)/1.6,0,1)*np.where(a>1.1,.55+.45*np.sin(s.fl*40+t*26),1)*s.k;setpts(s.o,P,zto(v),np.maximum(L,1e-4))
def wintex(seed):
    f=MY+'ny_win%d.png'%seed;r=np.random.default_rng(seed);W,H=24,48;im=np.zeros((H*16,W*16,3));C_=np.array([(255,196,116),(255,224,170),(190,214,255),(255,170,90)])
    for y in range(H):
        for x in range(W):
            if r.random()<.42: im[y*16+4:y*16+12,x*16+4:x*16+12]=C_[int(r.integers(4))]*r.uniform(.25,1)
    Image.fromarray(im.clip(0,255).astype('uint8')).save(f);return f
def skyline(y=60,n=17,seed=1,em=1.3,hs=(16,40)):
    r=np.random.default_rng(seed);d=plain((.012,.014,.022),.7);T=[wintex(i) for i in range(4)]
    for i in range(n): w=r.uniform(6,10);h=r.uniform(*hs);x=(i-(n-1)/2)*7.2+r.uniform(-1,1);q=y+r.uniform(0,16);box(w,6,h,d,(x,q+3,h/2),bev=0);pic(w*.94,h*.97,T[i%4],(x,q-.05,h/2),em=em)
def nightsky(): world((.012,.020,.055),1);box(600,600,.1,plain((.03,.03,.035),.5),(0,0,-.05),bev=0)
def party(h,c=(.75,.06,.10)):  # paper party hat
    E_=h.eyeh;return onhead(h,[one([cyl(.062,.004,.17,plain(c,.5),(0,E_.y+.075,E_.z+.205),(6,0,0)),ball(.018,plain((.9,.75,.2),.5),(0,E_.y+.084,E_.z+.295))]+[ball(.0075,plain((.9,.85,.7),.5),(.05*math.cos(a*2.4)*(1-k*.8),E_.y+.075+.05*math.sin(a*2.4)*(1-k*.8),E_.z+.135+k*.14),n=8) for a,k in enumerate(np.linspace(.05,.8,14))])])
def cheer(h,t,i=0,amt=1):
    b=.5+.5*math.sin(t*7+i*2);h.reset();h.stand();h.spine(-4,3*math.sin(t*3+i),0);h.head(-8,4*math.sin(t*3+i),8*math.sin(t*2+i*2));arms(h,1,.12+.06*b,.30+.08*b);h.loc=V((0,0,-.02*b));h.expr({'grin':1},mouth_open=.38+.1*b,eye_closure=blink(t,.6+.35*i,2.1+.3*i));h.apply()
def confetti(n=260,x=(-3,3),y=(-2.5,5),z=(0,5),seed=5):
    r=np.random.default_rng(seed);C_=[(.85,.55,.10),(.75,.05,.08),(.10,.25,.75),(.80,.80,.78)];I=[(instances(np.zeros((n//4,3)),np.tile([1.,0,0,0],(n//4,1)),stash(box(.022,.014,.001,plain(c,.35),bev=0)),np.ones(n//4)),np.stack([r.uniform(*x,n//4),r.uniform(*y,n//4),r.uniform(*z,n//4)],-1),r.normal(size=(n//4,3)),r.uniform(.5,1,n//4)) for c in C_]
    def f(t):
        for o,P,a,s in I: Q=P.copy();Q[:,2]=(Q[:,2]-t*.8*s-z[0])%(z[1]-z[0])+z[0];Q[:,0]+=.12*np.sin(t*3+s*20);setpts(o,Q,spinq(a/np.linalg.norm(a,axis=1,keepdims=True),t*6*s+s*30),s)
    return f
def joined(e):  # one mesh from the parts under an empty
    bpy.context.view_layer.update();ch=[o for o in bpy.data.objects if o.parent==e];bm=bmesh.new();mats=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in ch:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));me.transform(o.matrix_world);b=len(mats);mats.append(o.data.materials[0])
        for p in me.polygons: p.material_index=b
        bm.from_mesh(me);bpy.data.objects.remove(o)
    me=bpy.data.meshes.new('jn');bm.to_mesh(me);bm.free();[me.materials.append(m) for m in mats]
    for p in me.polygons: p.use_smooth=len(p.vertices)<5 and p.area<.002
    bpy.data.objects.remove(e);return obj(me,None)
# ---- 1  why do we celebrate?
def A():
    nightsky();skyline(46,15,2);P=packed(-8,8,1.4,24,.66,1);C=Crowd(P,np.random.default_rng(2).normal(0,.2,len(P)),7,(p_cheer,p_stand));w=(np.random.default_rng(3).random(len(P))<.25).astype(int);H=[hero('guy',.0,0,0),hero('woman',-.62,.15,10),hero('friend',.64,.18,-10)];party(H[0]);party(H[1],(.10,.30,.70));F=[Fire((-9,42,33),-.25,13,'g',seed=1,light=9e4),Fire((8,44,40),.45,15,'r',seed=2,light=9e4),Fire((-1,40,27),1.15,12,'b',seed=3,light=9e4),Fire((11,42,28),1.9,12,'w',seed=4,light=9e4)];cf=confetti();area((-2.2,-3.2,3.0),(0,0,1.5),1.2,120,(1,.78,.50));area((3.0,1.8,3.2),(0,0,1.5),1.0,130,(.45,.60,1));area((0,-9,7),(0,8,1),5,900,(1,.72,.45));c=cam((0,-1,1.4),(0,.3,1.1),40,1.5,3.5);D=2.9
    def up(t):
        for i,h in enumerate(H): cheer(h,t,i)
        C(w,.05*np.abs(np.sin(t*6+np.arange(len(P)))));cf(t);[f(t) for f in F];u=sm(t/D);shotcam(c,(lr(.25,-.15,u),lr(-2.0,-3.6,u),lr(1.35,1.15,u)),(0,2,lr(1.75,2.25,u)),t,lr(46,54,u),(0,0,1.6),1.0,lr(-2,1,u),201)
    return up,D
# ---- 2  nothing special out there
def B1():
    s=V((-1,-.1,.1)).normalized();SP_.stars(1.3,SP_.galaxy(20,25,50));R=6.5;S=SP_.sun_ball(1.5,(0,9,0),2.0);c=cam((0,-1,1.4),(0,.3,1.1),40,3,22);SP_.glare(4.2,(0,8.4,0),(1,.55,.22),.8,.30,3.4);SP_.sunlight((.5,-1,.5),2.2,(.55,.70,1));l=bpy.data.lights.new('s','POINT');l.energy=9000;l.shadow_soft_size=1;o=link(bpy.data.objects.new('s',l));o.location=(0,9,0);e=SP_.earth(.55,(0,0,0),(0,1,0),seg=192);m=glow((.35,.60,1),1.6);tube([(R*math.cos(a),9+R*math.sin(a),0) for a in np.linspace(0,2*math.pi,120)],.014,m);D=3.0;G=[bpy.data.objects[e[k]] for k in('ground','air')]
    def up(t): a=-math.pi/2-.16+.11*t;p=V((R*math.cos(a),9+R*math.sin(a),0));e.location=p;e.rotation_euler=(rad(-20),0,2.2*t);d=(V((0,9,0))-p).normalized();SP_.setsun(G,e.rotation_euler.to_matrix().inverted()@d if False else d);SP_.sun_time(S,t*.15);u=t/D;shotcam(c,(lr(-1.5,-.4,u),lr(-6.0,-5.2,u),lr(2.6,2.2,u)),(0,6,lr(-.5,-.3,u)),t,50,None,.3,lr(-5,2,u),202)
    return up,D
def B2():  # a finish line in space
    s=V((-.75,-.55,.35)).normalized();SP_.stars(1.3,SP_.galaxy(-25,30,55));SP_.sunlight(s,4.6);e=SP_.earth(1,(0,0,0),s);G=[bpy.data.objects[e[k]] for k in('ground','air')];f=MY+'ny_check.png';n=24;im=np.kron((np.indices((3,n)).sum(0)%2*225+14).astype('uint8'),np.ones((32,32),'uint8'));Image.fromarray(im).convert('RGB').save(f);ft=sign('fin',(('ANOTHER YEAR',150),),1500,330,(170,20,18),(245,238,222));P=[pic(3.4,.425,f,(0,0,1.95),em=.10),pic(2.9,.64,ft,(0,-.03,2.52),em=.15),box(3.5,.06,1.25,plain((.05,.05,.06),.4),(0,.06,2.30),bev=.01)]+[cyl(.06,.06,8,plain((.55,.56,.60),.3,1),(x,.06,-1.0)) for x in(-1.72,1.72)];[setattr(o,'visible_shadow',False) for o in P];g=par(P,empty((0,1.6,0)));c=cam((0,-1,1.4),(0,.3,1.1),40,3,22);D=3.25
    def up(t): x=lr(4.6,-2.6,cl(t/D)**.9);y=lr(5.2,-.9,cl(t/D));e.location=(x*.28,y+.6,-.15);e.rotation_euler=SP_.face(-40-26*t,12);u=t/D;shotcam(c,(lr(-.9,.6,u),-9.4,lr(.9,.4,u)),(0,1.6,.45),t,40,None,.5+1.6*math.exp(-abs(t-1.95)*5),lr(3,-2,u),203)
    return up,D
# ---- 3  Babylon
def upright(m):  # bricks that lie level on standing walls
    t=m.node_tree;N=t.nodes;L=t.links;k=[n for n in N if n.type=='TEX_BRICK'][0];tc=[n for n in N if n.type=='TEX_COORD'][0];s=N.new('ShaderNodeSeparateXYZ');a=N.new('ShaderNodeMath');c=N.new('ShaderNodeCombineXYZ');L.new(tc.outputs['Object'],s.inputs[0]);L.new(s.outputs[0],a.inputs[0]);L.new(s.outputs[1],a.inputs[1]);L.new(a.outputs[0],c.inputs[0]);L.new(s.outputs[2],c.inputs[1]);L.new(c.outputs[0],k.inputs['Vector']);return m
@once
def mud(): return upright( bricks('mud',(.44,.28,.15),(.54,.37,.21),(.34,.22,.12),.6,.2,.02,.95,.5,.01,'Object'))
@once
def glaze(): m=upright(bricks('glz',(.015,.08,.28),(.03,.14,.40),(.02,.05,.13),.45,.16,.012,.30,.4,.006,'Object'));m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.5;return m
def frustum(w,h,k,mat,loc):  # block with sloping walls
    a,b=w/2,w/2*k;v=[(-a,-a,0),(a,-a,0),(a,a,0),(-a,a,0),(-b,-b,h),(b,-b,h),(b,b,h),(-b,b,h)];me=bpy.data.meshes.new('fr');me.from_pydata(v,[],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]);return obj(me,mat,loc)
ANC=[('guy',old((.75,.66,.48),skin='middleage_asian_male',st=dict(style='crop',color=(.012,.009,.007)))),('woman',old((.55,.13,.07),skin='young_asian_female',hair=('culturalibre_hair_01',(.05,.035,.03)))),('friend',old((.20,.30,.42),skin='middleage_african_male')),('randy',old((.58,.40,.13),skin='young_asian_male',st=dict(style='crop',color=(.015,.01,.008)))),('woman',old((.62,.55,.42),age=48,skin='middleage_african_female',hair=('braid01',(.04,.03,.025)))),('guy',old((.32,.10,.16),age=45,skin='old_asian_male',st=dict(style='back',color=(.10,.09,.08))))]
@once
def void(): m,t,b=newmat('void');b.inputs['Base Color'].default_value=(.004,.003,.003,1);b.inputs['Specular IOR Level'].default_value=0;b.inputs['Roughness'].default_value=1;return m
def babylon():
    sky(34,-125,sun=3.8,clouds=.25,col=(1,.90,.74));box(900,900,.1,LD.ground((.42,.29,.17),(.52,.38,.23),1.5,.02,.95),(0,0,-.05),bev=0);m=mud();z=0
    for w,h in((54,11),(42,7),(32,6),(22,6),(13,6)): frustum(w,h,.93,m,(9,95,z));z+=h
    box(5,40,1.2,m,(9,62,8),(-22,0,0),bev=0);box(7,7,6,glaze(),(9,95,z+3),bev=0);b=glaze();g=plain((.70,.48,.14),.45,.3)
    for s in(-1,1):
        box(5.2,5,13,b,(s*5.4,26,6.5),bev=0);box(26,3,8.5,m,(s*21,27,4.25),bev=0)
        for i in range(4): box(.8,5.1,1.0,b,(s*5.4+(i-1.5)*1.45,26,13.5),bev=0)
        for i in range(13): box(1.1,3.1,.9,m,(s*(9+i*2),27,8.95),bev=0)
        for zz in(2.2,11.6): box(5.3,.1,.28,g,(s*5.4,23.46,zz),bev=0)
        for zz in(4.2,6.6,9.0): cyl(.62,.62,.10,g,(s*5.4,23.46,zz),(90,0,0));[ball(.17,plain((.85,.82,.72),.4),(s*5.4+.95*math.cos(a),23.44,zz+.95*math.sin(a)),n=12) for a in np.linspace(0,2*math.pi,12,endpoint=False)]
    box(6,4.0,7,b,(0,26.3,9.5),bev=0);box(5.6,.1,.3,g,(0,24.25,9.9),bev=0);k=void();box(5.0,.1,5.2,k,(0,24.2,2.6),bev=0);cyl(2.5,2.5,.1,k,(0,24.2,5.2),(90,0,0));cyl(2.75,2.75,.08,g,(0,24.26,5.2),(90,0,0));[box(.25,.1,5.2,g,(q*2.62,24.26,2.6),bev=0) for q in(-1,1)]
    for i,(x,y) in enumerate(((-9.5,15),(10.5,13),(-13,20),(14,20))): LD.palm((x,y,0),7+i%2*1.5,.8,i,i*90)
def anc_in(h): h.stand();h.spine(2,0,0);h.expr({'smile':.7})
def C1():
    babylon();P=packed(-9,9,-3,20,1.05,2);n=len(P);r=np.random.default_rng(2);P[:,:2]+=r.normal(0,.12,(n,2));C=Crowd(P,math.pi+r.normal(0,.2,n),6,WALK,looks=ANC,hair=4000);ph=r.random(n);c=cam((0,-1,1.4),(0,.3,1.1),40,8,14);c.data.clip_end=1500;D=2.5
    def up(t): Q=P.copy();Q[:,1]+=1.2*t;C((ph*6+t*6).astype(int)%6,0,Q);u=sm(t/D);shotcam(c,(lr(-5,-1.5,u),lr(-15,-11,u),lr(10,5.2,u)),(0,26,lr(7,6.5,u)),t,54,None,.8,lr(-2,1,u),204)
    return up,D
def C2():
    babylon();P=packed(-6,6,-1,16,.80,3);n=len(P);r=np.random.default_rng(4);C=Crowd(P,r.normal(0,.35,n),6,(p_cheer,p_stand),looks=ANC,hair=5000);w=((r.random(n)<.35)&(P[:,1]>2)).astype(int);ph=r.random(n);area((-3,-6,4),(0,0,1),2,260,(1,.86,.62));c=cam((0,-1,1.4),(0,.3,1.1),40,3,5);D=2.35
    def up(t): C(w,.07*np.abs(np.sin(t*6+ph*6))*(w==0));u=t/D;shotcam(c,(lr(1.3,.2,u),lr(-4.6,-3.9,u),lr(1.5,1.7,u)),(0,6,lr(2.6,2.9,u)),t,54,(0,-.8,1.4),1.3,lr(2,-1,u),205)
    return up,D
# ---- 4  barley
def barley(seed=0):
    r=np.random.default_rng(seed);m=plain((.62,.40,.12),.7);h=r.uniform(.78,.95);P=[tube([(0,0,0),(.01,0,h*.6),(.05,.0,h)],.0022,m)]
    for i in range(9):
        for s in(-1,1): z=i*.0095;P.append(ball(.5,plain((.72,.49,.17),.65),(.05+s*.006+z*.35,0,h+z),(.008,.008,.016),8));P.append(tube([(.05+s*.006+z*.35,0,h+z),(.05+s*.03+z*.7,.004*s,h+z+.10)],.0006,m))
    bpy.context.view_layer.update();return stash(one([bake_(o) for o in P]))
def bake_(o):  # curves to mesh
    if o.type=='MESH': return o
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));n=obj(me,o.data.materials[0]);bpy.data.objects.remove(o);return n
def D1():
    sky(20,-50,sun=4.0,clouds=.4,col=(1,.82,.55));box(600,600,.1,LD.ground((.30,.19,.08),(.40,.27,.11),2,.02,.95),(0,0,-.05),bev=0);r=np.random.default_rng(1);K=[barley(i) for i in range(4)];I=[]
    for i,o in enumerate(K): n=2600;y=r.uniform(-1.6,1,n)+r.random(n)**1.8*22;x=r.uniform(-1,1,n)*(1.6+.42*(y+2));P=np.stack([x,y,0*x],-1);P=P[~((abs(x-.1)<.34)&(y<1.45)&(y>.75))];P=P[~((abs(P[:,0])<.16)&(P[:,1]<-.5))];I.append((instances(P,yaw(r.uniform(-.5,.5,len(P))),o,r.uniform(.85,1.1,len(P))),P))
    h=hero('guy',.1,1.1,0,**old((.60,.50,.34),skin='middleage_asian_male',st=dict(style='crop',color=(.012,.009,.007))));b=plain((.60,.38,.16),.25,1);sk=par([tube([(0,0,0),(.05,0,.10),(.02,0,.24),(-.12,0,.30),(-.22,0,.24)],.008,b),cyl(.014,.014,.13,wood((.25,.13,.06),(.14,.07,.03),2),(0,0,-.05))],empty());area((-2.0,-1.8,2.4),(0,1,1.3),1.2,110,(1,.84,.60));c=cam((0,-1,1.4),(0,.3,1.1),40,2,3.0);treeline(120,-130,130,8,3);D=3.1
    def up(t):
        q=sm((t-.6)/.5);z=.5+.5*math.sin(t*3.4);h.reset();h.stand();h.spine(8,0,10*math.sin(t*3.4)*.5);h.head(8-10*q,0,-8+8*q);p=V((-.30,.72,1.06+.28*q));hold(h,'R',p,pole=(-1,.4,-.5),fingers=(.5,-.6,.5),palm=(.6,.6,0));h.curl('R',62,34);hold(h,'L',(.42,.74,1.02),pole=(1,.3,-.6),fingers=(-.2,-.9,-.2),palm=(0,-.1,-1));h.curl('L',18,10);h.expr({'smile':.5+.5*q},eye_closure=blink(t,.5,1.9));h.apply();sk.location=p+V((.045,-.075,.06));sk.rotation_euler=(rad(10),rad(8),rad(20));u=t/D;shotcam(c,(lr(-.5,.12,u),lr(-2.6,-1.5,u),lr(1.02,1.32,u)),(.05,1.1,lr(1.12,1.36,u)),t,46,lr(0,1,1) and (.1,1.0,1.5),.9,lr(-2,1,u),206)
    return up,D
# ---- 5  the slap
def crown(h):
    E_=h.eyeh;g=GOLD();P=[lathe([(.098,0),(.103,.02),(.100,.05),(.090,.13),(.078,.17),(0,.175)],g,(0,E_.y+.075,E_.z+.055)),cyl(.106,.106,.018,plain((.02,.10,.35),.3),(0,E_.y+.075,E_.z+.080),n=48)]
    for i in range(18): a=i/18*2*math.pi;P.append(ball(.0095,plain((.75,.72,.62),.35),(.106*math.cos(a),E_.y+.075+.106*math.sin(a),E_.z+.108),n=24))
    P.append(cyl(.030,.004,.07,g,(0,E_.y+.075,E_.z+.26)));return onhead(h,[one(P)])
def mitre(h): E_=h.eyeh;return onhead(h,[one([lathe([(.100,0),(.103,.05),(.088,.15),(.050,.25),(0,.285)],fabric((.60,.57,.50),500),(0,E_.y+.078,E_.z+.050)),cyl(.1055,.1045,.025,GOLD(),(0,E_.y+.078,E_.z+.072),n=48)])])
def king(x=0,y=0,rz=0,z=0): h=hero('guy',x,y,rz,z,**old((.55,.06,.10),age=42,skin='middleage_asian_male',st=dict(style='back',color=(.014,.010,.008),seed=5,lift=.35)));crown(h);onhead(h,[furbeard(h)]);return h
def priest(x=0,y=0,rz=0,z=0): h=hero('doc',x,y,rz,z,**old((1.5,1.45,1.3),skin='old_asian_male',st=None));mitre(h);return h
def temple():
    world((.30,.24,.18),.18);m=mud();box(14,14,.1,marble((.40,.31,.21),(.30,.22,.14),.8,.6),(0,0,-.05),bev=0);box(14,.4,7,m,(0,3.4,3.5),bev=0);gz=glaze();g=plain((.70,.48,.14),.4,.3)
    for x in(-2.5,2.5): box(.9,.5,7,gz,(x,3.1,3.5),bev=0);[box(.94,.54,.10,g,(x,3.1,z),bev=0) for z in(.5,2.6)]
    box(2.2,.1,2.6,gz,(0,3.15,1.9),bev=0);cyl(.62,.62,.06,GOLD(),(0,3.06,2.05),(90,0,0),64)
    for i in range(8): a=i/8*2*math.pi;o=box(.10,.03,.34,GOLD(),(.80*math.sin(a),3.07,2.05+.80*math.cos(a)),(0,math.degrees(a),0));
    for x in(-1.55,1.55):
        cyl(.05,.08,1.15,plain((.30,.18,.08),.35,1),(x,2.5,.575));lathe([(0,0),(.15,.04),(.21,.14),(.20,.14),(0,.07)],plain((.30,.18,.08),.35,1),(x,2.5,1.12))
        for i in range(7): a=i*2.4;ball(.5,glow((1,.42,.08),7),(x+.07*math.cos(a),2.5+.07*math.sin(a),1.32+.03*(i%3)),(.05,.05,.20+.05*(i%3)),16)
        l=bpy.data.lights.new('f','POINT');l.energy=55;l.color=(1,.55,.22);l.shadow_soft_size=.15;o=link(bpy.data.objects.new('f',l));o.location=(x,2.3,1.6)
def E1():  # a priest slapped the king
    temple();k=king(-.30,0,90);p=priest(.34,.02,-90);area((-1.4,-2.6,2.9),(0,0,1.5),.9,95,(1,.80,.55));area((2.4,1.4,2.8),(0,0,1.5),.7,70,(.55,.70,1));c=cam((0,-1,1.4),(0,.3,1.1),40,2,3.0);D=2.05;T0=1.12
    def up(t): pose_slap(k,p,t,T0);u=t/D;shotcam(c,(lr(.25,.05,u),lr(-2.75,-2.25,u),1.60),(lr(.02,-.04,u),0,1.50),t,42,(0,-.05,1.6),.8+3.5*math.exp(-abs(t-T0-.03)*9),lr(-2,2,u),207)
    return up,D
def pose_slap(k,p,t,T0,sp=1):
    a=(t-T0)*sp;k.reset();p.reset();k.stand();p.stand();wi=sm((a+.75)/.45);go=cl((a+.13)/.13)**1.6;af=1-(1-cl(a/.28))**2 if a>0 else 0;bk=sm((a-.45)/.5)
    p.spine(3+5*go,0,lr(0,24,wi)-58*go*(1-.45*bk));p.head(2,0,lr(0,-20,wi)+44*go*(1-.45*bk));p.leg('L',(.12,p.H['foot.L'].y-.05,p.H['foot.L'].z),foot=(0,0,8))
    K=V(k.rig.location);f=K+V((.085,0,k.eyeh.z));rel=V(p.rig.location)+V((-.04,-.28,.98));up_=V((p.rig.location.x+.06,-.62,1.66));ct=V((f.x+.065,f.y-.128,f.z-.105));th=V((f.x+.17,f.y+.10,f.z-.15))
    h=rel.lerp(up_,wi)
    if go>0: h=up_.lerp(ct,go);h.y-=.10*math.sin(math.pi*go);
    if a>0: h=ct.lerp(th,af)
    if bk>0: h=th.lerp(rel,bk*.9)
    fi=V((-.1,-.3,-1)).lerp(V((-.55,-.25,.75)),wi).lerp(V((-.90,.06,.42)).lerp(V((-.55,.80,.20)),af),go).lerp(V((-.5,-.1,-.6)),bk);pa=V((1,0,0)).lerp(V((-.5,.85,.1)),wi).lerp(V((.05,1,.05)),go).lerp(V((1,.2,0)),bk);M=p.rig.rotation_euler.to_matrix().inverted();p.arm('L',M@(h-V(p.rig.location)),pole=(1,.5,-.5),fingers=M@fi,palm=M@pa);p.curl('L',lr(17,5,wi),8);p.expr({'angry':.55+.2*go},eye_closure=blink(t,.35));p.apply()
    j=af*math.exp(-max(0,a-.25)*.8);w=math.sin(a*55)*math.exp(-a*9) if a>0 else 0
    k.spine(-3*j,-7*j,10*j);k.head(-4*j+2*w,-12*j+4*w,34*j);k.look(0,-10*j);k.expr({'calm':1-j,'shock':1.0*j,'worry':.25*wi*(1-j)},eye_closure=max(blink(t,.45),.9*cl(1-abs(a-.06)/.10)),mouth_protusion=.5*j);k.apply()
def E2():  # slow motion, seen from the other side of the blow
    temple();k=king(-.30,0,90);p=priest(.34,.02,-90);area((-1.2,-2.0,2.4),(-.3,0,1.6),.6,58,(1,.80,.55));area((1.8,1.6,2.6),(-.3,0,1.6),.6,70,(.50,.68,1));c=cam((0,-1,1.4),(0,.3,1.1),40,1,2.4);D=1.15
    def up(t): pose_slap(k,p,t,.26,.42);u=t/D;shotcam(c,(lr(.42,.30,u),lr(-.98,-.86,u),1.66),(-.20,-.02,1.60),t,40,face_at(k),.6+3*math.exp(-abs(t-.28)*8),lr(5,-3,u),208)
    return up,D
def skinpt(h,dx,dz):  # a point on the face, seen from straight in front (person standing still)
    dg=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update();o=h.body.evaluated_get(dg);M=o.matrix_world.inverted();f=face_at(h);ok,p,n,_=o.ray_cast(M@(f+V((dx,-.4,dz))),(M.to_3x3()@V((0,1,0))).normalized());return (o.matrix_world@p if ok else f+V((dx,-.03,dz)))
def F1():  # he must cry
    temple();k=king(0,0,0);area((-1.0,-1.6,2.3),(0,0,1.6),.5,32,(1,.82,.60));area((1.3,.9,2.2),(0,0,1.6),.5,40,(.5,.68,1));m=newmat('tear');b=m[2];[b.inputs[a].__setattr__('default_value',v) for a,v in {'Base Color':(1,1,1,1),'Roughness':0,'Transmission Weight':1,'IOR':1.45,'Emission Color':(.7,.86,1,1),'Emission Strength':.03}.items()];TE=[ball(.5,m[0],sc=(.0085,.0060,.0125),n=20) for _ in range(4)];
    WET=[]
    for s in (-1,1):  # the wet streak a tear leaves
        cu=bpy.data.curves.new('wet','CURVE');cu.dimensions='3D';cu.bevel_depth=.0021;cu.bevel_resolution=4;cu.use_fill_caps=True;cu.materials.append(m[0]);sp=cu.splines.new('POLY');sp.points.add(13);o=bpy.data.objects.new('wet',cu);bpy.context.scene.collection.objects.link(o);WET.append((s,o,sp))
    for o in TE+[w[1] for w in WET]: o.visible_shadow=False
    c=cam((0,-1,1.6),(0,0,1.6),30,.7,2.8);D=1.85
    def up(t):
        k.reset();k.stand();k.head(3,0,0);k.look(-4,0);k.expr({'sad':1.15,'worry':.35},eye_closure=blink(t,.35),mouth_protusion=.25+.1*math.sin(t*16));k.apply();bpy.context.view_layer.update()
        for i,o in enumerate(TE):
            s=(-1,1)[i%2];q=cl((t-.10-.42*i)/1.0);o.hide_render=q<=0 or q>=1;p=skinpt(k,s*(.034+.010*q),lr(-.018,-.088,q**1.5));o.location=p+V((0,-.0012,0));e=lr(.7,1.15,cl(q*3));o.scale=(.0088*e,.0058*e,.0140*e)
        for i,(s,o,sp) in enumerate(WET):
            q=cl((t-.10-.42*i)/1.0);o.hide_render=q<=.02
            for j,pt in enumerate(sp.points): a=q*j/13;p=skinpt(k,s*(.034+.010*a),lr(-.018,-.088,a**1.5));pt.co=(p.x,p.y-.0002,p.z,1);pt.radius=.45+.55*j/13
        u=t/D;f=face_at(k);shotcam(c,(lr(.10,.03,u),lr(-.95,-.66,u),f.z-.01),(0,f.y,f.z-.045),t,33,f,.35,lr(-3,1,u),209)
    return up,D
def F2():  # a good year!
    babylon();k=king(0,0,0);p=priest(-.60,.35,14);P=packed(-5,5,1.6,15,.80,3);n=len(P);r=np.random.default_rng(4);C=Crowd(P,r.normal(0,.3,n),6,(p_cheer,),looks=ANC,hair=4000);ph=r.random(n);area((-2,-3,3),(0,0,1.5),1,130,(1,.86,.64));c=cam((0,-1,1.4),(0,.3,1.1),40,2,4);D=1.1
    def up(t): cheer(k,t);cheer(p,t,1);C(0,.07*np.abs(np.sin(t*6+ph*6)));u=t/D;shotcam(c,(lr(.3,.1,u),lr(-2.6,-3.0,u),1.35),(0,.5,lr(1.72,1.9,u)),t,48,(0,0,1.6),1.2,lr(2,-1,u),210)
    return up,D
# ---- 7  the roman year
def roman(x,y,rz=0,c=(1.5,1.42,1.25),**k): h=hero(k.pop('who','guy'),x,y,rz,**old(c,**{**dict(skin='middleage_caucasian_male'),**k}));return h
def G1():  # the year starts in March
    forum();f=carve('ten',MON[2:],1000,1400,size=86,hot=(0,));s=slab(f,1.25,1.75,(.30,.55,1.45));box(1.6,.5,.55,marble(),(.30,.75,.275),bev=.02);h=roman(-.62,.25,28,(1.2,.10,.06),age=35);wreath(h);area((-2.0,-2.6,3.0),(0,.4,1.5),1.2,110,(1,.90,.74));c=cam((0,-1,1.4),(0,.3,1.1),40,2,4);g=area((.30,-.9,2.2),(.30,.5,2.1),.25,0,(1,.75,.35));D=2.7
    def up(t): q=sm((t-.75)/.45);h.reset();h.stand();h.spine(0,3*q,-8*q);h.head(-5*q,0,-26*q+6);h.look(-6*q,-8*q);hold(h,'L',V((-.28,-.0,1.12)).lerp(V((-.36,.36,2.02)),q),pole=(.6,.5,-.6),fingers=(.85,.35,.45),palm=(.2,-.4,-1));h.curl('L',0,10,0,(8,62,68,72));h.expr({'smile':.9},eye_closure=blink(t,.5,1.8));h.apply();g.data.energy=26*q;u=sm(t/D);shotcam(c,(lr(-.45,.05,u),lr(-3.5,-2.75,u),lr(1.5,1.66,u)),(lr(.0,.06,u),.4,lr(1.45,1.62,u)),t,46,(.1,.35,1.7),.8,lr(-1.5,1,u),211)
    return up,D
def numbers(word,cut,n,rom,seed):  # the number hiding in the month
    f=MY+'ny_w%d.png'%n;W,H=1500,1100;r=np.random.default_rng(n);a=np.asarray(Image.fromarray((r.random((20,28))*255).astype('uint8')).resize((W,H),3)).astype(float)/255-.5;im=Image.fromarray((np.array((206,198,180))+a[...,None]*26+r.normal(0,5,(H,W,1))).clip(0,255).astype('uint8'));ft=ImageFont.truetype(TX_+'DejaVuSerif-Bold.ttf',186);d=ImageDraw.Draw(im);x=W/2-ft.getlength(word)/2
    for o,c1,c2 in((5,(246,240,226),(246,240,226)),(0,(158,22,12),(84,74,60))): d.text((x+o,250+o),word[:cut],font=ft,fill=c1,anchor='lm');d.text((x+ft.getlength(word[:cut])+o,250+o),word[cut:],font=ft,fill=c2,anchor='lm')
    im.save(f);forum();s=slab(f,1.80,1.32,(0,.55,1.50));box(2.2,.5,.84,marble(),(0,.75,.42),bev=.02);area((-2.0,-2.6,3.0),(0,.4,1.5),1.2,110,(1,.90,.74));area((1.8,-1.6,1.2),(0,.5,1.4),.7,26,(.6,.78,1));m=5;B=[];rows=[n] if n<8 else [5,5]
    k=0
    for j,q in enumerate(rows):
        for i in range(q): B.append((ball(.092 if n<8 else .098,GOLD(),n=32),V(((i-(q-1)/2)*(.232 if n<8 else .29),.40,1.40-(.0 if n<8 else -.05+.25*j)))))
    big=pic(.62,.40,sign('n%d'%n,((str(n),330),),620,400,(150,16,14),(250,236,205)),(0,.27,1.06 if n<8 else .90),em=.25);c=cam((0,-1,1.4),(0,.3,1.1),40,2,4);D=2.3
    def up(t):
        for i,(o,p) in enumerate(B): q=cl((t-.25-.095*i*(7/n))/.22);e=q*(1+.45*math.sin(math.pi*q));o.scale=(max(e,1e-3),)*3;o.location=p+V((0,-.25*(1-q),.10*(1-q)))
        q=cl((t-1.18)/.18);big.scale=(max(1e-3,q*(1+.3*math.sin(math.pi*q))),)*3;u=t/D;shotcam(c,(lr(-.22,.14,u) *seed,lr(-3.7,-3.3,u),lr(1.62,1.52,u)),(0,.5,lr(1.40,1.38,u)),t,48,(0,.45,1.5),.6,lr(-2,1.5,u)*seed,212+n)
    return up,D
def H1(): return numbers('SEPTEMBER',6,7,'VII',1)
def H2(): return numbers('DECEMBER',5,10,'X',-1)
# ---- 9  war in Spain
def gear(h):
    if getattr(h,'gear',0): return
    h.gear=1;E_=h.eyeh;o=helmet();o.location=(0,E_.y+.082,E_.z+.052);o.scale=(.98,.96,1.0);onhead(h,[o]);r=plain((.50,.030,.022),.5);g=plain((.66,.42,.16),.3,1);n=12;v=[];F=[]
    for z in(-.52,.52):
        for i in range(n+1): a=rad(-58+116*i/n);v.append((.40*math.sin(a),-.40*math.cos(a)+.20,z))
    for i in range(n): F.append((i,i+1,n+2+i,n+1+i))
    me=bpy.data.meshes.new('sc');me.from_pydata(v,[],F);s=obj(me,r,smooth=True);a=s.modifiers.new('s','SOLIDIFY');a.thickness=.02;P=[s,ball(.085,g,(0,-.205,0),(1,.6,1),20)]+[tube([(.40*math.sin(rad(q)),-.404*math.cos(rad(q))+.196,z) for q in range(-58,59,8)],.011,g) for z in(-.51,.51)]+[tube([(s_*.10,-.20,0),(s_*.22,-.145,s2*.26),(s_*.30,-.07,s2*.42)],.009,g) for s_ in(-1,1) for s2 in(-1,1)]
    q=one(P);q.location=(.17,-.27,.98);q.rotation_euler=(rad(4),0,rad(14));q.parent=h.rig;w=one([cyl(.011,.011,2.1,wood((.28,.16,.08),(.15,.08,.04),2,.5,'Z'),(0,0,1.05),n=10),cyl(.022,.002,.24,plain((.55,.56,.58),.25,1),(0,0,2.20),n=8)]);w.location=(-.27,-.20,.12);w.parent=h.rig
def march(i,n=6):
    def f(h):
        gear(h);walk(h,i/n,step=.34,drop=.03);h.arm('R',V((-.255,-.19,1.12)),pole=(-1,.5,-.6),fingers=(.25,-.9,.2),palm=(.9,.3,0));h.curl('R',58,35);h.arm('L',V((.15,-.20,1.02)),pole=(1,.5,-.4),fingers=(-1,-.1,0),palm=(0,-1,0));h.curl('L',40,20);h.expr({'angry':.5})
    return f
LEG=[('guy',dict(old((1.1,.07,.05),skin=s,age=a),st=None,height=.55,muscle=.6,weight=.46)) for s,a in(('middleage_caucasian_male',35),('young_caucasian_male',26),('young_caucasian_male2',28))]
def I1():
    sky(24,-120,sun=3.8,clouds=.5,col=(1,.84,.62));box(900,900,.1,LD.ground((.36,.26,.15),(.27,.24,.11),1.2,.03,.95),(0,0,-.05),bev=0);far=LD.grid(-260,260,90,420,90,60,lambda X,Y:np.clip((Y-90)/110,0,1)*(26+30*LD.fbm(X/95,Y/95,5,3)+20),LD.ground((.20,.17,.10),(.13,.15,.07),.05,.05,.95));P=np.array([((i-3.5)*1.0,j*1.25,0) for j in range(26) for i in range(8)],float);n=len(P);r=np.random.default_rng(2);P[:,:2]+=r.normal(0,.035,(n,2));C=Crowd(P,0,3,tuple(march(i) for i in range(6)),looks=LEG,hair=3000);C.sc[:]=1;area((-3,-7,4),(0,0,1.2),1.6,300,(1,.84,.62));fl=[par([cyl(.02,.02,3.3,GOLD(),(0,0,1.65),n=12),box(.62,.02,.75,fabric((.50,.03,.025),500),(0,-.03,2.75),bev=0),pic(.52,.30,sign('spqr',(('SPQR',170),),520,300,(128,16,14),(232,180,70),font='DejaVuSerif-Bold'),(0,-.045,2.78)),box(.72,.03,.03,GOLD(),(0,-.02,3.13)),ball(.07,GOLD(),(0,0,3.34))],empty((x,-.62,0))) for x in(-.5,)];c=cam((0,-1,1.4),(0,.3,1.1),40,4,5);c.data.clip_end=2000;D=2.65
    for f in fl: f.location=(-.18,2.5,.45)
    def up(t):
        k=t*1.55;Q=P.copy();Q[:,1]-=1.45*t;C(int(k*6)%6,0,Q);[setattr(f.location,'y',2.5-1.45*t) for f in fl];u=t/D;b=abs(math.sin(k*2*math.pi));shotcam(c,(lr(1.8,.7,u),lr(-5.6,-7.3,u),lr(.75,1.5,u)),(lr(-.3,-.2,u),2,lr(1.65,1.75,u)),t,46,(0,-1.5*t,1.3),1.6,lr(3,-1,u),221)
    return up,D
def ll(lo,la,R=1.0): return V((math.cos(rad(la))*math.cos(rad(lo)),math.cos(rad(la))*math.sin(rad(lo)),math.sin(rad(la))))*R
def I2():  # Rome to Spain
    s=V((-.45,-.80,.40)).normalized();SP_.stars(1.0,SP_.galaxy(-20,35,55));e=SP_.earth(1,(0,0,0),s,clouds=.35,atm=.8);SP_.sunlight(s,5.2);a=ll(12.5,41.9);b=ll(-2.5,41.7);m=glow((1,.08,.04),1.3);pts=[a.slerp(b,q)*(1.004+.045*math.sin(math.pi*q)) for q in np.linspace(0,1,40)];cu=tube(pts,.0042,m);cu.parent=e;T=[]
    for p,w,c_ in((a,'ROME',(190,20,18)),(b,'SPAIN',(200,120,10))):
        n=empty(p);n.parent=e;up_=p.normalized();n.rotation_euler=up_.to_track_quat('Z','Y').to_euler();T.append((n,par([cyl(.0028,.0008,.05,plain((.7,.7,.72),.25,1),(0,0,.025),n=12),ball(.012,plain(tuple((q/255)**2.2 for q in c_),.3,0,1),(0,0,.055),n=20)],n)));
    L=[pic(.118,.038,sign('L'+w,((w,190),),720,232,c_,(255,250,238)),(0,0,0),em=.5) for w,c_ in(('ROME',(170,18,16)),('SPAIN',(176,96,8)))];[setattr(o,'visible_shadow',False) for o in L+[cu]];c=cam((0,-1,1.4),(0,.3,1.1),40,3,22);c.data.clip_start=.01;D=2.3;ce=bpy.context.scene.camera
    def up(t):
        u=t/D;e.rotation_euler=SP_.face(lr(8,3.5,sm(u)),lr(36,41,sm(u)));cu.data.bevel_factor_end=sm((t-.75)/.75);shotcam(c,(0,lr(-3.4,-2.12,sm(t/1.5)),.02),(0,0,0),t,34,None,.12,lr(-4,1,u),222);bpy.context.view_layer.update()
        for o,p,d in zip(L,(a,b),(.0,1.05)): w=e.matrix_world@(p*1.005);o.location=w+V((0,-.085,.075));o.rotation_euler=(rad(90),0,0);q=cl((t-d-.1)/.18);o.scale=(max(1e-3,q*(1+.3*math.sin(math.pi*q))),)*3
        for (n,_),d in zip(T,(0,1.0)): q=cl((t-d)/.2);n.scale=(max(1e-3,q),)*3
    return up,D
# ---- 10  new leaders, early
def J1():
    forum();H=[roman(-.34,0,0,age=48,skin='middleage_caucasian_male',st=dict(style='crop',color=(.16,.14,.12),seed=4)),roman(.36,.5,0,who='friend',age=44,skin='middleage_caucasian_male',race={'caucasian':1},st=dict(style='side',color=(.05,.03,.018),seed=8))];[wreath(h) for h in H];sc=one([cyl(.022,.022,.32,paint((.72,.62,.42)),(0,0,0),(0,90,0)),ball(.028,plain((.35,.16,.06),.4),(-.165,0,0),n=12),ball(.028,plain((.35,.16,.06),.4),(.165,0,0),n=12)]);area((-2.4,-4.4,3.2),(0,-1,1.4),1.4,190,(1,.90,.74));c=cam((0,-1,1.4),(0,.3,1.1),40,2,3.6);D=2.3
    def up(t):
        for i,h in enumerate(H):
            h.rig.location.y=(1.6,2.3)[i]-1.9*t;walk(h,t*1.75+.45*i,step=.42,lift=.16,lean=10,arms=.34);h.head(-8,0,(-14,10)[i]*math.sin(t*3+i));h.expr({'worry':.7,'shock':.3},eye_closure=blink(t,.7+.5*i))
            if i==0: w=V(h.rig.location)+V((-.20,-.30,1.22));hold(h,'R',w,pole=(-1,.5,-.6),fingers=(.5,-.5,.6),palm=(.6,.5,.2));h.curl('R',58,30);sc.location=w+V((.045,-.075,.06));sc.rotation_euler=(0,rad(-30),rad(20))
            h.apply()
        u=t/D;shotcam(c,(lr(.5,-.2,u),lr(-1.6,-5.2,u),lr(1.45,1.6,u)),(0,lr(1.6,-2.2,u),lr(1.45,1.42,u)),t,48,V(H[0].rig.location)+V((0,0,1.6)),2.0,lr(3,-2,u),223)
    return up,D
def J2():  # the marker jumps from March to January
    forum();f=carve('year',MON,1000,1500,size=80,top=80);s=slab(f,1.30,1.95,(0,.55,1.55));box(1.7,.5,.50,marble(),(0,.75,.25),bev=.02);area((-2.0,-2.6,3.2),(0,.4,1.7),1.2,105,(1,.90,.74));g=GOLD();rw=1.95*(1340/1500)/12;z0=1.55+1.95/2-1.95*80/1500;zz=lambda i:z0-rw*(i+.5);W=1.02;fr=par([box(W,.045,.020,g,(0,0,q*rw*.56),bev=.006) for q in(-1,1)]+[box(.020,.045,rw*1.12+.02,g,(q*W/2,0,0),bev=.006) for q in(-1,1)],empty((0,.52,zz(2))));l=area((0,-.6,2.6),(0,.5,2.35),.2,6,(1,.72,.30));tag=pic(.62,.235,sign('jan1',(('JANUARY 1',118),),760,288,(150,16,14),(250,236,205)),(.06,.40,2.135),(90,0,0),em=.25);tag.rotation_euler=(rad(90),rad(4),0);c=cam((0,-1,1.4),(0,.3,1.1),40,2,4);D=3.5
    def up(t):
        q=sm((t-.75)/.50);q=q+.12*math.sin(math.pi*cl((t-1.20)/.35))*(1-cl((t-1.20)/.35));z=lr(zz(2),zz(0),q);fr.location.z=z;l.data.energy=5+9*q;k=cl((t-1.84)/.16);tag.scale=(max(1e-3,k*(1+.35*math.sin(math.pi*k))),)*3;u=sm(t/D);shotcam(c,(lr(.40,-.05,u),lr(-2.6,-1.95,u),lr(1.70,1.95,u)),(0,.5,lr(1.80,1.98,u)),t,44,(0,.52,2.2),.6+2.0*math.exp(-abs(t-1.26)*9),lr(2.5,-1,u),224)
    return up,D
# ---- 11  Janus
def bust():  # two marble heads grown together
    m=marble((.66,.63,.57),(.46,.43,.38),5,.38);e=empty()
    h=make('doc',outfit=[],shoes=[],bare=1,st=None,age=46,weight=.5,d={**EY,'nose/nose-hump-incr':.5,'head/head-square':.4,'chin/chin-width-incr':.3});E_=h.eyeh;b=beard(h,l=.085,mat=m,r=.0105);r=np.random.default_rng(2);C_=(0,E_.y+.088,E_.z+.035);Q=[]
    for i in range(620):
        z=1-2*(i+.5)/620;a=i*2.399963;q=math.sqrt(1-z*z);p=V((.082*q*math.cos(a),.104*q*math.sin(a),.100*z));
        if p.z<-.055 or (p.y<-.045 and p.z<.045) or (abs(p.x)>.066 and -.03<p.y<.02 and p.z<.03): continue
        Q.append(ball(r.uniform(.010,.0135),m,V(C_)+p,(1,1,.8),8))
    k=one(Q);onhead(h,[b,k]);h.reset();h.stand();h.head(-2,0,0);h.expr({'calm':.6});h.apply();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();P=[]
    for o in [q for q in bpy.data.objects if q.parent==h.rig]:
        if o.name.endswith(('_lash','_brow')) or o.type!='MESH': continue
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg);me.transform(o.matrix_world);bm=bmesh.new();bm.from_mesh(me);[(bmesh.ops.holes_fill(bm,edges=[e_ for e_ in bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=pc,plane_no=pn,clear_outer=True)['geom_cut'] if isinstance(e_,bmesh.types.BMEdge)],sides=0)) for pc,pn in(((0,0,E_.z-.40),(0,0,-1)),((.165,0,0),(1,0,0)),((-.165,0,0),(-1,0,0)))];bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free();me.materials.clear();me.materials.append(m)
        for p in me.polygons: p.material_index=0;p.use_smooth=len(p.vertices)<5
        P.append(me)
    for o in [q for q in bpy.data.objects if q.parent==h.rig]+[h.rig]: o.hide_render=True
    for rz in(0,180):
        s=empty((0,0,0),(0,0,rz));s.parent=e;s.scale=(1 if rz==0 else .975,1,1 if rz==0 else .997)  # never two surfaces in one place
        for me in P: o=link(bpy.data.objects.new('ja',me));o.parent=s;o.location=(0,-E_.y-.125,-E_.z)
    bs=marble((.20,.17,.15),(.10,.08,.07),4,.3);Z=-.40;[setattr(o,'parent',e) for o in(box(.47,.36,.07,m,(0,0,Z),bev=.02),cyl(.13,.10,.14,m,(0,0,Z-.10)),box(.40,.40,.07,m,(0,0,Z-.20),bev=.01),box(.52,.52,1.2,bs,(0,0,Z-.83),bev=.015))];return e
def shrine(w=.10):
    world((.30,.26,.24),w);box(20,20,.1,marble((.34,.29,.23),(.22,.18,.14),.7,.45),(0,0,-.05),bev=0);[column(x,y,5,.28) for y in(2.2,4.6) for x in(-2.2,-1.1,1.1,2.2)];box(20,.3,7,paint((.22,.06,.035)),(0,6.5,3.5),bev=0)
def K1():
    shrine();e=bust();e.location=(0,0,1.66);area((-1.5,-1.7,2.9),(0,0,1.7),.7,62,(1,.80,.56));area((1.9,.5,2.4),(0,0,1.7),.6,60,(.48,.66,1));area((0,5.4,.6),(0,6.5,2.5),2.5,90,(1,.50,.22));c=cam((0,-1,1.4),(0,.3,1.1),40,1.5,2.8);D=4.6
    def up(t): u=t/D;e.rotation_euler=(0,0,rad(kf(t,(0,8),(2.3,22),(3.5,90),(4.6,98))));shotcam(c,(lr(-.15,.05,u),kf(t,(0,-1.9),(2.3,-1.45),(4.6,-1.65)),1.66),(0,0,1.57),t,40,(0,-.10,1.66),.5,lr(-2,1,u),225)
    return up,D
def K2():  # one looks back, the other looks ahead
    shrine(.06);e=bust();e.location=(0,0,1.66);e.rotation_euler=(0,0,rad(90));a=area((-1.7,-.5,2.0),(0,0,1.65),.7,50,(.36,.55,1));b=area((1.7,-.5,2.0),(0,0,1.65),.7,4,(1,.66,.28));bg=area((1.2,5.2,.8),(1.6,6.5,2.4),2,10,(1,.55,.2));c=cam((0,-1,1.4),(0,.3,1.1),40,1.5,2.8);f=confetti(180,(-1.6,-.15),(-.9,1.6),(.8,3.0),8)
    sn=instances(np.zeros((260,3)),np.tile([1.,0,0,0],(260,1)),stash(ball(.0045,plain((.85,.88,.95),.8),n=6)),np.ones(260));r=np.random.default_rng(4);P=np.stack([r.uniform(-1.3,-.12,260),r.uniform(-.8,1.5,260),r.uniform(0,2.2,260)],-1);[setattr(o,'hide_render',True) for o in bpy.data.objects if o.name.startswith('pts') and o!=sn];D=2.8
    def up(t): q=sm((t-1.15)/.4);a.data.energy=lr(62,26,q);b.data.energy=lr(3,80,q);bg.data.energy=lr(5,160,q);Q=P.copy();Q[:,2]=(Q[:,2]-t*.35)%2.2+.8;Q[:,0]+=.03*np.sin(t*2+np.arange(260));setpts(sn,Q);shotcam(c,(kf(t,(0,-.42),(1.1,-.34),(1.7,.34),(2.8,.42)),kf(t,(0,-1.35),(1.4,-1.5),(2.8,-1.30)),1.68),(kf(t,(0,-.10),(1.1,-.09),(1.7,.09),(2.8,.10)),0,1.61),t,38,(0,-.05,1.66),.4,lr(-2,2,t/D),226)
    return up,D
# ---- 13  Caesar's very long year
def L1():
    forum();h=roman(0,.15,0,(1.2,.10,.06),age=50,skin='middleage_caucasian_male',st=dict(style='crop',color=(.10,.08,.065),seed=9,lift=.5),d={**CAST['guy']['d'],'cheek/*-cheek-volume-decr':.6,'nose/nose-hump-incr':.5});wreath(h);table((0,-.42,0),1.7,.75,.86,wood((.20,.10,.045),(.09,.04,.02)));r=np.random.default_rng(5);P=[]
    f=[carve('tb%d'%i,(s,),700,420,size=92,top=20) for i,s in enumerate(('MARTIVS','MAIVS','APRILIS','SEXTILIS','OCTOBER','IVNIVS','FEBRVARIVS'))]
    for i in range(17): x=r.uniform(-.68,.68);y=-.42+r.uniform(-.24,.16);a=r.uniform(-35,35);z=.875+.027*(i//4);e=par([box(.30,.18,.024,marble(),(0,0,0),bev=.004),pic(.285,.168,f[i%7],(0,0,.0126),(0,0,0))],empty((x,y,z),(r.uniform(-3,3),r.uniform(-3,3),a)));P.append((e,x,y,z))
    area((-2.0,-2.4,3.0),(0,0,1.4),1.1,105,(1,.90,.72));c=cam((0,-1,1.4),(0,.3,1.1),40,2,3.6);fl=par([box(.30,.18,.024,marble(),(0,0,0),bev=.004),pic(.285,.168,f[2],(0,0,.0126),(0,0,0))],empty());D=3.75
    def up(t):
        q=sm((t-1.85)/.35);s=math.sin(t*7)*(1-q);h.reset();h.stand();h.spine(10-4*q,0,4*s);h.head(14-22*q,-6*q,10*math.sin(t*2.6)*(1-q));h.look(8*(1-q),0);O=V(h.rig.location);f_=face_at(h)
        for sd,g in(('L',1),('R',-1)): w=V((g*.20,-.36+.05*s*g,1.06)).lerp(V((g*.155,f_.y+.045,f_.z+.02)),q);hold(h,sd,w,pole=(g,.2,-.5),fingers=V((-g*.2,-1,-.35)).lerp(V((-g*.30,.25,1)),q),palm=V((0,-.2,-1)).lerp(V((-g,.1,.1)),q));h.curl(sd,lr(24,10,q),12)
        h.expr({'confused':1-q,'shock':.55*q,'worry':.7*q},eye_closure=blink(t,.6,1.7,3.1));h.apply();u=t/D;fl.location=V((.42,-.25,1.0)) if t<.9 else V((.42,-.25,1.0)).lerp(V((.95,-.9,.75)),cl((t-.9)/.55));fl.location.z+=.45*math.sin(math.pi*cl((t-.9)/.55));fl.rotation_euler=(rad(300*cl((t-.9)/.55)),rad(20),rad(25));shotcam(c,(lr(-.45,.12,u),lr(-2.75,-2.15,u),lr(1.62,1.66,u)),(0,-.05,lr(1.28,1.40,u)),t,45,f_,1.0+1.2*q*math.exp(-abs(t-2.0)*4),lr(-2,1.5,u),227)
    return up,D
def L2():  # four hundred and forty-five days in a row
    sky(22,-60,sun=3.6,clouds=.5,col=(1,.84,.62));box(4000,4000,.1,LD.ground((.46,.34,.20),(.55,.43,.27),.6,.02,.95),(0,0,-.05),bev=0);n=445;st=stash(box(.50,.10,.80,marble(),(0,0,.40),bev=.02));y=np.arange(n)*.52;x=1.25*np.sin(y*.085);a=np.arctan(1.25*.085*np.cos(y*.085));P=np.stack([x,y,0*x],-1);o=instances(P,yaw(-a),st,np.ones(n))
    sh=[pic(.42,.42,sign('d%d'%i,((str(i+1),250),),460,460,(206,198,180),(70,60,48),font='DejaVuSerif-Bold'),(0,0,0)) for i in range(0,70)];
    for i,q in enumerate(sh): q.location=(x[i]-.055*math.sin(a[i])*-1,y[i]-.053,.47);q.rotation_euler=(rad(90),0,-a[i])
    big=par([box(3.4,.3,2.0,marble(),(0,.16,0),bev=.05),pic(3.2,1.8,sign('445',(('445 DAYS',290),),1600,900,(150,16,14),(250,236,205)),(0,0,0),em=.25)],empty());c=cam((0,-1,1.4),(0,.3,1.1),40,4,8);c.data.clip_end=5000;D=4.7;rem=[]
    def up(t):
        k=10+435*sm(t/2.6)**1.4;g=np.clip((k-np.arange(n))/8,0,1);setpts(o,P,yaw(-a),np.maximum(1e-4,g*(1+.25*np.sin(np.pi*g))))
        for i,q in enumerate(sh): q.hide_render=bool(g[i]<.98)
        u=sm(t/3.6);p=(lr(1.5,2.2,u),lr(-2.4,-7.0,u),lr(1.1,11.5,u));l=(.3,lr(3.5,32,u),lr(.45,3.0,u));q=cl((t-2.25)/.30);big.scale=(max(1e-3,q*(1+.25*math.sin(math.pi*q)))*3.7,)*3;big.location=(.6,38,10.2);big.rotation_euler=(rad(-8),0,0);shotcam(c,p,l,t,lr(46,48,u),None,.8,lr(-3,1,u),228)
    return up,D
# ---- 14  England is late
def tricorn(h):
    E_=h.eyeh;k=plain((.018,.016,.018),.75);g=plain((.60,.42,.14),.35,1);n=72;v=[];F=[];rim=lambda a:(.150+.022*math.cos(3*(a+math.pi/2)),.018+.062*(.5-.5*math.cos(3*(a+math.pi/2))))
    for a in np.linspace(0,2*math.pi,n,endpoint=False):
        R_,zr=rim(a)
        for q in(0,.5,1): v.append((lr(.088,R_,q)*math.cos(a),lr(.106,R_*1.06,q)*math.sin(a),zr*q**1.5))
    for i in range(n):
        for j in(0,1): F.append((i*3+j,i*3+j+1,((i+1)%n)*3+j+1,((i+1)%n)*3+j))
    me=bpy.data.meshes.new('tr');me.from_pydata(v,[],F);b=obj(me,k,smooth=True);b.modifiers.new('s','SOLIDIFY').thickness=.006;d=lathe([(.100,0),(.098,.05),(.080,.085),(0,.098)],k);d.scale=(.92,1.08,1);bpy.context.view_layer.update();ed=tube([(rim(a)[0]*math.cos(a),rim(a)[0]*1.06*math.sin(a),rim(a)[1]) for a in np.linspace(0,2*math.pi,73)],.004,g);o=one([b,ed]);d.location=(0,0,0);P=[o,d]
    for q in P: q.location=(0,E_.y+.080,E_.z+.062)
    return onhead(h,P)
def cravat(h):  # white neckcloth with three tiers of folded lace
    E_=h.eyeh;m=fabric((.66,.64,.58),500);v=[];F=[];nc=40
    for k in range(3):
        for j in range(8):
            q=j/7;b=len(v)
            for i in range(nc+1): u=i/nc*2-1;w=lr(.016,.046+.006*k,q**.7);v.append((u*w,E_.y-.004-.006*k-.012*q-.010*q*math.sin(u*13+k)+.022*u*u,E_.z-.196-.046*k-.062*q+.006*u*u))
            if j: F+=[(b+i,b+i+1,b-nc+i,b-nc-1+i) for i in range(nc)]
    me=bpy.data.meshes.new('jb');me.from_pydata(v,[],F);l=obj(me,m,smooth=True);l.modifiers.new('s','SOLIDIFY').thickness=.002;k=[cyl(.064,.070,.046,m,(0,E_.y+.095,E_.z-.180),(-8,0,0),48),l];b=h.rig.data.bones['spine01'];bpy.context.view_layer.update()
    for o in k: o.parent=h.rig;o.parent_type='BONE';o.parent_bone=b.name;o.matrix_parent_inverse=(b.matrix_local@Matrix.Translation((0,b.length,0))).inverted()
    return k
def wig(h):
    E_=h.eyeh;m=plain((.62,.60,.56),.9);P=[]
    for s in(-1,1):
        for j in range(3):
            for i in range(7): P.append(ball(.0165,m,(s*(.084+.004*j),E_.y+.045+i*.014,E_.z+.018-.034*j),(1,.8,1),10))
    for i in range(30): a=rad(0+i*6.2);[P.append(ball(.017,m,(.082*math.cos(a),E_.y+.088+.100*math.sin(a),E_.z+.050-.026*j),n=8)) for j in range(6)]
    return onhead(h,[one(P)])
def parlour():
    world((.20,.24,.34),.16);wl=paint((.16,.22,.20));tr=plain((.52,.50,.45),.5);wall(5,2.8,wl,(0,1.5,0),0,(-.80,1.55,.85,1.2),tr);wall(5,2.8,wl,(2.3,0,0),-90);floor(7,6,wood((.20,.10,.05),(.10,.045,.02),1,.38,'X',.14));pic(6,5,MY+'night.png',(-1,4.5,1.8),(90,0,0),em=.5);cd=plain((.75,.70,.56),.5);br=plain((.55,.36,.12),.3,1)
    def candle(x,y,z): par([cyl(.05,.045,.015,br,(0,0,.008)),cyl(.011,.011,.15,cd,(0,0,.09)),ball(.5,glow((1,.58,.16),14),(0,0,.190),(.013,.013,.040),14)],empty((x,y,z)));l=bpy.data.lights.new('c','POINT');l.energy=5;l.color=(1,.60,.26);l.shadow_soft_size=.02;o=link(bpy.data.objects.new('c',l));o.location=(x,y,z+.24);return l
    return candle
def M1():  # still waiting
    cn=parlour();table((0,-.30,0),1.35,.62,.76,wood((.17,.075,.03),(.07,.03,.014)));L_=[cn(-.46,-.22,.76),cn(.50,-.12,.76)];h=hero('doc',0,.20,0,-.02,outfit='male_elegantsuit01',shoes='shoes03',st=None,age=50);wig(h);tricorn(h);cravat(h);chair((0,.32,0),180) if 0 else None;f=sign('mar25',(('MARCH',130,(150,24,18)),('25',330)),640,720,(226,214,184),(40,32,26),font='DejaVuSerif-Bold');cal=par([box(.50,.03,.58,wood((.16,.07,.03),(.07,.03,.014)),(0,.02,0)),pic(.44,.50,f,(0,0,0),em=.10)],empty((.62,1.46,1.72)));area((-1.4,-1.6,2.3),(0,.1,1.2),.7,40,(1,.74,.46));area((1.6,.9,2.3),(0,.1,1.2),.5,26,(.46,.62,1));c=cam((0,-1,1.4),(0,.3,1.1),40,1.5,3.2);gl=par([lathe([(0,0),(.030,0),(.006,.008),(.006,.06),(.034,.085),(.038,.15)],plain((.45,.50,.50),.08,0,1),n=40)],empty((.22,-.30,.76)));D=2.85
    def up(t):
        s=math.sin(t*1.9);k=sm((t-1.55)/.25)*(1-sm((t-2.5)/.3));h.reset();h.stand();sit(h,.13,-.40,.42) if 0 else None;h.loc=V((0,0,-.42));[h.leg(sd,(g*.13,h.H['foot.'+sd].y-.42,h.H['foot.'+sd].z),foot=(0,0,g*6)) for sd,g in(('L',1),('R',-1))];h.spine(13,-5,0);h.head(10+5*s*(1-k)-12*k,-13*(1-k),-6);f_=face_at(h);O=V(h.rig.location);hold(h,'R',V((f_.x-.085,f_.y+.005,f_.z-.235)),pole=(-.9,-.2,-1),fingers=(.18,.10,1),palm=(.5,.85,.1));h.curl('R',26,10);hold(h,'L',V((.17,-.26,.815)),pole=(1,.3,-.2),fingers=(-.6,-.8,-.05),palm=(0,0,-1));h.curl('L',8,8);h.expr({'tired':1-k,'worry':.4*k},eye_closure=.62*(1-k)+.0*k);h.apply()
        for i,l in enumerate(L_): l.energy=5+.8*math.sin(t*17+i*3)*math.sin(t*7.3)
        u=t/D;shotcam(c,(lr(-.30,.06,u),lr(-2.35,-1.95,u),lr(1.42,1.46,u)),(.10,.1,lr(1.30,1.34,u)),t,45,f_,.6,lr(-1.5,1,u),229)
    return up,D
def M2():  # the years go by: 1749 1750 1751 1752
    cn=parlour();cn(-.30,1.20,1.0);box(1.9,.34,.05,wood((.17,.075,.03),(.07,.03,.014)),(0,1.30,.98));Y=(1600,1700,1751,1752);S_=[par([box(.66,.014,.46,plain((.55,.50,.38),.8),(0,.008,-.23),bev=.002),pic(.64,.44,sign('y%d'%y,((str(y),270),),900,620,(226,214,184) if y<1752 else (150,16,14),(40,32,26) if y<1752 else (250,236,205),font='DejaVuSerif-Bold'),(0,0,-.23),em=.10)],empty((0,1.10,1.62))) for y in Y];box(.78,.05,.10,wood((.16,.07,.03),(.07,.03,.014)),(0,1.125,1.65));[cyl(.012,.012,.62,wood((.16,.07,.03),(.07,.03,.014)),(x,1.135,1.33)) for x in(-.37,.37)];area((-1.2,-.7,2.3),(0,1.1,1.4),.5,30,(1,.78,.50));area((1.4,.2,1.9),(0,1.1,1.4),.5,14,(.48,.64,1));c=cam((0,-1,1.4),(0,.3,1.1),40,1.5,3);D=2.4;T_=(.20,.62,1.05)
    def up(t):
        for i,e in enumerate(S_): q=cl((t-T_[i])/.26) if i<3 else 0;e.rotation_euler=(rad(-172*sm(q)),0,0);e.location.y=1.10+.004*i;e.hide_render=q>=1;[setattr(k,'hide_render',q>=1) for k in e.children]
        u=t/D;shotcam(c,(lr(.20,-.05,u),lr(-1.15,-.90,u),1.46),(0,1.1,1.38),t,40,(0,1.1,1.40),.5+1.6*math.exp(-abs(t-1.33)*9),lr(2,-1,u),230)
    return up,D
# ---- 15  an old roman habit
def N1():
    world((.40,.44,.52),.20);box(3,2,.05,wood((.24,.12,.055),(.12,.055,.025),1,.32),(0,0,-.025),bev=0);box(6,.1,3,paint((.20,.26,.28)),(0,1.35,.9),bev=0);f=sign('jan',(('JANUARY',112,(250,240,225)),),620,170,(168,24,20));g=sign('one',(('1',470),),620,560,(240,236,226),(34,32,36));cal=par([box(.235,.05,.30,plain((.80,.78,.72),.7),(0,.026,.15),bev=.004),pic(.232,.064,f,(0,-.0008,.265)),pic(.232,.21,g,(0,-.0008,.125)),*[cyl(.006,.006,.03,plain((.5,.5,.52),.25,1),(x,.02,.305),n=16) for x in(-.06,.06)]],empty((-.145,.02,0),(0,0,14)));hm=helmet();hm.location=(.175,.10,.155);hm.rotation_euler=(rad(-4),0,rad(-28));cyl(.085,.11,.09,marble((.62,.59,.53),(.4,.37,.33),9),(.175,.12,.045));a_=Image.open(sign('dec',(('DECEMBER',100,(250,240,225)),),620,170,(168,24,20)));b_=Image.open(sign('thirty1',(('31',420),),620,560,(240,236,226),(34,32,36)));q_=Image.new('RGB',(620,735),(240,236,226));q_.paste(b_,(0,172));q_.paste(a_,(0,0));q_.save(MY+'ny_dec31.png');pg=pic(.233,.276,MY+'ny_dec31.png',(0,0,0));pg.parent=cal;area((-.9,-.9,1.3),(0,0,.15),.5,16,(1,.88,.70));area((.9,.5,.9),(0,0,.15),.4,12,(.58,.76,1));c=cam((0,-1,1.4),(0,.3,1.1),40,.8,2.8);D=2.9;[cal.children]
    def up(t):
        q=cl((t-.45)/.75);e=q*q;pg.location=(lr(0,-.25,e),-.0035-.35*e,.159+.10*math.sin(math.pi*q*.8)-.25*e);pg.rotation_euler=(rad(90-70*e),rad(-50*e),rad(30*e));pg.hide_render=q>=1;u=t/D;shotcam(c,(lr(-.14,.06,u),lr(-1.36,-1.22,u),lr(.36,.40,u)),(lr(-.05,.01,sm(u)),.03,.115),t,40,V((-.14,-.01,.15)).lerp(V((.17,-.03,.16)),sm((t-1.5)/.5)),.4,lr(-2,1,u),231)
    return up,D
# ---- 16  start again
def clockface(t_): pass
def O1():  # one minute to midnight
    nightsky();skyline(40,13,7,1.2);e=empty((0,0,3.2));st=marble((.48,.45,.40),(.32,.30,.27),2);P=[box(3.3,2.4,9,st,(0,1.45,-1.5),bev=.05),box(3.7,2.8,.35,st,(0,1.45,1.95),bev=.04),box(3.7,2.8,.25,st,(0,1.45,-1.75),bev=.04),cyl(.0,2.5,.01,st,(0,1.4,3)) if 0 else ball(.01,st),lathe([(1.42,0),(1.55,.02),(1.55,.14),(1.40,.16)],GOLD(),n=96)];P[-1].rotation_euler=(rad(90),0,0);P[-1].location=(0,.26,0);fc=sign('clk',((' ',20),),1024,1024,(246,236,208));im=Image.new('RGB',(1024,1024),(120,112,98));d=ImageDraw.Draw(im);d.ellipse((4,4,1020,1020),fill=(246,236,208));ft=ImageFont.truetype(TX_+'DejaVuSerif-Bold.ttf',88)
    for i,s in enumerate(('XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI')): a=rad(i*30);d.text((512+385*math.sin(a),512-385*math.cos(a)),s,font=ft,fill=(28,26,30),anchor='mm')
    for i in range(60): a=rad(i*6);d.line([(512+q*math.sin(a),512-q*math.cos(a)) for q in((462 if i%5 else 448),482)],fill=(28,26,30),width=5 if i%5 else 12)
    im.save(fc);P.append(pic(2.9,2.9,fc,(0,.20,0),em=.85));k=plain((.02,.02,.024),.4);H=par([box(.10,.03,.85,k,(0,0,.34),bev=.01)],empty((0,.13,0)));M_=par([box(.065,.03,1.25,k,(0,0,.50),bev=.01)],empty((0,.09,0)));cc=cyl(.09,.09,.10,GOLD(),(0,.10,0),(90,0,0));par(P+[H,M_,cc],e);F=[Fire((-9,26,13),1.62,10,'g',seed=11,light=4e4),Fire((9,26,15),1.78,10,'r',seed=12,light=4e4),Fire((3,28,18),2.0,9,'b',seed=13,light=4e4)];area((-3,-4,2),(0,0,3),1.4,190,(1,.72,.42));area((3,-2,6),(0,0,3),1.2,130,(.42,.58,1));c=cam((0,-1,1.4),(0,.3,1.1),40,6,8);D=2.35
    def up(t): q=sm((t-1.20)/.16);m=-6+6*q;b=.8*math.sin(t*60)*math.exp(-max(0,t-1.34)*14)*(t>1.34);M_.rotation_euler=(0,rad(m+b),0);H.rotation_euler=(0,rad(m/12),0);[f(t) for f in F];u=t/D;shotcam(c,(lr(-1.4,-.5,u),lr(-5.2,-6.6,u),lr(1.9,2.1,u)),(0,0,lr(3.25,3.0,u)),t,48,None,.8+2*math.exp(-abs(t-1.36)*9),lr(-4,1,u),232)
    return up,D
def O2():  # friends, a new start
    nightsky();skyline(46,15,2);P=packed(-8,8,1.8,18,.70,1);C=Crowd(P,np.random.default_rng(2).normal(0,.3,len(P)),6,(p_cheer,p_stand),hair=5000);w=(np.random.default_rng(3).random(len(P))<.35).astype(int);G_=hero('guy',-.20,0,-12);W=hero('woman',.30,.06,18);party(G_);party(W,(.10,.30,.70));cf=confetti(260,(-2,2),(-1.6,4),(0,4),6);F=[Fire((-8,40,30),-.3,13,'r',seed=21,light=9e4),Fire((7,42,33),.5,14,'g',seed=22,light=9e4),Fire((-2,40,38),1.2,12,'t',seed=23,light=9e4)];area((-1.8,-2.4,2.6),(0,0,1.5),.9,72,(1,.78,.50));area((2.2,1.5,2.6),(0,0,1.5),.8,80,(.45,.60,1));area((0,-9,7),(0,8,1),5,900,(1,.72,.45));c=cam((0,-1,1.4),(0,.3,1.1),40,1.5,2.8);D=2.25
    def up(t):
        cf(t);[f(t) for f in F];C(w,.05*np.abs(np.sin(t*6+np.arange(len(P)))))
        for h,s,o in((G_,1,W),(W,-1,G_)):
            i=s<0;h.reset();h.stand();h.spine(0,s*3+1.5*math.sin(t*5+i),s*6);h.head(-3,s*5,s*(16+8*math.sin(t*2)));h.look(0,s*8);h.expr({'grin':1},mouth_open=.22+.12*math.sin(t*5+i),eye_closure=blink(t,.5+.5*i,1.7));sd='R' if s>0 else 'L';q=V(h.rig.location)+V((-s*.26,-.10,1.86+.05*math.sin(t*7+i)));hold(h,sd,q,pole=(-s,.4,-.4),fingers=(-s*.1,-.1,1),palm=(s*.3,-1,0));h.curl(sd,80,50);h.apply()
        u=t/D;shotcam(c,(lr(-.18,.14,u),lr(-2.75,-2.35,u),1.62),(.05,.1,lr(1.62,1.66,u)),t,50,face_at(G_),1.0,lr(2,-1,u),233)
    return up,D
def P1():  # happy new year
    nightsky();skyline(58,19,3,1.3,(14,34));P=packed(-13,13,-4,36,.78,2);n=len(P);r=np.random.default_rng(3);C=Crowd(P,math.pi+r.normal(0,.15,n),6,(p_cheer,p_stand),hair=4000);w=(r.random(n)<.25).astype(int);ph=r.random(n);S_=[((-10,50,34),-.35,15,'g'),((9,52,42),.05,17,'r'),((0,48,50),.45,18,'w'),((-13,50,46),.85,15,'b'),((12,50,30),1.15,14,'v'),((-3,48,34),1.5,15,'t'),((6,50,50),1.85,17,'g'),((-9,50,52),2.2,15,'r')];F=[Fire(p,t0,R,k,300,seed=31+i,light=1.4e5) for i,(p,t0,R,k) in enumerate(S_)];area((0,-10,8),(0,4,1),6,900,(1,.66,.40));cf=confetti(400,(-5,5),(-6,10),(0,8),9);c=cam((0,-1,1.4),(0,.3,1.1),40,5,8);D=3.3
    def up(t): cf(t);[f(t) for f in F];C(w,.06*np.abs(np.sin((t*1.9+ph*.5)*math.pi))*(w==0));u=sm(t/D);shotcam(c,(lr(.6,-.2,u),lr(-8.2,-12.0,u),lr(2.3,5.0,u)),(0,40,lr(22,23,u)),t,lr(58,62,u),None,.8,lr(-2,0,u),234)
    return up,D
FN={k:v for k,v in globals().items() if re.fullmatch(r'[A-P][12]?',k) and callable(v)}
SPEED=1
CUTS=[('A',0.0,0),('B1',2.875,0),('B2',5.875,0),('C1',9.083,0),('C2',11.542,0),('D1',13.792,0),('E1',16.875,0),('E2',18.875,0),('F1',19.958,0),('F2',21.792,0),('G1',22.833,0),('H1',25.542,0),('H2',27.792,0),('I1',29.958,0),('I2',32.667,0),('J1',34.917,0),('J2',37.208,0),('K1',40.708,0),('K2',45.25,0),('L1',48.0,0),('L2',51.708,0),('M1',56.333,0),('M2',59.125,0),('N1',61.5,0),('O1',64.375,0),('O2',66.667,0),('P1',68.875,0)]

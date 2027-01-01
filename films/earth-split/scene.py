"""blender -b -P scene.py -- --frames 0:1068:1 --scale 100 --spp 16 --assets hi --out out/exr"""
import bpy, sys, os, math, argparse, numpy as np, time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import common as K
ap=argparse.ArgumentParser(); ap.add_argument('--frames',default='0:1068:1');ap.add_argument('--scale',type=int,default=100);ap.add_argument('--spp',type=int,default=16)
ap.add_argument('--assets',default='hi');ap.add_argument('--out',default='out/exr');ap.add_argument('--threads',type=int,default=4)
A=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
os.makedirs(os.path.join(HERE,A.out),exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.shading_system=True; c.samples=A.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.adaptive_min_samples=max(4,A.spp//2)
c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
c.max_bounces=0; c.diffuse_bounces=0; c.glossy_bounces=0; c.transparent_max_bounces=8; c.transmission_bounces=0; c.volume_bounces=0; c.caustics_reflective=False; c.caustics_refractive=False
c.sample_clamp_indirect=4; c.use_light_tree=False; c.blur_glossy=1.
R=S.render; R.resolution_x,R.resolution_y=1080,1920; R.resolution_percentage=A.scale; R.film_transparent=True; R.use_persistent_data=True; R.threads_mode='FIXED'; R.threads=A.threads
R.use_motion_blur=False; R.fps=K.FPS
R.image_settings.media_type='MULTI_LAYER_IMAGE' if hasattr(R.image_settings,'media_type') else R.image_settings.media_type
R.image_settings.file_format='OPEN_EXR_MULTILAYER'; R.image_settings.color_depth='16'; R.image_settings.exr_codec='DWAA'
S.view_layers[0].use_pass_z=True
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.02,.035,.07,1);W.node_tree.nodes['Background'].inputs[1].default_value=.22
def mesh(name,v,f,smooth=True):
    m=bpy.data.meshes.new(name);m.vertices.add(len(v));m.vertices.foreach_set('co',np.ascontiguousarray(v,np.float32).ravel())
    n=len(f);m.loops.add(4*n);m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,np.int32).ravel());m.polygons.add(n);m.polygons.foreach_set('loop_start',np.arange(0,4*n,4,dtype=np.int32))
    m.update(calc_edges=True); m.shade_smooth() if smooth else None; return m
LIVE={}   # script nodes whose inputs change per frame (cheaper than object attributes: no geometry re-sync)
def osl(name,file,params,attrs=()):
    M=bpy.data.materials.new(name);M.use_nodes=True;nt=M.node_tree;nt.nodes.clear();s=nt.nodes.new('ShaderNodeScript');s.mode='EXTERNAL';s.filepath=os.path.join(HERE,'osl',file);s.update()
    if not s.outputs: raise SystemExit('OSL failed: '+file)
    for k,v in params.items(): s.inputs[k].default_value=v
    LIVE.setdefault(name,s)
    for k in attrs: a=nt.nodes.new('ShaderNodeAttribute');a.attribute_type='OBJECT' if k!='heat' else 'INSTANCER';a.attribute_name=k;nt.links.new(a.outputs['Fac'],s.inputs[k])
    o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(s.outputs[0],o.inputs[0]);M.cycles.emission_sampling='NONE'
    if hasattr(M,'cycles') and hasattr(M.cycles,'use_transparent_shadow'): M.cycles.use_transparent_shadow=False
    return M
def obj(name,m,mat=None):
    o=bpy.data.objects.new(name,m);S.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
def mat4(o,m): from mathutils import Matrix; o.matrix_world=Matrix([list(map(float,r)) for r in m])
g=np.load(f'{HERE}/out/geo{"_lo" if A.assets=="lo" else ""}.npz'); M3=K.S2E; tex=HERE+'/tex/'
# maps live in Earth coordinates; dot(rowi, d) with d in the split frame gives the Earth coordinate
planet=osl('planet','planet.osl',dict(dir=tex,crk=f'{tex}cracks_{A.assets}.exr',r0=tuple(M3[0]),r1=tuple(M3[1]),r2=tuple(M3[2]),sun=tuple(K.SUN)))
core=osl('core','core.osl',dict(dir=tex))
half=[]
for i,(nm,sg) in enumerate((('A',1),('B',-1))):
    sh=obj('shell'+nm,mesh('shell'+nm,g['shell_v'+nm],g['shell_f'+nm]),planet); fc=obj('face'+nm,mesh('face'+nm,g['face_v'],g['face_f'+nm]),core)
    at=osl('atmo'+nm,'atmo.osl',dict(side=float(sg),sun=tuple(K.SUN)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256,ring_count=128,radius=1);ao=bpy.context.object;ao.data.shade_smooth();ao.data.materials.append(at)
    ao.visible_shadow=False;ao.visible_diffuse=False;ao.visible_glossy=False
    # unit sphere; the shell's radius (1.05) lives in the object matrix and in atmo.osl
    half.append((sh,fc,ao))
sun=bpy.data.lights.new('sun','SUN');sun.energy=4.6;sun.angle=math.radians(.5);sun.color=(1,.965,.91);so=obj('sun',sun)
from mathutils import Vector
so.rotation_euler=Vector(K.SUN).to_track_quat('Z','Y').to_euler()
glow=bpy.data.lights.new('glow','POINT');glow.color=(1,.42,.12);glow.shadow_soft_size=.16;go=obj('glow',glow)
glow2=bpy.data.lights.new('glow2','POINT');glow2.color=(1,.30,.07);glow2.shadow_soft_size=.3;go2=obj('glow2',glow2)
bpy.ops.mesh.primitive_uv_sphere_add(segments=192,ring_count=96,radius=1);moon=bpy.context.object;moon.data.shade_smooth();moon.data.materials.append(osl('moon','moon.osl',dict(f=tex+'moon.tif')))
# ---- debris: closed-form trajectories, instanced rocks
rng=np.random.default_rng(7); rocks=bpy.data.collections.new('rocks'); rockm=osl('rock','rock.osl',{},('heat',))
from mathutils import noise as mn
DIRS=[Vector(rng.normal(size=3)).normalized() for _ in range(26)]
for k in range(9):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4 if A.assets=='lo' else 5,radius=1);o=bpy.context.object;sc=rng.uniform(.55,1.2,3)
    for v in o.data.vertices:
        p=v.co*1.15+Vector((k*7.3,0,0)); q=v.co.normalized()
        cut=min([1.]+[(.62+.10*((k*j)%4))/max(1e-3,q.dot(d)) for j,d in enumerate(DIRS)])     # facets
        v.co=q*cut*(1+.16*mn.noise(p*1.3)+.07*mn.noise(p*3.7)+.03*mn.noise(p*9))
        v.co=Vector((v.co.x*sc[0],v.co.y*sc[1],v.co.z*sc[2]))
    o.data.shade_smooth();o.data.materials.append(rockm);S.collection.objects.unlink(o);rocks.objects.link(o)
ND=2600; th=rng.uniform(0,2*np.pi,ND); r0=np.where(rng.random(ND)<.62,rng.uniform(.90,1.01,ND),rng.uniform(.30,.92,ND)); size=np.clip(.0032*rng.pareto(1.55,ND)+.0022,0,.036)
size=np.where(r0<.8,np.minimum(size,.016),size)
p0=np.stack([r0*np.cos(th),r0*np.sin(th),rng.normal(0,.02,ND)],1); er=np.stack([np.cos(th),np.sin(th),np.zeros(ND)],1)
vel=er*(rng.gamma(2.0,.085,ND)*(1.1-.5*(size/.036)))[:,None]+np.stack([rng.normal(0,.03,ND),rng.normal(0,.03,ND),rng.normal(0,.085,ND)],1); axis=rng.normal(size=(ND,3));spinr=rng.normal(0,.9,ND)/(1+size*60);rot0=rng.uniform(0,6.28,(ND,3))
heat0=np.clip(rng.uniform(.25,1.1,ND)+.5*(r0<.9),0,1.4)
def deb(t):
    tau=max(0.,t-19.); d=1.05*(1-math.exp(-tau*1.5))+.16*tau             # burst, then coast
    return p0+vel*d*2.1+np.array([0,0,0])
pm=bpy.data.meshes.new('pts');pm.vertices.add(ND);po=obj('debris',pm)
for n,ty in (('rot','FLOAT_VECTOR'),('sz','FLOAT'),('heat','FLOAT')): pm.attributes.new(n,ty,'POINT')
ng=bpy.data.node_groups.new('gn','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
N=ng.nodes;L=ng.links;gi=N.new('NodeGroupInput');gout=N.new('NodeGroupOutput');iop=N.new('GeometryNodeInstanceOnPoints');ci=N.new('GeometryNodeCollectionInfo');ci.inputs[0].default_value=rocks;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
def na(n,ty): a=N.new('GeometryNodeInputNamedAttribute');a.data_type=ty;a.inputs[0].default_value=n;return a.outputs[0]
e2r=N.new('FunctionNodeEulerToRotation');L.new(na('rot','FLOAT_VECTOR'),e2r.inputs[0])
L.new(gi.outputs[0],iop.inputs['Points']);L.new(ci.outputs[0],iop.inputs['Instance']);iop.inputs['Pick Instance'].default_value=True;L.new(e2r.outputs[0],iop.inputs['Rotation']);L.new(na('sz','FLOAT'),iop.inputs['Scale']);L.new(iop.outputs[0],gout.inputs[0])
po.modifiers.new('gn','NODES').node_group=ng
cam=bpy.data.cameras.new('cam');cam.sensor_fit='VERTICAL';cam.clip_start=.002;cam.clip_end=200;co=obj('cam',cam);S.camera=co
def setup(t):
    H=K.halves(t)
    for (sh,fc,ao),h in zip(half,H):
        mat4(sh,h);mat4(fc,h)
        fc.hide_render=t<18.95
        a=h.copy();a[:3,:3]*=1.05;mat4(ao,a)
    live=dict(planet=dict(T=K.crackT(t),tim=t),core=dict(melt=.35+.75*K.ss(19.5,26,t),tim=t))
    for x in 'AB': live['atmo'+x]=dict(cut=float(t>=19),dens=1. if t<19 else 1-.35*K.ss(19,24,t))
    for n,d in live.items():
        for k,v in d.items():
            i=LIVE[n].inputs[k]
            if abs(i.default_value-v)>1e-7: i.default_value=float(v)
    half[1][2].hide_render=t<19. or 24.6<t<35.2; half[0][2].hide_render=24.6<t<35.2      # shells are out of view inside the gap
    w=K.W(t);gp=K.gap(t);go.location=w@np.array([.02 if t<30 else .0,0,-gp*.5+.10*min(1,gp*3)-.02 if gp>.3 else 0.]);glow.energy=0 if gp<=0 else 7*min(1,gp*2.2)*(1+1.8*math.exp(-(t-19)*2.2))
    go2.location=w@np.array([.72,.1,0]);glow2.energy=0 if gp<=0 else 3*min(1,gp*2.2)
    # the moon: true relative size, placed for the frame
    mp=np.array([1.75,9.5,2.9]) if t<12.1 else np.array([-3.4,14,4.6]);
    if t<5.2: mp=np.array([0,0,-60.])
    a=np.eye(4);a[:3,:3]=K.rot([0,0,1],2.2)*.273;a[:3,3]=mp;mat4(moon,a);moon.hide_render=t<5.2 or 12.1<=t<19 or 24<t<35.2
    po.hide_render=t<19.
    if t>=19:
        tau=t-19;P=deb(t);pm.vertices.foreach_set('co',P.astype(np.float32).ravel());pm.attributes['rot'].data.foreach_set('vector',(rot0+axis*(spinr*tau)[:,None]*.6).astype(np.float32).ravel())
        cm,_=K.camera(t); cl=np.linalg.inv(np.block([[w,np.zeros((3,1))],[np.zeros((1,3)),np.ones((1,1))]]))@cm[:,3]; dc=np.linalg.norm(P-cl[:3],axis=1)
        inside=(np.hypot(P[:,0],P[:,1])<1.02)&(np.abs(P[:,2])>gp/2-.03)
        s=size*np.clip((dc-size*2.2)/.10,0,1)*np.where(inside,0,1)*min(1,tau*6); pm.attributes['sz'].data.foreach_set('value',s.astype(np.float32));pm.attributes['heat'].data.foreach_set('value',(heat0*np.exp(-tau*.075)).astype(np.float32));pm.update();mat4(po,np.block([[w,np.zeros((3,1))],[np.zeros((1,3)),np.ones((1,1))]]))
    m,f=K.camera(t);mat4(co,m);cam.angle=math.radians(f)
a,b,st=(list(map(int,A.frames.split(':')))+[1])[:3] if ':' in A.frames else (0,0,1)
fr=range(a,b,st) if ':' in A.frames else list(map(int,A.frames.split(',')))
for f in fr:
    p=os.path.join(HERE,A.out,f'f{f:04d}.exr')
    if os.path.exists(p): continue
    t0=time.time();c.seed=f;S.frame_set(f);setup(f/K.FPS);R.filepath=p[:-4]+'.part.exr';bpy.ops.render.render(write_still=True);os.replace(R.filepath,p);print(f'FRAME {f} {time.time()-t0:.1f}s',flush=True)

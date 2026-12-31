"""Mix: narration, ducked score, sound effects on the shared timeline -> out/mix.wav (48 kHz stereo).
mix.py also writes out/stem_voice.wav for the speech check."""
import os,subprocess,sys
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../core/audio'))
import sfx
from timeline import SEG,TEMPO
SR=48000;DUR=44.5;N=int(DUR*SR);T=np.arange(N)/SR
def ld(f,af='anull'): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'audio/{f}.mp3','-af',af,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(np.float64)
def filt(x,f,kind): return sosfiltfilt(butter(2,f,kind,fs=SR,output='sos'),x,axis=0)
def env(*p): a=np.array(p,float);return np.interp(T,a[:,0],a[:,1])          # (time, gain) breakpoints
def place(b,x,at,g=1.,fi=.01,fo=.05):
    x=x.copy() if x.ndim==2 else np.stack([x,x],1);i=int(at*SR);x=x[:max(0,N-i)];a,c=int(fi*SR),int(fo*SR);x[:a]*=np.linspace(0,1,a)[:,None];x[-c:]*=np.linspace(1,0,c)[:,None];b[i:i+len(x)]+=x*g
def rs(x): return np.interp(np.arange(0,len(x),sfx.SR/SR),np.arange(len(x)),x) if sfx.SR!=SR else x
def boom(d,f0,f1,tau):
    t=np.arange(int(d*SR))/SR;f=f1+(f0-f1)*np.exp(-t/.12);return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/tau)*(1-np.exp(-t/.004))
v=ld('voice',f'atempo={TEMPO}');SEG=[(a/TEMPO,b/TEMPO,f) for a,b,f in SEG];V=np.zeros((N,2))
for a,b,at in SEG: place(V,v[int(max(0,a-.02)*SR):int((b+.12)*SR)],at-(.02 if a>=.02 else 0),1.,.012,.06)
V=filt(V,75,'high');V*=.155/np.sqrt(np.mean(V[np.abs(V).max(1)>.02]**2))
e=np.abs(V).max(1);e=sosfilt(butter(1,3.2,'low',fs=SR,output='sos'),(e>.012).astype(float));e=np.clip(np.roll(e,-int(.10*SR))*1.25,0,1)   # voice activity, 0.1 s look-ahead
M=np.zeros((N,2));place(M,ld('music')[int(.85*SR):],0,1.,.02,.4)               # the score's own hit lands just after the fracture
M=filt(M,28,'high');M*=1.45*(1-.70*e)[:,None]*env((0,1.5),(6,1.25),(10,1),(18.25,1),(18.6,.06),(18.98,.0),(19.0,1.2),(21,.8),(22,.64),(30.5,.64),(31.2,.52),(35.0,.55),(35.25,1),(40,1.25),(44.5,1.4))[:,None]
F=np.zeros((N,2))
place(F,ld('sfx_cracks'),11.7,1.,.4,.5);F*=env((0,0),(11.7,.9),(15.4,1.15),(18.2,1.0),(18.55,.05),(18.9,0),(19,0),(44.5,0))[:,None]
s=np.zeros((N,2));place(s,filt(ld('sfx_steam'),250,'high'),15.2,.34,.6,.3);s*=env((0,1),(17.8,1),(18.5,.05),(18.95,0),(44.5,0))[:,None];F+=s
fr=ld('sfx_fracture');place(F,fr*np.interp(np.arange(len(fr))/SR,[0,1.8,3,15],[1,1,.35,.25])[:,None],18.985,.95,.002,1.);place(F,boom(3.,95,31,1.0),19.0,.62)
l=np.zeros((N,2));place(l,ld('sfx_lava'),19.6,1.,1.,.5);F+=l*(env((0,0),(19.6,0),(22,.10),(27,.13),(33.5,.15),(35.0,.18),(35.2,.45),(35.4,.10),(44.0,.03),(44.5,0)))[:,None]
d=ld('sfx_debris')
for at,g,p in ((21.9,.5,-.5),(24.0,.7,.6),(27.0,.45,-.6),(31.6,.2,.4)): place(F,d*np.array([1-max(p,0)*.7,1+min(p,0)*.7]),at,g,.1,.3)
for at,D,g in ((4.45,1.5,.16),(11.45,1.3,.18),(15.0,.9,.15),(34.55,1.2,.13)): place(F,filt(rs(sfx.norm(sfx.whoosh(D))),1800,'low'),at,g,.05,.2)
place(F,boom(2.6,70,30,1.1),35.2,.42);place(F,boom(1.6,62,27,.55),43.36,.5,.004,.15);place(F,boom(2.,60,34,.9),1.52,.22)
F*=(1-.50*e*env((0,1),(18.9,1),(19,0),(20.5,0),(21.2,1),(44.5,1)))[:,None];X=V+M+F;X=np.tanh(X*.9)/.9
X[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None]
os.makedirs('out',exist_ok=True);p=np.abs(X).max();sf.write('out/mix.wav',X*min(1,.95/p),SR,subtype='PCM_24');sf.write('out/stem_voice.wav',V,SR)
mid=lambda x:sosfilt(butter(2,[300,4000],'band',fs=SR,output='sos'),x,axis=0)
Vm,Bm=mid(V),mid(M+F)
def db(x,a,b): return 20*np.log10(np.sqrt(np.mean(x[int(a*SR):int(b*SR)]**2))+1e-6)
print('peak %.2f'%p)
for a,b,at in SEG: z=at+b-a;print('%.1f-%.1f voice over bed %.1f dB, in the 300-4000 Hz speech band %.1f dB'%(at,z,db(V,at,z)-db(M+F,at,z),db(Vm,at,z)-db(Bm,at,z)))
for a in range(0,44): print('%d:%.0f'%(a,db(X,a,a+1)),end=' ')
print('| hush %.0f'%db(X,18.7,18.97),'hit %.0f'%db(X,19,19.5))

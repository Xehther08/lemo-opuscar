"""Checks on the finished film: format, length, loudness, black / frozen / broken frames, where the cuts fall. Writes out/sheet_*.jpg (2 frames per second)."""
import json,re,subprocess,sys
import cv2,numpy as np
f=sys.argv[1];ok=True
def t(n,c,i=''):
    global ok;ok&=bool(c);print('PASS' if c else 'FAIL',n,i)
p=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',f],capture_output=True,text=True).stdout);v=[s for s in p['streams'] if s['codec_type']=='video'][0];a=[s for s in p['streams'] if s['codec_type']=='audio'][0]
t('1080x1920 24 fps h264 yuv420p',(v['width'],v['height'],v['r_frame_rate'],v['codec_name'],v['pix_fmt'])==(1080,1920,'24/1','h264','yuv420p'),v['pix_fmt'])
t('length 35-45 s, audio = picture',35<=float(v['duration'])<=45 and abs(float(v['duration'])-float(a['duration']))<.06,f"{v['duration']} / {a['duration']}")
e=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128=peak=true','-vn','-f','null','-'],capture_output=True,text=True).stderr;I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]);P=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',e)[-1])
t('loudness -14 +-1 LUFS, peak <= -1 dBTP',abs(I+14)<=1 and P<=-1,f'{I} LUFS {P} dBTP')
c=cv2.VideoCapture(f);S=[];M=[];D=[];prev=None;n=0
while True:
    r,x=c.read()
    if not r: break
    s=cv2.resize(x,(270,480),interpolation=cv2.INTER_AREA);M.append(s.mean());D.append(0 if prev is None else np.abs(s.astype(int)-prev).mean());prev=s.astype(int);n+=1
    if (n-1)%12==0: S.append(s)
M,D=np.array(M),np.array(D);t('1068 frames',n==1068,n)
t('no black frames inside the film',M[12:1052].min()>3,'darkest %.1f at f%d'%(M[12:1052].min(),12+M[12:1052].argmin()));t('no frozen frames',D[2:1060].min()>.15,'least motion %.2f at f%d'%(D[2:1060].min(),2+D[2:1060].argmin()))
med=np.array([np.median(D[max(0,i-6):i+7]) for i in range(n)]);J=[i for i in range(2,n-2) if D[i]>4*med[i]+3];print('jumps at',[(i,round(i/24,2),round(float(D[i]),1)) for i in J])
for k in range(0,len(S),30):
    q=S[k:k+30]+[np.zeros_like(S[0])]*(30-len(S[k:k+30]));cv2.imwrite(f'out/sheet_{k//30}.jpg',np.vstack([np.hstack(q[i:i+10]) for i in(0,10,20)]),[1,88])
import os
if os.path.exists('out/film/p0960.png'):                 # levels: a second full->limited range conversion lifts the blacks to about 17
    c=cv2.VideoCapture(f);c.set(cv2.CAP_PROP_POS_FRAMES,960);b=c.read()[1].astype(float);a=cv2.imread('out/film/p0960.png').astype(float);t('levels match the rendered frame',abs(np.percentile(a,5)-np.percentile(b,5))<4 and abs(a.mean()-b.mean())<3,'mean %.1f / %.1f'%(a.mean(),b.mean()))
sys.exit(0 if ok else 1)

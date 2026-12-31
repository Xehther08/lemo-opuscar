"""Transcribe the audio of the finished mix and compare word times with the burned subtitles."""
import difflib,json,os,re,subprocess,sys
from timeline import cues
a=sys.argv[1] if len(sys.argv)>1 else 'out/mix.wav'
subprocess.run(['ffmpeg','-v','error','-y','-i',a,'-vn','-ac','1','-b:a','128k','out/asr.mp3'],check=True)
key=['-H','xi-api-key: '+os.environ.get('ELEVENLABS_API_KEY','x'*32)]
R=json.loads(subprocess.run(['curl','-sS','--max-time','90','https://api.elevenlabs.io/v1/speech-to-text',*key,'--form-string','model_id=scribe_v1','--form-string','language_code=en','--form-string','tag_audio_events=false','-F','file=@out/asr.mp3'],capture_output=True,text=True,check=True).stdout)
if 'words' not in R: sys.exit(json.dumps(R)[:400])
n=lambda s:re.sub(r"[^a-z']",'',s.lower())
h=[(n(w['text']),w['start'],w['end']) for w in R['words'] if w['type']=='word' and n(w['text'])];print(' '.join(x[0] for x in h))
C=[[.40,3.0,'What if Earth split in half?']]+cues();ref=[(n(x),i) for i,c in enumerate(C) for x in re.split(r'[\s\u2026]+',c[2]) if n(x)]
sm=difflib.SequenceMatcher(None,[r[0] for r in ref],[x[0] for x in h],autojunk=False);print('word match %.1f%%'%(100*sm.ratio()))
hit={i+k:j+k for i,j,l in sm.get_matching_blocks() for k in range(l)}
for i,c in enumerate(C):
    m=[h[hit[k]] for k,r in enumerate(ref) if r[1]==i and k in hit]
    if m: print('%5.2f-%5.2f heard %5.2f-%5.2f  lead %+.2f tail %+.2f  %s'%(c[0],c[1],m[0][1],m[-1][2],m[0][1]-c[0],c[1]-m[-1][2],c[2].replace('\n',' ')))

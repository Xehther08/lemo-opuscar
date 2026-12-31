"""Voice placement, subtitles and on-screen type cues. Voice times are positions inside audio/voice.mp3."""
SEG=[(0.0,2.75,.45),(3.04,11.75,3.55),(11.88,14.72,12.30),(14.74,18.1,15.25),(19.95,26.45,21.30),(26.58,29.71,27.85),(29.715,34.0,31.05),(34.88,42.16,36.0)]   # voice from, to -> film start
def film(v):
    for a,b,f in SEG:
        if a<=v<=b: return f+v-a
    raise ValueError(v)
SUBS=[("Nothing we know of could do it.",3.12,4.76),("Gravity holds this planet together.",5.04,7.08),("Tearing it apart would take\nthree full days",7.28,9.6),("of the Sun's entire output.",9.64,11.6),
("But imagine\u2026 the crust gives way.",11.92,14.6),("Oceans pour into the cracks,\nand flash to steam.",14.8,17.84),("Inside, the mantle\nis mostly solid rock.",20.0,22.88),("But with the pressure suddenly gone,\nit begins to melt.",23.04,26.28),
("Deeper: an outer core\nof liquid iron.",26.64,29.68),("And at the centre, a solid ball,",29.72,31.92),("as hot as the surface of the Sun.",32.0,33.87),("But the halves can't escape each other.",34.92,36.84),
("Within about an hour,\ngravity pulls them back\u2026",37.04,40.08),("and Earth collides with itself.",40.16,42.14)]
def cues():
    c=[[film(a),film(b),s] for s,a,b in SUBS]
    for i,x in enumerate(c):
        lim=c[i+1][0]-.04 if i+1<len(c) else 44.3
        x[0]-=.05; x[1]=min(lim,max(x[1]+.6,x[0]+1.8))
    return c
if __name__=='__main__':
    f=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t%3600//60,t%60,round(t%1*1000)%1000)
    all_=[[.40,3.0,'What if Earth split in half?']]+cues()
    open('subtitles_en.srt','w').write('\n'.join(f'{i+1}\n{f(a)} --> {f(b)}\n{s}\n' for i,(a,b,s) in enumerate(all_)))
    for a,b,s in all_: print('%.2f-%.2f %.1fs  %s'%(a,b,b-a,s.replace('\n',' / ')))

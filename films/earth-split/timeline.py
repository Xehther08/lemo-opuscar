"""Voice placement, subtitles and on-screen type cues. Voice times are positions inside audio/voice.mp3."""
TEMPO=1.10                                    # the read is sped up a little (pitch kept) to match the reference narrator's pace
SEG=[(0.0,2.14,.45),(3.30,12.66,3.30),(12.84,15.56,12.35),(15.86,19.20,15.25),(20.18,26.98,21.30),(27.30,30.65,27.90),(30.66,35.54,31.00),(36.11,43.76,36.0)]   # voice from, to -> film start
def film(v):
    for a,b,f in SEG:
        if a<=v<=b: return f+(v-a)/TEMPO
    raise ValueError(v)
SUBS=[("Nothing we know of could do it.",3.36,4.88),
("Gravity holds this planet together.",5.28,7.48),
("Tearing it apart would take\nthree full days",7.68,10.48),
("of the Sun's entire output.",10.56,12.60),
("But imagine\u2026 the crust gives way.",12.88,15.44),
("Oceans pour into the cracks,\nand flash to steam.",15.92,19.12),
("Inside, the mantle\nis mostly solid rock.",20.24,23.12),
("But with the pressure suddenly gone,\nit begins to melt.",23.44,26.92),
("Deeper: an outer core\nof liquid iron.",27.36,30.60),
("And at the center, a solid ball,",30.68,32.88),
("as hot as the surface of the Sun.",32.96,35.48),
("But the halves can't escape each other.",36.13,38.32),
("Within about an hour,\ngravity pulls them back\u2026",38.44,41.44),
("and Earth collides with itself.",41.56,43.70)]
def cues():
    c=[[film(a),film(b),s] for s,a,b in SUBS]
    for i,x in enumerate(c):
        lim=c[i+1][0]-.04 if i+1<len(c) else 44.3
        x[0]-=.05; x[1]=min(lim,max(x[1]+.6,x[0]+1.8))
        if x[0]<35.2<x[1]: x[1]=35.7                        # gone before the white-out at the 35.2 s cut clears
    return c
if __name__=='__main__':
    f=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t%3600//60,t%60,round(t%1*1000)%1000)
    all_=[[.40,3.0,'What if Earth split in half?']]+cues()
    open('subtitles_en.srt','w').write('\n'.join(f'{i+1}\n{f(a)} --> {f(b)}\n{s}\n' for i,(a,b,s) in enumerate(all_)))
    for a,b,s in all_: print('%.2f-%.2f %.1fs  %s'%(a,b,b-a,s.replace('\n',' / ')))

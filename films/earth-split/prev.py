import sys,glob,numpy as np,OpenEXR,cv2
def rd(p):
    """linear RGBA, camera depth"""
    ch={n:v.pixels for q in OpenEXR.File(p).parts for n,v in q.channels.items()}
    a=next(v for n,v in ch.items() if 'Combined' in n and v.ndim==3); z=next(v for n,v in ch.items() if 'Combined' not in n and ('Depth' in n or n.endswith('.Z') or n.endswith('.V')))
    return a.astype(np.float32),np.asarray(z,np.float32).squeeze()
def tm(x): x=np.maximum(x,0);x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);return np.clip(x,0,1)**(1/2.2)
if __name__=='__main__':
    ims=[(tm(rd(p)[0][...,:3])*255).astype('u1')[...,::-1] for p in sorted(glob.glob(sys.argv[1]))]
    n=int(sys.argv[3]) if len(sys.argv)>3 else 6; h,w=ims[0].shape[:2]
    while len(ims)%n: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(sys.argv[2],np.vstack([np.hstack(ims[i:i+n]) for i in range(0,len(ims),n)]),[1,88])

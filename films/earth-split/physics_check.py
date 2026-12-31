"""Checks the two numbers the narration relies on (layered Earth, PREM-like densities)."""
import numpy as np
G,Re,Lsun=6.674e-11,6.371e6,3.828e26
def rho(r):  # kg/m3, r in Earth radii
    return np.select([r<.1915,r<.5462,r<.8948,r<.9965,r<=1],[12900,12166-2300*((r-.19)/.36)**1.5,5550-1100*(r-.546)/.349,3600,2800],0.)
N=64; g=(np.arange(N)+.5)/N*2-1; X=np.stack(np.meshgrid(g,g,g,indexing='ij'))
r=np.sqrt((X**2).sum(0)); m=rho(r)*(2/N*Re)**3; print('mass %.3e (real 5.972e24)'%m.sum()); m*=5.972e24/m.sum()
# potential of half A on a padded grid by FFT, then interaction energy and force as half B moves away
A=np.zeros((N*4,N*2,N*2)); A[:N//2,:N,:N]=m[:N//2]
k=lambda n:np.minimum(np.arange(n),n-np.arange(n))*(2/N*Re)
d=np.sqrt(sum(a**2 for a in np.meshgrid(k(4*N),k(2*N),k(2*N),indexing='ij'))); d[0,0,0]=2/N*Re/2.38
phi=np.fft.irfftn(np.fft.rfftn(A)*np.fft.rfftn(-G/d),s=A.shape)
B=m[N//2:]; seps=np.arange(0,2*N); U=np.array([(phi[N//2+s:N//2+s+N//2,:N,:N]*B).sum() for s in seps]); s=seps*2/N*Re
E=-U[0]; print('energy to pull the halves fully apart: %.2e J = %.1f days of total solar output'%(E,E/Lsun/86400))
mu=5.972e24/4
for gap in (.5,1.,2.):
    i=int(gap*N/2); U0=np.interp(gap*Re,s,U); x=np.linspace(0,gap*Re*.9999,4000); v=np.sqrt(np.maximum(2*(U0-np.interp(x,s,U))/mu,1e-9))
    print('gap %.1f R at rest -> fall back in %.0f min, impact %.1f km/s'%(gap,np.trapezoid(1/v,x)/60,v[0]/1e3))

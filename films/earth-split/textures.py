"""Fetch the source maps from their npm packages (pinned) into tex/ and convert them for Cycles."""
import io,json,os,tarfile,urllib.request
import numpy as np
from PIL import Image
SRC={('@sundownreel/mcp-geodata','0.1.0'):{'data/geo/imagery/bluemarble/world.topo.bathy.200407.3x5400x2700.jpg':'day.jpg'},
 ('three-globe','2.45.7'):{'example/clouds/clouds.png':'clouds.png'},
 ('earth-visualization','1.1.0'):{'dist/textures/earth_clouds_4096x2048.jpg':'earth_clouds_4096x2048.jpg','dist/textures/earth_landocean_4050x2025.png':'earth_landocean_4050x2025.png','dist/textures/topography_2048x1024.png':'topography_2048x1024.png'},
 ('globe-threejs','3.0.1'):{'assets/earth-night-4k.jpg':'night4k.jpg'},
 ('satviz','0.5.1'):{'public/textures/2k_moon.jpg':'moon.jpg'}}
os.makedirs('tex',exist_ok=True)
for (p,v),fs in SRC.items():
    if all(os.path.exists('tex/'+o) for o in fs.values()): continue
    u=json.load(urllib.request.urlopen(f'https://registry.npmjs.org/{p}/{v}'))['dist']['tarball']
    with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(u).read())) as z:
        for a,o in fs.items(): open('tex/'+o,'wb').write(z.extractfile('package/'+a).read())
    print(p,v)
c=np.asarray(Image.open('tex/clouds.png').convert('RGBA').resize((4096,2048),Image.LANCZOS)).astype(float)
a=c[...,3]/255*(c[...,:3].mean(-1)/255);b=np.asarray(Image.open('tex/earth_clouds_4096x2048.jpg').convert('L'))/255.
Image.fromarray((np.clip(.55*a+.62*b**1.5,0,1)*255).astype('u1')).save('tex/cloud.tif')
m=np.asarray(Image.open('tex/earth_landocean_4050x2025.png').convert('L'));sea=m[1012,1687]>127       # a mid-Atlantic pixel tells which value is water
Image.fromarray(np.where((m>127)==sea,255,0).astype('u1')).resize((4096,2048),Image.LANCZOS).save('tex/ocean.tif')
for s,d in(('day.jpg','day.tif'),('night4k.jpg','night.tif'),('topography_2048x1024.png','topo.tif'),('moon.jpg','moon.tif')): Image.open('tex/'+s).convert('RGB').save('tex/'+d)

import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import numpy as np, json
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, remove_small_objects, white_tophat, disk, binary_dilation
from skimage.filters import gaussian
from skimage.draw import polygon as poly_fill

# foto original de referencia (no se versiona): ponerla en <proyecto>/ala_foto/foto_referencia.png
im=np.asarray(Image.open(PROYECTO + '/ala_foto/foto_referencia.png').convert('RGB')).astype(float)
x0,y0,x1,y1=480,400,760,1040
c=im[y0:y1,x0:x1]; R,G,B=c[...,0],c[...,1],c[...,2]
V=gaussian(c.max(axis=2),0.8,preserve_range=True)
th=white_tophat(V,disk(6))

# --- contorno del ala: borde exterior detectado + margen interno cerrado a mano (tapado por el cuerpo)
cnt=np.load('contorno.npy')  # (fila, col) nativo
pts=[(p[1],p[0]) for p in cnt]           # (x,y) nativo
# quedarnos con el borde que NO toca el cuerpo: puntos con x>=48 o y>=410 (borde de fuga bajo)
# lado del cuerpo (x<75 entre y=60 y y=412): ahí el ala pasa por encima del abdomen y se ve morada,
# así que ese borde no se puede detectar: se cierra a mano, POR FUERA de la vena del clavo
def bueno(p): x,y=p; return not (x<75 and 60<y<412)
# el contorno de find_contours: buscar tramo continuo bueno más largo
ok=[bueno(p) for p in pts]; n=len(pts)
best=(0,0); i=0
while i<n:
    if ok[i]:
        j=i
        while j<n and ok[j]: j+=1
        if j-i>best[1]-best[0]: best=(i,j)
        i=j
    else: i+=1
borde=pts[best[0]:best[1]]
# margen interno (a mano, siguiendo la vena del clavo junto al cuerpo): de abajo hacia la base
interno=[(50,410),(32,350),(25,290),(23,230),(25,180),(31,140),(42,105),(55,75),(62,58)]
# ordenar: borde debe ir de base(arriba, x~60,y~20) a (50,410)
if np.hypot(borde[0][0]-60,borde[0][1]-20) > np.hypot(borde[-1][0]-60,borde[-1][1]-20): borde=borde[::-1]
contorno=borde+interno[::-1][::-1] if False else borde+interno
# máscara del ala con este contorno
mask=np.zeros(V.shape,bool)
rr,cc=poly_fill([p[1] for p in contorno],[p[0] for p in contorno],V.shape); mask[rr,cc]=True
dentro=ndi.binary_erosion(mask,iterations=3)

m=(th>28)&dentro
cuerpo=(R>G*1.1)&(R>B*0.9)&(R>70); m&=~cuerpo
m=remove_small_objects(m,max_size=40)
sk=skeletonize(m)

# --- grafo
H,W=sk.shape
nb=ndi.convolve(sk.astype(int),np.ones((3,3),int),mode='constant')-1
nb[~sk]=0
nodo=(sk&((nb==1)|(nb>=3)))
# agrupar nodos cercanos
lab,nn=ndi.label(binary_dilation(nodo,disk(2))&sk)
centros={k:np.array(ndi.center_of_mass(lab==k)) for k in range(1,nn+1)}
visit=np.zeros_like(sk)
ofs=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
aristas=[]
for k in range(1,nn+1):
    ys,xs=np.where(lab==k)
    for y,x in zip(ys,xs):
        for dy,dx in ofs:
            yy,xx=y+dy,x+dx
            if 0<=yy<H and 0<=xx<W and sk[yy,xx] and lab[yy,xx]==0 and not visit[yy,xx]:
                camino=[(x,y),(xx,yy)]; visit[yy,xx]=1; cy,cx=yy,xx; fin=None
                while True:
                    sig=None
                    for ddy,ddx in ofs:
                        ny,nx=cy+ddy,cx+ddx
                        if 0<=ny<H and 0<=nx<W and sk[ny,nx]:
                            if lab[ny,nx]>0 and lab[ny,nx]!=0 and (len(camino)>2 or lab[ny,nx]!=k):
                                fin=lab[ny,nx]; camino.append((nx,ny)); break
                            if lab[ny,nx]==0 and not visit[ny,nx]:
                                sig=(ny,nx); break
                    if fin is not None or sig is None: break
                    visit[sig]=1; cy,cx=sig; camino.append((cx,cy))
                aristas.append(dict(a=k,b=fin,pts=camino))
# grados
from collections import Counter
deg=Counter()
for e in aristas:
    deg[e['a']]+=1
    if e['b']: deg[e['b']]+=1
def largo(p): p=np.array(p,float); return float(np.sum(np.hypot(*np.diff(p,axis=0).T))) if len(p)>1 else 0
def fuerza(p): return float(np.mean([th[y,x] for x,y in p]))
limpias=[]
for e in aristas:
    L=largo(e['pts']); f=fuerza(e['pts'])
    colgante = e['b'] is None or deg[e['a']]==1 or deg[e['b']]==1
    if colgante and L<10: continue          # espinitas
    if f<34 and L<40: continue               # tenues y cortas
    e['L']=L; e['f']=f; limpias.append(e)
print(len(aristas),'aristas ->',len(limpias))
json.dump(dict(contorno=[list(map(float,p)) for p in contorno],
               venas=[[list(map(float,q)) for q in e['pts']] for e in limpias],
               fuerza=[e['f'] for e in limpias]),open('red_foto.json','w'))
o=Image.fromarray((c*0.5).astype(np.uint8)).resize((560,1280)); d=ImageDraw.Draw(o)
d.line([(x*2,y*2) for x,y in contorno+[contorno[0]]],fill=(255,220,0),width=2)
for e in limpias:
    col=(255,70,70) if e['f']>45 else (255,170,60)
    d.line([(x*2,y*2) for x,y in e['pts']],fill=col,width=3)
o.save('red.png')

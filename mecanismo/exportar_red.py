import numpy as np, json
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
exec(open('grafo.py').read().split('# --- grafo')[0])   # reutiliza máscara, tophat, contorno
H,W=sk.shape
# re-hacer el grafo guardando centros de nodos
nb=ndi.convolve(sk.astype(int),np.ones((3,3),int),mode='constant')-1; nb[~sk]=0
nodo=(sk&((nb==1)|(nb>=3)))
from skimage.morphology import dilation, disk as dk
lab,nn=ndi.label(dilation(nodo,dk(2))&sk)
cen={k:np.array(ndi.center_of_mass(lab==k))[::-1] for k in range(1,nn+1)}  # (x,y)
visit=np.zeros_like(sk); ofs=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
ar=[]
for k in range(1,nn+1):
    ys,xs=np.where(lab==k)
    for y,x in zip(ys,xs):
        for dy,dx in ofs:
            yy,xx=y+dy,x+dx
            if 0<=yy<H and 0<=xx<W and sk[yy,xx] and lab[yy,xx]==0 and not visit[yy,xx]:
                cam=[(xx,yy)]; visit[yy,xx]=1; cy,cx=yy,xx; fin=None
                while True:
                    sig=None
                    for a,b in ofs:
                        ny,nx=cy+a,cx+b
                        if 0<=ny<H and 0<=nx<W and sk[ny,nx]:
                            if lab[ny,nx]>0 and (len(cam)>2 or lab[ny,nx]!=k): fin=lab[ny,nx]; break
                            if lab[ny,nx]==0 and not visit[ny,nx]: sig=(ny,nx); break
                    if fin is not None or sig is None: break
                    visit[sig]=1; cy,cx=sig; cam.append((cx,cy))
                ar.append(dict(a=k,b=fin,pts=cam))
from collections import Counter
deg=Counter()
for e in ar:
    deg[e['a']]+=1
    if e['b']: deg[e['b']]+=1
dist=ndi.distance_transform_edt(m)
def L(p): p=np.array(p,float); return float(np.sum(np.hypot(*np.diff(p,axis=0).T))) if len(p)>1 else 0
out=[]
for e in ar:
    p=[tuple(map(float,q)) for q in e['pts']]
    f=float(np.mean([th[int(y),int(x)] for x,y in p])); w=float(np.mean([dist[int(y),int(x)] for x,y in p]))*2
    # unir a los centros de sus nodos (cierra los huecos en las uniones)
    if deg[e['a']]>=2: p=[tuple(cen[e['a']])]+p
    if e['b'] and deg[e['b']]>=2: p=p+[tuple(cen[e['b']])]
    colg = e['b'] is None or deg[e['a']]==1 or (e['b'] and deg[e['b']]==1)
    aislada = (deg[e['a']]==1) and (e['b'] is None or deg[e['b']]==1)
    Ln=L(p)
    if colg and Ln<10: continue
    if f<34 and Ln<40: continue
    # tenue y aislada: no toca ninguna otra vena -> es el ala posterior vista por transparencia
    # (o el borde interno de la banda de la costa), no una vena del ala anterior
    if aislada and f<48: continue
    out.append(dict(pts=p,f=f,w=w))
# venas marcadas a mano donde la foto está tapada (ver base_manual.py)
exec(open('base_manual.py').read())
for v in MANUAL:
    out.append(dict(pts=[tuple(map(float,q)) for q in v], f=80.0, w=4.0, manual=True))
print(len(out),'venas (', len(MANUAL), 'a mano )')

# ---- marco del ala (mm): bisagra -> origen+5.5 mm en y, punta -> y=275, costa hacia +x
cont=np.array(contorno,float)
bisagra=np.array([62.,22.])
punta=cont[np.argmax(np.hypot(*(cont-bisagra).T))]
a=(punta-bisagra)/np.linalg.norm(punta-bisagra); n=np.array([a[1],-a[0]])
Y0,YF=5.5,275.0; s=(YF-Y0)/np.linalg.norm(punta-bisagra)
def T(p): d=np.array(p)-bisagra; return [float(d@n*s), float(d@a*s+Y0)]
contmm=[T(p) for p in cont]
# antihorario
A=sum(x0*y1-x1*y0 for (x0,y0),(x1,y1) in zip(contmm,contmm[1:]+contmm[:1]))/2
if A<0: contmm=contmm[::-1]
venas=[dict(pts=[T(q) for q in e['pts']],fuerza=e['f'],ancho_mm=e['w']*s,manual=e.get('manual',False)) for e in out]
nodo_basal=T((88,93))
json.dump(dict(fuente='foto de referencia, ala derecha; extraída con top-hat + esqueleto',
               escala_mm_por_px=s, bisagra_mm=T(bisagra), nodo_basal_mm=nodo_basal,
               contorno=contmm, venas=venas), open('ala_foto.json','w'), indent=0)
xs=[p[0] for p in contmm]; print('cuerda mm', round(max(xs)-min(xs),1), 'escala', round(s,3), 'mm/px')
print('ancho venas mm (foto):', round(np.percentile([v['ancho_mm'] for v in venas],10),2), round(np.percentile([v['ancho_mm'] for v in venas],90),2))
# vista previa
img=Image.new('RGB',(500,1000),(15,18,30)); d=ImageDraw.Draw(img)
def P(q): return (250+q[0]*3, 980-q[1]*3.4)
d.polygon([P(q) for q in contmm],outline=(255,220,0))
for v in venas: d.line([P(q) for q in v['pts']],fill=(90,230,200),width=2)
d.ellipse([P(nodo_basal)[0]-4,P(nodo_basal)[1]-4,P(nodo_basal)[0]+4,P(nodo_basal)[1]+4],outline=(255,80,80))
img.save('preview_mm.png')

# ---- suavizar y remuestrear (cada 1.5 mm): quita el "pixelado" del esqueleto
def suavizar(p, ventana=7, paso=1.5, cerrada=False):
    p=np.array(p,float)
    if len(p)<3: return p.tolist()
    k=min(ventana, len(p) if len(p)%2 else len(p)-1)
    if k>=3:
        if cerrada:
            q=np.vstack([p[-(k//2):],p,p[:k//2]]); s_=np.array([np.convolve(q[:,i],np.ones(k)/k,'valid') for i in (0,1)]).T
        else:
            s_=np.array([np.convolve(np.pad(p[:,i],(k//2,k//2),'edge'),np.ones(k)/k,'valid') for i in (0,1)]).T
            s_[0],s_[-1]=p[0],p[-1]
    else: s_=p
    seg=np.hypot(*np.diff(s_,axis=0).T); Lc=np.concatenate([[0],np.cumsum(seg)])
    if Lc[-1]<paso: return [s_[0].tolist(),s_[-1].tolist()]
    t=np.linspace(0,Lc[-1],max(2,int(Lc[-1]/paso)+1))
    return np.array([np.interp(t,Lc,s_[:,0]),np.interp(t,Lc,s_[:,1])]).T.tolist()
dd=json.load(open('ala_foto.json'))
dd['contorno']=suavizar(dd['contorno'],ventana=15,paso=1.5,cerrada=True)
for vv in dd['venas']: vv['pts']=suavizar(vv['pts'])
json.dump(dd,open('ala_foto.json','w'))

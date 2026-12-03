# Contorno del chasis que sigue la huella de las piezas: pies de bandas, mesonoto y pronoto, base de la
# cabeza y de los soportes. Margen fijo alrededor (MARGEN) y suavizado. Escribe chasis_contorno_v4.json.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import json, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPoint
from shapely.ops import unary_union
MARGEN = 3.0          # mm desde el pie de cada pieza hasta el borde del acrílico (ranura 0,5 + alma 2,5)
S = {k: [np.array(c) for c in v] for k, v in json.load(open("secciones_v3.json")).items()}
M = json.load(open("meso_B_plano.json"))
E = json.load(open(PROYECTO + "/_exp_ensamble.json"))["mallas"]
huellas = []
for k, cols in S.items():                       # bandas y pronoto: zona entre sus dos líneas de pie
    pie_d = [c[0][:2] for c in cols]; pie_i = [c[-1][:2] for c in cols]
    huellas.append(Polygon(pie_d + pie_i[::-1]).buffer(0))
for k in ("Meso_B_atras", "Meso_B_adelante"):   # mesonoto: sus dos pies (generatrices de los extremos)
    A, B = np.array(M[k]["A"]), np.array(M[k]["B"])
    huellas.append(MultiPoint([tuple(A[0][:2]), tuple(B[0][:2]), tuple(A[-1][:2]), tuple(B[-1][:2])]).convex_hull)
for nm in ("Cabeza.001", "Soporte izq", "Soporte der"):
    m = trimesh.Trimesh(np.array(E[nm]["V"]), np.array(E[nm]["F"]), process=False)
    s = m.section(plane_origin=[0, 0, 0.2], plane_normal=[0, 0, 1]); p, _ = s.to_2D(to_2D=np.eye(4))
    huellas.append(unary_union([Polygon(q.exterior) for q in p.polygons_full]))
H = unary_union(huellas)
from shapely.geometry import box as _box
# puntas (cola y cabeza): envolvente convexa, para que el borde las rodee sin quiebres
H = unary_union([H, H.intersection(_box(-200, -200, -70, 200)).convex_hull, H.intersection(_box(95, -200, 200, 200)).convex_hull])
# el cuerpo es simétrico: se toma el semiancho máximo de la huella en cada x y se suaviza
# (máximo móvil + promedio) para que el borde sea una curva continua y no una escalera de pies
from shapely.geometry import LineString
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
x0, _, x1, _ = H.bounds; X = np.arange(x0, x1 + 0.25, 0.25); Wd = np.zeros(len(X))
for i, x in enumerate(X):
    I = H.intersection(LineString([(x, -200), (x, 200)]))
    Wd[i] = 0 if I.is_empty else max(abs(I.bounds[1]), abs(I.bounds[3]))
paso = 0.25
def suave(win, sig):
    W1 = np.maximum(gaussian_filter1d(maximum_filter1d(Wd, int(win / paso)), sig / paso), Wd)
    return np.maximum(gaussian_filter1d(maximum_filter1d(W1, int(win / 2 / paso)), sig / 2 / paso), Wd)
Wf, Wc = suave(12, 5), suave(2, 0.8)                       # muy suave en el cuerpo, casi exacto en las puntas
d = np.minimum(X - X[0], X[-1] - X); peso = np.clip((d - 3) / 15, 0, 1)
Ws = np.maximum(peso * Wf + (1 - peso) * Wc, Wd)
cuerpo = Polygon(list(zip(X, Ws)) + list(zip(X[::-1], -Ws[::-1])))
C = cuerpo.buffer(MARGEN, join_style=1).simplify(0.05)
C = Polygon(max(getattr(C, "geoms", [C]), key=lambda g: g.area).exterior)
json.dump(list(C.exterior.coords), open("chasis_contorno_v4.json", "w"))
viejo = Polygon(json.load(open("chasis_contorno.json")))
print("área nueva", round(C.area), "vieja", round(viejo.area), "bounds", [round(b, 1) for b in C.bounds])

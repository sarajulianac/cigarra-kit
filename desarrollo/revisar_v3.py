# Revisa las secciones v3: desarrollabilidad, pies dentro del chasis y choques con las piezas impresas.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import json, numpy as np, trimesh, sys
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
sys.path.insert(0, _os.path.join(_RAIZ, "mecanismo", "mesonoto"))
from reglada_v3 import desarrollar
S = {k: [np.array(c) for c in v] for k, v in json.load(open("secciones_v3.json")).items()}
E = json.load(open(PROYECTO + "/_exp_ensamble.json"))["mallas"]
AL = json.load(open(PROYECTO + "/_exp_alas.json"))
ch = E["Chasis (acrilico)"]; V = np.array(ch["V"]); F = np.array(ch["F"])
top = [Polygon(V[f][:, :2]) for f in F if np.all(np.abs(V[f][:, 2]) < 1e-3) and Polygon(V[f][:, :2]).area > 1e-9]
chasis = unary_union([p.buffer(1e-4) for p in top]); chasis = Polygon(max(getattr(chasis, "geoms", [chasis]), key=lambda g: g.area).exterior)
json.dump(list(chasis.exterior.coords), open("chasis_contorno.json", "w"))
print("chasis área", round(chasis.area), "bounds", [round(b, 1) for b in chasis.bounds])
# 1. desarrollabilidad (error de diagonales al aplanar, tira por tira)
for k, cols in S.items():
    err = max(desarrollar(cols[j], cols[j + 1])[2] for j in range(len(cols) - 1))
    print(f"{k}: error al aplanar {err:.3f} mm")
# 2. pies dentro del chasis (margen al borde)
for k, cols in S.items():
    m = min(chasis.exterior.distance(Point(c[e, 0], c[e, 1])) * (1 if chasis.contains(Point(c[e, 0], c[e, 1])) else -1)
            for c in cols for e in (0, -1))
    print(f"{k}: pie más cercano al borde del chasis {m:.1f} mm")
# 3. choques con piezas impresas y alas: puntos de la superficie (densos) vs mallas
def muestras(cols, n=30):
    P = []
    for j in range(len(cols) - 1):
        for t in np.linspace(0, 1, n):
            P.append(cols[j] * (1 - t) + cols[j + 1] * t)
    return np.concatenate(P)
mallas = {k: v for k, v in E.items() if not k.startswith("Chasis")}; mallas.update(AL)
TM = {k: trimesh.Trimesh(np.array(v["V"]), np.array(v["F"]), process=False) for k, v in mallas.items()}
for k, cols in S.items():
    P = muestras(cols); peor = []
    for nm, m in TM.items():
        lo, hi = m.bounds
        sel = np.all((P > lo - 3) & (P < hi + 3), axis=1)
        if not sel.any(): continue
        _, d, _ = trimesh.proximity.closest_point(m, P[sel])
        dentro = m.contains(P[sel]) if m.is_watertight else np.zeros(sel.sum(), bool)
        dm = d.min(); n_in = int(dentro.sum())
        if dm < 1.5 or n_in: peor.append(f"{nm}: dist mín {dm:.2f} mm, puntos dentro {n_in}")
    print(k, "→", peor if peor else "sin piezas a menos de 1,5 mm")

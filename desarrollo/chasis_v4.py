# Chasis de acrílico 3 mm v3: contorno del chasis + ranuras nuevas (bandas, pronoto y mesonoto con
# pestaña de flecha), pasadores y colgadores. Revisa almas mínimas y genera el SVG de corte y la malla.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import json, numpy as np, shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity
T, ALMA = 3.0, 2.5                               # grosor, ancho mínimo de acrílico entre cortes/borde
ch0 = Polygon(json.load(open("chasis_contorno_v4.json")))
R = []
for p in json.load(open("cartulinas_v3.json")).values():
    for r in p["ranuras"]: R.append(dict(r, tipo="pestaña"))
for r in json.load(open("ranuras_meso_v3.json"))["B"]:
    R.append(dict(r, pieza="Mesonoto", largo=6.6, ancho=1.0, tipo="pestaña"))
for x, y in [(110, 18), (110, -18)]: R.append(dict(pieza="Pasador cabeza", x=x, y=y, ang=0, largo=4.8, ancho=7.3, tipo="pasador"))
for x, y in [(28.2, 43), (45, 43), (28.2, -43), (45, -43)]: R.append(dict(pieza="Pasador soporte", x=x, y=y, ang=0, largo=4.8, ancho=7.3, tipo="pasador"))
def rect(r):
    b = box(-r["largo"] / 2, -r["ancho"] / 2, r["largo"] / 2, r["ancho"] / 2)
    return affinity.translate(affinity.rotate(b, r["ang"], origin=(0, 0)), r["x"], r["y"])
huecos = [rect(r) for r in R]
for px, py in [(40, 0), (-60, 0)]:            # ojo de cerradura de cada colgador (igual que antes)
    huecos.append(unary_union([box(px - 8 - 4.3, py - 4.3, px - 8 + 4.3, py + 4.3), box(px - 2.8 - 5.2, py - 2.2, px - 2.8 + 5.2, py + 2.2)]))
    R.append(dict(pieza="Colgador", x=px, y=py, tipo="colgador"))
# refuerzo del borde: donde una ranura queda a menos de ALMA del borde, el contorno crece un poco (redondeado)
ext = [h.buffer(ALMA + 0.5) for h in huecos if not ch0.buffer(-ALMA).contains(h)]
contorno = unary_union([ch0] + ext).buffer(1.5).buffer(-1.5)
contorno = Polygon(max(getattr(contorno, "geoms", [contorno]), key=lambda g: g.area).exterior)
print("refuerzos de borde:", len(ext), " área extra", round(contorno.area - ch0.area, 1), "mm²")
mal = 0
for r, h in zip(R, huecos):
    w = contorno.exterior.distance(h) if contorno.contains(h) else -1
    if w < ALMA - 1e-6: print("ALMA BORDE", r["pieza"], round(r["x"], 1), round(r["y"], 1), round(w, 2)); mal += 1
for i in range(len(huecos)):
    for j in range(i + 1, len(huecos)):
        d = huecos[i].distance(huecos[j])
        if d < ALMA: print("ALMA ENTRE", R[i]["pieza"], R[j]["pieza"], round(R[i]["x"], 1), round(R[i]["y"], 1), round(d, 2)); mal += 1
print("ranuras/huecos:", len(huecos), " problemas:", mal)
placa = contorno.difference(unary_union(huecos))
# SVG de corte (rojo 0,1 mm), vista desde arriba
x0, y0, x1, y1 = placa.bounds; X0, Y1 = x0 - 10, y1 + 10; W, H = x1 - x0 + 20, y1 - y0 + 20
L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" viewBox="0 0 {W:.1f} {H:.1f}">']
for ring in [placa.exterior] + list(placa.interiors):
    pts = " ".join(f"{x - X0:.3f},{Y1 - y:.3f}" for x, y in ring.coords)
    L.append(f'<polygon points="{pts}" fill="none" stroke="#ff0000" stroke-width="0.1"/>')
L.append("</svg>"); open("chasis_acrilico_3mm_corte_laser.svg", "w").write("\n".join(L))
# malla cerrada (mm): tapa de arriba z=0, abajo z=-3, paredes
tri = shapely.constrained_delaunay_triangles(placa)
TR = [np.array(t.exterior.coords)[:3] for t in tri.geoms]
V, F, idx = [], [], {}
def vid(p, z):
    k = (round(p[0], 5), round(p[1], 5), z)
    if k not in idx: idx[k] = len(V); V.append([p[0], p[1], z])
    return idx[k]
for t in TR:
    a, b, c = t
    if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0: b, c = c, b
    F.append([vid(a, 0), vid(b, 0), vid(c, 0)]); F.append([vid(a, -T), vid(c, -T), vid(b, -T)])
for ring in [placa.exterior] + list(placa.interiors):
    cs = list(ring.coords)
    for p, q in zip(cs[:-1], cs[1:]):
        F.append([vid(p, 0), vid(p, -T), vid(q, -T)]); F.append([vid(p, 0), vid(q, -T), vid(q, 0)])
json.dump(dict(V=V, F=F, ranuras=R), open("chasis_v3_malla.json", "w"))
print("malla chasis", len(V), "vértices", len(F), "caras")

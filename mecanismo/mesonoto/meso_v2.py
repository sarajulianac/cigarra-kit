# Mesonoto B v2 (30 nov, después de la prueba en papel):
#  1. Solapa continua de 5 mm en la pieza de atrás, a lo largo de la costura; queda escondida
#     debajo de la pieza de adelante (se corta donde pasan el soporte y la esfera del hombro).
#  2. Flechas invertidas: salen del borde de la pieza de ADELANTE, se doblan hacia adentro y entran
#     en ranuras de la pieza de ATRÁS, justo en la costura. Por fuera solo se ve la costura.
#  3. 4 uniones: una a ~6 mm de cada pie (sujeta las puntas) y dos en el tramo libre del centro.
#  4. La unión de cada pie queda pegada a la línea de doblez de las pestañas, así las dos piezas
#     bajan parejas al chasis.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import pickle, json, numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
P = pickle.load(open("piezas_meso.pkl", "rb")); ba, bd = P["B"]
n = len(ba["FB"])
SOLAPA, CHAFLAN = 5.0, 2.0
RANURA_L, RANURA_W, RANURA_DENTRO = 7.5, 0.5, 0.8
ARCO_UNIONES = [6.0, 85.0, 135.0, None]          # None = a 6 mm del otro pie

S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ba["FB"], axis=0), axis=1))]; L = S[-1]
ARCO_UNIONES[-1] = L - 6.0
def en_arco(F, s):
    j = min(np.searchsorted(S, s) - 1, n - 2); j = max(j, 0); f = (s - S[j]) / (S[j + 1] - S[j])
    p = F[j] * (1 - f) + F[j + 1] * f; t = F[j + 1] - F[j]; t = t / np.linalg.norm(t)
    return p, t
def normal_afuera(F, Fo, p, t, s):
    nr = np.array([-t[1], t[0]]); q, _ = en_arco(Fo, s)
    return nr if nr @ (p - q) > 0 else -nr
hue_ba = unary_union(ba["huecos"]); hue_bd = unary_union(bd["huecos"])

# 1. solapa en B_atras (del lado de la costura = FB), cortada donde la pieza de adelante tiene huecos
libre = []
for j in range(n - 1):
    a, b = ba["FB"][j], ba["FB"][j + 1]; sm = (S[j] + S[j + 1]) / 2
    _, t = en_arco(ba["FB"], sm)
    pa, ta = en_arco(bd["FA"], sm); ni = -normal_afuera(bd["FA"], bd["FB"], pa, ta, sm)   # hacia adentro de B_adelante
    choca = any(hue_bd.buffer(1.0).contains(Point(pa + ni * d)) for d in np.linspace(0, SOLAPA, 6)) or hue_ba.buffer(1.0).contains(Point((a + b) / 2))
    libre.append(not choca)
quads, j = [], 0
cont_ba = Polygon(list(map(tuple, ba["FA"])) + list(map(tuple, ba["FB"][::-1])))
while j < n - 1:
    if not libre[j]: j += 1; continue
    k = j
    while k < n - 1 and libre[k]: k += 1
    tramo = LineString(ba["FB"][j:k + 1])
    for lado in (SOLAPA, -SOLAPA):
        q = tramo.buffer(lado, single_sided=True, cap_style=2, join_style=2)
        if q.intersection(cont_ba).area < 0.2 * q.area: quads.append(q); break
    j = k
solapa = unary_union(quads)
# chaflán en las puntas (que no toque el chasis) y en los cortes por los huecos
geoms = getattr(solapa, "geoms", [solapa]); sol2 = []
for g in geoms:
    g = g.buffer(-0.01)
    cs = list(g.exterior.coords)[:-1]
    sol2.append(g)
solapa = unary_union(sol2)
pie0 = LineString([ba["FA"][0], ba["FB"][0]]); pie1 = LineString([ba["FA"][-1], ba["FB"][-1]])
for pie, j in ((pie0, 0), (pie1, n - 1)):
    p = ba["FB"][j]; s = S[j]; _, t = en_arco(ba["FB"], min(max(s, 0.5), L - 0.5)); no = normal_afuera(ba["FB"], ba["FA"], p, t, s)
    sgn = 1 if j == 0 else -1
    corte = Polygon([p + no * 0.0, p + no * (SOLAPA + 1), p + no * (SOLAPA + 1) + t * sgn * (CHAFLAN + 1), p - t * sgn * 3]).buffer(0)
    # triángulo que quita la esquina exterior de la solapa
    tri = Polygon([p - t * sgn * 1, p + no * (SOLAPA + 2) - t * sgn * 1, p + no * (SOLAPA + 2) + t * sgn * (CHAFLAN + 2)])
    solapa = solapa.difference(tri)
print("solapa: tramos", len(getattr(solapa, "geoms", [solapa])), "largo cubierto ~", round(solapa.area / SOLAPA, 1), "de", round(L, 1))

# 2. uniones: ranuras en la costura de B_atras, flechas en el borde de B_adelante
ranuras, flechas, dob_flechas = [], [], []
for s in ARCO_UNIONES:
    p, t = en_arco(ba["FB"], s); no = normal_afuera(ba["FB"], ba["FA"], p, t, s)
    c = p - no * RANURA_DENTRO
    ranuras.append(Polygon([c - t * RANURA_L / 2 - no * RANURA_W / 2, c + t * RANURA_L / 2 - no * RANURA_W / 2,
                            c + t * RANURA_L / 2 + no * RANURA_W / 2, c - t * RANURA_L / 2 + no * RANURA_W / 2]))
    q, t2 = en_arco(bd["FA"], s); nr = normal_afuera(bd["FA"], bd["FB"], q, t2, s)
    pts = [q - t2 * 3 - nr * 0.6, q - t2 * 3 + nr * 3, q - t2 * 4.5 + nr * 3.5, q + nr * 7, q + t2 * 4.5 + nr * 3.5, q + t2 * 3 + nr * 3, q + t2 * 3 - nr * 0.6]
    flechas.append(Polygon(pts)); dob_flechas.append((q - t2 * 3, q + t2 * 3))
    assert not hue_ba.buffer(1).intersects(ranuras[-1]) and not hue_bd.buffer(1).intersects(flechas[-1]), s
print("uniones en arco (mm):", [round(s, 1) for s in ARCO_UNIONES])

import sys; sys.path.insert(0, _os.path.join(_RAIZ, "desarrollo"))
from cartulina_v3 import flecha, CUELLO_W
def pestanas_flecha(p, fracs):
    """Pestañas de los pies como flecha (atraviesan el acrílico y se traban por debajo, sin doblar).
    Atrás (39 mm de ancho): 2 por pie; adelante (18 mm): 1 centrada, para que las puntas no se toquen."""
    out, ran = [], []
    n = len(p["FA"]); cont = Polygon(list(map(tuple, p["FA"])) + list(map(tuple, p["FB"][::-1])))
    cen = np.array(cont.centroid.coords[0])
    for j in (0, n - 1):
        a2, b2 = np.array(p["FA"][j]), np.array(p["FB"][j]); u = (b2 - a2) / np.linalg.norm(b2 - a2)
        nn = np.array([-u[1], u[0]])
        if nn @ (cen - a2) > 0: nn = -nn
        A3, B3 = np.array(p["A3"][j]), np.array(p["B3"][j])
        for f in fracs:
            m = a2 + (b2 - a2) * f
            out.append((flecha(m, u, nn), (m - u * CUELLO_W / 2, m + u * CUELLO_W / 2)))
            c3 = A3 + (B3 - A3) * f; d3 = (B3 - A3)
            ran.append(dict(x=float(c3[0]), y=float(c3[1]), ang=float(np.degrees(np.arctan2(d3[1], d3[0])))))
    return out, ran
_d = json.load(open("rediseno.json"))
ba["A3"], ba["B3"] = map(np.array, _d["B_atras"]); bd["A3"], bd["B3"] = map(np.array, _d["B_adelante"])
(FL_BA, R_BA), (FL_BD, R_BD) = pestanas_flecha(ba, [0.25, 0.75]), pestanas_flecha(bd, [0.5])
json.dump(dict(B=R_BA + R_BD), open("ranuras_meso_v3.json", "w"), indent=1)
def base(p):
    c = Polygon(list(map(tuple, p["FA"])) + list(map(tuple, p["FB"][::-1]))).buffer(0)
    return unary_union([c] + [q for q, _ in (FL_BA if p is ba else FL_BD)])
forma_ba = unary_union([base(ba), solapa]).buffer(0.01).buffer(-0.01).difference(hue_ba)
for r in ranuras: forma_ba = forma_ba.difference(r)
forma_bd = unary_union([base(bd)] + flechas).buffer(0.01).buffer(-0.01).difference(hue_bd)
def limpiar(g):
    partes = [q for q in getattr(g, "geoms", [g]) if q.area > 1.0]
    assert len(partes) == 1, [q.area for q in partes]
    return partes[0]
forma_ba, forma_bd = limpiar(forma_ba), limpiar(forma_bd)
costura_ba = [(ba["FB"][j], ba["FB"][j + 1]) for j in range(n - 1)]       # doblez suave de la solapa

def anillos(g):
    geoms = getattr(g, "geoms", [g]); g = max(geoms, key=lambda q: q.area)
    return [list(map(list, g.exterior.coords))[:-1], [list(map(list, i.coords))[:-1] for i in g.interiors]]
d = json.load(open("rediseno.json"))
L2 = lambda pr: [[list(map(float, a)), list(map(float, b))] for a, b in pr]
out = {
  "Meso_B_atras": dict(forma=anillos(forma_ba), FA=ba["FA"].tolist(), FB=ba["FB"].tolist(), A=d["B_atras"][0], B=d["B_atras"][1],
                       ranuras=[list(map(list, r.exterior.coords))[:-1] for r in ranuras],
                       dobleces=L2([q for _, q in FL_BA]), costura=L2(costura_ba), lado_costura="FB"),
  "Meso_B_adelante": dict(forma=anillos(forma_bd), FA=bd["FA"].tolist(), FB=bd["FB"].tolist(), A=d["B_adelante"][0], B=d["B_adelante"][1],
                          ranuras=[], dobleces=L2([q for _, q in FL_BD] + dob_flechas), costura=[], lado_costura="FA"),
}
json.dump(out, open("meso_B_plano.json", "w"))
pickle.dump(dict(ba=forma_ba, bd=forma_bd, pest_ba=[q for _, q in FL_BA], pest_bd=[q for _, q in FL_BD],
                 dob_flechas=dob_flechas, costura=costura_ba, huecos_ba=ba["huecos"], huecos_bd=bd["huecos"],
                 cont_ba=Polygon(list(map(tuple, ba["FA"])) + list(map(tuple, ba["FB"][::-1]))),
                 cont_bd=Polygon(list(map(tuple, bd["FA"])) + list(map(tuple, bd["FB"][::-1])))), open("meso_v2.pkl", "wb"))
print({k: (len(v["forma"][0]), len(v["forma"][1])) for k, v in out.items()}, "válidas", forma_ba.is_valid, forma_bd.is_valid,
      type(forma_ba).__name__, type(forma_bd).__name__)

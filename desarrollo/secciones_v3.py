# Secciones v3 (30 nov): bandas y pronoto que llegan al chasis (z = 0), bandas anidadas como tejas
# con 0,6 mm de holgura, y pronoto cónico que copia el perfil de la cabeza impresa (+0,6 mm).
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import json, numpy as np
SRC = PROYECTO + "/texturas_cartulina/bandas_tiras.json"
t = json.load(open(SRC))
HOLG = 0.6          # papel (0,3) + juego
NP = 81             # puntos por sección (de pie a pie)

def ajustar_elipse(c):
    """Sección original (de pie a pie) → semiejes a (ancho), b (alto) y centro zc."""
    y, z = np.abs(c[:, 1]), c[:, 2]
    zc = z[np.argmax(y)]; a = y.max(); b = z.max() - zc
    phi = np.arctan2((z - zc) / b, c[:, 1] / a)
    res = np.hypot(a * np.cos(phi) - c[:, 1], zc + b * np.sin(phi) - z).max()
    return a, b, zc, res

def seccion(x, a, b, zc, n=NP):
    """Elipse desde el pie derecho (z=0) por arriba hasta el pie izquierdo (z=0)."""
    f0 = np.arcsin(np.clip(-zc / b, -1, 1))
    f = np.linspace(f0, np.pi - f0, n)
    return np.c_[np.full(n, x), a * np.cos(f), zc + b * np.sin(f)]

def radio(S, th):
    a = np.arctan2(S[:, 2], S[:, 1]); r = np.hypot(S[:, 1], S[:, 2]); o = np.argsort(a)
    return np.interp(th, a[o], r[o], left=np.nan, right=np.nan)

def en_x(cols, x):
    xs = [c[0, 0] for c in cols]
    if x < xs[0] - 1e-6 or x > xs[-1] + 1e-6: return None
    for i in range(len(cols) - 1):
        if xs[i] - 1e-6 <= x <= xs[i + 1] + 1e-6:
            f = (x - xs[i]) / (xs[i + 1] - xs[i]); return cols[i] * (1 - f) + cols[i + 1] * f

nuevo, info, CONO = {}, {}, {}
# 1. bandas: cada banda original ya es un cono (secciones semejantes). Se rehace como cono con el
#    vértice sobre el chasis (z = 0): así las secciones se prolongan hasta el chasis y los pies quedan
#    en línea recta sobre el acrílico, y la banda se sigue abriendo en una sola pieza.
for i in range(1, 9):
    k = f"H_Banda_{i}"
    C = sorted([np.array(c) for c in t[k]["cols"]], key=lambda c: c[0, 0])
    (a0, b0, z0, r0), (a1, b1, z1, r1) = ajustar_elipse(C[0]), ajustar_elipse(C[-1])
    s = (a1 / a0 + b1 / b0) / 2
    zc0 = (z0 + z1 / s) / 2                                  # reparte la diferencia entre atrás y adelante
    CONO[k] = dict(x0=C[0][0, 0], x1=C[-1][0, 0], a0=a0, b0=b0, zc0=zc0, s=s)
    info[k] = round(max(abs(zc0 - z0), abs(s * zc0 - z1)), 2)
def secciones(c, n_cols=4):
    xs = np.linspace(c["x0"], c["x1"], n_cols)
    return [seccion(x, c["a0"] * f, c["b0"] * f, c["zc0"] * f) for x, f in zip(xs, np.linspace(1, c["s"], n_cols))]
for k, c in CONO.items(): nuevo[k] = secciones(c)
print("cambio de altura del centro de la elipse vs original (mm):", info)

# 2. anidar: la banda i+1 (de atrás) queda 0,6 mm por dentro de la banda i en todo el traslapo.
#    Se conserva su borde de atrás y se reduce su crecimiento hacia adelante (sigue siendo un cono).
TH = np.linspace(0.02, np.pi - 0.02, 300)
def holgura(ext, inn):
    x0 = max(ext[0][0, 0], inn[0][0, 0]); x1 = min(ext[-1][0, 0], inn[-1][0, 0])
    return min(np.nanmin(radio(en_x(ext, x), TH) - radio(en_x(inn, x), TH)) for x in np.linspace(x0, x1, 40))
for i in range(1, 8):
    ce, ci = CONO[f"H_Banda_{i}"], CONO[f"H_Banda_{i + 1}"]
    ext = nuevo[f"H_Banda_{i}"]
    if holgura(ext, secciones(ci)) >= HOLG: continue
    lo, hi = 0.5 * ci["s"], ci["s"]
    for _ in range(40):
        m = (lo + hi) / 2; cc = dict(ci, s=m)
        if holgura(ext, secciones(cc)) >= HOLG: lo = m
        else: hi = m
    print(f"Banda {i + 1}: crecimiento {ci['s']:.4f} → {lo:.4f}")
    ci["s"] = lo; nuevo[f"H_Banda_{i + 1}"] = secciones(ci)

# 3. pronoto: cono con el perfil de la cabeza (+0,6) en x = 99 y escala lineal hacia atrás
prof = np.array(json.load(open("perfil_frente.json")))       # (y, z) de pie a pie, ya con +0,6 mm
prof = np.array([prof[int(round(q))] if False else None for q in []]) if False else prof
from shapely.geometry import LineString
L = LineString(prof); prof = np.array([L.interpolate(s, normalized=True).coords[0] for s in np.linspace(0, 1, 41)])
PEND = 0.0090                                                # k(x) = 1 + PEND·(99 − x)
XS = np.linspace(52.0, 99.0, 8)
nuevo["H_Pronoto"] = [np.c_[np.full(len(prof), x), prof * (1 + PEND * (99 - x))] for x in XS]

json.dump({k: [c.tolist() for c in v] for k, v in nuevo.items()}, open("secciones_v3.json", "w"))
# reporte
for i in range(1, 8):
    ext, inn = nuevo[f"H_Banda_{i}"], nuevo[f"H_Banda_{i + 1}"]
    x0 = max(ext[0][0, 0], inn[0][0, 0]); x1 = min(ext[-1][0, 0], inn[-1][0, 0])
    m = min(np.nanmin(radio(en_x(ext, x), TH) - radio(en_x(inn, x), TH)) for x in np.linspace(x0, x1, 40))
    print(f"Banda {i} sobre {i + 1}: holgura mínima {m:.2f} mm")
for k, v in nuevo.items():
    print(k, "pies y:", [round(c[0, 1], 1) for c in v], "alto:", [round(c[:, 2].max(), 1) for c in v])

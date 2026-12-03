# Mesonoto B v2 en 3D: arco por coordenadas baricéntricas; la solapa de B_atras queda debajo de
# B_adelante (0.6 mm por dentro); las flechas de B_adelante se doblan hacia adentro por la costura;
# las pestañas de los pies atraviesan el acrílico (3 mm) y se doblan hacia el centro.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import json, numpy as np, shapely
from scipy.spatial import Delaunay
from shapely.geometry import Polygon, Point, LineString
from shapely.prepared import prep
OUT = DATOS + '/'
meso = json.load(open('meso_B_plano.json'))
GROSOR, DEBAJO = 3.0, 0.35
def malla_densa(ext, holes, dobleces, cont, paso=1.2):
    """Malla por partes: la tira (arco) y lo que sobresale (solapa, flechas, pestañas) se triangulan por
    separado para que ningún triángulo cruce la línea de doblez."""
    poly = Polygon(ext, holes).buffer(0)
    partes = [g for g in (poly.intersection(cont), poly.difference(cont)) for g in getattr(g, "geoms", [g]) if g.area > 0.05]
    pts = []
    for pp in partes:
        for ring in [pp.exterior] + list(pp.interiors):
            L = ring.length; pts += [ring.interpolate(t).coords[0] for t in np.arange(0, L, 0.4)] + list(ring.coords)
    for a, b in dobleces:
        l = LineString([a, b]); pts += [l.interpolate(t).coords[0] for t in np.linspace(0, l.length, max(3, int(l.length / 0.4)))]
    P = prep(poly); x0, y0, x1, y1 = poly.bounds
    bordes = shapely.union_all([pp.boundary for pp in partes])
    for x in np.arange(x0, x1, paso):
        for y in np.arange(y0, y1, paso):
            q = Point(x, y)
            if P.contains(q) and bordes.distance(q) > 0.3: pts.append((x, y))
    pts = np.unique(np.round(np.array(pts), 4), axis=0)
    Fs = []
    for pp in partes:
        cerca = shapely.dwithin(shapely.points(pts), pp, 1e-3); idx = np.where(cerca)[0]
        if len(idx) < 3: continue
        tri = Delaunay(pts[idx]).simplices
        ok = shapely.contains_xy(pp, *pts[idx][tri].mean(1).T)
        Fs.append(idx[tri[ok]])
    F = np.concatenate(Fs)
    usados = np.unique(F); remap = -np.ones(len(pts), int); remap[usados] = np.arange(len(usados))
    return pts[usados], remap[F]
def tris_de(A, B, FA, FB):
    T2, T3 = [], []
    for j in range(len(A) - 1):
        q2 = [FA[j], FA[j + 1], FB[j + 1], FB[j]]; q3 = [A[j], A[j + 1], B[j + 1], B[j]]
        for t in ((0, 1, 2), (0, 2, 3)): T2.append([q2[x] for x in t]); T3.append([q3[x] for x in t])
    return np.array(T2), np.array(T3)
def bary_all(p, T2):
    a, b, c = T2[:, 0], T2[:, 1], T2[:, 2]
    v0, v1, v2 = b - a, c - a, p - a
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return np.stack([1 - v - w, v, w], 1)
def cr(P, j, u):
    """Catmull-Rom entre P[j] y P[j+1]: la superficie queda suave entre generatrices (sin facetas)."""
    n = len(P); p0, p1, p2, p3 = P[max(j - 1, 0)], P[j], P[j + 1], P[min(j + 2, n - 1)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
def levantar(p, g, tol=1e-3):
    """Punto plano → 3D sobre la superficie reglada: (u a lo largo del arco, v a lo ancho) por la
    inversa bilineal del cuadrilátero plano, y 3D = mezcla de las curvas suaves de atrás y adelante."""
    T2, T3 = g['T2'], g['T3']
    L = bary_all(p, T2); k = int(np.argmax(L.min(1))); dentro = L[k].min() >= -tol
    j = min(k // 2, len(g['A']) - 2)
    a0, a1, b0, b1 = g['FA'][j], g['FA'][j + 1], g['FB'][j], g['FB'][j + 1]
    u, v = 0.5, 0.5
    for _ in range(12):
        Q = (1 - v) * ((1 - u) * a0 + u * a1) + v * ((1 - u) * b0 + u * b1)
        Ju = (1 - v) * (a1 - a0) + v * (b1 - b0); Jv = ((1 - u) * b0 + u * b1) - ((1 - u) * a0 + u * a1)
        J = np.array([Ju, Jv]).T; d = np.linalg.solve(J, p - Q); u += d[0]; v += d[1]
        if abs(d).max() < 1e-9: break
    uc = min(max(u, 0.0), 1.0)
    X = (1 - v) * cr(g['A'], j, uc) + v * cr(g['B'], j, uc)
    if uc != u:   # fuera del arco (más allá del primer/último tramo): extrapola en línea recta
        X = X + ((1 - v) * (g['A'][j + 1] - g['A'][j]) + v * (g['B'][j + 1] - g['B'][j])) * (u - uc)
    return X, dentro, k
def normal_adentro(T3, k, X):
    a, b, c = T3[k]; nrm = np.cross(b - a, c - a); nrm /= np.linalg.norm(nrm)
    ref = np.array([X[0], 0.0, -10.0])                   # el interior queda abajo y hacia la línea media
    return nrm if nrm @ (ref - X) > 0 else -nrm
def normal_liso(p, g, X):
    e = 0.3; Xu, _, _ = levantar(p + np.array([e, 0.0]), g); Xv, _, _ = levantar(p + np.array([0.0, e]), g)
    nrm = np.cross(Xu - X, Xv - X); nrm /= np.linalg.norm(nrm)
    ref = np.array([X[0], 0.0, -10.0])
    return nrm if nrm @ (ref - X) > 0 else -nrm
def proyectar(p, F):
    best = None
    for j in range(len(F) - 1):
        a, b = F[j], F[j + 1]; u = b - a; f = np.clip((p - a) @ u / (u @ u), 0, 1); q = a + u * f
        dd = np.linalg.norm(p - q)
        if best is None or dd < best[0]: best = (dd, j, f, q)
    return best
m_ba, m_bd = meso['Meso_B_atras'], meso['Meso_B_adelante']
D = {}
for k, m in meso.items():
    A, B, FA, FB = map(np.array, (m['A'], m['B'], m['FA'], m['FB']))
    T2, T3 = tris_de(A, B, FA, FB)
    D[k] = dict(A=A, B=B, FA=FA, FB=FB, T2=T2, T3=T3, cont=Polygon(list(map(tuple, FA)) + list(map(tuple, FB[::-1]))))
res, planas_meso = {}, {}
for k, nombre in (('Meso_B_atras', 'Mesonoto B · atrás'), ('Meso_B_adelante', 'Mesonoto B · adelante')):
    m = meso[k]; g = D[k]; A, B, FA, FB = g['A'], g['B'], g['FA'], g['FB']; n = len(A)
    costura2 = FB if m['lado_costura'] == 'FB' else FA
    dob = m['dobleces'] + m['costura']
    if m['costura']:      # filas paralelas a la costura dentro de la solapa: el doblez queda limpio
        C = np.array([a for a, b in m['costura']] + [m['costura'][-1][1]]); Cn = []
        cen = np.array(g['cont'].centroid.coords[0])
        for j in range(len(C) - 1):
            t = C[j + 1] - C[j]; t = t / np.linalg.norm(t); nr = np.array([-t[1], t[0]])
            if g['cont'].contains(Point(*(0.5 * (C[j] + C[j + 1]) + nr * 0.3))): nr = -nr
            for o in (0.2, 0.5, 0.9, 1.4, 2.0):
                dob = dob + [[list(C[j] + nr * o), list(C[j + 1] + nr * o)]]
    ext, holes = m['forma']; holes = holes
    pts2, F = malla_densa(ext, holes, dob, g['cont'])
    pies = []
    for j in (0, n - 1):
        a3, b3 = A[j], B[j]; mid = (a3 + b3) / 2; t = (b3 - a3)[:2]; nrm = np.array([-t[1], t[0]]); nrm /= np.linalg.norm(nrm)
        if nrm @ (-mid[:2] * np.array([0, 1])) < 0: nrm = -nrm
        pies.append((FA[j], FB[j], a3, b3, np.array([nrm[0], nrm[1], 0])))
    CENTRO = np.array(g['cont'].centroid.coords[0])
    V3 = np.zeros((len(pts2), 3)); tipo = np.zeros(len(pts2), int)
    for i, p in enumerate(pts2):
        X, dentro, kk = levantar(p, g)
        if dentro or g['cont'].buffer(0.02).contains(Point(p)): V3[i] = X; continue
        dc, j, f, q = proyectar(p, costura2)
        # distancia a los pies (pestañas al chasis)
        mejor = None
        for (a2, b2, a3, b3, nin) in pies:
            u = b2 - a2; L = np.linalg.norm(u); u = u / L; s = (p - a2) @ u / L
            nr = np.array([-u[1], u[0]]); d = (p - a2) @ nr
            afuera = np.sign((CENTRO - a2) @ nr) != np.sign(d)
            if -0.05 <= s <= 1.05 and abs(d) > 0.02 and afuera and (mejor is None or abs(d) < abs(mejor[1])): mejor = (s, d, a3, b3, nin)
        if mejor is None or dc < abs(mejor[1]):
            if k == 'Meso_B_atras':       # solapa → debajo de B_adelante
                o = D['Meso_B_adelante']; q2 = o['FA'][j] * (1 - f) + o['FA'][j + 1] * f
                t = o['FA'][j + 1] - o['FA'][j]; t /= np.linalg.norm(t); nr = np.array([-t[1], t[0]])
                if not o['cont'].contains(Point(q2 + nr * 0.5)): nr = -nr
                Y, _, k2 = levantar(q2 + nr * dc, o)
                V3[i] = Y + normal_liso(q2 + nr * dc, o, Y) * DEBAJO * min(1.0, dc / 1.2) ** 0.5; tipo[i] = 1
            else:                          # flecha → entra por la costura hacia adentro
                S3 = A[j] * (1 - f) + A[j + 1] * f
                Y, _, k2 = levantar(q, g)
                V3[i] = S3 + normal_liso(q, g, S3) * dc; tipo[i] = 2
        else:
            s, d, a3, b3, nin = mejor; d = abs(d); base = a3 + (b3 - a3) * np.clip(s, 0, 1)
            V3[i] = base + np.array([0, 0, -d]); tipo[i] = 3          # flecha: baja derecho por la ranura
    if k == 'Meso_B_adelante':        # va por encima de la solapa: se separa 0.3 mm (grosor del papel)
        N = np.zeros_like(V3)
        for f in F: N[f] += np.cross(V3[f[1]] - V3[f[0]], V3[f[2]] - V3[f[0]])
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        ref = np.c_[V3[:, 0], 0 * V3[:, 0], -10 + 0 * V3[:, 0]]; N *= np.sign(((V3 - ref) * N).sum(1))[:, None]
        V3[tipo == 0] += N[tipo == 0] * 0.1
    res[nombre] = dict(V2=pts2.tolist(), V3=V3.tolist(), F=F.tolist())
    planas_meso[nombre] = dict(V=pts2.tolist(), F=F.tolist(), dob=dob, ranuras=m['ranuras'])
    print(nombre, len(pts2), 'triángulos', len(F), 'solapa', (tipo == 1).sum(), 'flecha', (tipo == 2).sum(), 'pies', (tipo == 3).sum(), 'z min', round(V3[:, 2].min(), 2))
json.dump(dict(armadas=res, planas=planas_meso), open('meso_v2_mallas.json', 'w'))

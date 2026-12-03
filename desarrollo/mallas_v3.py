# Mallas plana y armada de bandas y pronoto v3 + triángulos para la textura de foil.
import json, pickle, numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.prepared import prep
from scipy.spatial import Delaunay
S = {k: [np.array(c) for c in v] for k, v in json.load(open("secciones_v3.json")).items()}
PZ = pickle.load(open("piezas_v3.pkl", "rb"))
NOMBRE = {f"H_Banda_{i}": f"Banda {i}" for i in range(1, 9)}; NOMBRE["H_Pronoto"] = "Pronoto"

def malla(forma, tira, dob, paso=1.0):
    partes = [g for g in (forma.intersection(tira), forma.difference(tira)) for g in getattr(g, "geoms", [g]) if g.area > 0.05]
    pts = []
    for pp in partes:
        for ring in [pp.exterior] + list(pp.interiors):
            pts += [ring.interpolate(t).coords[0] for t in np.arange(0, ring.length, 0.5)] + list(ring.coords)
    for a, b in dob:
        l = LineString([a, b]); pts += [l.interpolate(t).coords[0] for t in np.linspace(0, l.length, 15)]
    x0, y0, x1, y1 = forma.bounds; P = prep(forma); bordes = shapely.union_all([pp.boundary for pp in partes])
    for x in np.arange(x0, x1, paso):
        for y in np.arange(y0, y1, paso):
            q = Point(x, y)
            if P.contains(q) and bordes.distance(q) > 0.3: pts.append((x, y))
    pts = np.unique(np.round(np.array(pts), 4), axis=0); Fs = []
    for pp in partes:
        idx = np.where(shapely.dwithin(shapely.points(pts), pp, 1e-3))[0]
        tri = Delaunay(pts[idx]).simplices
        ok = shapely.contains_xy(pp, *pts[idx][tri].mean(1).T); Fs.append(idx[tri[ok]])
    F = np.concatenate(Fs); u = np.unique(F); m = -np.ones(len(pts), int); m[u] = np.arange(len(u))
    F = m[F]; V = pts[u]
    # todos los triángulos en el mismo sentido
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    neg = ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) < 0
    F[neg] = F[neg][:, [0, 2, 1]]
    return V, F

def levantar_factory(P, cols):
    K, n = len(P), len(P[0])
    quads = [(k, i) for k in range(K - 1) for i in range(n - 1)]
    Q2 = np.array([[P[k][i], P[k + 1][i], P[k + 1][i + 1], P[k][i + 1]] for k, i in quads])
    cen = Q2.mean(1)
    def lev(p):
        cand = np.argsort(np.linalg.norm(cen - p, axis=1))[:8]
        best = None
        for q in cand:
            k, i = quads[q]; a0, a1, b1, b0 = P[k][i], P[k + 1][i], P[k + 1][i + 1], P[k][i + 1]
            u, v = 0.5, 0.5
            for _ in range(15):     # inversa bilineal: u entre columnas, v a lo largo del arco
                X = (1 - v) * ((1 - u) * a0 + u * a1) + v * ((1 - u) * b0 + u * b1)
                Ju = (1 - v) * (a1 - a0) + v * (b1 - b0); Jv = ((1 - u) * b0 + u * b1) - ((1 - u) * a0 + u * a1)
                d = np.linalg.solve(np.array([Ju, Jv]).T, p - X); u += d[0]; v += d[1]
                if abs(d).max() < 1e-10: break
            fuera = max(-u, u - 1, -v, v - 1, 0)
            if best is None or fuera < best[0]: best = (fuera, k, i, u, v)
            if fuera < 1e-6: break
        _, k, i, u, v = best; u = min(max(u, 0), 1); v = min(max(v, 0), 1)
        X3 = (1 - v) * ((1 - u) * cols[k][i] + u * cols[k + 1][i]) + v * ((1 - u) * cols[k][i + 1] + u * cols[k + 1][i + 1])
        return X3, best[0] < 1e-3
    return lev

out = {}
for k, cols in S.items():
    pz = PZ[k]; P = pz["P"]; K, n = len(P), len(P[0])
    V2, F = malla(pz["forma"], pz["tira"], pz["dob"])
    lev = levantar_factory(P, cols)
    pies = []
    for e in (0, n - 1):
        f2 = np.array([P[j][e] for j in range(K)]); f3 = np.array([cols[j][e] for j in range(K)])
        pies.append((LineString(f2), f3, np.r_[0, np.cumsum(np.linalg.norm(np.diff(f3, axis=0), axis=1))]))
    tira = pz["tira"].buffer(0.02)
    V3 = np.zeros((len(V2), 3)); ntab = 0
    for j, p in enumerate(V2):
        X, ok = lev(p)
        if ok or tira.contains(Point(p)): V3[j] = X; continue
        L2, f3, L3 = min(pies, key=lambda f: f[0].distance(Point(p)))
        s = L2.project(Point(p)) / L2.length; d = L2.distance(Point(p))
        s3 = s * L3[-1]; i = int(np.clip(np.searchsorted(L3, s3) - 1, 0, K - 2)); t = (s3 - L3[i]) / (L3[i + 1] - L3[i])
        V3[j] = f3[i] * (1 - t) + f3[i + 1] * t + np.array([0, 0, -d]); ntab += 1
    # triángulos para la textura (en el plano y en 3D, con S = 0 atrás..1 adelante y A = 0..1 de pie a pie)
    t2, t3 = [], []
    for kk in range(K - 1):
        for i in range(n - 1):
            q2 = [P[kk][i], P[kk + 1][i], P[kk + 1][i + 1], P[kk][i + 1]]
            q3 = [cols[kk][i], cols[kk + 1][i], cols[kk + 1][i + 1], cols[kk][i + 1]]
            ks, iis = [kk, kk + 1, kk + 1, kk], [i, i, i + 1, i + 1]
            for tt in ((0, 1, 2), (0, 2, 3)):
                t2.append([list(map(float, q2[x])) for x in tt])
                t3.append([list(map(float, q3[x])) + [ks[x] / (K - 1), iis[x] / (n - 1)] for x in tt])
    nm = NOMBRE[k]
    out[nm] = dict(clave=k, V2=V2.tolist(), V3=V3.tolist(), F=F.tolist(), dob=pz["dob"], ranuras=pz["ranuras"],
                   contorno=[list(c) for c in pz["forma"].exterior.coords][:-1], tris2=t2, tris3=t3)
    print(nm, "vértices", len(V2), "pestañas", ntab, "z min", round(V3[:, 2].min(), 2), "z max", round(V3[:, 2].max(), 1))
json.dump(out, open("cartulinas_v3.json", "w"))

# Bandas y pronoto v3: plantilla plana con pestañas de flecha, ranuras del chasis y malla armada.
# Pestaña de flecha: cuello del ancho de la ranura − 0,6 que atraviesa los 3 mm de acrílico; luego una
# punta 2,4 mm más ancha que la ranura que se abre por debajo y queda trabada. Sin pegante ni doblez.
import json, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from scipy.spatial import Delaunay

RANURA_L, RANURA_W = 6.6, 1.0                     # ranura en el acrílico (mm)
CUELLO_W, CUELLO_L = RANURA_L - 0.6, 3.4          # 3 mm de acrílico + 0,4
PUNTA_W, PUNTA_L, PUNTA_FIN = RANURA_L + 2.4, 4.0, 3.0
TABS = {f"H_Banda_{i}": [0.5] for i in range(1, 9)}
TABS["H_Pronoto"] = [0.35, 0.8]
NOMBRE = {f"H_Banda_{i}": f"Banda {i}" for i in range(1, 9)}; NOMBRE["H_Pronoto"] = "Pronoto"

def flecha(c, u, n):
    """Polígono de la pestaña: c = centro en el pie, u = a lo largo del pie, n = hacia afuera (plano)."""
    a, b, d = CUELLO_W / 2, PUNTA_W / 2, PUNTA_FIN / 2
    pts = [c - u * a - n * 0.3, c - u * a + n * CUELLO_L, c - u * b + n * CUELLO_L, c - u * d + n * (CUELLO_L + PUNTA_L),
           c + u * d + n * (CUELLO_L + PUNTA_L), c + u * b + n * CUELLO_L, c + u * a + n * CUELLO_L, c + u * a - n * 0.3]
    return Polygon(pts)

def tercer(a, b, da, db, lado):
    L = np.linalg.norm(b - a); x = (da ** 2 - db ** 2 + L ** 2) / (2 * L); h = np.sqrt(max(da ** 2 - x ** 2, 0))
    u = (b - a) / L; n = np.array([-u[1], u[0]]); return a + u * x + lado * n * h

def _tira(A, B):
    n = len(A); FA = np.zeros((n, 2)); FB = np.zeros((n, 2)); FB[0] = [np.linalg.norm(B[0] - A[0]), 0]
    for j in range(n - 1):
        FA[j + 1] = tercer(FA[j], FB[j], np.linalg.norm(A[j + 1] - A[j]), np.linalg.norm(A[j + 1] - B[j]), +1)
        FB[j + 1] = tercer(FB[j], FA[j + 1], np.linalg.norm(B[j + 1] - B[j]), np.linalg.norm(B[j + 1] - A[j + 1]), -1)
    return FA, FB

def _alinear(src, dst):
    """Rotación + traslación (sin espejo) que lleva los puntos src sobre dst."""
    cs, cd = src.mean(0), dst.mean(0); H = (src - cs).T @ (dst - cd); U, _, Vt = np.linalg.svd(H)
    R = (U @ Vt).T
    if np.linalg.det(R) < 0: Vt[-1] *= -1; R = (U @ Vt).T
    return lambda X: (X - cs) @ R.T + cd

def desplegar(cols):
    """Cada tira entre dos columnas se aplana sola (exacta) y se pega a la anterior por la columna común."""
    P = list(_tira(cols[0], cols[1]))
    for k in range(1, len(cols) - 1):
        FA, FB = _tira(cols[k], cols[k + 1])
        T = _alinear(FA, P[k]); FBt = T(FB)
        P.append(FBt)
    err = 0
    D = lambda p, q: np.linalg.norm(p - q)
    for k in range(len(cols) - 1):
        for i in range(len(cols[0]) - 1):
            err = max(err, abs(D(P[k][i], P[k + 1][i + 1]) - D(cols[k][i], cols[k + 1][i + 1])),
                      abs(D(P[k][i + 1], P[k + 1][i]) - D(cols[k][i + 1], cols[k + 1][i])),
                      abs(D(P[k][i], P[k + 1][i]) - D(cols[k][i], cols[k + 1][i])))
    return P, err

def pieza(k, cols):
    P, err = desplegar(cols); K, n = len(P), len(P[0])
    tira = Polygon(list(map(tuple, P[0])) + [tuple(P[j][-1]) for j in range(1, K)] + list(map(tuple, P[-1][::-1]))
                   + [tuple(P[j][0]) for j in range(K - 2, 0, -1)]).buffer(0)
    cen = np.array(tira.centroid.coords[0])
    tabs, dob, ran = [], [], []
    for e in (0, n - 1):                                     # los dos pies
        pie2 = LineString([P[j][e] for j in range(K)]); pie3 = np.array([cols[j][e] for j in range(K)])
        L3 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pie3, axis=0), axis=1))]
        for f in TABS[k]:
            s = f * pie2.length; c = np.array(pie2.interpolate(s).coords[0])
            q = np.array(pie2.interpolate(min(s + 0.5, pie2.length)).coords[0]); p = np.array(pie2.interpolate(max(s - 0.5, 0)).coords[0])
            u = (q - p) / np.linalg.norm(q - p); nn = np.array([-u[1], u[0]])
            if nn @ (c - cen) < 0: nn = -nn
            # en 3D: mismo punto del pie por longitud de arco (el pie es una línea sobre el chasis)
            s3 = f * L3[-1]; j = min(np.searchsorted(L3, s3) - 1, K - 2); j = max(j, 0); t = (s3 - L3[j]) / (L3[j + 1] - L3[j])
            c3 = pie3[j] * (1 - t) + pie3[j + 1] * t; d3 = pie3[j + 1] - pie3[j]
            tabs.append(flecha(c, u, nn)); dob.append([list(c - u * CUELLO_W / 2), list(c + u * CUELLO_W / 2)])
            ran.append(dict(pieza=NOMBRE[k], x=float(c3[0]), y=float(c3[1]), ang=float(np.degrees(np.arctan2(d3[1], d3[0]))),
                            largo=RANURA_L, ancho=RANURA_W, z_pie=float(c3[2])))
    forma = unary_union([tira] + tabs).buffer(0.01).buffer(-0.01)
    forma = max(getattr(forma, "geoms", [forma]), key=lambda g: g.area)
    return dict(P=P, err=err, forma=forma, tira=tira, dob=dob, ranuras=ran, tabs=tabs)

if __name__ == "__main__":
    S = {k: [np.array(c) for c in v] for k, v in json.load(open("secciones_v3.json")).items()}
    out = {}
    for k, cols in S.items():
        p = pieza(k, cols)
        print(k, "error", round(p["err"], 4), "área", round(p["forma"].area), "pestañas", len(p["tabs"]), "válida", p["forma"].is_valid)
        out[k] = p
    import pickle; pickle.dump(out, open("piezas_v3.pkl", "wb"))

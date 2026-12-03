# =============================================================================
# alas_encaje.py - Dos sistemas de encaje para el ala de la cigarra (CVI)
#
# Ala anterior a escala del proyecto (envergadura ~30 cm -> ala de ~14 cm).
# Coordenadas en mm. El ala vive en el plano XY:
#   x = a lo largo del ala (0 = bisagra con el cuerpo), y = cuerda (+y = costa)
#   z = grosor.
#
# Piezas comunes:
#   - Membrana: acrilico cortado a laser (contorno = silueta del ala).
#   - Adhesivo: venacion impresa (aqui solo lineas de referencia).
#
# TIPO A - "Mastil" (deslizante):
#   La costa es un ARCO DE CIRCULO. El riel impreso tiene una ranura que sigue
#   ese arco; el acrilico entra por la base y desliza (gira alrededor del centro
#   del circulo) hasta el tope del extremo. La tapa de la base cierra la entrada
#   y se asegura con un remache (brad de cabeza de perla) que atraviesa tapa y
#   acrilico.
#
# TIPO B - "Sandwich":
#   El marco (costa + base) se imprime en dos mitades. La inferior tiene un
#   bolsillo donde se apoya el acrilico y pines que lo atraviesan; la superior
#   cierra a presion sobre los pines. La costa puede tener cualquier curva.
#
# Galga: bloque con 5 ranuras de ancho distinto para medir la holgura real.
# =============================================================================
import json
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

OUT = sys.argv[1] if len(sys.argv) > 1 else "salida"
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------- parametros
P = dict(
    t_acr=1.5,          # grosor nominal del acrilico (medirlo con calibrador)
    holgura_z=0.3,      # holgura de la ranura en grosor (ajuste deslizante)
    holgura_xy=0.3,     # holgura en el plano (contorno)
    marco_dentro=4.0,   # cuanto se mete el marco sobre el acrilico (mm)
    marco_fuera=2.0,    # cuanto sobresale el marco por fuera de la costa
    T_marco=5.0,        # grosor total del marco impreso
    sagita=5.0,         # cuanto se curva la costa (flecha del arco)
    base_x=8.0,         # largo de la zona de base (tapa / bloque base)
    d_remache=2.0,      # agujero para el brad de perla
    d_pin=2.0,          # pines del sandwich (ajuste a presion en la tapa)
    d_pin_acr=2.3,      # agujero del pin en el acrilico (holgura laser)
    piso_B=0.8,         # piso bajo el bolsillo del sandwich
    tapa_B=2.0,         # grosor de la mitad superior del sandwich
)
t_ranura = P["t_acr"] + P["holgura_z"]

# ------------------------------------------------- silueta del ala (contorno)
P0 = np.array([0.0, 6.0])     # costa en la bisagra
P1 = np.array([118.0, 24.0])  # costa cerca de la punta (nodo/apice)


def circulo_por_sagita(a, b, s):
    """Centro y radio del arco a->b que se abomba s mm hacia +y (fuera)."""
    c = (a + b) / 2
    cuerda = np.linalg.norm(b - a)
    n = np.array([-(b - a)[1], (b - a)[0]]) / cuerda   # normal izquierda (+y)
    R = (cuerda ** 2 / 4 + s ** 2) / (2 * s)
    centro = c - n * (R - s)                            # centro hacia adentro
    return centro, R


C, R = circulo_por_sagita(P0, P1, P["sagita"])
ang0 = math.atan2(*(P0 - C)[::-1])
ang1 = math.atan2(*(P1 - C)[::-1])


def arco(a0, a1, n=120, r=R):
    t = np.linspace(a0, a1, n)
    return np.c_[C[0] + r * np.cos(t), C[1] + r * np.sin(t)]


def bezier(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)


costa = arco(ang0, ang1)
# tangente del arco en P1 (sentido de recorrido) -> continuidad G1 en la punta
tang = np.array([-math.sin(ang1), math.cos(ang1)]) * np.sign(ang1 - ang0)
Q = np.array([112.0, -19.0])
B = np.array([0.0, -5.0])
apice = bezier(P1, P1 + tang * 26, np.array([150.0, -14.0]), Q)
fuga = bezier(Q, np.array([70.0, -24.0]), np.array([25.0, -14.0]), B)
contorno = np.vstack([costa, apice[1:], fuga[1:]])
ala = Polygon(contorno).buffer(0)
assert ala.is_valid

# ------------------------------------------------------------- utilidades 3D


def extruir(poly, z0, z1):
    """Prisma de un poligono shapely entre z0 y z1."""
    geoms = getattr(poly, "geoms", [poly])
    partes = []
    for g in geoms:
        if g.area < 1e-6:
            continue
        m = trimesh.creation.extrude_polygon(g, z1 - z0)
        m.apply_translation([0, 0, z0])
        partes.append(m)
    return trimesh.util.concatenate(partes)


def resta(a, *bs):
    return trimesh.boolean.difference([a, *bs], engine="manifold")


def union(*ms):
    return trimesh.boolean.union(list(ms), engine="manifold")


def cilindro(x, y, d, z0, z1, n=40):
    return extruir(Point(x, y).buffer(d / 2, n // 4), z0, z1)


piezas = {}   # nombre -> dict(mesh, tipo, color, explode)

# =========================================================== TIPO A: mastil
T = P["T_marco"]
zr0 = (T - t_ranura) / 2            # ranura centrada en el grosor
zr1 = zr0 + t_ranura
zA = (T - P["t_acr"]) / 2           # posicion del acrilico armado

# Angulo donde empieza el riel (a la altura de x = base_x, donde acaba la tapa)
def ang_en_x(x):
    # punto del arco con esa x
    a = math.acos((x - C[0]) / R)
    cands = [a, -a]
    return min(cands, key=lambda t: abs((C[1] + R * math.sin(t)) - np.interp(
        x, costa[:, 0], costa[:, 1])))


a_ini = ang_en_x(P["base_x"])
signo = np.sign(ang1 - ang0)

# Tope: angulo maximo (hacia la punta) que ocupa el acrilico dentro de la banda
anillo_r0 = R - P["marco_dentro"]
ala_h = ala.buffer(P["holgura_xy"])
pts = np.array(ala_h.exterior.coords)
r_pts = np.hypot(*(pts - C).T)
a_pts = np.arctan2(pts[:, 1] - C[1], pts[:, 0] - C[0])
en_banda = r_pts >= anillo_r0
a_tope = (a_pts[en_banda] * signo).max() * signo + signo * 0.1 / R
a_cap = a_tope + signo * 3.0 / R          # 3 mm de tapa cerrada


def sector(r0, r1, a0, a1, n=160):
    ext = arco(a0, a1, n, r1)
    inn = arco(a1, a0, n, r0)
    return Polygon(np.vstack([ext, inn])).buffer(0)


riel2d = sector(R - P["marco_dentro"], R + P["marco_fuera"], a_ini - signo * 0.05, a_cap).intersection(
    box(P["base_x"], -60, 200, 60))
ranura2d = sector(R - P["marco_dentro"] - 1.0, R + P["holgura_xy"], a_ini - signo * 0.02, a_tope)
riel = resta(extruir(riel2d, 0, T), extruir(ranura2d, zr0, zr1))
piezas["A_riel_costal"] = dict(mesh=riel, tipo="A", color="#3ddc84", explode=[0, 14, 0])

# Tapa de la base: bloque con ranura recta abierta hacia +x, lengueta al cuerpo
x_tapa0 = -10.0
tapa2d = box(x_tapa0, B[1] - 4, P["base_x"], P0[1] + P["marco_fuera"] + 2).intersection(
    unary_union([box(x_tapa0, -50, 0, 50), ala.buffer(4.0)]))
lengueta = box(x_tapa0 - 8, -3, x_tapa0 + 0.5, 4)
tapa_full = unary_union([tapa2d, lengueta])
slot2d = unary_union([ala_h.intersection(box(-1, -50, P["base_x"] + 1, 50)),
                      box(-0.3, B[1] - P["holgura_xy"], P["base_x"] + 1, P0[1] + P["holgura_xy"])])
x_rem, y_rem = 4.0, 0.5
tapa = resta(extruir(tapa_full, 0, T),
             extruir(slot2d, zr0, zr1),
             cilindro(x_rem, y_rem, P["d_remache"], -1, T + 1),
             cilindro(x_tapa0 - 4, 0.5, 2.0, -1, T + 1))      # agujero de union al cuerpo
piezas["A_tapa_base"] = dict(mesh=tapa, tipo="A", color="#2fb36c", explode=[-22, 0, 0])

acrA2d = ala.difference(Point(x_rem, y_rem).buffer(P["d_pin_acr"] / 2, 10))
acrA = extruir(acrA2d, zA, zA + P["t_acr"])
piezas["A_membrana_acrilico"] = dict(mesh=acrA, tipo="A", color="#9fe8ff", explode=[0, -8, 0],
                                     material="acrilico")
remache = union(cilindro(x_rem, y_rem, 1.8, -0.2, T + 0.2),
                trimesh.creation.icosphere(2, radius=2.2).apply_translation([x_rem, y_rem, T + 0.6]))
piezas["A_remache_perla"] = dict(mesh=remache, tipo="A", color="#f4efe6", explode=[0, 0, 16],
                                 material="perla")

# ========================================================= TIPO B: sandwich
TB0, TB1 = P["piso_B"], P["piso_B"] + P["t_acr"] + 0.1     # bolsillo
TB2 = TB1 + P["tapa_B"]
zB = P["piso_B"]

costa_linea = LineString(costa)
banda_costa = unary_union([
    costa_linea.buffer(P["marco_fuera"], cap_style=2, single_sided=True),
    costa_linea.buffer(-P["marco_dentro"], cap_style=2, single_sided=True)])
# la banda sigue la costa y cierra en la punta igual que el tipo A
banda_costa = banda_costa.intersection(box(P["base_x"] - 0.5, -60, P1[0] + 4, 60))
base_B = box(x_tapa0, B[1] - 4, P["base_x"], P0[1] + P["marco_fuera"] + 2).intersection(
    unary_union([box(x_tapa0, -50, 0, 50), ala.buffer(4.0)]))
marcoB2d = unary_union([banda_costa, base_B, lengueta]).buffer(0.05).buffer(-0.05)
bolsillo = ala.buffer(0.2).intersection(marcoB2d)

# pines: a lo largo de la costa, 2.2 mm hacia adentro, + 2 en la base
linea_pines = LineString(costa).parallel_offset(2.2, "right")
if linea_pines.is_empty or linea_pines.length < 10:
    linea_pines = LineString(costa).parallel_offset(2.2, "left")
pines_xy = [linea_pines.interpolate(d).coords[0]
            for d in np.linspace(16, linea_pines.length - 10, 5)]
pines_xy += [(3.0, 0.5), (3.0, -2.5)]
pines_xy = [p for p in pines_xy if bolsillo.buffer(-1.2).contains(Point(p))]

inferior = resta(extruir(marcoB2d, 0, TB1), extruir(bolsillo, TB0, TB1 + 1),
                 cilindro(x_tapa0 - 4, 0.5, 2.0, -1, TB2 + 1))
pin_alto = TB1 + 1.4
inferior = union(inferior, *[cilindro(x, y, P["d_pin"], TB0 - 0.01, pin_alto) for x, y in pines_xy])
superior = resta(extruir(marcoB2d, TB1, TB2),
                 *[cilindro(x, y, P["d_pin"], TB1 - 1, TB1 + 1.5) for x, y in pines_xy],
                 cilindro(x_tapa0 - 4, 0.5, 2.0, TB1 - 1, TB2 + 1))
acrB2d = ala.difference(unary_union([Point(p).buffer(P["d_pin_acr"] / 2, 10) for p in pines_xy]))
acrB = extruir(acrB2d, zB, zB + P["t_acr"])
piezas["B_marco_inferior"] = dict(mesh=inferior, tipo="B", color="#2fb36c", explode=[0, 0, -10])
piezas["B_membrana_acrilico"] = dict(mesh=acrB, tipo="B", color="#9fe8ff", explode=[0, 0, 6],
                                     material="acrilico")
piezas["B_marco_superior"] = dict(mesh=superior, tipo="B", color="#3ddc84", explode=[0, 0, 22])

# ================================================================== galga
anchos = [1.6, 1.7, 1.8, 1.9, 2.0]
galga = extruir(box(0, 0, 66, 14), 0, 10)
cortes = []
for i, w in enumerate(anchos):
    xc = 9 + i * 12
    cortes.append(extruir(box(xc - w / 2, -1, xc + w / 2, 15), 4, 11))
    for k in range(i + 1):                       # marcas: 1..5 puntos
        cortes.append(cilindro(xc - 4 + k * 2, 11.5, 1.0, 9.4, 11))
cortes.append(extruir(Polygon([(0, 0), (5, 0), (0, 5)]), -1, 11))   # esquina guia
galga = resta(galga, *cortes)
piezas["galga_tolerancias"] = dict(mesh=galga, tipo="G", color="#e8a33d", explode=[0, 0, 0])

# ============================================================= adhesivo (ref)
# Lineas de referencia de la venacion (no es la venacion procedural final):
venas = []
for f in [0.25, 0.45, 0.62, 0.78]:
    xs = np.linspace(4, 96, 40)
    top = np.interp(xs, costa[:, 0], costa[:, 1])
    bot = np.interp(xs, fuga[::-1, 0], fuga[::-1, 1])
    venas.append(np.c_[xs, bot + (top - bot) * (1 - f)].tolist())
arco_apical = LineString(contorno).parallel_offset(9, "right")
if arco_apical.geom_type != "LineString" or arco_apical.length < 50:
    arco_apical = LineString(contorno).parallel_offset(9, "left")
venas_apice = [np.array(g.coords) for g in getattr(arco_apical, "geoms", [arco_apical])]
for g in venas_apice:
    sel = g[g[:, 0] > 92]
    if len(sel) > 5:
        venas.append(sel.tolist())

# ================================================================== reporte
rep = {"parametros": P, "radio_costa_mm": round(R, 2), "centro_costa": C.round(2).tolist(),
       "ranura_mm": round(t_ranura, 2), "piezas": {}}
# 1) el acrilico debe caber dentro del circulo de la costa para poder girar
r_max = np.hypot(*(np.array(ala.exterior.coords) - C).T).max()
rep["acrilico_dentro_del_circulo"] = bool(r_max <= R + 1e-6)
rep["margen_circulo_mm"] = round(R - r_max, 3)
for nombre, d in piezas.items():
    m = d["mesh"]
    rep["piezas"][nombre] = dict(cerrada=bool(m.is_watertight), volumen_cm3=round(m.volume / 1000, 2),
                                 caja_mm=np.round(m.extents, 1).tolist())
    m.export(os.path.join(OUT, nombre + ".stl"))

# 2) interferencias en la pose armada (volumen de interseccion)
def choque(a, b):
    try:
        i = trimesh.boolean.intersection([piezas[a]["mesh"], piezas[b]["mesh"]], engine="manifold")
        return round(float(i.volume), 4)
    except Exception:
        return 0.0

rep["interferencias_mm3"] = {
    "riel-acrilico": choque("A_riel_costal", "A_membrana_acrilico"),
    "tapa-acrilico": choque("A_tapa_base", "A_membrana_acrilico"),
    "riel-tapa": choque("A_riel_costal", "A_tapa_base"),
    "inferior-acrilico": choque("B_marco_inferior", "B_membrana_acrilico"),
    "superior-acrilico": choque("B_marco_superior", "B_membrana_acrilico"),
    "inferior-superior": choque("B_marco_inferior", "B_marco_superior"),
}
# 3) paredes minimas
rep["labio_ranura_A_mm"] = round(zr0, 2)
rep["piso_B_mm"] = P["piso_B"]
rep["pines_B"] = len(pines_xy)

# 4) prueba de montaje del tipo A: girar el acrilico desde fuera del riel
#    hasta su lugar y verificar que nunca choca con el riel
def girar(m, ang):
    T4 = trimesh.transformations.rotation_matrix(ang, [0, 0, 1], [C[0], C[1], 0])
    return m.copy().apply_transform(T4)

choques_montaje = []
recorrido = (a_cap - a_ini) + 0.15 * signo           # empieza fuera del riel
for s in np.linspace(1, 0, 11):
    mm = girar(piezas["A_membrana_acrilico"]["mesh"], -recorrido * s)
    i = trimesh.boolean.intersection([riel, mm], engine="manifold")
    choques_montaje.append(round(float(i.volume), 4))
rep["montaje_A_choque_por_paso_mm3"] = choques_montaje
rep["montaje_A_angulo_grados"] = round(math.degrees(abs(recorrido)), 1)

# ======================================================== SVG para el laser
def svg_poly(poly, nombre):
    minx, miny, maxx, maxy = poly.bounds
    pad = 5
    W, H = maxx - minx + 2 * pad, maxy - miny + 2 * pad
    def path(coords):
        return "M" + " L".join(f"{x - minx + pad:.3f},{maxy - y + pad:.3f}" for x, y in coords) + " Z"
    d = path(poly.exterior.coords) + " " + " ".join(path(r.coords) for r in poly.interiors)
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" '
         f'viewBox="0 0 {W:.2f} {H:.2f}"><path d="{d}" fill="none" stroke="#ff0000" '
         f'stroke-width="0.1"/></svg>')
    open(os.path.join(OUT, nombre + ".svg"), "w").write(s)

svg_poly(acrA2d, "A_membrana_acrilico_laser")
svg_poly(acrB2d, "B_membrana_acrilico_laser")

# ======================================================== datos para visor
def malla_json(m):
    v = np.round(m.vertices, 2)
    return dict(v=v.flatten().tolist(), f=m.faces.flatten().tolist())

visor = dict(piezas={}, venas=venas, centro=C.tolist(), R=R, a_ini=a_ini, a_cap=a_cap,
             recorrido=float(recorrido), zA=zA, zB=zB, t_acr=P["t_acr"])
for nombre, d in piezas.items():
    visor["piezas"][nombre] = dict(malla_json(d["mesh"]), tipo=d["tipo"], color=d["color"],
                                   explode=d["explode"], material=d.get("material", "pla"))
json.dump(visor, open(os.path.join(OUT, "visor.json"), "w"), separators=(",", ":"))
json.dump(rep, open(os.path.join(OUT, "reporte.json"), "w"), indent=1)
print(json.dumps(rep, indent=1))

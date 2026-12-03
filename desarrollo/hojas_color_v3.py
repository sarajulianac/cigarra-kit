# Hojas carta 1:1 con la máscara de foil holográfico de TODAS las cartulinas (8 bandas, pronoto y
# mesonoto B en 2 piezas). Negro = foil. Línea negra = cortar, punteada = doblar.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import json, pickle, numpy as np
from shapely.geometry import Polygon, LineString
from shapely import affinity
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
U = PROYECTO + "/texturas_cartulina/"
W, H, M, SEP, SANG = 215.9, 279.4, 9.0, 6.0, 2.0
PL = json.load(open(U + "cartulinas_planas.json"))
C = json.load(open("cartulinas_v3.json")); G = pickle.load(open("meso_v2.pkl", "rb"))
piezas = []
for nm, v in C.items():
    piezas.append(dict(nm=nm, forma=Polygon(v["contorno"]), dob=v["dob"], png=PL[nm]["png"], caja=PL[nm]["caja"]))
for nm, k, dob in (("Mesonoto B · atrás", "ba", G["pest_ba"] + G["costura"]), ("Mesonoto B · adelante", "bd", G["pest_bd"] + G["dob_flechas"])):
    piezas.append(dict(nm=nm, forma=G[k], dob=[[list(a), list(b)] for a, b in dob], png=PL[nm]["png"], caja=PL[nm]["caja"]))
for p in piezas:
    best = None
    for a in range(0, 180, 2):
        x0, y0, x1, y1 = affinity.rotate(p["forma"], a, origin=(0, 0)).bounds
        w, h = x1 - x0, y1 - y0
        if h > H - 2 * M - 14 or w > W - 2 * M: continue
        if best is None or w + 0.05 * h < best[0]: best = (w + 0.05 * h, a, w, h)
    p["a"], p["w"], p["h"] = best[1:]
piezas.sort(key=lambda p: -p["h"])
hojas, hoja, x, y, alto = [], [], M, H - M - 14, 0
for p in piezas:
    if x + p["w"] > W - M: x = M; y -= alto + SEP + 4; alto = 0
    if y - p["h"] < M + 12:
        hojas.append(hoja); hoja = []; x, y, alto = M, H - M - 14, 0
    p["pos"] = (x, y - p["h"]); hoja.append(p); x += p["w"] + SEP; alto = max(alto, p["h"])
hojas.append(hoja)
REG = [(5.0, 5.0), (W - 5.0, H - 5.0), (5.0, H - 5.0)]
c = canvas.Canvas("cartulinas_color_majestic_carta.pdf", pagesize=(W * mm, H * mm)); c.setTitle("Cigarra · cartulinas a color (v3)")
def ruta(poly):
    pa = c.beginPath()
    for ring in [poly.exterior] + list(poly.interiors):
        pts = list(ring.coords); pa.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for q in pts[1:]: pa.lineTo(q[0] * mm, q[1] * mm)
        pa.close()
    return pa
for n, hoja in enumerate(hojas, 1):
    c.setFont("Helvetica-Bold", 9); c.drawString(M * mm, (H - M - 3) * mm, f"Cigarra · bandas, pronoto y mesonoto · versión a color (sin foil) · hoja {n}/{len(hojas)}")
    c.setFont("Helvetica", 6.3)
    c.drawString(M * mm, (H - M - 7) * mm, "Imprimir al 100 % a COLOR sobre cartulina Majestic Fresh Mint 250 g (lo blanco no lleva tinta). Línea negra = cortar (también las ranuras).")
    c.drawString(M * mm, (H - M - 10.5) * mm, "Punteada = doblar. Pestañas de flecha de los pies: NO se doblan; se empujan por la ranura del acrílico hasta que la punta se abre por debajo y queda trabada.")
    for p in hoja:
        R = lambda g: affinity.rotate(g, p["a"], origin=(0, 0)); bx0, by0, _, _ = R(p["forma"]).bounds
        ox, oy = p["pos"][0] - bx0, p["pos"][1] - by0
        c.saveState(); c.translate(ox * mm, oy * mm); c.rotate(p["a"])
        c.clipPath(ruta(p["forma"].buffer(SANG, join_style=2)), stroke=0, fill=0)
        x0, y0, wi, hi = p["caja"]; c.drawImage("color_" + p["png"], x0 * mm, y0 * mm, wi * mm, hi * mm)
        c.restoreState()
        c.saveState(); c.translate(ox * mm, oy * mm); c.rotate(p["a"])
        c.setLineWidth(0.25); c.setStrokeColorRGB(0, 0, 0); c.drawPath(ruta(p["forma"]), stroke=1, fill=0)
        c.setDash(2, 1.5); c.setStrokeColorRGB(0.15, 0.35, 1.0); c.setLineWidth(0.35)
        for a, b in p["dob"]: c.line(a[0] * mm, a[1] * mm, b[0] * mm, b[1] * mm)
        c.restoreState()
        c.setFont("Helvetica", 6); c.setFillColorRGB(0.3, 0.3, 0.3)
        c.drawString(p["pos"][0] * mm, (p["pos"][1] + p["h"] + 1.2) * mm, p["nm"]); c.setFillColorRGB(0, 0, 0)
    for (mx, my) in REG:      # marcas de registro (mismas que en el SVG del láser)
        c.setLineWidth(0.2); c.setStrokeColorRGB(0, 0, 0); c.circle(mx * mm, my * mm, 2.5 * mm)
        c.line((mx - 4) * mm, my * mm, (mx + 4) * mm, my * mm); c.line(mx * mm, (my - 4) * mm, mx * mm, (my + 4) * mm)
    c.setLineWidth(0.25); c.rect((W - M - 10) * mm, M * mm, 10 * mm, 10 * mm); c.setFont("Helvetica", 6); c.drawRightString((W - M - 12) * mm, (M + 4) * mm, "1 cm")
    c.showPage()
c.save(); print(len(hojas), "hojas:", [[p["nm"] for p in h] for h in hojas])



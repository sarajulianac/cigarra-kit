# Capas UV en vectores + LÍNEA DE CORTE (color directo "CutContour", el estándar de imprimir-y-cortar)
# y dobleces ("Doblez", punteado). Un PDF con todo junto y los PDF/SVG por capa.
import numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union
exec(open("uv_vector.py").read().split("from reportlab.pdfgen import canvas")[0])
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import CMYKColorSep
BLANCO = CMYKColorSep(0, 0, 0, 1, spotName="White", density=1)
MENTA = CMYKColorSep(0.40, 0.0, 0.20, 0.0, spotName="Menta", density=1)
CORTE = CMYKColorSep(0, 1, 0, 0, spotName="CutContour", density=1)
DOBLEZ = CMYKColorSep(1, 0, 0, 0, spotName="Doblez", density=1)
def colocar(p, g):
    R2 = lambda q: affinity.rotate(q, p["a"], origin=(0, 0)); bx0, by0, _, _ = R2(p["forma"]).bounds
    return affinity.translate(R2(g), p["pos"][0] - bx0, p["pos"][1] - by0)
def path(c, geom, mm_=mm):
    pa = c.beginPath()
    for q in getattr(geom, "geoms", [geom]):
        if q.is_empty: continue
        for ring in [q.exterior] + list(q.interiors):
            cs = list(ring.coords); pa.moveTo(cs[0][0]*mm_, cs[0][1]*mm_)
            for x, y in cs[1:]: pa.lineTo(x*mm_, y*mm_)
            pa.close()
    return pa
salidas = {"todo": "uv_impresion_y_corte_carta.pdf", "blanco": "uv_capa_tinta_blanca_carta_vector.pdf", "menta": "uv_capa_color_menta_carta_vector.pdf"}
pdfs = {k: canvas.Canvas(v, pagesize=(W * mm, H * mm)) for k, v in salidas.items()}
for n, hoja in enumerate(hojas, 1):
    Z = unary_union([zona_tinta(p) for p in hoja])
    formas = [colocar(p, p["forma"]) for p in hoja]
    dobs = [colocar(p, LineString([tuple(a), tuple(b)])) for p in hoja for a, b in p["dob"]]
    for k, c in pdfs.items():
        c.setFont("Helvetica", 6); c.setFillColorRGB(0, 0, 0)
        c.drawString(9 * mm, (H - 6) * mm, f"Cigarra · {'blanco + menta + corte' if k=='todo' else ('TINTA BLANCA' if k=='blanco' else 'COLOR MENTA')} · hoja {n}/{len(hojas)} · 100 % · CutContour = cortar · Doblez = marcar")
        for (mx, my) in REG:
            c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.2); c.circle(mx*mm, my*mm, 2.5*mm)
            c.line((mx-4)*mm, my*mm, (mx+4)*mm, my*mm); c.line(mx*mm, (my-4)*mm, mx*mm, (my+4)*mm)
        if k in ("todo", "blanco"):
            c.setFillColor(BLANCO); c.setFillOverprint(k == "todo"); c.drawPath(path(c, Z), stroke=0, fill=1)
        if k in ("todo", "menta"):
            c.setFillColor(MENTA); c.setFillOverprint(k == "todo"); c.drawPath(path(c, Z), stroke=0, fill=1)
        c.setStrokeColor(CORTE); c.setStrokeOverprint(True); c.setLineWidth(0.25)
        for f in formas: c.drawPath(path(c, f), stroke=1, fill=0)
        c.setStrokeColor(DOBLEZ); c.setDash(2, 1.5)
        for l in dobs:
            (xa, ya), (xb, yb) = l.coords; c.line(xa*mm, ya*mm, xb*mm, yb*mm)
        c.setDash(); c.setStrokeColorRGB(0, 0, 0); c.rect((W - 19)*mm, 9*mm, 10*mm, 10*mm)
        c.showPage()
    # SVG con capas (grupos con id) para Illustrator / software del plotter
    Yf = lambda y: H - y
    def d_of(g):
        out = []
        for q in getattr(g, "geoms", [g]):
            for ring in [q.exterior] + list(q.interiors):
                out.append("M" + " L".join(f"{x:.3f},{Yf(y):.3f}" for x, y in ring.coords) + " Z")
        return " ".join(out)
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">',
         f'<g id="TINTA_blanco_y_menta"><path fill="#9fd4bf" fill-rule="evenodd" d="{d_of(Z)}"/></g>',
         '<g id="CutContour" fill="none" stroke="#ff00ff" stroke-width="0.1">'] + [f'<path d="{d_of(f)}"/>' for f in formas] + ['</g>',
         '<g id="Doblez" stroke="#0000ff" stroke-width="0.1" stroke-dasharray="2 1.5">'] + \
        [f'<line x1="{l.coords[0][0]:.3f}" y1="{Yf(l.coords[0][1]):.3f}" x2="{l.coords[1][0]:.3f}" y2="{Yf(l.coords[1][1]):.3f}"/>' for l in dobs] + ['</g>',
         '<g id="Registro" fill="none" stroke="#000" stroke-width="0.1">'] + \
        [f'<circle cx="{mx}" cy="{Yf(my)}" r="2.5"/><path d="M{mx-4},{Yf(my)} H{mx+4} M{mx},{Yf(my)-4} V{Yf(my)+4}"/>' for mx, my in REG] + ['</g>', '</svg>']
    open(f"uv_impresion_y_corte_hoja{n}.svg", "w").write("\n".join(L))
for c in pdfs.values(): c.save()
print("ok")

# Capa UV en VECTORES: celdas de 1,5 mm de la máscara → polígonos, recortados a la pieza + 2 mm de sangrado.
# Salida: SVG por hoja (relleno negro = tinta) y PDF vectorial con la tinta como color directo "White" / menta.
import numpy as np, shapely
from PIL import Image
from shapely.geometry import box
from shapely.ops import unary_union
src = open("hojas_foil_v3.py").read(); src = src[:src.index("REG = ")]
NS = {}; exec(src, NS)
hojas, U, W, H, SANG, affinity = NS["hojas"], NS["U"], NS["W"], NS["H"], NS["SANG"], NS["affinity"]
REG = [(5.0, 5.0), (W - 5.0, H - 5.0), (5.0, H - 5.0)]
def zona_tinta(p):
    im = np.array(Image.open(U + p["png"]).convert("L")) > 127          # True = papel → lleva tinta
    Hp, Wp = im.shape; x0, y0, w, h = p["caja"]; R = Wp / w; c = int(round(1.5 * R))
    cuadros = []
    for ci in range(0, Hp, c):
        for cj in range(0, Wp, c):
            if im[min(ci + c // 2, Hp - 1), min(cj + c // 2, Wp - 1)]:
                cuadros.append(box(x0 + cj / R, y0 + h - min(ci + c, Hp) / R, x0 + min(cj + c, Wp) / R, y0 + h - ci / R))
    g = unary_union([q.buffer(0.01, join_style=2) for q in cuadros]).buffer(-0.01, join_style=2)
    g = g.intersection(p["forma"].buffer(SANG, join_style=2))
    R2 = lambda q: affinity.rotate(q, p["a"], origin=(0, 0)); bx0, by0, _, _ = R2(p["forma"]).bounds
    return affinity.translate(R2(g), p["pos"][0] - bx0, p["pos"][1] - by0)
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import CMYKColorSep
BLANCO = CMYKColorSep(0, 0, 0, 1, spotName="White", density=1)
MENTA = CMYKColorSep(0.30, 0.0, 0.20, 0.10, spotName="Menta", density=1)
def anillos(g):
    for q in getattr(g, "geoms", [g]):
        if q.is_empty: continue
        yield q
pdfs = {"blanco": canvas.Canvas("uv_capa_tinta_blanca_carta_vector.pdf", pagesize=(W * mm, H * mm)),
        "menta": canvas.Canvas("uv_capa_color_menta_carta_vector.pdf", pagesize=(W * mm, H * mm))}
for n, hoja in enumerate(hojas, 1):
    Z = unary_union([zona_tinta(p) for p in hoja])
    # SVG (negro = tinta). Mismo origen y tamaño que el PDF y los SVG de corte.
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">']
    for (mx, my) in REG:
        L.append(f'<circle cx="{mx}" cy="{H-my}" r="2.5" fill="none" stroke="#000" stroke-width="0.1"/>')
        L.append(f'<path d="M{mx-4},{H-my} H{mx+4} M{mx},{H-my-4} V{H-my+4}" stroke="#000" stroke-width="0.1"/>')
    d = []
    for q in anillos(Z):
        for ring in [q.exterior] + list(q.interiors):
            cs = list(ring.coords); d.append("M" + " L".join(f"{x:.3f},{H-y:.3f}" for x, y in cs) + " Z")
    L.append(f'<path fill="#000000" fill-rule="evenodd" d="{" ".join(d)}"/>'); L.append("</svg>")
    open(f"uv_tinta_vector_hoja{n}.svg", "w").write("\n".join(L))
    for nom, c in pdfs.items():
        c.setFont("Helvetica", 6); c.drawString(9 * mm, (H - 6) * mm, f"Cigarra · capa {'TINTA BLANCA (color directo White)' if nom=='blanco' else 'COLOR MENTA'} · vectores · hoja {n}/{len(hojas)} · 100 %")
        for (mx, my) in REG:
            c.setLineWidth(0.2); c.circle(mx * mm, my * mm, 2.5 * mm); c.line((mx-4)*mm, my*mm, (mx+4)*mm, my*mm); c.line(mx*mm, (my-4)*mm, mx*mm, (my+4)*mm)
        c.setFillColor(BLANCO if nom == "blanco" else MENTA)
        pa = c.beginPath()
        for q in anillos(Z):
            for ring in [q.exterior] + list(q.interiors):
                cs = list(ring.coords); pa.moveTo(cs[0][0]*mm, cs[0][1]*mm)
                for x, y in cs[1:]: pa.lineTo(x*mm, y*mm)
                pa.close()
        c.drawPath(pa, stroke=0, fill=1, fillMode=0)
        c.setFillColorRGB(0, 0, 0); c.setLineWidth(0.25); c.rect((W - 19) * mm, 9 * mm, 10 * mm, 10 * mm)
        c.showPage()
    print("hoja", n, "polígonos", len(list(anillos(Z))), "área tinta", round(Z.area), "mm²")
for c in pdfs.values(): c.save()

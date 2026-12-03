import pickle
from shapely.geometry import Polygon, LineString
from shapely import affinity
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
g = pickle.load(open("meso_v2.pkl", "rb"))
W, H, M = 215.9, 279.4, 10
def orientar(forma):
    best = None
    for a in range(0, 180, 2):
        x0, y0, x1, y1 = affinity.rotate(forma, a, origin=(0, 0)).bounds
        if (x1 - x0) <= W - 2 * M and (y1 - y0) <= H - 2 * M - 22 and (best is None or (y1 - y0) < best[0]): best = (y1 - y0, a)
    return best[1]
c = canvas.Canvas("mesonoto_B_v2_prueba_carta.pdf", pagesize=(W * mm, H * mm))
paginas = [("pieza de ATRÁS (con solapa y 4 ranuras)", g["ba"], g["cont_ba"], g["huecos_ba"], g["pest_ba"] + g["costura"],
            "La solapa (derecha) se dobla apenas por la línea punteada y queda DEBAJO de la pieza de adelante. Las 4 ranuras reciben las flechas."),
           ("pieza de ADELANTE (con 4 flechas)", g["bd"], g["cont_bd"], g["huecos_bd"], g["pest_bd"] + g["dob_flechas"],
            "Pon esta pieza ENCIMA de la solapa, borde con borde en la costura. Dobla cada flecha hacia adentro y métela en su ranura: por fuera no se ve.")]
for titulo, forma, cont, huecos, dob, nota in paginas:
    a = orientar(forma); R = lambda q: affinity.rotate(q, a, origin=(0, 0))
    x0, y0, x1, y1 = R(forma).bounds
    ox = (W - (x1 - x0)) / 2 - x0; oy = M + 8 + ((H - 2 * M - 22) - (y1 - y0)) / 2 - y0
    T = lambda q: affinity.translate(R(q), ox, oy)
    c.setFont("Helvetica-Bold", 11); c.drawString(M * mm, (H - M - 2) * mm, "Cigarra · mesonoto B v2 · " + titulo)
    c.setFont("Helvetica", 7)
    c.drawString(M * mm, (H - M - 7) * mm, "Imprimir al 100 % (sin ajustar). Continua = cortar (también las ranuras) · punteada = doblar · gris = hueco (soporte y hombro).")
    c.drawString(M * mm, (H - M - 11) * mm, nota)
    c.drawString(M * mm, (H - M - 15) * mm, "Pestañas de flecha de los pies: NO se doblan; se empujan por la ranura del chasis hasta que la punta se abre por debajo. Uniones a 6 mm de cada pie y dos en el centro.")
    def poly(q, fill=None, w=0.3):
        for gg in getattr(q, "geoms", [q]):
            for ring in [gg.exterior] + list(gg.interiors):
                pts = list(ring.coords); pa = c.beginPath(); pa.moveTo(pts[0][0] * mm, pts[0][1] * mm)
                for p in pts[1:]: pa.lineTo(p[0] * mm, p[1] * mm)
                pa.close(); c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(w)
                if fill: c.setFillColorRGB(*fill)
                c.drawPath(pa, stroke=1, fill=1 if fill else 0)
    for h in huecos: poly(T(h.intersection(cont)), fill=(0.85, 0.85, 0.85), w=0.01)
    poly(T(forma))
    c.setDash(2, 1.5); c.setLineWidth(0.3); c.setStrokeColorRGB(0.2, 0.2, 0.9)
    for q0, q1 in dob:
        (xa, ya), (xb, yb) = T(LineString([tuple(q0), tuple(q1)])).coords; c.line(xa * mm, ya * mm, xb * mm, yb * mm)
    c.setDash(); c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.25)
    c.rect((W - M - 10) * mm, M * mm, 10 * mm, 10 * mm); c.setFont("Helvetica", 6); c.drawRightString((W - M - 12) * mm, (M + 4) * mm, "1 cm")
    c.showPage()
c.save(); print("ok")

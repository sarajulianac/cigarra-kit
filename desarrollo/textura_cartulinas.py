# textura_cartulinas.py — Textura impresa para las cartulinas (bandas, pronoto, mesonoto)
# 1) Despliega cada pieza (misma "triangulación con compás" de plantillas_cigarra.py, a escala real,
#    pestañas para acrílico de 3 mm). 2) Para cada pixel de la pieza plana busca el triángulo que lo
#    contiene y su punto 3D (coordenadas baricéntricas). 3) Evalúa ahí una textura procedural
#    (ruido fractal, simétrica en Y, inspirada en la cigarra de referencia). El mismo PNG sirve para
#    imprimir (pixel = mm reales) y para el render (como UV del modelo).
import bpy, bmesh, os, math, json
import numpy as np
from mathutils import Vector

D = os.path.dirname(bpy.data.filepath)
OUT = os.path.join(D, "texturas_cartulina"); os.makedirs(OUT, exist_ok=True)
R = 12.0          # px por mm (~305 dpi)
SANGRADO = 4.0    # mm de imagen más allá del borde
PIEZAS = [f"H_Banda_{i}" for i in range(1, 9)] + ["H_Pronoto"]

# --- desarrollo: funciones de plantillas_cigarra.py, a escala 1 y con pestañas para 3 mm de acrílico
src = open(os.path.join(D, "plantillas_cigarra.py"), encoding="utf-8").read().splitlines()
a = next(i for i, l in enumerate(src) if l.startswith("def longitud_arco"))
b = next(i for i, l in enumerate(src) if l.startswith("def acomodar"))
DES = dict(bpy=bpy, bmesh=bmesh, os=os, math=math, Vector=Vector, ESCALA=1.0, CHASIS="H_Chasis",
           GROSOR_CARTON=3.0, SOLAPA=5.0, ALIVIO=False, ALIVIO_LARGO=1.5, ALIVIO_ANCHO=0.8, TOL=1e-4)
exec("\n".join(src[a:b]), DES)

# --- ruido de valor 3D y fractal (numpy)
_rng = np.random.default_rng(7); _tab = _rng.random(1 << 16)
def _h(ix, iy, iz):
    return _tab[((ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)) & 0xFFFF]
def ruido(p):
    i = np.floor(p).astype(np.int64); f = p - i; u = f * f * (3 - 2 * f)
    x, y, z = i[:, 0], i[:, 1], i[:, 2]; ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
    def L(a, b, t): return a + (b - a) * t
    c00 = L(_h(x, y, z), _h(x+1, y, z), ux);       c10 = L(_h(x, y+1, z), _h(x+1, y+1, z), ux)
    c01 = L(_h(x, y, z+1), _h(x+1, y, z+1), ux);   c11 = L(_h(x, y+1, z+1), _h(x+1, y+1, z+1), ux)
    return L(L(c00, c10, uy), L(c01, c11, uy), uz)
def fbm(p, oct=4):
    s, amp, tot = 0.0, 1.0, 0.0
    for _ in range(oct):
        s = s + amp * ruido(p); tot += amp; p = p * 2.03 + 17.0; amp *= 0.5
    return s / tot
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mezcla(c1, c2, t): return c1 + (np.array(c2) - c1) * t[:, None]

# colores de tinta (sRGB): sobre la cartulina aluminio la plata se ve a través y quedan metalizados
OLIVA_OSC = np.array((0.20, 0.25, 0.07)); OLIVA = np.array((0.40, 0.49, 0.15))
AMARILLO = np.array((0.63, 0.72, 0.24)); VERDE = np.array((0.40, 0.68, 0.20)); CAFE = np.array((0.33, 0.26, 0.10))

def textura(P, pieza, info):
    """P: puntos 3D en mm (mundo). Simétrica respecto a la línea media (|Y|)."""
    X, Y, Z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
    S = P[:, 3] if P.shape[1] > 3 else None          # 0 = borde de atrás, 1 = adelante (a lo ancho)
    A = P[:, 4] if P.shape[1] > 4 else None          # 0..1 de pie a pie (a lo largo del arco)
    P = P[:, :3]
    Q = np.stack([X, Y, Z], 1)
    manchas = fbm(Q / 7.0); grano = fbm(Q / 1.2, 2)
    lado = np.clip(Y / 50.0, 0, 1)
    if pieza.startswith("H_Banda"):
        s = S
        centro = ss(0.0, 0.22, s) * ss(1.0, 0.70, s)                   # más oscuro en las uniones
        c = mezcla(np.tile(OLIVA_OSC, (len(X), 1)), OLIVA, centro)
        lado = np.abs(A - 0.5) * 2                                      # 0 arriba, 1 en los pies
        c = mezcla(c, AMARILLO, lado ** 2 * 0.7)                        # los lados más claros
        c = mezcla(c, CAFE, ss(0.62, 0.8, manchas) * 0.55)              # manchas café
    elif pieza.startswith("Meso"):   # mesonoto: oliva, línea media clara, lóbulos oscuros a los lados
        c = mezcla(np.tile(OLIVA, (len(X), 1)), AMARILLO, lado ** 1.5 * 0.6)
        lobulo = np.exp(-(((X - 30) / 16) ** 2 + ((Y - 20) / 9) ** 2))
        c = mezcla(c, OLIVA_OSC, ss(0.25, 0.7, lobulo * (0.6 + 0.8 * manchas)) * 0.8)
        c = mezcla(c, AMARILLO, np.exp(-(Y / 3.0) ** 2) * 0.55)
        c = mezcla(c, CAFE, ss(0.65, 0.8, manchas) * 0.4)
    else:   # pronoto: verde amarillo, collar verde atrás, dos pares de manchas oliva simétricas
        c = mezcla(np.tile(AMARILLO, (len(X), 1)), VERDE, lado)
        collar = ss(info["xmin"] + 9, info["xmin"] + 4, X)
        c = mezcla(c, VERDE * 1.12, collar)
        # dos franjas oscuras curvas que se abren hacia atrás (forma de "violín"), con borde irregular,
        # una línea media clara y manchas oliva en los costados
        t = (info["xmax"] - X) / (info["xmax"] - info["xmin"])          # 0 adelante, 1 atrás
        guia = 5.0 + 22.0 * t ** 1.3
        franja = np.exp(-((Y - guia + 6.0 * (manchas - 0.5)) / (4.5 + 3.0 * t)) ** 2) * ss(0.02, 0.2, t) * ss(1.0, 0.75, t)
        costado = np.exp(-((Y - 38) / 6.0) ** 2) * ss(0.2, 0.5, t)
        mk = np.clip((franja + 0.7 * costado) * (0.5 + 1.0 * manchas), 0, 1)
        c = mezcla(c, OLIVA, ss(0.2, 0.7, mk) * 0.75)
        c = mezcla(c, OLIVA_OSC, ss(0.55, 0.9, mk) * 0.6)
        c = mezcla(c, AMARILLO * 1.1, np.exp(-(Y / 2.2) ** 2) * 0.6)        # línea media clara
        c = mezcla(c, OLIVA_OSC, ss(X.max() - 2.5, X.max(), X) * 0.7)     # borde delantero
    c = c * (0.86 + 0.28 * manchas[:, None]) * (0.95 + 0.1 * grano[:, None])
    return np.clip(c, 0, 1)

def rasterizar(tris2, tris3, extra2):
    pts = np.array([p for t in tris2 for p in t] + extra2)
    x0, y0 = pts.min(0) - SANGRADO; x1, y1 = pts.max(0) + SANGRADO
    W, H = int(math.ceil((x1 - x0) * R)), int(math.ceil((y1 - y0) * R))
    P = np.full((H, W, len(tris3[0][0])), np.nan)
    for (A, B, C), (a3, b3, c3) in zip(tris2, tris3):
        A, B, C = map(np.array, (A, B, C)); a3, b3, c3 = map(np.array, (a3, b3, c3))
        lo = np.floor((np.minimum(np.minimum(A, B), C) - (x0, y0)) * R).astype(int) - 1
        hi = np.ceil((np.maximum(np.maximum(A, B), C) - (x0, y0)) * R).astype(int) + 1
        lo = np.maximum(lo, 0); hi = np.minimum(hi, (W, H))
        jj, ii = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        X = x0 + (jj + 0.5) / R; Y = y0 + (ii + 0.5) / R
        d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(d) < 1e-12: continue
        l0 = ((B[1] - C[1]) * (X - C[0]) + (C[0] - B[0]) * (Y - C[1])) / d
        l1 = ((C[1] - A[1]) * (X - C[0]) + (A[0] - C[0]) * (Y - C[1])) / d
        l2 = 1 - l0 - l1
        m = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        P[ii[m], jj[m]] = l0[m, None] * a3 + l1[m, None] * b3 + l2[m, None] * c3
    # relleno por "jump flooding": cada pixel fuera de la pieza (sangrado, pestañas) toma el punto 3D
    # del pixel de la pieza más cercano.
    lleno = ~np.isnan(P[..., 0])
    gi, gj = np.mgrid[0:H, 0:W]
    SI = np.where(lleno, gi, -1); SJ = np.where(lleno, gj, -1)
    def mover(A, dy, dx, vacio):
        Bm = np.full_like(A, vacio)
        if abs(dy) >= H or abs(dx) >= W: return Bm
        ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
        xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
        Bm[ys, xs] = A[yd, xd]; return Bm
    k = 1 << int(math.ceil(math.log2(max(W, H))))
    while k >= 1:
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if dy == 0 and dx == 0: continue
                ci, cj = mover(SI, dy, dx, -1), mover(SJ, dy, dx, -1)
                ok = ci >= 0
                dn = (gi - ci) ** 2 + (gj - cj) ** 2
                do = np.where(SI >= 0, (gi - SI) ** 2 + (gj - SJ) ** 2, 1 << 60)
                mejor = ok & (dn < do)
                SI = np.where(mejor, ci, SI); SJ = np.where(mejor, cj, SJ)
        k //= 2
    P = P[SI, SJ]
    return P, (float(x0), float(y0), W, H)

def guardar_png(nombre, C):
    H, W, _ = C.shape
    img = bpy.data.images.get(nombre) or bpy.data.images.new(nombre, W, H, alpha=False)
    if img.size[0] != W or img.size[1] != H: img.scale(W, H)
    rgba = np.concatenate([C, np.ones((H, W, 1))], 2).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    ruta = os.path.join(OUT, nombre + ".png"); img.filepath_raw = ruta; img.file_format = "PNG"; img.save()
    return ruta

def malla_render(nombre, columnas, plano, caja):
    x0, y0, W, H = caja; w, h = W / R, H / R
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("Impresion")
    V = [[bm.verts.new(p) for p in col] for col in columnas]
    for k in range(len(columnas) - 1):
        for i in range(len(columnas[k]) - 1):
            f = bm.faces.new((V[k][i], V[k+1][i], V[k+1][i+1], V[k][i+1]))
            for lp, (kk, ii) in zip(f.loops, ((k, i), (k+1, i), (k+1, i+1), (k, i+1))):
                p = plano[kk][ii]; lp[uvl].uv = ((p.x - x0) / w, (p.y - y0) / h)
    me = bpy.data.meshes.new("T_" + nombre); bm.to_mesh(me); bm.free()
    return me

def correr(piezas=PIEZAS):
    info_out = {}
    for nombre in piezas:
        columnas, pares, pie_z = DES["leer_columnas"](nombre)
        plano, error = DES["desarrollar"](columnas)
        pz = DES["pieza_plegada"](nombre)
        tris2, tris3 = [], []
        for k in range(len(columnas) - 1):
            for i in range(len(columnas[k]) - 1):
                q2 = [plano[k][i], plano[k+1][i], plano[k+1][i+1], plano[k][i+1]]
                q3 = [columnas[k][i], columnas[k+1][i], columnas[k+1][i+1], columnas[k][i+1]]
                for t in ((0, 1, 2), (0, 2, 3)):
                    tris2.append([(q2[j].x, q2[j].y) for j in t])
                    kk = [k, k + 1, k + 1, k]; ii = [i, i, i + 1, i + 1]
                    tris3.append([tuple(q3[j] * 1000) + (kk[j] / (len(columnas) - 1), ii[j] / (len(columnas[k]) - 1)) for j in t])
        P, caja = rasterizar(tris2, tris3, [(p.x, p.y) for p in pz["contorno"]])
        xs = [p[0] for t in tris3 for p in t]
        ruta = salida(nombre, P, dict(xmin=min(xs), xmax=max(xs)))
        me = malla_render(nombre, columnas, plano, caja)
        info_out[nombre] = dict(png=ruta, caja_mm=[caja[0], caja[1], caja[2] / R, caja[3] / R], px_por_mm=R,
                                contorno=[[p.x, p.y] for p in pz["contorno"]],
                                dobleces=[[[a.x, a.y], [b.x, b.y]] for a, b in pz["dobleces"]],
                                error_mm=error, pestana_mm=pz["T"], malla=me.name)
    json.dump(info_out, open(os.path.join(OUT, "piezas.json"), "w"), indent=1)
    return info_out


def correr_malla(nombre):
    """Para piezas sin columnas (mesonoto reglado): despliegue conforme de Blender en una copia,
    escalado a mm con las longitudes 3D. Solo para el render mientras se define su plantilla."""
    src_o = bpy.data.objects[nombre]
    o = bpy.data.objects.new("_unwrap_" + nombre, src_o.data.copy()); o.matrix_world = src_o.matrix_world
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o]):
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0); bpy.ops.object.mode_set(mode="OBJECT")
    me = o.data; me.calc_loop_triangles(); uv = me.uv_layers.active.data
    Mw = o.matrix_world
    tris2, tris3, l3, l2 = [], [], 0.0, 0.0
    for t in me.loop_triangles:
        a2 = [tuple(uv[li].uv) for li in t.loops]; a3 = [tuple(Mw @ me.vertices[v].co * 1000) for v in t.vertices]
        tris2.append(a2); tris3.append(a3)
        for i in range(3):
            l3 += (Vector(a3[i]) - Vector(a3[i - 1])).length; l2 += (Vector(a2[i]) - Vector(a2[i - 1])).length
    k = l3 / l2
    tris2 = [[(x * k, y * k) for x, y in t] for t in tris2]
    P, caja = rasterizar(tris2, tris3, [])
    xs = [p[0] for t in tris3 for p in t]
    ruta = salida(nombre, P, dict(xmin=min(xs), xmax=max(xs)))
    x0, y0, W, H = caja; w, h = W / R, H / R
    for d in me.uv_layers.active.data:
        d.uv = ((d.uv[0] * k - x0) / w, (d.uv[1] * k - y0) / h)
    me.uv_layers.active.name = "Impresion"; me.name = "T_" + nombre
    bpy.data.objects.remove(o)
    return ruta, me.name


# ---------------------------------------------------------------- versión holográfica pixelada
# Referencia: cartulina menta mate con "pixeles" de foil holográfico (tramado tipo glitch).
# El campo continuo (manchas de la cigarra + ondas) se muestrea en celdas cuadradas DEL PAPEL
# y se cuantiza a 1 bit con una matriz de Bayer (tramado ordenado): densidad de pixeles = tono.
MODO = "holo"          # "holo" o "color"
CELDA = 1.5            # mm de cada pixel en el papel
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32

def campo_holo(P, pieza, info):
    """0..1: cuánto foil lleva cada zona."""
    C = textura(P, pieza, info)                                   # el patrón de la cigarra (color)
    lum = C @ np.array([0.3, 0.59, 0.11])
    oscuro = np.clip((0.62 - lum) / 0.45, 0, 1)                    # manchas oscuras → más foil
    Q = np.stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]], 1)
    ondas = 0.5 + 0.5 * np.sin(0.32 * P[:, 0] + 0.22 * np.abs(P[:, 1]) + 7.0 * fbm(Q / 14.0, 3))
    return ss(0.12, 0.8, 0.55 * oscuro + 0.6 * ondas ** 1.8 + 0.05)        # contraste: zonas llenas y vacías

def salida(nombre, P, info):
    H, W, dim = P.shape
    if MODO != "holo":
        C = textura(P.reshape(-1, dim), nombre, info).reshape(H, W, 3)
        return guardar_png("tex_" + nombre, C)
    c = max(2, int(round(CELDA * R)))
    ci, cj = np.arange(H) // c, np.arange(W) // c
    ni, nj = ci.max() + 1, cj.max() + 1
    centros_i = np.minimum(np.arange(ni) * c + c // 2, H - 1); centros_j = np.minimum(np.arange(nj) * c + c // 2, W - 1)
    Pc = P[centros_i][:, centros_j].reshape(-1, dim)
    F = campo_holo(Pc, nombre, info).reshape(ni, nj)
    umbral = BAYER[np.arange(ni)[:, None] % 4, np.arange(nj)[None, :] % 4]
    celdas = F > umbral                                              # True = foil
    foil = celdas[ci][:, cj]
    # imagen: blanco = papel, negro = foil (para imprimir en láser y pasar el foil)
    img = np.repeat((~foil)[:, :, None].astype(float), 3, 2)
    return guardar_png("holo_" + nombre, img)


# ---------------------------------------------------------------- versión verde (30 nov)
# Mismo patrón (campo de la cigarra + ondas, tramado de Bayer en celdas del papel), pero con 3 niveles:
#   0 = sin tinta (se ve la cartulina metalizada plateada), 1 = verde agua, 2 = verde intenso.
# Son los dos tonos del PLA seda bicolor de las alas. Tinta de color sobre plata = verde metalizado.
VERDE_AGUA = np.array((0.36, 0.84, 0.70)); VERDE_INTENSO = np.array((0.12, 0.70, 0.18))
def salida_verde(nombre, P, info):
    H, W, dim = P.shape
    c = max(2, int(round(CELDA * R)))
    ci, cj = np.arange(H) // c, np.arange(W) // c
    ni, nj = ci.max() + 1, cj.max() + 1
    centros_i = np.minimum(np.arange(ni) * c + c // 2, H - 1); centros_j = np.minimum(np.arange(nj) * c + c // 2, W - 1)
    Pc = P[centros_i][:, centros_j].reshape(-1, dim)
    F = campo_holo(Pc, nombre, info).reshape(ni, nj)
    umbral = BAYER[np.arange(ni)[:, None] % 4, np.arange(nj)[None, :] % 4]
    nivel = np.clip(np.floor(F * 2 + umbral), 0, 2).astype(int)          # tramado ordenado de 3 niveles
    paleta = np.array([(1.0, 1.0, 1.0), VERDE_AGUA, VERDE_INTENSO])
    img = paleta[nivel][ci][:, cj]
    return guardar_png("verde_" + nombre, img)
_salida_holo = salida
def salida(nombre, P, info):
    return salida_verde(nombre, P, info) if MODO == "verde" else _salida_holo(nombre, P, info)
MODO = "verde"

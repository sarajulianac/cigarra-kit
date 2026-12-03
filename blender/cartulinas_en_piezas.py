# cartulinas_en_piezas.py — agrega a Piezas_Impresion_3D.blend las piezas de cartulina con foil:
# planas (como se imprimen y cortan) y curvas dentro del ENSAMBLADO.
import bpy, os, json, math
from mathutils import Vector, Matrix
D = os.path.dirname(bpy.data.filepath); T = os.path.join(D, "texturas_cartulina"); MM = 0.001
def nodo(nt, tipo, x, y, **kw):
    n = nt.nodes.new(tipo); n.location = (x, y)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def ccw(F, V2):
    """Triángulos con el mismo sentido (en el plano) para que las normales no se volteen."""
    out = []
    for f in F:
        (ax, ay), (bx, by), (cx, cy) = [V2[i][:2] for i in f]
        out.append(tuple(f) if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else (f[0], f[2], f[1]))
    return out
def mat_foil(nombre, png):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 1100, 0); mix = nodo(nt, "ShaderNodeMixShader", 900, 0)
    papel = nodo(nt, "ShaderNodeBsdfPrincipled", 600, 250)
    papel.inputs["Base Color"].default_value = (0.30, 0.52, 0.44, 1); papel.inputs["Roughness"].default_value = 0.85
    foil = nodo(nt, "ShaderNodeBsdfPrincipled", 600, -250)
    foil.inputs["Metallic"].default_value = 0.65; foil.inputs["Roughness"].default_value = 0.18
    uv = nodo(nt, "ShaderNodeUVMap", -900, 0); uv.uv_map = "Impresion"
    img = nodo(nt, "ShaderNodeTexImage", -650, 0)
    img.image = bpy.data.images.load(os.path.join(T, png), check_existing=True)
    img.interpolation = "Closest"; img.image.colorspace_settings.name = "Non-Color"; L(uv.outputs["UV"], img.inputs["Vector"])
    inv = nodo(nt, "ShaderNodeMath", -350, 0, operation="SUBTRACT"); inv.inputs[0].default_value = 1.0
    L(img.outputs["Color"], inv.inputs[1]); L(inv.outputs[0], mix.inputs["Fac"])
    lw = nodo(nt, "ShaderNodeLayerWeight", -650, -350); lw.inputs["Blend"].default_value = 0.5
    tc = nodo(nt, "ShaderNodeTexCoord", -900, -500); nz = nodo(nt, "ShaderNodeTexNoise", -650, -550); nz.inputs["Scale"].default_value = 25.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    s1 = nodo(nt, "ShaderNodeMath", -400, -400, operation="MULTIPLY_ADD"); L(lw.outputs["Facing"], s1.inputs[0]); s1.inputs[1].default_value = 1.6; L(nz.outputs["Fac"], s1.inputs[2])
    fr = nodo(nt, "ShaderNodeMath", -200, -400, operation="FRACT"); L(s1.outputs[0], fr.inputs[0])
    rmp = nodo(nt, "ShaderNodeValToRGB", 50, -400); cr = rmp.color_ramp
    cols = [(0.0, (0.95, 0.45, 0.55)), (0.2, (1.0, 0.75, 0.35)), (0.4, (0.55, 0.95, 0.6)), (0.6, (0.35, 0.8, 0.95)), (0.8, (0.6, 0.45, 0.95)), (1.0, (0.95, 0.45, 0.55))]
    cr.elements[0].position, cr.elements[0].color = 0.0, cols[0][1] + (1,); cr.elements[1].position, cr.elements[1].color = 1.0, cols[-1][1] + (1,)
    for pos, c in cols[1:-1]: cr.elements.new(pos).color = c + (1,)
    L(fr.outputs[0], rmp.inputs["Fac"]); L(rmp.outputs["Color"], foil.inputs["Base Color"])
    L(papel.outputs["BSDF"], mix.inputs[1]); L(foil.outputs["BSDF"], mix.inputs[2]); L(mix.outputs[0], out.inputs["Surface"])
    m.diffuse_color = (0.45, 0.65, 0.58, 1); return m
for nombre in ("CARTULINAS CON FOIL (planas)",):
    old = bpy.data.collections.get(nombre)
    if old:
        for o in list(old.objects): bpy.data.objects.remove(o)
        bpy.data.collections.remove(old)
col = bpy.data.collections.new("CARTULINAS CON FOIL (planas)"); bpy.context.scene.collection.children.link(col)
rot = bpy.data.materials.get("Rotulo")
def texto(s, x, y, tam):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = tam * MM
    o = bpy.data.objects.new("Rotulo · " + s[:28], cu); o.location = (x * MM, y * MM, 0.0002); col.objects.link(o)
    if rot: o.data.materials.append(rot)
    return o
P = json.load(open(os.path.join(T, "cartulinas_planas.json")))
X0, Y0 = 1180.0, 0.0                                     # a la derecha del ensamblado (mm)
texto("CARTULINA MENTA + FOIL HOLOGRÁFICO (planas, se curvan al armar)", X0, Y0 + 8, 12)
x, y, alto = X0, Y0 - 12, 0.0
orden = [f"Banda {i}" for i in range(1, 9)] + ["Pronoto", "Mesonoto B · atrás", "Mesonoto B · adelante"]
for nombre in orden:
    v = P[nombre]; V = [Vector((p[0], p[1], 0)) for p in v["V"]]
    xs = [p.x for p in V]; ys = [p.y for p in V]; w = max(xs) - min(xs); h = max(ys) - min(ys)
    if x + w > X0 + 560: x, y, alto = X0, y - alto - 25, 0.0
    me = bpy.data.meshes.new("Plana " + nombre)
    me.from_pydata([((p.x - min(xs) + x) * MM, (p.y - max(ys) + y) * MM, 0) for p in V], [], ccw(v["F"], v["V"]))
    uvl = me.uv_layers.new(name="Impresion"); cx0, cy0, cw, ch = v["caja"]
    for poly in me.polygons:
        for li in poly.loop_indices:
            p = V[me.loops[li].vertex_index]; uvl.data[li].uv = ((p.x - cx0) / cw, (p.y - cy0) / ch)
    me.materials.append(mat_foil("Foil " + nombre, v["png"]))
    o = bpy.data.objects.new(nombre, me); col.objects.link(o)
    texto(nombre, x, y + 3, 4)
    x += w + 12; alto = max(alto, h)
# curvas dentro del ENSAMBLADO, con las pestañas atravesando el chasis y dobladas por debajo
ens = bpy.data.collections.get("ENSAMBLADO")
if ens:
    for o in [o for o in ens.objects if o.name.startswith("Cartulina ")]: bpy.data.objects.remove(o)
    Arm = json.load(open(os.path.join(T, "cartulinas_armadas.json")))
    for pieza, v in Arm.items():
        me = bpy.data.meshes.new("Armada " + pieza)
        me.from_pydata([(0.95 + p[0] * MM, -0.33 + p[1] * MM, p[2] * MM) for p in v["V3"]], [], ccw(v["F"], v["V2"]))
        uvl = me.uv_layers.new(name="Impresion"); cx0, cy0, cw, ch = v["caja"]
        for poly in me.polygons:
            for li in poly.loop_indices:
                q = v["V2"][me.loops[li].vertex_index]; uvl.data[li].uv = ((q[0] - cx0) / cw, (q[1] - cy0) / ch)
        me.materials.append(mat_foil("Foil " + pieza, v["png"]))
        for f in me.polygons: f.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))   # dobleces nítidos (sin picos de sombreado)
        o = bpy.data.objects.new("Cartulina " + pieza, me); ens.objects.link(o)
        if pieza.startswith("Mesonoto"): continue          # solapa bajo la otra pieza: sin grosor (Solidify hace picos en el doblez)
        s = o.modifiers.new("grosor", "SOLIDIFY"); s.thickness = 0.0003; s.offset = 0
# encuadre
pts = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type in ("MESH", "FONT") and o.name != "Mesa" for c in o.bound_box]
x0, x1 = min(p.x for p in pts), max(p.x for p in pts); y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
mesa = bpy.data.objects.get("Mesa")
if mesa: mesa.location = ((x0 + x1) / 2, (y0 + y1) / 2, -0.0002); mesa.scale = ((x1 - x0) / 2 + 0.05, (y1 - y0) / 2 + 0.05, 1)
cam = bpy.data.objects.get("Camara")
if cam: cam.data.ortho_scale = max(x1 - x0, y1 - y0) * 1.05; cam.location = ((x0 + x1) / 2, (y0 + y1) / 2, 0.6)
bpy.ops.wm.save_mainfile(); print("CARTULINAS_OK", len(col.objects))

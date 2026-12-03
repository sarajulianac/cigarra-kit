# piezas_impresion_blend.py — arma Piezas_Impresion_3D.blend: todas las piezas que se van a imprimir,
# en la cantidad real, agrupadas por color de filamento y con su rótulo. Escala real (mm).
import bpy, os, math
from mathutils import Vector, Matrix
D = os.getcwd(); SRC = os.path.join(D, "produccion_final")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "MILLIMETERS"
MM = 0.001
def mat(nombre, col, rug, metal=0.0):
    m = bpy.data.materials.new(nombre); m.diffuse_color = col; m.roughness = rug
    m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    return m
COL = {
    "A": ("PLA SEDA BICOLOR VERDE", mat("PLA seda aqua", (0.12, 0.70, 0.30, 1), 0.3)),
    "B": ("PLA SEDA BICOLOR VERDE (cabeza)", mat("PLA menta mate", (0.12, 0.70, 0.30, 1), 0.3)),
    "C": ("OJOS (color por elegir)", mat("PLA seda azul-morado", (0.32, 0.035, 0.02, 1), 0.2)),
    "D": ("CUALQUIER COLOR (ocultas)", mat("PLA cualquiera", (0.22, 0.22, 0.24, 1), 0.6)),
}
mt = mat("Rotulo", (0.02, 0.02, 0.025, 1), 0.8)
PIEZAS = [  # archivo, nombre, cantidad, grupo, espejo
    ("ala_C_estructura", "Ala anterior", 2, "A", True),
    ("ala_C_posterior_estructura", "Ala posterior", 2, "A", True),
    ("hombro_1_tapa", "Hombro 1 · tapa", 2, "A", True),
    ("hombro_2_medio", "Hombro 2 · medio", 2, "A", True),
    ("hombro_3_bajo", "Hombro 3 · bajo", 2, "A", True),
    ("hombro_4_base", "Hombro 4 · base", 2, "A", True),
    ("soporte", "Soporte del hombro", 2, "A", True),
    ("cabeza", "Cabeza", 1, "B", False),
    ("ojo_izquierdo", "Ojo izquierdo", 1, "C", False),
    ("ojo_derecho", "Ojo derecho", 1, "C", False),
    ("pasador_soporte", "Pasador soporte", 4, "D", False),
    ("pasador_cabeza", "Pasador cabeza", 2, "D", False),
    ("chaveta", "Chaveta", 8, "D", False),
    ("colgador", "Colgador", 2, "D", False),
]
def texto(s, x, y, tam, col=None):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = tam * MM; cu.align_x = "LEFT"
    o = bpy.data.objects.new("Rotulo · " + s[:30], cu); o.location = (x * MM, y * MM, 0); (col or bpy.context.scene.collection).objects.link(o)
    o.data.materials.append(mt); return o
SEP, y = 12.0, 0.0
for g in ("A", "B", "C", "D"):
    titulo, m = COL[g]
    colg = bpy.data.collections.new(titulo); sc.collection.children.link(colg)
    texto(titulo, 0, y + 6, 12, colg)
    y -= 8
    x, fila_alto = 0.0, 0.0
    for archivo, nombre, n, gg, espejo in PIEZAS:
        if gg != g: continue
        bpy.ops.wm.stl_import(filepath=os.path.join(SRC, archivo + ".stl"))
        base = bpy.context.selected_objects[0]; base.name = nombre
        base.data.transform(Matrix.Scale(MM, 4)); base.scale = (1, 1, 1); base.location = (0, 0, 0); base.rotation_euler = (0, 0, 0)
        base.data.materials.clear(); base.data.materials.append(m)
        for c in list(base.users_collection): c.objects.unlink(base)
        colg.objects.link(base)
        vs = [v.co for v in base.data.vertices]
        mnx, mxx = min(v.x for v in vs), max(v.x for v in vs); mny, mxy = min(v.y for v in vs), max(v.y for v in vs)
        mnz = min(v.z for v in vs)
        w, d = (mxx - mnx) / MM, (mxy - mny) / MM
        copias = [base]
        for i in range(1, n):
            o = base.copy(); colg.objects.link(o); copias.append(o)
            o.name = nombre + (" (espejo)" if espejo and i % 2 else f" {i+1}")
            if espejo and i % 2: o.scale.x = -1
        etiqueta = f"{nombre}  ×{n}" + ("  (1 en espejo)" if espejo else "")
        ancho_grupo = max(n * w + (n - 1) * 4, len(etiqueta) * 2.4)
        if x + ancho_grupo > 520 and x > 0:
            y -= fila_alto + 22; x, fila_alto = 0.0, 0.0
        for i, o in enumerate(copias):
            ox = (x + i * (w + 4)) * MM
            o.location = (ox + (mxx if o.scale.x < 0 else -mnx), (y - d) * MM - mny, -mnz)
        texto(etiqueta, x, y + 2, 4, colg)
        x += ancho_grupo + SEP; fila_alto = max(fila_alto, d)
    y -= fila_alto + 30
# piso, luz y cámara cenital
bpy.ops.mesh.primitive_plane_add(size=2, location=(0.3, y * MM / 2, -0.0002)); piso = bpy.context.object; piso.name = "Mesa"
piso.data.materials.append(mat("Mesa", (0.55, 0.57, 0.60, 1), 0.85)); piso.scale = (1.5, 1.5, 1)
sol = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sol.data.energy = 3.5; sol.rotation_euler = (math.radians(35), 0, math.radians(30))
sc.collection.objects.link(sol)
cam = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"
pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type in ("MESH", "FONT") and o.name != "Mesa" for c in o.bound_box]
x0, x1 = min(p.x for p in pts), max(p.x for p in pts); y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
cam.data.ortho_scale = max(x1 - x0, y1 - y0) * 1.06; cam.location = ((x0 + x1) / 2, (y0 + y1) / 2, 0.5)
sc.view_settings.view_transform = "Standard"
sc.world = bpy.data.worlds.new("Mundo"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.8, 1); sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x = 1400; sc.render.resolution_y = int(1400 * (y1 - y0) / (x1 - x0)) if (x1 - x0) > (y1 - y0) else 1400; sc.render.resolution_x = 1400 if (x1 - x0) >= (y1 - y0) else int(1400 * (x1 - x0) / (y1 - y0))
sc.render.filepath = os.path.join(D, "render", "piezas_impresion_vista.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "Piezas_Impresion_3D.blend"))
bpy.ops.render.render(write_still=True)
print("PIEZAS_OK", y)

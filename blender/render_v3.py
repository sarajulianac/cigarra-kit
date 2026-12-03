# render_v3.py — render final (2 dic) sobre Render_Cigarra.blend, con lo que se produjo de verdad:
# cartulinas v3 (bandas, pronoto, mesonoto con flechas), chasis v4 esmerilado, PLA turquesa-lima real,
# holográfico líquido + tinta salvia UV, ojos naranja, fondo blanco. Corre render_materiales.py y luego ajusta.
# Uso: Blender -b Render_Cigarra.blend --python render_v3.py -- final menta frente pizarra naranja
import bpy, os, json, sys
from mathutils import Vector
D = os.path.dirname(bpy.data.filepath); T = os.path.join(D, "texturas_cartulina")
def lin(c): return tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in c) + (1,)
# 3. materiales base del render (sin guardar ni renderizar)
s = open(os.path.join(D, "render_materiales.py"), encoding="utf-8").read()
s = s.replace("bpy.ops.wm.save_mainfile()", "pass").replace("bpy.ops.render.render(write_still=True, scene=sc.name)", "pass").replace('print("RENDER_OK", r.filepath)', "pass")
NS = {"__name__": "rm"}; exec(compile(s, "render_materiales", "exec"), NS)
# 1. geometría nueva de las cartulinas (antes de crear los materiales)
AR = json.load(open(os.path.join(T, "cartulinas_armadas.json")))
MAPA = {f"T_H_Banda_{i}": f"Banda {i}" for i in range(1, 9)}
MAPA.update({"T_H_Pronoto": "Pronoto", "T_Meso_B_atras": "Mesonoto B · atrás", "T_Meso_B_adelante": "Mesonoto B · adelante"})
for on, key in MAPA.items():
    o = bpy.data.objects[on]; v = AR[key]; old = o.data
    me = bpy.data.meshes.new(on + "_v3")
    F = []
    for f in v["F"]:
        (ax, ay), (bx, by), (cx, cy) = [v["V2"][i][:2] for i in f]
        F.append(tuple(f) if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else (f[0], f[2], f[1]))
    me.from_pydata([(p[0] / 1000, p[1] / 1000, p[2] / 1000) for p in v["V3"]], [], F)
    uvl = me.uv_layers.new(name="Impresion"); cx0, cy0, cw, ch = v["caja"]
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            q = v["V2"][me.loops[li].vertex_index]; uvl.data[li].uv = ((q[0] - cx0) / cw, (q[1] - cy0) / ch)
    me.set_sharp_from_angle(angle=0.6)
    mat = old.materials[0] if len(old.materials) else None
    if mat: me.materials.append(mat)
    o.matrix_world = __import__("mathutils").Matrix.Identity(4); o.data = me
    o["png_v3"] = v["png"]
    if old.users == 0: bpy.data.meshes.remove(old)
# 2. chasis v4
C = json.load(open(os.path.join(T, "chasis_v4_malla.json"))); ch_o = bpy.data.objects["R_Chasis_Acrilico_L"]
me = bpy.data.meshes.new("Chasis_v4"); me.from_pydata([(x / 1000, y / 1000, z / 1000) for x, y, z in C["V"]], [], C["F"])
import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
ch_o.matrix_world = __import__("mathutils").Matrix.Identity(4); ch_o.data = me
# 4. ajustes a lo real
m = bpy.data.materials["R_Seda_Verde_Bicolor"]; nt = m.node_tree; L = nt.links.new
el = next(n for n in nt.nodes if n.type == "VALTORGB").color_ramp.elements
for e, (p, c) in zip(el, [(0.30, (0, 95, 175)), (0.60, (0, 150, 170)), (0.95, (120, 190, 60))]): e.position = p; e.color = lin(c)
bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.2; bs.inputs["Sheen Weight"].default_value = 0.0
bs.inputs["Coat Weight"].default_value = 0.0; bs.inputs["Specular Tint"].default_value = lin((150, 230, 120))
gt = next(n for n in nt.nodes if n.type == "MATH" and n.operation == "GREATER_THAN")
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.1; mr.inputs["To Max"].default_value = 0.75
for lk in list(gt.outputs[0].links): dst = lk.to_socket; nt.links.remove(lk); L(mr.outputs["Result"], dst)
L(gt.outputs[0], mr.inputs["Value"])
ro = next(n for n in NS["M"]["ojo"].node_tree.nodes if n.type == "VALTORGB")
ro.color_ramp.elements[0].color = lin((235, 95, 20)); ro.color_ramp.elements[-1].color = lin((170, 50, 10))
pastel = [(0.0, (230, 230, 240)), (0.15, (150, 175, 250)), (0.3, (130, 220, 240)), (0.45, (240, 245, 205)),
          (0.6, (250, 190, 220)), (0.75, (195, 165, 245)), (0.9, (160, 230, 205)), (1.0, (230, 230, 240))]
for on in MAPA:
    o = bpy.data.objects[on]; mm = o.data.materials[0]; t = mm.node_tree
    img = next(x for x in t.nodes if x.type == "TEX_IMAGE"); img.image = bpy.data.images.load(os.path.join(T, o["png_v3"]), check_existing=True)
    img.image.colorspace_settings.name = "Non-Color"
    B = [x for x in t.nodes if x.type == "BSDF_PRINCIPLED"]; foil = min(B, key=lambda b: b.location.y); tinta = max(B, key=lambda b: b.location.y)
    tinta.inputs["Base Color"].default_value = lin((178, 204, 186)); tinta.inputs["Roughness"].default_value = 0.55
    foil.inputs["Metallic"].default_value = 0.6; foil.inputs["Roughness"].default_value = 0.16; foil.inputs["Coat Weight"].default_value = 0.5
    nz = next(x for x in t.nodes if x.type == "TEX_NOISE"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 1.0
    ma = next(x for x in t.nodes if x.type == "MATH" and x.operation == "MULTIPLY_ADD"); ma.inputs[1].default_value = 0.9
    cr = next(x for x in t.nodes if x.type == "VALTORGB").color_ramp
    while len(cr.elements) > 2: cr.elements.remove(cr.elements[1])
    cr.elements[0].position, cr.elements[0].color = 0.0, lin(pastel[0][1]); cr.elements[1].position, cr.elements[1].color = 1.0, lin(pastel[-1][1])
    for p, c in pastel[1:-1]: cr.elements.new(p).color = lin(c)
# chasis: acrílico esmerilado (satinado)
ac = bpy.data.materials.get("R_Acrilico_Esmerilado") or bpy.data.materials.new("R_Acrilico_Esmerilado"); ac.use_nodes = True
pb = ac.node_tree.nodes.get("Principled BSDF"); pb.inputs["Base Color"].default_value = (0.95, 0.97, 0.97, 1)
pb.inputs["Transmission Weight"].default_value = 0.9; pb.inputs["Roughness"].default_value = 0.45; pb.inputs["IOR"].default_value = 1.49
ch_o.data.materials.clear(); ch_o.data.materials.append(ac)
# alas sin membrana (como se armó)
for n in ("R_AlaAnt_Memb_L", "R_AlaAnt_Memb_R", "R_AlaPost_Memb_L", "R_AlaPost_Memb_R"): bpy.data.objects[n].hide_render = True
# fondo blanco: pared blanca mate
pw = bpy.data.materials.get("R_Pared_Blanca") or bpy.data.materials.new("R_Pared_Blanca"); pw.use_nodes = True
pp = pw.node_tree.nodes.get("Principled BSDF"); pp.inputs["Base Color"].default_value = (0.85, 0.85, 0.84, 1); pp.inputs["Roughness"].default_value = 0.9
pa = bpy.data.objects["R_Pared"]; pa.data.materials.clear(); pa.data.materials.append(pw)
w = bpy.context.scene.world
if w and w.node_tree:
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg: bg.inputs[0].default_value = (0.9, 0.9, 0.9, 1)
sc = NS["sc"]; r = sc.render
r.filepath = os.path.join(D, "render", "render_final_v3_blanco.png")
bpy.ops.wm.save_mainfile()
bpy.ops.render.render(write_still=True, scene=sc.name); print("HECHO", r.filepath)

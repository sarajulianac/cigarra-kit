# manual_pasos.py — ilustraciones por paso para el manual de armado (PNG transparente).
import bpy, os, math
from mathutils import Vector, Matrix
D = os.path.dirname(bpy.data.filepath); OUT = os.path.join(D, "render", "manual", "linea"); os.makedirs(OUT, exist_ok=True)
sc = bpy.data.scenes["Render_Final"]; r = sc.render; O = bpy.data.objects
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: r.engine = eng; break
    except Exception: pass
try: sc.eevee.taa_render_samples = 48; sc.eevee.use_raytracing = True
except Exception: pass
r.film_transparent = True; r.resolution_x, r.resolution_y, r.resolution_percentage = 1800, 1350, 100
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
O["R_Pared"].hide_render = True
def modo_linea(sc, grosor=2.2, crease=134):
    r = sc.render; r.film_transparent = False
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    m = bpy.data.materials.new("_Blanco"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, 1, 1, 1); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    vl = sc.view_layers[0]; vl.material_override = m
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    r.use_compositing = False; r.use_sequencer = False
    try: sc.use_nodes = False
    except Exception: pass
    r.use_freestyle = True; r.line_thickness_mode = "ABSOLUTE"; r.line_thickness = grosor
    fs = vl.freestyle_settings; fs.crease_angle = math.radians(crease)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("L")
    ls.select_by_visibility = True; ls.visibility = "VISIBLE"
    for a in ("select_silhouette", "select_border", "select_crease", "select_external_contour"): setattr(ls, a, True)
    ls.linestyle.color = (0.07, 0.07, 0.07); ls.linestyle.thickness = grosor
    for l in [o for o in sc.objects if o.type == "LIGHT"]: l.hide_render = True
modo_linea(sc)

bandas = [f"T_H_Banda_{i}" for i in range(8, 0, -1)]
G = {"chasis": ["R_Chasis_Acrilico_L"], "bandas": bandas, "meso": ["T_Meso_B_atras", "T_Meso_B_adelante"], "pronoto": ["T_H_Pronoto"],
     "hombros": ["R_Soporte_L", "R_Esfera_L", "R_AlaAnt_Est_L", "R_AlaAnt_Adh_L", "R_AlaPost_Est_L", "R_Soporte_R", "R_Esfera_R", "R_AlaAnt_Est_R", "R_AlaAnt_Adh_R", "R_AlaPost_Est_R"],
     "cabeza": ["R_Cabeza_Impresion_L", "R_Ojo_Impresion_L_L", "R_Ojo_Impresion_R_L"]}

cm = O.new("_CamManual", bpy.data.cameras.new("_CamManual")); sc.collection.objects.link(cm)
cm.data.type = "ORTHO"; cm.data.ortho_scale = 0.36
tgt = Vector((0.0, 0.0, 0.02)); cm.location = tgt + Vector((-0.55, -0.75, 0.95)).normalized() * 1.2
cm.rotation_euler = (tgt - cm.location).to_track_quat("-Z", "Y").to_euler(); cm.data.clip_end = 5
# acrilico claro para papel
ma = bpy.data.materials.new("_AcrManual"); ma.use_nodes = True
bs = ma.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value = (0.80, 0.88, 0.86, 1); bs.inputs["Roughness"].default_value = 0.6
ch = O["R_Chasis_Acrilico_L"]; ch.data.materials.clear(); ch.data.materials.append(ma)
# alas cerradas en los pasos
def girar_alas(t):
    for lado, s in (("L", 1), ("R", -1)):
        piv = Vector((0.0368, 0.0681 * s, 0.0458)); ax = Vector((-0.189, 0.204 * s, 0.961)).normalized()
        for tipo, ang in (("Ant", 105), ("Post", 65)):
            Rm = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(ang * s * t), 4, ax) @ Matrix.Translation(-piv)
            for n in [x for x in G["hombros"] if ("Ala" + tipo) in x and x.endswith(lado)]:
                O[n].matrix_world = Rm @ O[n].matrix_world
orden = ["chasis", "bandas", "meso", "pronoto", "hombros", "cabeza"]
todos = [n for g in G.values() for n in g] + ["R_Colgador_1_L", "R_Colgador_2_L"]
mb = {n: O[n].matrix_world.copy() for n in todos if n in O}
def estado(k, alzar=0.05, alas=0.0):
    for n in mb: O[n].hide_render = True; O[n].matrix_world = mb[n]
    if alas: girar_alas(alas)
    for j, g in enumerate(orden[:k + 1]):
        for n in G[g]:
            if n not in O: continue
            O[n].hide_render = False
            if j == k and k > 0: O[n].location = O[n].location + Vector((0, 0, alzar))
sc.camera = cm
for k, g in enumerate(orden):
    estado(k, alas=1.0 if k >= 4 else 0.0)
    cm.data.ortho_scale = 0.50 if k >= 4 else 0.36
    cm.data.shift_x = -0.08 if k >= 4 else 0.0
    r.filepath = os.path.join(OUT, f"paso_{k}_{g}.png"); bpy.ops.render.render(write_still=True, scene=sc.name); print("OK", g)
cm.data.ortho_scale = 0.36; cm.data.shift_x = 0
estado(1, 0)
for i, n in enumerate(bandas): O[n].location = O[n].location + Vector((0, 0, 0.012 * (i + 1)))
r.filepath = os.path.join(OUT, "paso_1_bandas_escalonadas.png"); bpy.ops.render.render(write_still=True, scene=sc.name)
estado(5, 0)
for n in ["R_Colgador_1_L", "R_Colgador_2_L"]:
    if n in O: O[n].hide_render = False
sc.camera = O["R_Cam_Frente"]
r.filepath = os.path.join(OUT, "final_frente.png"); bpy.ops.render.render(write_still=True, scene=sc.name)
cm.data.ortho_scale = 0.70; cm.data.shift_y = 0.05; sc.camera = cm
r.filepath = os.path.join(OUT, "final_34.png"); bpy.ops.render.render(write_still=True, scene=sc.name)
cm.location = Vector((0.0, 0.0, 1.5)); cm.rotation_euler = (0, 0, -math.pi / 2); cm.data.ortho_scale = 0.50; cm.data.shift_x = cm.data.shift_y = 0
r.filepath = os.path.join(OUT, "final_top.png"); bpy.ops.render.render(write_still=True, scene=sc.name)
print("HECHO")

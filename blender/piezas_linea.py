# piezas_linea.py — dibujo de línea de cada STL de producción (inventario del manual).
import bpy, os, sys, math, glob
from mathutils import Vector
P = sys.argv[sys.argv.index("--") + 1]
SRC = os.path.join(P, "produccion_final"); OUT = os.path.join(P, "render", "manual", "piezas"); os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; r = sc.render
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: r.engine = eng; break
    except Exception: pass
r.resolution_x = r.resolution_y = 900; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (1, 1, 1, 1)
m = bpy.data.materials.new("_Blanco"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
sc.view_layers[0].material_override = m
sc.view_settings.view_transform = "Standard"
r.use_freestyle = True; r.line_thickness_mode = "ABSOLUTE"; r.line_thickness = 2.0
fs = sc.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(134)
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("L")
for a in ("select_silhouette", "select_border", "select_crease", "select_external_contour"): setattr(ls, a, True)
ls.linestyle.color = (0.07, 0.07, 0.07)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
d = Vector((-0.6, -0.8, 1.0)).normalized()
for f in sorted(glob.glob(os.path.join(SRC, "*.stl"))):
    for ob in [x for x in sc.objects if x.type == "MESH"]: bpy.data.objects.remove(ob)
    bpy.ops.wm.stl_import(filepath=f)
    ob = bpy.context.selected_objects[0]
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS"); ob.location = (0, 0, 0)
    bpy.context.view_layer.update()
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    cam.location = d * 1000; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 5000
    bpy.context.view_layer.update()
    mi = cam.matrix_world.inverted(); q = [mi @ p for p in pts]
    xs = [p.x for p in q]; ys = [p.y for p in q]
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    cam.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.12
    n = os.path.splitext(os.path.basename(f))[0]
    with open(os.path.join(OUT, n + ".txt"), "w") as t: t.write("%.1f %.1f %.1f" % tuple(ob.dimensions))
    r.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True); print("OK", n)
print("HECHO")

# video_clips.py — 3 tomas animadas para el video pitch (EEVEE, 1920x1080, 24 fps, MP4).
# Uso: Blender -b Render_Cigarra.blend --python video_clips.py -- armado|alas|holo
import bpy, os, sys, math
from mathutils import Vector, Matrix
D = os.path.dirname(bpy.data.filepath); OUT = os.path.join(D, "render", "video"); os.makedirs(OUT, exist_ok=True)
clip = sys.argv[sys.argv.index("--") + 1]
sc = bpy.data.scenes["Render_Final"]; r = sc.render
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: r.engine = eng; break
    except Exception: pass
try:
    sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 32
except Exception: pass
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
r.fps = 24; r.image_settings.media_type = 'VIDEO' if hasattr(r.image_settings, "media_type") else None
try:
    r.image_settings.file_format = "FFMPEG"
except Exception: pass
r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.ffmpeg_preset = "REALTIME"
O = bpy.data.objects
def ease(f, a, b, v0, v1, obj, prop, idx=None):
    setattr(obj, prop, v0) if idx is None else None
def key(obj, prop, frame, val):
    if isinstance(val, (int, float)):
        getattr(obj, prop)[2] = val if prop == "delta_rotation_euler" else None
    obj.keyframe_insert(prop, frame=frame)
alas = {"L": ["R_AlaAnt_Est_L", "R_AlaAnt_Adh_L", "R_AlaPost_Est_L"], "R": ["R_AlaAnt_Est_R", "R_AlaAnt_Adh_R", "R_AlaPost_Est_R"]}
def ejes_alas():
    E = {}
    for lado, s in (("L", 1), ("R", -1)):
        piv = Vector((0.0368, 0.0681 * s, 0.0458)); ax = Vector((-0.189, 0.204 * s, 0.961)).normalized()
        for tipo in ("Ant", "Post"):
            e = O.new(f"_Eje_{tipo}_{lado}", None); sc.collection.objects.link(e)
            e.matrix_world = Matrix.Translation(piv) @ Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
            for n in alas[lado]:
                if (tipo in n) and n in O:
                    w = O[n]; mw = w.matrix_world.copy(); w.parent = e; w.matrix_parent_inverse = e.matrix_world.inverted()
            E[(tipo, lado)] = (e, s)
    return E
def girar(E, frames_vals):   # frames_vals: [(frame, fracción 0=abierta..1=cerrada)]
    for (tipo, lado), (e, s) in E.items():
        ang = math.radians(105 if tipo == "Ant" else 65) * s
        for f, t in frames_vals:
            e.delta_rotation_euler = (0, 0, ang * t); e.keyframe_insert("delta_rotation_euler", index=2, frame=f)
cam_frente = O["R_Cam_Frente"]
if clip == "alas":
    E = ejes_alas()
    girar(E, [(1, 1.0), (12, 1.0), (60, 0.0), (84, 0.0), (120, 1.0), (132, 1.0)])
    sc.camera = cam_frente; sc.frame_start, sc.frame_end = 1, 132
elif clip == "armado":
    E = ejes_alas(); girar(E, [(1, 1.0), (250, 1.0), (300, 0.0)])
    orden = [f"T_H_Banda_{i}" for i in range(8, 0, -1)] + ["T_Meso_B_atras", "T_Meso_B_adelante", "T_H_Pronoto",
             "R_Cabeza_Impresion_L", "R_Ojo_Impresion_L_L", "R_Ojo_Impresion_R_L"]
    grupos = [[n] for n in orden] + [["R_Soporte_L", "R_Esfera_L", "_Eje_Ant_L", "_Eje_Post_L"], ["R_Soporte_R", "R_Esfera_R", "_Eje_Ant_R", "_Eje_Post_R"]]
    f0, paso, dur = 20, 14, 22
    for i, g in enumerate(grupos):
        a = f0 + i * paso
        for n in g:
            if n not in O: continue
            o = O[n]; fin = o.location.copy()
            o.location = fin + Vector((0, 0, 0.16)); o.keyframe_insert("location", frame=1); o.keyframe_insert("location", frame=a)
            o.location = fin; o.keyframe_insert("location", frame=a + dur)
            for oo in [o] + [O[x] for x in alas.get(n[-1], []) if n.startswith("_Eje") and x in O]:
                oo.hide_render = True; oo.keyframe_insert("hide_render", frame=1); oo.keyframe_insert("hide_render", frame=a - 1)
                oo.hide_render = False; oo.keyframe_insert("hide_render", frame=a)
    cam = O.get("R_Cam"); sc.camera = cam; sc.frame_start, sc.frame_end = 1, 320
elif clip == "holo":
    c = O.new("_CamHolo", bpy.data.cameras.new("_CamHolo")); sc.collection.objects.link(c); c.data.lens = 70
    c.location = (-0.02, -0.17, 0.20); c.rotation_euler = (Vector((-0.03, 0, 0.04)) - c.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = c
    lz = bpy.data.lights.new("_Barrido", "AREA"); lz.energy = 12; lz.size = 0.08; L = O.new("_Barrido", lz); sc.collection.objects.link(L)
    for f, y in ((1, -0.35), (72, 0.35), (144, -0.35)):
        L.location = (0.02, y, 0.25); L.rotation_euler = (Vector((-0.03, 0, 0.03)) - L.location).to_track_quat("-Z", "Y").to_euler()
        L.keyframe_insert("location", frame=f); L.keyframe_insert("rotation_euler", frame=f)
    sc.frame_start, sc.frame_end = 1, 144
r.filepath = os.path.join(OUT, f"clip_{clip}_")
print("RENDER", clip, r.engine, sc.frame_start, sc.frame_end, sc.camera.name)
bpy.ops.render.render(animation=True, scene=sc.name)
print("HECHO", clip)

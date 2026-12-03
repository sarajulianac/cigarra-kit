# Cabeza v2: refuerzo (anillo) por dentro alrededor de los huecos de los ojos. Por fuera no cambia nada.
import os as _os
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_RAIZ = _AQUI if _os.path.isdir(_os.path.join(_AQUI, "datos")) else _os.path.dirname(_AQUI)
while not _os.path.isdir(_os.path.join(_RAIZ, "datos")) and _os.path.dirname(_RAIZ) != _RAIZ: _RAIZ = _os.path.dirname(_RAIZ)
DATOS = _os.environ.get("CIGARRA_DATOS", _os.path.join(_RAIZ, "datos"))            # intermedios (JSON, PKL)
PROYECTO = _os.environ.get("CIGARRA_PROYECTO", _os.path.dirname(_RAIZ))            # carpeta del proyecto (.blend, STL, texturas)
_os.chdir(DATOS)                                                                    # los archivos intermedios se leen y escriben aquí
import trimesh, numpy as np
from skimage.measure import marching_cubes
h = trimesh.load(PROYECTO + "/produccion_final/cabeza.stl")
hull = h.convex_hull
eq = np.c_[hull.face_normals, -np.einsum("ij,ij->i", hull.face_normals, hull.triangles[:, 0])]
C = np.array([111.5, 27.0]); RIN, ROUT, PROF = 11.2, 14.2, 2.8
paso = 0.15
anillos = []
for sg in (1, -1):
    xs = np.arange(98, 125.5, paso); ys = np.arange(36, 44.6, paso); zs = np.arange(11, 42, paso)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij"); P = np.stack([X, Y * sg, Z], -1).reshape(-1, 3)
    # superficie exterior real vista desde ese lado: y_s(x,z) (un rayo por columna)
    gx, gz = np.meshgrid(xs, zs, indexing="ij"); o = np.c_[gx.ravel(), np.full(gx.size, 90.0 * sg), gz.ravel()]
    loc, ir, _ = h.ray.intersects_location(o, np.tile([0, -sg, 0], (len(o), 1)), multiple_hits=False)
    ysur = np.full(len(o), np.nan); ysur[ir] = loc[:, 1] * sg; ysur = ysur.reshape(gx.shape)
    YS = np.broadcast_to(ysur[:, None, :], X.shape).ravel()
    depth = YS - P[:, 1] * sg                                   # >0 bajo la superficie
    sd = np.where(np.isnan(depth), 5.0, -depth)
    r = np.hypot(P[:, 0] - C[0], P[:, 2] - C[1])
    f = np.max(np.stack([sd + 0.05, -(sd + PROF), RIN - r, r - ROUT, 99.35 - P[:, 0]]), 0)
    F = np.pad(f.reshape(X.shape), 1, constant_values=1.0)
    v, fa, _, _ = marching_cubes(F, 0.0, spacing=(paso, paso, paso))
    v = v - paso + np.array([xs[0], ys[0], zs[0]]); v[:, 1] *= sg
    m = trimesh.Trimesh(v, fa, process=True); m.merge_vertices(digits_vertex=5)
    m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); m.merge_vertices(digits_vertex=5)
    from trimesh.grouping import group_rows
    print("  bordes abiertos", len(group_rows(m.edges_sorted, require_count=1)), "cuerpos", m.body_count)
    m = max(m.split(only_watertight=False), key=lambda q: abs(q.volume)); m.fix_normals()
    if m.volume < 0: m.invert()
    print("anillo", sg, "vol", round(m.volume, 1), "estanco", m.is_watertight)
    anillos.append(m)
nuevo = trimesh.boolean.union([h] + anillos, engine="manifold")
print("nueva estanca", nuevo.is_watertight, "cuerpos", nuevo.body_count, "vol", round(h.volume, 1), "->", round(nuevo.volume, 1),
      "bounds", nuevo.bounds.round(2).tolist())
nuevo.export("cabeza_v2.stl")

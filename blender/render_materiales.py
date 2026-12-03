# render_materiales.py — materiales del render de la cigarra (archivo aparte: Render_Cigarra.blend)
# Uso: Blender -b Render_Cigarra.blend --python render_materiales.py -- [preview|final]
import bpy, sys, os
D = os.path.dirname(bpy.data.filepath)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
modo = args[0] if args else "preview"
PALETA = args[1] if len(args) > 1 else "menta"   # elegida el 29 nov
FONDO = args[3] if len(args) > 3 else "galaxia"   # galaxia · azul_medio · pizarra   # verde · holo · menta
sc = bpy.data.scenes["Render_Final"]

def nodo(nt, tipo, x, y, **kw):
    n = nt.nodes.new(tipo); n.location = (x, y)
    for k, v in kw.items(): setattr(n, k, v)
    return n

def seda_bicolor(nombre, a, b, rugosidad=0.22):
    """PLA seda bicolor: los dos colores cambian con el ángulo de vista, brillo satinado
    anisotrópico y las líneas de capa de la impresión (0,2 mm) como relieve."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 900, 0)
    bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 600, 0)
    tc = nodo(nt, "ShaderNodeTexCoord", -900, 0)
    # color: mezcla por ángulo (fresnel) + ruido suave a lo largo de la pieza
    lw = nodo(nt, "ShaderNodeLayerWeight", -600, 300); lw.inputs["Blend"].default_value = 0.45
    noi = nodo(nt, "ShaderNodeTexNoise", -600, 120); noi.inputs["Scale"].default_value = 60.0
    L(tc.outputs["Object"], noi.inputs["Vector"])
    mezf = nodo(nt, "ShaderNodeMath", -350, 250, operation="MULTIPLY_ADD")
    L(lw.outputs["Facing"], mezf.inputs[0]); mezf.inputs[1].default_value = 0.8; L(noi.outputs["Fac"], mezf.inputs[2])
    mezf.use_clamp = True
    rampa = nodo(nt, "ShaderNodeValToRGB", -150, 250)
    rampa.color_ramp.elements[0].color = a; rampa.color_ramp.elements[1].color = b
    rampa.color_ramp.elements[0].position = 0.45; rampa.color_ramp.elements[1].position = 1.0
    L(mezf.outputs[0], rampa.inputs["Fac"]); L(rampa.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rugosidad
    bsdf.inputs["Specular IOR Level"].default_value = 0.7
    bsdf.inputs["Anisotropic"].default_value = 0.6
    bsdf.inputs["Coat Weight"].default_value = 0.15
    # líneas de capa (a lo largo de z local) y líneas de la cara superior (diagonal)
    capas = nodo(nt, "ShaderNodeTexWave", -600, -200, wave_type="BANDS", bands_direction="Z", wave_profile="SIN")
    capas.inputs["Scale"].default_value = 5000.0 / 6.28; capas.inputs["Distortion"].default_value = 0.0
    sup = nodo(nt, "ShaderNodeTexWave", -600, -420, wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="SIN")
    sup.inputs["Scale"].default_value = 2500.0 / 6.28; sup.inputs["Distortion"].default_value = 0.0
    for w in (capas, sup): L(tc.outputs["Object"], w.inputs["Vector"])
    suma = nodo(nt, "ShaderNodeMath", -350, -300, operation="ADD"); L(capas.outputs["Fac"], suma.inputs[0]); L(sup.outputs["Fac"], suma.inputs[1])
    bump = nodo(nt, "ShaderNodeBump", 300, -250); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.00006
    L(suma.outputs[0], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = a
    return m

def cartulina_aluminio(nombre="R_Cartulina_Aluminio"):
    """Cartulina metalizada plateada: metal cepillado fino, algo satinado, con la fibra del papel."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 700, 0)
    bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 400, 0)
    tc = nodo(nt, "ShaderNodeTexCoord", -700, 0)
    bsdf.inputs["Base Color"].default_value = (0.80, 0.81, 0.83, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Anisotropic"].default_value = 0.7
    cep = nodo(nt, "ShaderNodeTexNoise", -400, -150); cep.inputs["Scale"].default_value = 900.0; cep.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], cep.inputs["Vector"])
    rug = nodo(nt, "ShaderNodeMapRange", 100, 150); rug.inputs["To Min"].default_value = 0.22; rug.inputs["To Max"].default_value = 0.34
    L(cep.outputs["Fac"], rug.inputs["Value"]); L(rug.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nodo(nt, "ShaderNodeBump", 150, -200); bump.inputs["Strength"].default_value = 0.08
    L(cep.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = (0.8, 0.81, 0.83, 1)
    return m

def acrilico_iridiscente(nombre="R_Acrilico_Iridiscente"):
    """Acrílico dicroico: transparente, con película delgada que tiñe los reflejos y un tinte
    que pasa de cian a magenta y dorado según el ángulo de vista."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 700, 0)
    bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 400, 0)
    lw = nodo(nt, "ShaderNodeLayerWeight", -400, 150); lw.inputs["Blend"].default_value = 0.35
    rmp = nodo(nt, "ShaderNodeValToRGB", 0, 150); cr = rmp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.35, 0.85, 0.95, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (1.0, 0.75, 0.25, 1)
    e = cr.elements.new(0.5); e.color = (0.9, 0.35, 0.85, 1)
    L(lw.outputs["Facing"], rmp.inputs["Fac"]); L(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Transmission Weight"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.49
    bsdf.inputs["Thin Film Thickness"].default_value = 520.0
    bsdf.inputs["Thin Film IOR"].default_value = 1.9
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = (0.6, 0.6, 0.9, 1)
    return m

def acrilico_verde(nombre="R_Acrilico_Verde"):
    """Acrílico transparente teñido verde (3 mm): vidrio de color, liso y brillante."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 500, 0); bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 200, 0)
    bsdf.inputs["Base Color"].default_value = (0.10, 0.62, 0.22, 1)
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.49
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = (0.1, 0.6, 0.2, 1)
    return m

def ojo_cigarra(nombre="R_Ojo_Cigarra"):
    """Ojo compuesto: granate muy oscuro, con brillo húmedo y un leve brillo rojizo interno."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 700, 0)
    bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 400, 0)
    lw = nodo(nt, "ShaderNodeLayerWeight", -300, 100); lw.inputs["Blend"].default_value = 0.5
    rmp = nodo(nt, "ShaderNodeValToRGB", 0, 100); cr = rmp.color_ramp
    cr.elements[0].color = (0.012, 0.002, 0.002, 1); cr.elements[1].color = (0.20, 0.03, 0.018, 1)
    cr.elements[0].position = 0.05; cr.elements[1].position = 0.75
    L(lw.outputs["Facing"], rmp.inputs["Fac"]); L(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.3
    bsdf.inputs["Coat Weight"].default_value = 1.0; bsdf.inputs["Coat Roughness"].default_value = 0.05
    bsdf.inputs["Subsurface Weight"].default_value = 0.15; bsdf.inputs["Subsurface Radius"].default_value = (0.004, 0.001, 0.001)
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = (0.2, 0.03, 0.02, 1)
    return m

def pla_bicolor_real(nombre, a, b, rugosidad=0.25, fase=0.6):
    """PLA seda bicolor coextruido: cada línea impresa es mitad color A y mitad color B.
    · En las paredes, el color que se ve depende de hacia dónde mira la cara en el sistema de
      impresión de la pieza (ángulo en XY del objeto): un lado A, el opuesto B, degradé entre ambos.
    · En las caras de arriba/abajo (la cara grande de las alas) las líneas de 0.42 mm muestran
      franjas finas A/B que de lejos se mezclan.
    Usa las coordenadas del OBJETO: los STL del render están en la misma orientación en que se imprimen."""
    m = seda_bicolor(nombre, a, b, rugosidad); nt = m.node_tree; L = nt.links.new
    rampa = next(n for n in nt.nodes if n.type == "VALTORGB")
    for lk in list(rampa.inputs["Fac"].links): nt.links.remove(lk)
    rampa.color_ramp.elements[0].position = 0.0; rampa.color_ramp.elements[1].position = 1.0
    geo = nodo(nt, "ShaderNodeNewGeometry", -1500, 600)
    vt = nodo(nt, "ShaderNodeVectorTransform", -1300, 600, vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    L(geo.outputs["Normal"], vt.inputs["Vector"])
    sep = nodo(nt, "ShaderNodeSeparateXYZ", -1100, 600); L(vt.outputs["Vector"], sep.inputs[0])
    az = nodo(nt, "ShaderNodeMath", -900, 700, operation="ARCTAN2"); L(sep.outputs["Y"], az.inputs[0]); L(sep.outputs["X"], az.inputs[1])
    ds = nodo(nt, "ShaderNodeMath", -750, 700, operation="ADD"); L(az.outputs[0], ds.inputs[0]); ds.inputs[1].default_value = fase
    co = nodo(nt, "ShaderNodeMath", -600, 700, operation="COSINE"); L(ds.outputs[0], co.inputs[0])
    lado = nodo(nt, "ShaderNodeMath", -450, 700, operation="MULTIPLY_ADD"); L(co.outputs[0], lado.inputs[0])
    lado.inputs[1].default_value = 0.5; lado.inputs[2].default_value = 0.5
    cxy = nodo(nt, "ShaderNodeCombineXYZ", -900, 500); L(sep.outputs["X"], cxy.inputs[0]); L(sep.outputs["Y"], cxy.inputs[1])
    hl = nodo(nt, "ShaderNodeVectorMath", -750, 500, operation="LENGTH"); L(cxy.outputs[0], hl.inputs[0])
    hs = nodo(nt, "ShaderNodeMapRange", -600, 500, interpolation_type="SMOOTHSTEP")
    hs.inputs["From Min"].default_value = 0.3; hs.inputs["From Max"].default_value = 0.75; L(hl.outputs["Value"], hs.inputs["Value"])
    tc = nodo(nt, "ShaderNodeTexCoord", -1500, 350); sp = nodo(nt, "ShaderNodeSeparateXYZ", -1300, 350); L(tc.outputs["Object"], sp.inputs[0])
    xy = nodo(nt, "ShaderNodeMath", -1100, 350, operation="ADD"); L(sp.outputs["X"], xy.inputs[0]); L(sp.outputs["Y"], xy.inputs[1])
    dv = nodo(nt, "ShaderNodeMath", -950, 350, operation="DIVIDE"); L(xy.outputs[0], dv.inputs[0]); dv.inputs[1].default_value = 0.00042 * 1.4142
    fr = nodo(nt, "ShaderNodeMath", -800, 350, operation="FRACT"); L(dv.outputs[0], fr.inputs[0])
    fr2 = nodo(nt, "ShaderNodeMath", -650, 350, operation="GREATER_THAN"); L(fr.outputs[0], fr2.inputs[0]); fr2.inputs[1].default_value = 0.5
    mx = nodo(nt, "ShaderNodeMix", -300, 500, data_type="FLOAT")
    L(hs.outputs["Result"], mx.inputs["Factor"]); L(fr2.outputs[0], mx.inputs["A"]); L(lado.outputs[0], mx.inputs["B"])
    L(mx.outputs["Result"], rampa.inputs["Fac"])
    return m

OJOS = {   # opciones de color para los ojos (PLA seda bicolor)
    "violeta":   ("R_Ojo_Violeta",   (0.035, 0.010, 0.075, 1), (0.010, 0.060, 0.070, 1)),
    "cobre":     ("R_Ojo_Cobre",     (0.32, 0.035, 0.02, 1),   (0.10, 0.012, 0.03, 1)),
    "negro_oro": ("R_Ojo_NegroOro",  (0.012, 0.012, 0.015, 1), (0.42, 0.26, 0.04, 1)),
    "naranja":   ("R_Ojo_Naranja",   (0.75, 0.18, 0.02, 1),    (0.45, 0.05, 0.02, 1)),
    "dorado":    ("R_Ojo_Dorado",    (0.75, 0.48, 0.08, 1),    (0.40, 0.20, 0.03, 1)),
    "granate":   ("R_Ojo_Granate",   (0.12, 0.005, 0.02, 1),   (0.03, 0.002, 0.01, 1)),
}
OJO = args[4] if len(args) > 4 else "violeta"

M = dict(
    verde=seda_bicolor("R_Seda_Verde", (0.015, 0.55, 0.06, 1), (0.10, 0.80, 0.42, 1)),
    rojo=seda_bicolor("R_Seda_Roja", (0.62, 0.03, 0.03, 1), (0.30, 0.01, 0.08, 1)),
    oro=seda_bicolor("R_Seda_Dorada", (0.80, 0.45, 0.05, 1), (0.55, 0.28, 0.02, 1)),
    alu=cartulina_aluminio(),
    acril=acrilico_verde(),
    ojo=ojo_cigarra(),
)
def pla_mate(nombre, col, rug=0.6):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nodo(nt, "ShaderNodeOutputMaterial", 300, 0); b = nodo(nt, "ShaderNodeBsdfPrincipled", 0, 0)
    b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rug
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"]); m.diffuse_color = col; return m

def acrilico_claro(nombre="R_Acrilico_Claro"):
    m = acrilico_verde(nombre)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.92, 0.97, 0.95, 1)
    return m

# paletas de color para combinar con la cartulina menta + foil holográfico
if PALETA == "holo":      # alas en seda bicolor pastel (lila/aqua), cabeza menta, chasis iridiscente
    M["verde"] = seda_bicolor("R_Seda_Pastel", (0.55, 0.35, 0.75, 1), (0.25, 0.75, 0.70, 1))
    M["cabeza"] = pla_mate("R_PLA_Menta", (0.30, 0.52, 0.44, 1)); M["acril"] = acrilico_iridiscente()
elif PALETA == "menta":   # tono a tono: alas en seda aqua, cabeza menta, chasis transparente
    # ojos: los tonos lila y aqua del foil, muy oscurecidos (seda bicolor violeta/azul petróleo)
    _n, _a, _b = OJOS[OJO]
    M["ojo"] = seda_bicolor(_n, _a, _b, rugosidad=0.12)
    M["ojo"].node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    # 30 nov: alas, hombros, soportes y cabeza en el PLA seda bicolor verde / verde agua del paquete
    M["verde"] = pla_bicolor_real("R_Seda_Verde_Bicolor", (0.025, 0.42, 0.035, 1), (0.04, 0.50, 0.30, 1), rugosidad=0.3)
    M["verde"].node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.0
    # 30 nov: colores ajustados por Sara en Blender (3 paradas en la rampa del bicolor)
    _cr = next(n for n in M["verde"].node_tree.nodes if n.type == "VALTORGB").color_ramp
    _paradas = [(0.248, (0.1144, 0.8388, 0.1046, 1.0)), (0.505, (0.3763, 0.9473, 0.3005, 1.0)), (0.67, (0.0578, 0.5906, 0.4678, 1.0))]
    while len(_cr.elements) < len(_paradas): _cr.elements.new(0.5)
    for _e, (_pos, _col) in zip(_cr.elements, _paradas): _e.position = _pos; _e.color = _col
    M["cabeza"] = M["verde"]; M["acril"] = acrilico_claro()
elif PALETA == "contraste":   # alas verde seda (como ahora), cabeza menta, chasis iridiscente
    M["cabeza"] = pla_mate("R_PLA_Menta", (0.30, 0.52, 0.44, 1)); M["acril"] = acrilico_iridiscente()

def elegir(n):
    if any(k in n for k in ("Banda", "Pronoto", "Meso")): return M["alu"]
    if "Chasis" in n: return M["acril"]
    if "Ojo" in n: return M["ojo"]
    if "Cabeza" in n and "cabeza" in M: return M["cabeza"]
    if any(k in n for k in ("AlaAnt_Est", "AlaPost_Est", "Esfera", "Soporte", "Cabeza", "Colgador")): return M["verde"]
    return None
for o in sc.collection.all_objects:
    if o.type != "MESH": continue
    if o.name in ("R_Chasis_Acrilico", "R_Chasis_Impreso", "R_Chasis_Acrilico_Iridiscente"): o.name = "R_Chasis_Acrilico_Verde"
    mat = elegir(o.name)
    if mat:
        for s in o.material_slots: s.link = "OBJECT"; s.material = mat

# ---- cartulinas con textura impresa (de textura_cartulinas.py): la tinta sobre la cartulina aluminio
TEX = os.path.join(D, "texturas_cartulina")
def tinta_sobre_aluminio(pieza):
    nombre = "R_Impreso_" + pieza
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 800, 0); bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 500, 0)
    uv = nodo(nt, "ShaderNodeUVMap", -700, 0); uv.uv_map = "Impresion"
    img = nodo(nt, "ShaderNodeTexImage", -450, 0)
    archivo = ("verde_" if CARTULINA == "verde" else "tex_") + pieza + ".png"
    img.image = bpy.data.images.load(os.path.join(TEX, archivo), check_existing=True)
    img.interpolation = "Closest" if CARTULINA == "verde" else "Cubic"; L(uv.outputs["UV"], img.inputs["Vector"])
    # la tinta es transparente: la plata se ve a través y el color queda metalizado
    plata = nodo(nt, "ShaderNodeMix", -150, 100, data_type="RGBA", blend_type="MULTIPLY")
    plata.inputs["Factor"].default_value = 1.0; plata.inputs["A"].default_value = (0.92, 0.93, 0.95, 1)
    L(img.outputs["Color"], plata.inputs["B"]); L(plata.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.85; bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Anisotropic"].default_value = 0.5
    cep = nodo(nt, "ShaderNodeTexNoise", -450, -300); cep.inputs["Scale"].default_value = 900.0
    tc = nodo(nt, "ShaderNodeTexCoord", -700, -300); L(tc.outputs["Object"], cep.inputs["Vector"])
    bump = nodo(nt, "ShaderNodeBump", 200, -250); bump.inputs["Strength"].default_value = 0.06
    L(cep.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

CARTULINA = "holo"   # elegida (30 nov) · "verde": tinta verde pixelada sobre plata · "holo": cartulina menta + pixeles de foil holográfico · "color": tinta sobre aluminio
def foil_holografico(pieza):
    """Cartulina menta mate; donde la máscara es negra, foil holográfico (arcoíris que cambia con el ángulo)."""
    nombre = "R_Holo_" + pieza
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 1100, 0)
    mix = nodo(nt, "ShaderNodeMixShader", 900, 0)
    papel = nodo(nt, "ShaderNodeBsdfPrincipled", 600, 250)
    papel.inputs["Base Color"].default_value = (0.30, 0.52, 0.44, 1); papel.inputs["Roughness"].default_value = 0.85
    foil = nodo(nt, "ShaderNodeBsdfPrincipled", 600, -250)
    foil.inputs["Metallic"].default_value = 0.65; foil.inputs["Roughness"].default_value = 0.18; foil.inputs["Coat Weight"].default_value = 0.6
    uv = nodo(nt, "ShaderNodeUVMap", -900, 0); uv.uv_map = "Impresion"
    img = nodo(nt, "ShaderNodeTexImage", -650, 0)
    img.image = bpy.data.images.load(os.path.join(TEX, "holo_" + pieza + ".png"), check_existing=True)
    img.interpolation = "Closest"; img.image.colorspace_settings.name = "Non-Color"
    L(uv.outputs["UV"], img.inputs["Vector"])
    inv = nodo(nt, "ShaderNodeMath", -350, 0, operation="SUBTRACT"); inv.inputs[0].default_value = 1.0
    L(img.outputs["Color"], inv.inputs[1]); L(inv.outputs[0], mix.inputs["Fac"])
    # arcoíris: ángulo de vista + posición, envuelto (fract) por una rampa de colores
    lw = nodo(nt, "ShaderNodeLayerWeight", -650, -350); lw.inputs["Blend"].default_value = 0.5
    tc = nodo(nt, "ShaderNodeTexCoord", -900, -500)
    nz = nodo(nt, "ShaderNodeTexNoise", -650, -550); nz.inputs["Scale"].default_value = 25.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    s1 = nodo(nt, "ShaderNodeMath", -400, -400, operation="MULTIPLY_ADD")
    L(lw.outputs["Facing"], s1.inputs[0]); s1.inputs[1].default_value = 1.6; L(nz.outputs["Fac"], s1.inputs[2])
    fr = nodo(nt, "ShaderNodeMath", -200, -400, operation="FRACT"); L(s1.outputs[0], fr.inputs[0])
    rmp = nodo(nt, "ShaderNodeValToRGB", 50, -400); cr = rmp.color_ramp
    cols = [(0.0, (0.95, 0.45, 0.55)), (0.2, (1.0, 0.75, 0.35)), (0.4, (0.55, 0.95, 0.6)), (0.6, (0.35, 0.8, 0.95)), (0.8, (0.6, 0.45, 0.95)), (1.0, (0.95, 0.45, 0.55))]
    cr.elements[0].position, cr.elements[0].color = cols[0][0], cols[0][1] + (1,)
    cr.elements[1].position, cr.elements[1].color = cols[-1][0], cols[-1][1] + (1,)
    for pos, c in cols[1:-1]:
        e = cr.elements.new(pos); e.color = c + (1,)
    L(fr.outputs[0], rmp.inputs["Fac"]); L(rmp.outputs["Color"], foil.inputs["Base Color"])
    L(papel.outputs["BSDF"], mix.inputs[1]); L(foil.outputs["BSDF"], mix.inputs[2]); L(mix.outputs[0], out.inputs["Surface"])
    return m

ruta_cart = os.path.join(TEX, "cartulinas_render.blend")
if os.path.exists(ruta_cart):
    for o in [o for o in sc.collection.all_objects if o.name.startswith("T_")]:
        bpy.data.objects.remove(o)
    for me in [m for m in bpy.data.meshes if m.name.startswith("T_")]:
        bpy.data.meshes.remove(me)
    with bpy.data.libraries.load(ruta_cart) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("T_")]
    for o in dst.objects:
        sc.collection.objects.link(o)
        pieza = o.name[2:]
        o.data.materials.clear(); o.data.materials.append(foil_holografico(pieza) if CARTULINA == "holo" else tinta_sobre_aluminio(pieza))  # "verde" y "color": tinta sobre plata
        for f in o.data.polygons: f.use_smooth = True          # la cartulina se curva suave, sin facetas
        viejo = bpy.data.objects.get("R_" + pieza + "_L")
        if viejo: viejo.hide_render = True; viejo.hide_viewport = True

# estudio: fondo claro arriba y más oscuro abajo, para que el metal y la seda tengan qué reflejar
w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); L = nt.links.new
o = nodo(nt, "ShaderNodeOutputWorld", 600, 0); bg = nodo(nt, "ShaderNodeBackground", 400, 0)
tc = nodo(nt, "ShaderNodeTexCoord", -400, 0); sep = nodo(nt, "ShaderNodeSeparateXYZ", -200, 0)
rmp = nodo(nt, "ShaderNodeValToRGB", 100, 0)
rmp.color_ramp.elements[0].position = 0.45; rmp.color_ramp.elements[0].color = (0.05, 0.05, 0.06, 1)
rmp.color_ramp.elements[1].position = 0.8; rmp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
mr = nodo(nt, "ShaderNodeMapRange", -50, 0); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
L(tc.outputs["Generated"], sep.inputs[0]); L(sep.outputs["Y"], mr.inputs["Value"]); L(mr.outputs["Result"], rmp.inputs["Fac"])
L(rmp.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.6; L(bg.outputs[0], o.inputs[0])
# ---- fondo: azul profundo como de galaxia (nebulosa suave + estrellas muy finas)
def fondo_galaxia(nombre="R_Pared_Galaxia"):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 1000, 0); b = nodo(nt, "ShaderNodeBsdfPrincipled", 750, 0)
    b.inputs["Roughness"].default_value = 0.9
    tc = nodo(nt, "ShaderNodeTexCoord", -900, 0)
    neb = nodo(nt, "ShaderNodeTexNoise", -650, 150); neb.inputs["Scale"].default_value = 3.0; neb.inputs["Detail"].default_value = 8.0
    neb.inputs["Distortion"].default_value = 0.6; L(tc.outputs["Object"], neb.inputs["Vector"])
    rmp = nodo(nt, "ShaderNodeValToRGB", -400, 150); cr = rmp.color_ramp
    cr.elements[0].position = 0.35; cr.elements[0].color = (0.0003, 0.0012, 0.018, 1)
    cr.elements[1].position = 0.75; cr.elements[1].color = (0.001, 0.010, 0.11, 1)
    e = cr.elements.new(0.6); e.color = (0.004, 0.003, 0.045, 1)
    L(neb.outputs["Fac"], rmp.inputs["Fac"])
    est = nodo(nt, "ShaderNodeTexVoronoi", -650, -200); est.inputs["Scale"].default_value = 220.0
    est.feature = "DISTANCE_TO_EDGE" if False else "F1"; L(tc.outputs["Object"], est.inputs["Vector"])
    pt = nodo(nt, "ShaderNodeMapRange", -400, -200); pt.inputs["From Min"].default_value = 0.06; pt.inputs["From Max"].default_value = 0.0
    L(est.outputs["Distance"], pt.inputs["Value"])
    azar = nodo(nt, "ShaderNodeMath", -200, -300, operation="GREATER_THAN"); azar.inputs[1].default_value = 0.85
    L(est.outputs["Color"], azar.inputs[0])
    brillo = nodo(nt, "ShaderNodeMath", 0, -200, operation="MULTIPLY"); L(pt.outputs["Result"], brillo.inputs[0]); L(azar.outputs[0], brillo.inputs[1])
    L(rmp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (0.75, 0.85, 1.0, 1)
    fuerza = nodo(nt, "ShaderNodeMath", 300, -200, operation="MULTIPLY"); fuerza.inputs[1].default_value = 4.0
    L(brillo.outputs[0], fuerza.inputs[0]); L(fuerza.outputs[0], b.inputs["Emission Strength"])
    L(b.outputs["BSDF"], out.inputs["Surface"])
    return m
pared = bpy.data.objects.get("R_Pared")
if pared:
    pared.data.materials.clear(); pared.data.materials.append(fondo_galaxia())
    crp = pared.data.materials[0].node_tree.nodes["Color Ramp"].color_ramp
    if FONDO == "azul_medio":      # la misma nebulosa, en un azul medio: contrasta sin oscurecer
        crp.elements[0].color = (0.010, 0.025, 0.090, 1); crp.elements[1].color = (0.030, 0.075, 0.280, 1)
        crp.elements[2].color = (0.020, 0.030, 0.150, 1)
    elif FONDO == "pizarra":       # gris azulado liso
        for e in crp.elements: e.color = (0.085, 0.115, 0.165, 1)
        ntp = pared.data.materials[0].node_tree; bp = ntp.nodes["Principled BSDF"]
        for lk in list(bp.inputs["Emission Strength"].links): ntp.links.remove(lk)   # sin estrellas
        bp.inputs["Emission Strength"].default_value = 0.0
    pared.visible_glossy = False          # que la pared no se vea lavada por los reflejos
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25

for n in [x.name for x in bpy.data.scenes if x.name != "Render_Final"]:
    bpy.data.scenes.remove(bpy.data.scenes[n])   # que el archivo abra directo en la escena del render
for look in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy", "Punchy"):
    try: sc.view_settings.look = look; break
    except Exception: pass
# ---- vista de frente: la cigarra colgada (cabeza arriba) vista de frente, con las alas abiertas
VISTA = args[2] if len(args) > 2 else "perspectiva"
if VISTA == "frente":
    import json, math
    from mathutils import Matrix, Vector
    pose = json.load(open(os.path.join(D, "render", "_pose_abierta.json")))
    PA, PP, PE = (Matrix(pose["M"][k]) for k in ("Pose_Ant", "Pose_Post", "Hombro_Esfera"))
    MIR = Matrix.Scale(-1, 4, (0, 1, 0))
    for o in sc.collection.all_objects:
        n = o.name
        base = PA if ("AlaAnt" in n) else PP if ("AlaPost" in n) else PE if ("Esfera" in n) else None
        if base is None: continue
        o.matrix_world = (MIR @ base) if n.endswith("_R") else base
    # encuadre: todo lo visible, visto desde +Z, con la cabeza (+X) hacia arriba de la imagen
    pts = [o.matrix_world @ Vector(c) for o in sc.collection.all_objects
           if o.type == "MESH" and not o.hide_render and not o.name.startswith("R_Pared") for c in o.bound_box]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts); y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cam = bpy.data.objects.get("R_Cam_Frente") or bpy.data.objects.new("R_Cam_Frente", bpy.data.cameras.new("R_Cam_Frente"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    cam.data.lens = 85
    ancho, alto = (y1 - y0) * 1.12, (x1 - x0) * 1.12             # en la imagen: ancho = Y, alto = X
    sc.render.resolution_x, sc.render.resolution_y = 1600, int(1600 * max(alto / ancho, 0.55))
    fov = 2 * math.atan(36 / 2 / cam.data.lens)
    dist = max(ancho, alto * 1600 / sc.render.resolution_y) / 2 / math.tan(fov / 2)
    R = Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))).transposed()   # columnas: X cam = -Y, Y cam = +X (cabeza arriba), Z cam = +Z
    cam.matrix_world = Matrix.Translation((cx, cy, dist + 0.03)) @ R.to_4x4()
    cam.data.clip_end = 10; sc.camera = cam
    pared = bpy.data.objects.get("R_Pared")
    if pared: pared.scale = (3, 3, 1); pared.location = (cx, cy, -0.011)
    sol = bpy.data.objects.get("R_Sol")
    if sol: sol.location = (cx + 0.5, cy + 0.35, 0.8); sol.rotation_euler = (sol.location - Vector((cx, cy, 0))).to_track_quat("Z", "Y").to_euler()
    area = bpy.data.objects.get("R_Area")      # relleno como en el render de fondo blanco
    if area:
        area.location = (-0.3, 0.3, 0.4); area.data.size = 0.6; area.data.energy = 25
        area.rotation_euler = Vector((-0.3, 0.3, 0.4)).to_track_quat("Z", "Y").to_euler()
        area.visible_glossy = False     # que no se refleje como una mancha gris en el acetato del ala izquierda
        area.rotation_euler = (area.location - Vector((cx, cy, 0.02))).to_track_quat("Z", "Y").to_euler()

# acetato de las membranas: sin película delgada (con la luz rasante se veía café)
ac = bpy.data.materials.get("R_Acetato")
if ac and ac.node_tree:
    bb = ac.node_tree.nodes.get("Principled BSDF")
    if bb:
        bb.inputs["Thin Film Thickness"].default_value = 0.0
        bb.inputs["Base Color"].default_value = (0.95, 0.98, 0.97, 1)
        bb.inputs["Roughness"].default_value = 0.08
        bb.inputs["Alpha"].default_value = 1.0
        bb.inputs["Transmission Weight"].default_value = 1.0

r = sc.render
# Cycles: el metal, la seda y el acetato necesitan reflejos y transparencia reales (EEVEE dejaba halos)
r.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("GPU", e)
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
if modo == "alta":
    r.resolution_percentage = 200; sc.cycles.samples = 96; nombre = "render_cigarra_alta.png"
elif modo == "final":
    r.resolution_percentage = 100; sc.cycles.samples = 64; nombre = "render_cigarra.png"
else:
    r.resolution_percentage = 50; sc.cycles.samples = 48; nombre = "_preview.png"
if PALETA != "verde" and modo != "final": nombre = "paleta_" + PALETA + ".png"
if VISTA == "frente": nombre = ("render_frente" + ("" if FONDO == "galaxia" else "_" + FONDO) + ("_alta" if modo == "alta" else "") + ".png") if modo in ("final", "alta") else "_preview_frente.png"
r.filepath = os.path.join(D, "render", nombre)
bpy.ops.wm.save_mainfile()
bpy.ops.render.render(write_still=True, scene=sc.name)
print("RENDER_OK", r.filepath)

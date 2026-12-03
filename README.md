# Cigarra para armar

Proyecto final de **Computación Visual Interactiva** (Universidad de los Andes, 2026-2) · Sara Cuadrado ·
Prof. Pablo Figueroa.

Un pipeline en Python + Blender que convierte el modelo 3D de una cigarra en un **kit para colgar en la
pared que se arma sin pegante**. Las piezas son de tres familias:

- **11 láminas holográficas** (anillos del abdomen, espalda y cuello): curvas en el cuerpo, pero se
  imprimen y se cortan planas.
- **Piezas impresas en 3D**: cabeza, ojos, alas y hombros articulados tipo maniquí.
- **Una base de acrílico de 3 mm** con 34 cortes, donde todo se traba con pestañas de flecha y pasadores.

| La pieza real | El render en Blender |
|:---:|:---:|
| <img src="docs/img/foto_pared.jpg" alt="Foto de la cigarra armada colgada en la pared" width="420"> | <img src="docs/img/render_final.jpg" alt="Render de la cigarra con las mismas texturas que se imprimieron" width="420"> |

**El documento de código y conceptos del curso está en
[docs/CODIGO_Y_CONCEPTOS.md](docs/CODIGO_Y_CONCEPTOS.md).**

## Versiones

| Versión | Qué trajo |
|---|---|
| [v0.1.0](https://github.com/sarajulianac/cigarra-kit/releases/tag/v0.1.0) | Pipeline por capas: mapa de alturas por rayos, chasis y capas como curvas de nivel, SVG para láser. |
| [v0.2.0](https://github.com/sarajulianac/cigarra-kit/releases/tag/v0.2.0) | Árbol de armado y manual (BFS), escritos por Sara. |
| [v0.3.0](https://github.com/sarajulianac/cigarra-kit/releases/tag/v0.3.0) | Piezas con volumen: plantillas desarrolladas de bandas, pronoto y chasis, con longitud de arco. |
| [v0.4.0](https://github.com/sarajulianac/cigarra-kit/releases/tag/v0.4.0) | Alas procedurales con la regla de Sara, hombro articulado y mesonoto. |
| [**v1.0.0**](https://github.com/sarajulianac/cigarra-kit/releases/tag/v1.0.0) | **Entrega final**: anillos cónicos desarrollables, pestañas de flecha, textura holográfica, base filtrada, cabeza reforzada, render, video y manual. |

La versión por capas (v0.1–v0.2) funcionaba, pero la cigarra quedaba plana. Después de hablarlo con el
profesor, el proyecto cambió de enfoque: medir distancias sobre curvas para desdoblar piezas arqueadas y
recuperar el volumen.

## Estructura

```
cigarra-kit/
├─ cigarra/      v0.1–v0.2: entrada, mapa de alturas, curvas de nivel, árbol de armado, SVG
├─ pruebas/      pruebas automáticas de cigarra/
├─ desarrollo/   cuerpo: secciones cónicas, desdoblado, pestañas de flecha, textura,
│                contorno y ranuras de la base, hojas de impresión UV, revisión de choques
├─ mecanismo/    alas (regla de venas, alas procedurales, grafo de la foto, encaje),
│  │             refuerzo de la cabeza
│  └─ mesonoto/  espalda en dos piezas con costura de flechas
├─ blender/      ensamble, materiales, render, video y dibujos de línea del manual
├─ datos/        archivos intermedios (JSON, PKL) que los scripts leen y escriben en cadena
├─ salida/       SVG y PDF de las versiones anteriores
├─ legado/       scripts de las primeras exploraciones
└─ docs/         CODIGO_Y_CONCEPTOS.md, LEEME_produccion.txt, imágenes
```

## Pipeline final, paso a paso

1. **Secciones** (`desarrollo/secciones_v3.py`): cada anillo se rehace como un cono de secciones
   elípticas semejantes, con el vértice en el plano de la base. Es una superficie desarrollable, y los
   anillos quedan anidados con 0,6 mm de holgura.
2. **Desdoblado** (`desarrollo/cartulina_v3.py`, `plantillas_cigarra.py`): cada tira entre dos
   generatrices se aplana triángulo por triángulo, conservando las distancias. Cada tira se alinea con la
   anterior con Kabsch (SVD).
3. **Pestañas y ranuras** (`cartulina_v3.py`, `chasis_v4.py`): cada pieza termina en pestañas de flecha
   que atraviesan los 3 mm de acrílico y se abren por debajo.
4. **Textura** (`textura_cartulinas.py`, `hojas_*_v3.py`, `uv_vector*.py`): una textura sólida 3D se
   evalúa pixel por pixel sobre la pieza plana y se trama con una matriz de Bayer. El mismo PNG es la
   plantilla de impresión y el mapa UV del render.
5. **Base** (`contorno_chasis_v4.py`, `chasis_v4.py`): el contorno sigue la huella de todas las piezas,
   filtrado como señal. Revisa que el acrílico entre cortes nunca baje de 2,5 mm.
6. **Espalda** (`mecanismo/mesonoto/`): dos piezas unidas por una solapa con 4 flechas de costura.
7. **Alas** (`mecanismo/`): las venas salen de la regla recursiva `bifurcar()` con tropismo, y la red de
   una foto de referencia se convierte en grafo.
8. **Cabeza** (`mecanismo/cabeza_refuerzo_ojos.py`): refuerzo interior alrededor de los ojos, calculado
   lanzando rayos contra la superficie exterior.
9. **Revisión** (`desarrollo/revisar_v3.py`): desarrollabilidad, pies dentro de la base y choques con
   las piezas 3D.
10. **Blender** (`blender/`): ensamble, materiales, render, animaciones para el video y dibujos de línea
    para el manual de armado.

## Cómo ejecutarlo

El repositorio va dentro de la carpeta del proyecto, junto al `.blend`, los STL y las texturas, que no se
versionan:

```
Proyecto Final/
├─ Render_Cigarra.blend, Piezas_Impresion_3D.blend, ...
├─ produccion_final/   STL, SVG y PDF (también en el release v1.0.0)
├─ texturas_cartulina/
└─ cigarra-kit/        este repositorio
```

- **Scripts de geometría** (`desarrollo/`, `mecanismo/`): Python 3 con `numpy`, `scipy`, `shapely`,
  `trimesh`, `scikit-image` y `reportlab`. Leen y escriben sus intermedios en `datos/`, y buscan los
  archivos del proyecto en la carpeta que contiene al repositorio. Las dos rutas se pueden cambiar con las
  variables `CIGARRA_DATOS` y `CIGARRA_PROYECTO`.

  ```bash
  python3 desarrollo/contorno_chasis_v4.py     # contorno de la base
  python3 desarrollo/chasis_v4.py              # ranuras, SVG de corte láser y malla
  python3 desarrollo/revisar_v3.py             # choques y holguras
  ```

- **Scripts de Blender** (`blender/`, `desarrollo/textura_cartulinas.py`,
  `desarrollo/plantillas_cigarra.py`): con **Blender 5.2** y el `.blend` del proyecto.

  ```bash
  /Applications/Blender.app/Contents/MacOS/Blender -b Render_Cigarra.blend --python cigarra-kit/blender/render_v3.py
  ```

- **Versión por capas**: ver [`correr_en_blender.py`](correr_en_blender.py).

## Archivos de producción

Los STL, los SVG de corte láser y los PDF de impresión UV están en el release
[**v1.0.0**](https://github.com/sarajulianac/cigarra-kit/releases/tag/v1.0.0), como
`cigarra_produccion_v1.0.0.zip`. Las instrucciones de impresión 3D y la tornillería están en
[`docs/LEEME_produccion.txt`](docs/LEEME_produccion.txt).

## Cómo se hizo

Desarrollado en Blender y Python con apoyo de Claude (Anthropic) como asistente de programación. Las
partes conceptuales las escribió Sara con guía paso a paso, para poder explicarlas y defenderlas: el árbol
de armado (`cigarra/armado.py`), la función `longitud_arco` (`desarrollo/plantillas_cigarra.py`) y la
regla de venas `bifurcar()` (`mecanismo/mis_reglas.py`).

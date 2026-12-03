# Código y conceptos de CVI en la Cigarra

Este documento explica **qué concepto del curso resolvió cada problema del proyecto** y **dónde está en el
código**. Las referencias de capítulo son de Shirley & Marschner, *Fundamentals of Computer Graphics*
(5.ª ed.).

| # | Concepto | Problema que resolvió | Código |
|---|---|---|---|
| 1 | Curvas: longitud de arco | Cuánto mide en plano cada pieza curva | `desarrollo/plantillas_cigarra.py` · `longitud_arco` |
| 1b | Superficies desarrollables y desdoblado | Aplanar los anillos sin estirarlos | `desarrollo/secciones_v3.py`, `cartulina_v3.py` |
| 2 | Texturing: textura sólida, baricéntricas, tramado | El patrón holográfico impreso y el del render | `desarrollo/textura_cartulinas.py` |
| 3 | Modelado procedural (gramática recursiva) | Las venas de las alas | `mecanismo/mis_reglas.py`, `alas_procedurales.py` |
| 4 | Ray tracing: intersección rayo-triángulo | El borde roto de los ojos de la cabeza | `mecanismo/cabeza_refuerzo_ojos.py` |
| 5 | Procesamiento de señales: filtros y convolución | La forma de la base de acrílico | `desarrollo/contorno_chasis_v4.py` |

---

## 1. Longitud de arco (Curvas, cap. 15)

**Problema.** El cuerpo de la cigarra es curvo, pero el material holográfico viene en láminas planas.
Para que cada anillo encaje, la pieza plana tiene que medir exactamente lo que mide la curva en 3D.

**Concepto.** La longitud de una curva no es la distancia recta entre sus extremos:

```
s(t) = ∫₀ᵗ ‖p′(τ)‖ dτ  ≈  Σ ‖pᵢ₊₁ − pᵢ‖
```

Se parte la curva en N pedazos, se mide cada segmento (Pitágoras) y se suma; con más pedazos, más exacto.
Fue una de las preguntas del segundo parcial. Detalle importante: **t no es distancia**. Para repartir
cosas a distancias iguales sobre una curva hay que medir con s, no con t.

**Código** (escrito por Sara, `plantillas_cigarra.py`):

```python
def longitud_arco(puntos):
    total = 0
    for i in range(len(puntos) - 1):
        a = puntos[i]
        b = puntos[i + 1]
        d = (b - a).length
        total = total + d
    return total
```

La misma idea se usa en las alas (`alas_procedurales.py`): `punto_en_arco(puntos, s)` devuelve el punto
que está a distancia `s` sobre la curva. `coordenadas_ala()` arma la parametrización `P(u, v)` del ala
interpolando entre el borde de la costa y el borde de fuga, **ambos reparametrizados por longitud de
arco**, para que `u` sea una fracción real del largo del ala.

## 1b. Del 3D al plano: superficies desarrollables

**Problema.** Saber cuánto mide una curva no basta. Una lámina no se puede doblar en dos direcciones sin
arrugarse, así que la superficie tiene que poder aplanarse sin estirarse.

**Concepto.** Las superficies **regladas desarrollables** (cilindros, conos) tienen curvatura gaussiana
cero: se aplanan conservando todas las distancias. En `secciones_v3.py` cada anillo se rehace como un cono
de secciones elípticas semejantes, con el vértice en el plano de la base. Los anillos quedan anidados como
tejas, con 0,6 mm de holgura entre uno y otro.

**Desdoblado** (`cartulina_v3.py`). Entre dos generatrices vecinas, la superficie es una tira de
triángulos. Cada vértice nuevo se ubica en el plano conociendo su distancia a dos vértices ya ubicados:
es la intersección de dos círculos, la "triangulación con compás".

```python
def tercer(a, b, da, db, lado):
    L = np.linalg.norm(b - a); x = (da**2 - db**2 + L**2) / (2 * L)
    h = np.sqrt(max(da**2 - x**2, 0))
    u = (b - a) / L; n = np.array([-u[1], u[0]])
    return a + u * x + lado * n * h
```

Cada tira se aplana sola y después se pega a la anterior por la generatriz que comparten. La rotación que
mejor las superpone se calcula con **Kabsch** (SVD de la matriz de covarianza), que es álgebra lineal del
cap. 6:

```python
def _alinear(src, dst):
    cs, cd = src.mean(0), dst.mean(0); H = (src - cs).T @ (dst - cd)
    U, _, Vt = np.linalg.svd(H); R = (U @ Vt).T
    if np.linalg.det(R) < 0: Vt[-1] *= -1; R = (U @ Vt).T     # sin espejo
    return lambda X: (X - cs) @ R.T + cd
```

`desplegar()` devuelve además el error máximo de distancias entre el plano y el 3D. Este paso resolvió un
error de 39 mm que aparecía al elegir mal el lado de cada triángulo.

**Para volver del plano al 3D** (la pieza doblada que se ve en Blender), cada punto plano se ubica con
bilineal inversa dentro de su cuadrilátero y se interpola con **Catmull-Rom** entre generatrices, para que
la pieza no se vea facetada.

## 2. La textura de los anillos (Texturing, cap. 11)

**Problema.** El patrón impreso tenía que verse continuo sobre el cuerpo armado, aunque cada pieza se
imprime plana y por separado. Y el render tenía que mostrar exactamente lo que se iba a imprimir.

**Concepto.** En vez de dibujar la textura en el papel, se diseñó **sobre la superficie 3D** como una
**textura sólida**: una función de la posición en el espacio, no de (u, v).

**Código** (`textura_cartulinas.py`):

1. **Rasterizar la pieza plana**: `rasterizar()` recorre cada triángulo plano y, para cada pixel, calcula
   sus **coordenadas baricéntricas** (λ₀, λ₁, λ₂). Con ellas obtiene el punto 3D que le corresponde en el
   cuerpo: `P = λ₀A + λ₁B + λ₂C`.
2. **Textura sólida**: `ruido()` es ruido de valor 3D con interpolación suave, y `fbm()` suma varias octavas
   (ruido fractal). `textura()` combina el ruido con la posición: es simétrica respecto a la línea media
   (usa |y|) y tiene zonas oscuras en las uniones de los anillos.
3. **Tramado ordenado**: `salida()` muestrea el campo en celdas de 1,5 mm del papel y lo cuantiza a 1 bit
   con una **matriz de Bayer 4×4**. La densidad de pixeles representa el tono, como en una imagen
   semitonada; es cuantización, el mismo problema de muestreo del cap. 10.

   ```python
   BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
   celdas = F > BAYER[i % 4, j % 4]          # True = holográfico
   ```

4. **Una sola imagen para todo**: el PNG está a escala real (12 px/mm). Sirve como plantilla de impresión
   UV y como **mapa UV** del modelo en Blender, así que el render y la pieza real coinciden pixel a pixel.

| Máscara de 1 bit | Color para el render | En la cigarra |
|:---:|:---:|:---:|
| <img src="img/textura_mascara.png" width="200" alt="Máscara del cuello"> | <img src="img/textura_color.png" width="200" alt="Textura de color"> | <img src="img/render_holografico.jpg" width="280" alt="Render de los anillos"> |

La impresión UV usa capas separadas (`desarrollo/uv_vector.py`, `uv_vector_corte.py`): tinta blanca, color menta y
la línea de corte en vectores. Ahí entran raster frente a vector, y canales como máscaras (cap. 3).

## 3. Alas procedurales (modelado procedural)

**Problema.** Dibujar a mano cientos de venas no escala ni se puede ajustar. El profesor recomendó
generarlas con una regla.

**Concepto.** Una **gramática recursiva** estilo L-system: cada vena es una "tortuga" que avanza y, al
terminar, se divide en dos hijas que siguen la misma regla con parámetros más pequeños.

**Código** (escrito por Sara, `mis_reglas.py`):

```python
def bifurcar(u, v, v_destino, largo, abertura, generaciones, T=0.1, pasos=10):
    tramos = []
    du = largo / pasos
    pendiente = (v_destino - v) / largo
    uu, vv = u, v
    for i in range(pasos):
        pendiente = pendiente - T * pendiente    # tropismo: se endereza hacia la punta
        u_sig = uu + du
        v_sig = vv + (pendiente * du)
        tramos.append((uu, vv, u_sig, v_sig))
        uu, vv = u_sig, v_sig
    if generaciones == 0:
        return tramos
    tramos += bifurcar(uu, vv, vv - abertura / 2, largo * 0.4, abertura * 0.5, generaciones - 1, T, pasos)
    tramos += bifurcar(uu, vv, vv + abertura / 2, largo * 0.4, abertura * 0.5, generaciones - 1, T, pasos)
    return tramos
```

- **Coordenadas del ala**: la regla trabaja en (u, v), con u a lo largo y v de través. `alas_procedurales.py`
  las lleva a milímetros con `P(u, v)`, la parametrización por longitud de arco de la sección 1.
- **Tropismo**: en cada paso la pendiente se reduce un poco, así que las venas se enderezan hacia la punta
  como en una cigarra real.
- **De la foto al grafo** (`grafo.py`): la foto de referencia se filtra (top-hat), se binariza y se
  **esqueletiza**. Los pixeles con un vecino son puntas y los que tienen tres o más son cruces; cada grupo se
  junta en un nodo y los caminos entre nodos son las aristas. Con ese **grafo** se midieron la silueta y las
  venas principales, y la regla completa el resto.
- **Contorno suave**: `catmull_rom_cerrada()` (cap. 15) convierte los puntos de control del contorno en una
  curva que pasa por todos ellos.

## 4. Ray tracing para reforzar la cabeza (cap. 4)

**Problema.** En la primera impresión, el borde de los huecos de los ojos se rompió: medía 0,4–0,8 mm.
Había que engrosarlo por dentro sin cambiar la forma exterior.

**Concepto.** **Intersección rayo-triángulo.** Igual que una cámara ortográfica de ray tracing, pero en
vez de color cada rayo guarda dónde golpea la superficie.

**Código** (`cabeza_refuerzo_ojos.py`):

```python
# un rayo por columna (x, z), lanzado desde afuera hacia la cabeza
o = np.c_[gx.ravel(), np.full(gx.size, 90.0 * sg), gz.ravel()]
loc, ir, _ = h.ray.intersects_location(o, np.tile([0, -sg, 0], (len(o), 1)), multiple_hits=False)
ysur[ir] = loc[:, 1] * sg              # mapa de alturas de la superficie exterior real
```

1. Los impactos forman un **mapa de alturas** `y_s(x, z)` de la superficie exterior.
2. Con él se define una **función de distancia con signo** del anillo: dentro de la cáscara, entre 2,8 mm
   bajo la superficie, y entre los radios 11,2 y 14,2 mm alrededor del ojo.
3. **Marching cubes** (modelado implícito, cap. 21) extrae la malla de esa función.

Resultado: la cabeza es idéntica por fuera y el anillo interior le da 3 mm de material. Se verificó que los
ojos siguen encajando sin chocar.

## 5. La base como señal filtrada (procesamiento de señales, cap. 10)

**Problema.** La base de acrílico debía seguir la forma de la cigarra, cubrir todas las ranuras y no tener
quiebres raros. Un borde que solo une las piezas queda dentado.

**Concepto.** Tratar el ancho de la base a lo largo del cuerpo como una **señal 1D** `W(x)` y filtrarla.

**Código** (`contorno_chasis_v4.py`):

```python
def suave(win, sig):
    W1 = np.maximum(gaussian_filter1d(maximum_filter1d(Wd, int(win / paso)), sig / paso), Wd)
    return np.maximum(gaussian_filter1d(maximum_filter1d(W1, int(win / 2 / paso)), sig / 2 / paso), Wd)
```

1. `Wd(x)`: el ancho de la huella de todas las piezas, muestreado cada 0,25 mm.
2. **Filtro de máximo**: la base nunca queda más angosta que una ranura cercana.
3. **Filtro gaussiano**: una convolución que suaviza el borde.
4. `np.maximum(…, Wd)`: garantiza que el resultado nunca quede por debajo de la huella.
5. Se mezcla un suavizado fuerte en el cuerpo con uno casi exacto en las puntas.

`chasis_v4.py` coloca después las 26 ranuras de pestaña, los 6 pasadores y los 2 colgadores. Verifica que el
acrílico entre cortes nunca baje de 2,5 mm.

---

## Otros conceptos del curso en el proyecto

| Concepto | Dónde |
|---|---|
| Transformaciones: rotación sobre un eje arbitrario (cap. 7) | Las alas giran sobre el eje inclinado del tornillo del hombro (`blender/video_clips.py`, `blender/manual_pasos.py`) |
| Viewing: cámara ortográfica y perspectiva (cap. 8) | Dibujos del manual con cámara ortográfica; render y video en perspectiva (`blender/manual_linea.py`, `blender/video_clips.py`) |
| Pipeline gráfico: rasterización (cap. 9) | Animaciones del video con EEVEE (`blender/video_clips.py`) |
| Siluetas: cambio de signo de N·V | Dibujos de línea del manual con Freestyle (`blender/manual_linea.py`, `blender/piezas_linea.py`) |
| Normales y orientación de caras (producto cruz) | `blender/cartulinas_en_piezas.py` orienta todas las caras en sentido antihorario |
| Mapa de alturas por ray casting, *marching squares*, Douglas–Peucker (v1) | `cigarra/vista.py`, `cigarra/curvas_nivel.py` |
| Estructuras de datos: árbol de armado y recorrido BFS (v1) | `cigarra/armado.py`, escrito por Sara |

## Verificación antes de fabricar

Antes de enviar a producción, `revisar_v3.py` y los scripts del chasis comprobaron:

- 0 choques entre pestañas y base en las 11 láminas.
- Anillos anidados con al menos 0,6 mm de holgura; 1 mm entre el cuello y la espalda.
- Ninguna lámina a menos de 1,5 mm de una pieza 3D.
- La tinta siempre dentro de las piezas.
- Las alas giran sin chocar hasta 105° (anterior) y 65° (posterior).

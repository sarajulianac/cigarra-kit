# mis_reglas.py — la regla de bifurcación de las venas
#
# Trabajamos en las coordenadas del ala:
#   u = a lo largo del ala   (0 = base, 1 = ápice)
#   v = de través            (0 = costa, 1 = borde de fuga)
#
# Un TRAMO de vena es una tupla (u0, v0, u1, v1): sale de (u0, v0) y llega a (u1, v1).
# alas_procedurales.py llama a bifurcar() una vez por cada vena del abanico y dibuja
# todos los tramos que le devuelvas (con curva suave y grosor según la altura).


def bifurcar(u, v, v_destino, largo, abertura, generaciones, T=0.1, pasos=10):
    """Una vena que nace en (u, v) y avanza 'largo' en 'pasos' trocitos.
    En cada trocito se endereza un poco hacia la punta (TROPISMO, fuerza T).
    Si todavía le quedan generaciones, donde termina nacen DOS venas hijas.
    Devuelve la lista de todos los tramos: los suyos y los de sus hijas."""
    tramos = []

    # 1. La vena avanza en trocitos (cada vuelta = un tramo de color del dibujo)
    du = largo / pasos
    pendiente = (v_destino - v) / largo      # dirección inicial
    uu, vv = u, v                            # la tortuga (punto morado)

    for i in range(pasos):
        pendiente = pendiente - T * pendiente    # tropismo: se endereza un poco
        u_sig = uu + du                          # avanza du hacia la punta
        v_sig = vv + (pendiente * du)            # y sube dv = pendiente × du
        tramos.append((uu, vv, u_sig, v_sig))
        uu, vv = u_sig, v_sig                    # la tortuga se mueve

    # 2. Si generaciones es 0, la vena termina aquí
    if generaciones == 0:
        return tramos

    # 3. Nacen dos hijas DONDE TERMINÓ LA TORTUGA (uu, vv), más cortas y menos abiertas,
    #    y heredan la misma regla (T y pasos)
    tramos += bifurcar(uu, vv, vv - abertura / 2,        # hija izquierda
                       largo * 0.4, abertura * 0.5, generaciones - 1, T, pasos)
    tramos += bifurcar(uu, vv, vv + abertura / 2,        # hija derecha
                       largo * 0.4, abertura * 0.5, generaciones - 1, T, pasos)

    return tramos


if __name__ == "__main__":
    # Prueba: una vena que se divide una vez. Sin tropismo y en 1 paso = la versión vieja (3 tramos)
    print(len(bifurcar(0.0, 0.5, 0.5, 0.4, 0.2, 1, T=0.0, pasos=1)), "tramos sin tropismo")
    # Con tropismo y 10 pasos: 3 venas × 10 trocitos
    print(len(bifurcar(0.0, 0.5, 0.5, 0.4, 0.2, 1, T=0.1, pasos=10)), "tramos con tropismo")

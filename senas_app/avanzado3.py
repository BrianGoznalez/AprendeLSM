# -*- coding: utf-8 -*-
"""Avanzado 3: CONVERSACIONES en lengua de señas.

Isla "Avanzado 3" del nivel Avanzado. Cuatro etapas; cada etapa reúne varias conversaciones cortas (una persona te
habla y tú le contestas). En cada turno:
    - la otra persona "dice" su frase: en pantalla solo se ve en señas (GIFs) y el audio se puede reproducir (🔊);
    - tú respondes con GIFs: tocas las señas de tu respuesta en orden y pulsas «Comprobar».
Cada respuesta correcta suma progreso (barra de arriba); las falladas se repiten al final de la etapa. Al terminar
las 4 etapas se abre el Examen final (12 respuestas de conversaciones mezcladas; se aprueba con 15/20, o sea 9 de 12).
Progreso en Firebase (progreso_usuarios/{uid}): ava3_etapa (0-4), ava3_examen_mejor / ava3_examen_hecho /
ava3_examen_aprobado. Usa solo el vocabulario (GIFs) que ya existe en la colección `videos`.
"""
import math
import random
from .config import (
    COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_CASILLA, COLOR_CREMA, COLOR_TARJETA, COLOR_TEXTO_SECUNDARIO,
    COLOR_TEXTO_TITULO, D, E, GRIS, M, MSG_EXAMEN, PREGUNTAS_EXAMEN, ROJO, UMBRAL_MEDIO, USUARIO, VERDE, minimo,
)
from .base import (
    AVISO_SELECCIONA, aviso_corto, ayuda, barra_leccion, btn, clic, dim, fin, instruccion, lienzo, lim, pildora, rr,
    sena_t, tarjeta, txt, ventana,
)

# --- Conversaciones: (escena, (emoji, quién), [(lo que dice, sus señas, lo que contestas, tus señas), ...]) ---
ETAPAS_A3 = [
    ("Saludos", [
        ("Buenos días en casa", ("👩", "Mamá"), [
            ("Buenos días. ¿Cómo estás?", ["BUENOS DÍAS", "CÓMO ESTÁS"], "Buenos días, mamá. Gracias.",
             ["BUENOS DÍAS", "MAMÁ", "GRACIAS"]),
            ("De nada. Hoy es lunes.", ["DE NADA", "HOY", "LUNES"], "Hasta luego, mamá.", ["HASTA LUEGO", "MAMÁ"])]),
        ("La visita del abuelo", ("👴", "Abuelo"), [
            ("Hola. ¿Cómo estás?", ["HOLA", "CÓMO ESTÁS"], "Hola, abuelo. Gracias.", ["HOLA", "ABUELO", "GRACIAS"]),
            ("Buenas tardes. Hoy es domingo.", ["BUENAS TARDES", "HOY", "DOMINGO"], "Nos vemos, abuelo.",
             ["NOS VEMOS", "ABUELO"])]),
        ("Hora de dormir", ("👨", "Papá"), [
            ("Buenas noches. Hasta mañana.", ["BUENAS NOCHES", "HASTA MAÑANA"], "Buenas noches, papá.",
             ["BUENAS NOCHES", "PAPÁ"]),
            ("Cuídate. Nos vemos mañana.", ["CUÍDATE", "NOS VEMOS", "MAÑANA"], "Gracias, papá. Adiós.",
             ["GRACIAS", "PAPÁ", "ADIÓS"])]),
        ("Llega la hermana", ("👧", "Hermana"), [
            ("Bienvenido. Hola.", ["BIENVENIDO", "HOLA"], "Gracias, hermana.", ["GRACIAS", "HERMANA"]),
            ("¿Cómo estás?", ["CÓMO ESTÁS"], "Hola, hermana. Gracias.", ["HOLA", "HERMANA", "GRACIAS"])]),
    ]),
    ("Casa y favores", [
        ("Poniendo la mesa", ("👩", "Mamá"), [
            ("Por favor, silla roja.", ["POR FAVOR", "SILLA", "ROJO"], "Con permiso, mamá.", ["CON PERMISO", "MAMÁ"]),
            ("Gracias. Mesa azul, por favor.", ["GRACIAS", "MESA", "AZUL", "POR FAVOR"], "De nada, mamá.",
             ["DE NADA", "MAMÁ"])]),
        ("Arreglando la casa", ("👨", "Papá"), [
            ("Hola. Puerta verde, por favor.", ["HOLA", "PUERTA", "VERDE", "POR FAVOR"], "Perdón, papá.",
             ["PERDÓN", "PAPÁ"]),
            ("De nada. Ventana blanca.", ["DE NADA", "VENTANA", "BLANCO"], "Gracias, papá.", ["GRACIAS", "PAPÁ"])]),
        ("En el cuarto", ("👵", "Abuela"), [
            ("Cama blanca, por favor.", ["CAMA", "BLANCO", "POR FAVOR"], "Con permiso, abuela.",
             ["CON PERMISO", "ABUELA"]),
            ("Gracias. Hasta luego.", ["GRACIAS", "HASTA LUEGO"], "De nada, abuela. Hasta luego.",
             ["DE NADA", "ABUELA", "HASTA LUEGO"])]),
        ("Ordenando con mi hermano", ("👦", "Hermano"), [
            ("Disculpa. Silla negra.", ["DISCULPA", "SILLA", "NEGRO"], "Perdón, hermano.", ["PERDÓN", "HERMANO"]),
            ("De nada. Puerta amarilla.", ["DE NADA", "PUERTA", "AMARILLO"], "Con permiso, hermano.",
             ["CON PERMISO", "HERMANO"])]),
    ]),
    ("Comida", [
        ("El desayuno", ("👩", "Mamá"), [
            ("Buenos días. Huevo y pan.", ["BUENOS DÍAS", "HUEVO", "PAN"], "Gracias, mamá. Leche, por favor.",
             ["GRACIAS", "MAMÁ", "LECHE", "POR FAVOR"]),
            ("De nada. Fruta también.", ["DE NADA", "FRUTA"], "Gracias, mamá.", ["GRACIAS", "MAMÁ"])]),
        ("Con la abuela", ("👵", "Abuela"), [
            ("Hola. Tortilla y agua.", ["HOLA", "TORTILLA", "AGUA"], "Gracias, abuela. Fruta, por favor.",
             ["GRACIAS", "ABUELA", "FRUTA", "POR FAVOR"]),
            ("De nada. Hoy, fruta.", ["DE NADA", "HOY", "FRUTA"], "Gracias, abuela. Adiós.",
             ["GRACIAS", "ABUELA", "ADIÓS"])]),
        ("La comida", ("👧", "Hermana"), [
            ("Buenas tardes. Pan, agua.", ["BUENAS TARDES", "PAN", "AGUA"], "Buenas tardes, hermana. Gracias.",
             ["BUENAS TARDES", "HERMANA", "GRACIAS"]),
            ("De nada. Leche, huevo.", ["DE NADA", "LECHE", "HUEVO"], "Con permiso, hermana.",
             ["CON PERMISO", "HERMANA"])]),
        ("La cena", ("👨", "Papá"), [
            ("Buenas noches. Tortilla, huevo.", ["BUENAS NOCHES", "TORTILLA", "HUEVO"],
             "Gracias, papá. Agua, por favor.", ["GRACIAS", "PAPÁ", "AGUA", "POR FAVOR"]),
            ("De nada. Buenas noches.", ["DE NADA", "BUENAS NOCHES"], "Buenas noches, papá.",
             ["BUENAS NOCHES", "PAPÁ"])]),
    ]),
    ("Días y despedidas", [
        ("Planes de la semana", ("👩", "Mamá"), [
            ("Hoy es lunes. Mañana, martes.", ["HOY", "LUNES", "MAÑANA", "MARTES"], "Gracias, mamá. Nos vemos mañana.",
             ["GRACIAS", "MAMÁ", "NOS VEMOS", "MAÑANA"]),
            ("Cuídate. Hasta luego.", ["CUÍDATE", "HASTA LUEGO"], "Adiós, mamá.", ["ADIÓS", "MAMÁ"])]),
        ("Una visita larga", ("👴", "Abuelo"), [
            ("Ayer, sábado. Hoy, domingo.", ["AYER", "SÁBADO", "HOY", "DOMINGO"], "Hola, abuelo. Hasta mañana.",
             ["HOLA", "ABUELO", "HASTA MAÑANA"]),
            ("Buen viaje. Cuídate.", ["BUEN VIAJE", "CUÍDATE"], "Gracias, abuelo. Adiós.",
             ["GRACIAS", "ABUELO", "ADIÓS"])]),
        ("Después de clases", ("👦", "Hermano"), [
            ("Hoy, jueves. Después, viernes.", ["HOY", "JUEVES", "DESPUÉS", "VIERNES"], "Nos vemos, hermano.",
             ["NOS VEMOS", "HERMANO"]),
            ("Hasta mañana. Cuídate.", ["HASTA MAÑANA", "CUÍDATE"], "Hasta mañana, hermano.",
             ["HASTA MAÑANA", "HERMANO"])]),
        ("Un viaje", ("👨", "Papá"), [
            ("Buen viaje. Hasta luego.", ["BUEN VIAJE", "HASTA LUEGO"], "Gracias, papá. Adiós.",
             ["GRACIAS", "PAPÁ", "ADIÓS"]),
            ("Nos vemos el sábado.", ["NOS VEMOS", "SÁBADO"], "Hasta luego, papá.", ["HASTA LUEGO", "PAPÁ"])]),
    ]),
]
N_ETAPAS_A3 = len(ETAPAS_A3)                     # 4
CONV_POR_ETAPA = 3                               # conversaciones que se juegan en cada etapa (de las 4 de la etapa)
PREGUNTAS_EXAMEN_A3 = 12                         # 6 conversaciones de 2 turnos
NOMBRES_A3 = ["Conversaciones", "Examen final"]  # un punto del menú lateral por sección
AYUDA_A3 = ("Toca 🔊 las veces que quieras (🐢 la dice más despacio). Cada recuadro con GIF es una palabra: contesta "
            "tocando tus señas en orden y pulsa «Comprobar». «Por favor», «de nada» o «cómo estás» son una sola seña.")
V3 = {}                                          # estado de la etapa / examen de Avanzado 3 que se está jugando
D["ava3"] = {"etapa": 0, "examen": {"mejor": 0, "hecho": False}}
AVA3_REQUIERE_AVA2 = True                        # <- True: Avanzado 3 se abre al aprobar el examen final de Avanzado 2
VOCAB_A3 = sorted({s for _, convs in ETAPAS_A3 for _, _, ex in convs for t in ex for s in t[1] + t[3]})


def kw(p):
    return f"w:{p}"


def _entero(x):
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def armar_avanzado3(datos):
    a = D["ava3"]
    a["etapa"] = max(0, min(N_ETAPAS_A3, _entero(datos.get("ava3_etapa"))))
    a["examen"] = {"mejor": max(0, _entero(datos.get("ava3_examen_mejor"))), "hecho": bool(datos.get("ava3_examen_hecho"))}


def guardar_a3():
    guardar_perfil(ava3_etapa=D["ava3"]["etapa"])


# ---------------- Progreso y desbloqueo ----------------
def etapas_hechas3():
    return D["ava3"]["etapa"]


def ava3_completo():
    return etapas_hechas3() >= N_ETAPAS_A3


def ava3_perfecto():
    """¿Examen final de Avanzado 3 aprobado? (isla completada)"""
    return D["ava3"]["examen"]["mejor"] >= minimo(PREGUNTAS_EXAMEN_A3)


def es_examen_a3(k):
    return k == 1


def serie_libre_a3(k):
    return k == 0 or ava3_completo()


def pendiente_a3(k):
    return "las 4 etapas" if k else "Conversaciones"


def fracs_a3():
    return [etapas_hechas3() / N_ETAPAS_A3, 1.0 if ava3_perfecto() else 0.0]


def sub_nav_a3(k):
    if not serie_libre_a3(k):
        return "🔒 Bloqueado"
    if es_examen_a3(k):
        ex = D["ava3"]["examen"]
        return f"Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_A3}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_A3} respuestas"
    return f"{etapas_hechas3()}/{N_ETAPAS_A3} etapas"


def texto_progreso_a3(sec):
    if es_examen_a3(sec):
        ex = D["ava3"]["examen"]
        return f"🏆 Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_A3}" if ex["hecho"] else "🏆 Examen final"
    return f"💬 Etapa {min(etapas_hechas3() + 1, N_ETAPAS_A3)}/{N_ETAPAS_A3}"


# ---------------- Mapa de Avanzado 3 ----------------
def mapa_ava3():
    detener()
    cambiar_mundo("ava3")
    E["actual"] = mapa_ava3
    lim()
    W, H = dim()
    construir = M.pop("construir", False)
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(mapa_ava3)))
    pildora(W - 250, 34, texto_progreso_a3(M["sec"]), 220)
    antes = set(lienzo.find_all())
    serie_a3(construir and M["sec"] == 0)
    for it in set(lienzo.find_all()) - antes:
        lienzo.addtag_withtag("desliz", it)
    seccion(1, lambda: serie_examen_a3(construir and M["sec"] == 1))
    lienzo.move("desliz", 0, -M["sec"] * H)
    navegacion(W, H)
    volver_islas()
    fin()


def serie_a3(anim=False):
    W, H = dim()
    cx = W / 2
    p = etapas_hechas3()
    txt(cx, 58, "Avanzado 3", 34, sombra=True)
    txt(cx, 100, "Conversaciones en señas", 15, COLOR_CREMA)
    barra_progreso(cx, p / N_ETAPAS_A3, "b0", sid(0))
    nodos = []
    for e, (nombre, _) in enumerate(ETAPAS_A3):
        libre = e <= p
        col, sim = (COLOR_TARJETA, "✓") if p > e else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
        nodos.append({"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": e == p,
                      "t1": f"Etapa {e + 1}", "t2": nombre,
                      "cmd": (lambda e=e: transicion(lambda: iniciar_a3(e))) if libre else None})
    camino(nodos, sid(0), anim)


def serie_examen_a3(anim=False):
    W, H = dim()
    cx = W / 2
    ex, libre = D["ava3"]["examen"], serie_libre_a3(1)
    txt(cx, 58, "Avanzado 3", 34, sombra=True)
    txt(cx, 100, "Examen final", 15, COLOR_CREMA)
    barra_progreso(cx, min(1.0, ex["mejor"] / PREGUNTAS_EXAMEN_A3), "b1", sid(1))
    perfecto = ex["hecho"] and ava3_perfecto()
    col, sim = (COLOR_TARJETA, "🏆") if perfecto else ((COLOR_BOTON, "🏆") if libre else (GRIS, "🔒"))
    t2 = f"Mejor puntaje: {ex['mejor']}/{PREGUNTAS_EXAMEN_A3}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_A3} respuestas"
    camino([{"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": libre and not perfecto,
             "t1": "Examen final", "t2": t2, "cmd": (lambda: transicion(iniciar_examen_a3)) if libre else None}],
           sid(1), anim)


# ---------------- Turnos (cada turno = lo que dice el otro + tu respuesta) ----------------
def turno(conv, i, et, repetido=False):
    escena, (emoji, quien), turnos = conv
    dice, ds, resp, rs = turnos[i]
    pool = [w for w in VOCAB_A3 if w not in rs]
    o = rs + random.sample(pool, min(len(pool), 4 if len(rs) <= 3 else 3))
    random.shuffle(o)
    return {"escena": escena, "emoji": emoji, "quien": quien, "dice": dice, "ds": ds, "resp": resp, "rs": rs, "o": o,
            "et": et, "n": i + 1, "de": len(turnos)}


def turnos_de(convs, et):
    return [turno(c, i, et) for c in convs for i in range(len(c[2]))]


# ---------------- Etapas ----------------
def iniciar_a3(e=None):
    """Entra a la etapa e (0-3) de las conversaciones; sin 'e' entra a la que falta."""
    p = etapas_hechas3()
    e = min(p, N_ETAPAS_A3 - 1) if e is None else min(e, p, N_ETAPAS_A3 - 1)
    M["sec"] = 0
    V3.clear()
    V3.update(modo="leccion", etapa=e, repaso=e < p)
    preparar_etapa_a3()
    ejercicio_a3()


def preparar_etapa_a3():
    e = V3["etapa"]
    convs = random.sample(ETAPAS_A3[e][1], CONV_POR_ETAPA)
    cola = turnos_de(convs, e)
    V3.update(ok=0, resp=None, sel=[], n=len(cola), cola=cola, sonado=None)


def progreso_a3():
    if V3["modo"] == "examen":
        return (V3["n"] - len(V3["cola"]) + (1 if V3["resp"] else 0)) / V3["n"]
    return (V3["etapa"] + min(1.0, V3["ok"] / V3["n"])) / N_ETAPAS_A3


# ---------------- Pantalla de un turno ----------------
def escuchar(lento=False):
    if V3.get("cola") and not hablar(V3["cola"][0]["dice"], lento):
        aviso_corto("🔇 No se pudo cargar la voz en español (revisa tu internet): mira las señas para entender", 640)


def ejercicio_a3():
    E["actual"] = ejercicio_a3
    lim()
    W, H = dim()
    cx = W / 2
    ex = V3["modo"] == "examen"
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_ava3))
    barra_leccion(progreso_a3())
    cw = min(900, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    q, r = V3["cola"][0], V3["resp"]
    if ex:
        txt(cx, 97, f"Respuesta {V3['n'] - len(V3['cola']) + 1} de {V3['n']}   ·   {q['escena']}", 13,
            COLOR_TEXTO_SECUNDARIO)
    else:
        txt(cx, 97, f"{ETAPAS_A3[V3['etapa']][0]}  ·  Etapa {V3['etapa'] + 1} de {N_ETAPAS_A3}  ·  {q['escena']}", 13,
            COLOR_TEXTO_SECUNDARIO)
        ayuda(cx, cw, AYUDA_A3, [kw(w) for w in q["o"]])
    instruccion(cx, f"{q['emoji']} {q['quien']} te habla",
                "Mira sus señas (o escucha el audio 🔊) y contéstale con tus señas, en orden.")
    dibujar_turno(cx, cw, H, q, r)
    if r:
        retroalimentacion(r[0], "¡Correcto!" if r[0] else "Incorrecto. Esta era la respuesta", "Continuar",
                          continuar_a3)
    fin()
    if V3.get("sonado") is not q:                                   # el audio suena solo la primera vez que aparece
        V3["sonado"] = q
        tok = E["tok"]
        ventana.after(600, lambda: E["tok"] == tok and not V3["resp"] and escuchar())


def dibujar_turno(cx, cw, H, q, r):
    ds, rs, o, sel = q["ds"], q["rs"], q["o"], V3["sel"]
    cols = 4 if len(o) <= 8 else 5
    filas = -(-len(o) // cols)
    libre = cw - 300                                               # ancho para las señas; a la derecha queda la columna de botones
    s = int(max(50, min(96, (H - 440) / (2 + filas), (libre - 16) / cols - 12, libre / max(len(ds), len(rs)) - 12)))
    pw = cols * (s + 12) + 16
    borde_der = cx + max(pw, len(ds) * (s + 12)) / 2               # donde terminan las señas
    hueco = cx + cw / 2 - borde_der
    xb = borde_der + hueco / 2                                     # columna de botones: centrada en el hueco de la derecha
    bw = int(max(100, min(150, hueco - 24)))
    # --- lo que dice el otro: señas + audio ---
    y = 176
    txt(cx, y, f"{q['emoji']} {q['quien']} dice:", 14, COLOR_TEXTO_TITULO)
    ys = y + 24 + s / 2
    btn("🔊 Escuchar", lambda: escuchar(False), xb, ys - 24, ancho=bw, alto=36, tam=10)         # alineados con las primeras señas
    btn("🐢 Lento", lambda: escuchar(True), xb, ys + 24, ancho=bw, alto=36, tam=10, secundario=True)
    for j, w in enumerate(ds):
        sena_t(kw(w), cx + (j - (len(ds) - 1) / 2) * (s + 12), ys, s - 6, m=4)
    yh = ys + s / 2 + 22
    if r:
        txt(cx, yh, f"Dijo: «{q['dice']}»", 11, COLOR_TEXTO_SECUNDARIO, width=cw - 80, justify="center")
    else:
        txt(cx, yh, f"Tú quieres decir: «{q['resp']}»", 12, COLOR_CREMA, width=cw - 80, justify="center")
    # --- tu respuesta: casillas ---
    n = len(rs)
    y2 = yh + 20 + s / 2
    puestas = rs if (r and not r[0]) else [o[i] for i in sel]       # si falló, se muestran las correctas en verde
    for j in range(n):
        x = cx + (j - (n - 1) / 2) * (s + 12)
        if j < len(puestas):
            sena_t(kw(puestas[j]), x, y2, s - 6, tag=f"sl{j}", m=4, borde=VERDE if r else COLOR_BOTON, ancho=5 if r else 3)
            if not r:
                clic(f"sl{j}", lambda j=j: quitar_a3(j))
        else:
            rr(x - s / 2, y2 - s / 2, x + s / 2, y2 + s / 2, 14, fill=COLOR_CASILLA, outline=COLOR_BORDE_TARJETA, width=2,
               dash=(6, 4))
    # --- opciones ---
    y3 = y2 + s / 2 + 16
    ph = filas * (s + 12) + 10
    if not r:                                                        # alineados con las señas de abajo (las opciones)
        btn("Comprobar", comprobar_a3, xb, y3 + ph / 2 - 24, ancho=bw, alto=40, tam=11)
        btn("Borrar", quitar_ultima_a3, xb, y3 + ph / 2 + 24, ancho=bw, alto=36, tam=10, secundario=True)
    lienzo.create_image(cx, y3 + ph / 2, image=foto_tarjeta(pw, ph, 18), tags="pantalla")
    for k, w in enumerate(o):
        if k in sel and not r:                                       # las señas ya usadas dejan su lugar vacío
            continue
        gx = cx + ((k % cols) - (cols - 1) / 2) * (s + 12)
        gy = y3 + 5 + (s + 12) / 2 + (k // cols) * (s + 12)
        sena_t(kw(w), gx, gy, s - 6, tag=f"g{k}", m=3)
        if not r:
            clic(f"g{k}", lambda k=k: elegir_a3(k))


# ---------------- Responder / continuar ----------------
def anotar_a3(ok, q):
    if V3["modo"] == "examen":
        V3["pts"] += 1 if ok else 0
        tm = V3["tema"].setdefault(ETAPAS_A3[q["et"]][0], [0, 0])
        tm[0] += 1 if ok else 0
        tm[1] += 1
    elif ok:
        V3["ok"] += 1


def elegir_a3(k):
    if not V3["resp"] and len(V3["sel"]) < len(V3["cola"][0]["rs"]) and k not in V3["sel"]:
        V3["sel"].append(k)
        ejercicio_a3()


def quitar_a3(j):
    if not V3["resp"] and j < len(V3["sel"]):
        del V3["sel"][j]
        ejercicio_a3()


def quitar_ultima_a3():
    if not V3["resp"] and V3["sel"]:
        V3["sel"].pop()
        ejercicio_a3()


def comprobar_a3():
    if V3["resp"]:
        return
    q = V3["cola"][0]
    if len(V3["sel"]) < len(q["rs"]):
        aviso_corto(AVISO_SELECCIONA)
        return
    ok = [q["o"][i] for i in V3["sel"]] == q["rs"]
    V3["resp"] = (ok, None)
    anotar_a3(ok, q)
    ejercicio_a3()


def continuar_a3():
    detener()
    q = V3["cola"].pop(0)
    if V3["modo"] == "leccion" and not V3["resp"][0]:
        o = [w for w in q["o"]]
        random.shuffle(o)
        V3["cola"].append(dict(q, o=o))                           # lo fallado vuelve al final de la etapa
    V3.update(resp=None, sel=[])
    if V3["cola"]:
        nueva(ejercicio_a3)
    elif V3["modo"] == "examen":
        transicion(examen_a3_resultado)
    else:
        transicion(fin_etapa_a3)


def fin_etapa_a3():
    e = V3["etapa"]
    if not V3["repaso"]:
        D["ava3"]["etapa"] = max(D["ava3"]["etapa"], e + 1)
        guardar_a3()
    mapa_ava3()                                                   # siempre vuelve al mapa (ya estamos dentro de una transición)
    if V3["repaso"]:
        return
    if e < N_ETAPAS_A3 - 1:
        aviso_corto(f"🎉 ¡Etapa {e + 1} de {N_ETAPAS_A3} completada!")
    else:
        aviso_corto("🎉 ¡Terminaste las 4 etapas! 🔓 Ya puedes hacer el Examen final", 640)
        confeti()


# ---------------- Examen final de Avanzado 3 ----------------
def armar_examen_a3():
    """6 conversaciones de 2 turnos (12 respuestas): al menos una de cada etapa; cada conversación va en orden."""
    todas = [(et, c) for et, (_, convs) in enumerate(ETAPAS_A3) for c in convs]
    elegidas = [random.choice([t for t in todas if t[0] == et]) for et in range(N_ETAPAS_A3)]
    resto = [t for t in todas if t not in elegidas]
    elegidas += random.sample(resto, 6 - len(elegidas))
    random.shuffle(elegidas)
    return [turno(c, i, et) for et, c in elegidas for i in range(len(c[2]))]


def iniciar_examen_a3():
    if not serie_libre_a3(1):
        return
    M["sec"] = 1
    qs = armar_examen_a3()
    V3.clear()
    V3.update(modo="examen", cola=qs, n=len(qs), pts=0, resp=None, sel=[], tema={}, guardado=False, sonado=None)
    ejercicio_a3()


def examen_a3_resultado():
    E["actual"] = examen_a3_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = V3["n"], V3["pts"]
    if not V3.get("guardado"):                                # se guarda una sola vez por intento
        V3["guardado"] = True
        mejor = max(pts, D["ava3"]["examen"]["mejor"])
        D["ava3"]["examen"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(ava3_examen_mejor=mejor, ava3_examen_hecho=True, ava3_examen_aprobado=mejor >= minimo(n))
    mejor = D["ava3"]["examen"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in V3["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO, width=560, justify="center")
    if mejor > pts:
        txt(cx, cy + 90, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    if nivel == "perfecto":
        txt(cx, cy + 90, "🏝️ ¡Completaste Avanzado 3!", 12, COLOR_CREMA)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(islas_avanzado), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", lambda: transicion(mapa_ava3), cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa_ava3())), cx - 135, yb,
                ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_examen_a3), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .base import foto_tarjeta
from .datos import guardar_perfil
from .animaciones import barra_progreso, camino, confeti, nueva, retroalimentacion, transicion
from .navegacion import navegacion, seccion
from .numeros import cambiar_mundo, sid
from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
from .avanzado1 import volver_islas
from .islas import islas_avanzado
from .voz import detener, hablar

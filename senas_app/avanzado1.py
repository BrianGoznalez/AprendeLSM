# -*- coding: utf-8 -*-
"""Avanzado 1: relaciona las FRASES con las LETRAS y los NÚMEROS del nivel Principiante.

Isla "Avanzado 1" del nivel Avanzado. Dos secciones (cada una con 4 etapas) y un examen final:
    Letras y frases    1) Letra inicial     frase -> elige la seña de la letra con la que empieza
                       2) Frase y letra     seña de una letra -> elige la frase que empieza con ella
                       3) Deletrea          seña de una palabra -> forma la palabra con las señas de las letras
                       4) Reto de letras    mezcla de las tres anteriores
    Números y frases   1) Cuenta las señas  frase en señas (GIF) -> elige el número de señas que tiene
                       2) Frase y número    seña de un número -> elige la frase que tiene ese número de señas
                       3) Cuenta las letras seña de una palabra -> elige cuántas letras tiene (y repaso de contar señas)
                       4) Reto de números   mezcla de las tres anteriores
    Examen final       12 preguntas mezclando los 6 tipos
Progreso en Firebase (progreso_usuarios/{uid}): ava1_sec_1..2 (etapas terminadas, 0-4), ava1_examen_mejor /
ava1_examen_hecho / ava1_examen_aprobado. Las frases son las de Avanzado 2 (AVA_SECS en avanzado.py) y las señas de letras
y números son las del nivel Principiante.
"""
import math
import random
from .config import (
    COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_BOTON_HOVER, COLOR_CASILLA, COLOR_CREMA, COLOR_TARJETA,
    COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, D, E, GRIS, M, MSG_EXAMEN, ORDEN, PREGUNTAS_EXAMEN, ROJO,
    TODAS_PALABRAS, UMBRAL_MEDIO, USUARIO, VERDE, minimo, norm,
)
from .base import (
    AVISO_SELECCIONA, ayuda, instruccion, aviso_corto, barra_leccion, btn, clic, dim, fin, foto_tarjeta, lienzo, lim, pildora, rr,
    sena_t, tarjeta, txt,
)

ETAPAS_A1 = 4
A1_SECS = [
    {"nombre": "Letras y frases", "sub": "letra inicial y deletreo", "n": [4, 4, 3, 6],
     "etapas": [("Letra inicial", ["inicial"]), ("Frase y letra", ["frase_letra"]), ("Deletrea", ["deletrea"]),
                ("Reto de letras", ["inicial", "frase_letra", "deletrea"])]},
    {"nombre": "Números y frases", "sub": "cuenta de señas y de letras", "n": [4, 4, 4, 6],
     "etapas": [("Cuenta las señas", ["cuenta"]), ("Frase y número", ["frase_num"]),
                ("Cuenta las letras", ["letras_palabra", "cuenta"]),
                ("Reto de números", ["cuenta", "frase_num", "letras_palabra"])]},
]
TEMA_A1 = {"inicial": "Letra inicial", "frase_letra": "Frase y letra", "deletrea": "Deletrea",
           "cuenta": "Cuenta las señas", "frase_num": "Frase y número", "letras_palabra": "Cuenta las letras"}
AYUDA_A1 = {
    "inicial": "Solo importa la PRIMERA palabra de la frase y su primera letra (por ejemplo «Mamá» empieza con M). "
               "Ignora el resto de la frase.",
    "frase_letra": "Primero reconoce la letra que hace la mano. Luego mira solo la primera palabra de cada frase.",
    "deletrea": "Escribe la palabra sin acentos ni espacios. Si una letra se repite, verás esa misma seña dos veces "
                "entre las opciones. Con «Borrar» quitas la última.",
    "cuenta": "Cada recuadro con una seña cuenta UNA vez, aunque el texto lleve dos palabras (como «por favor» o "
              "«cómo estás»).",
    "frase_num": "Cuenta las señas de cada frase, no las palabras escritas: «por favor», «cómo estás» o «nos vemos» "
                 "son una sola seña.",
    "letras_palabra": "Deletrea la palabra en tu mente y cuenta las letras, sin acentos ni espacios: «MAMÁ» tiene 4.",
}
PREGUNTAS_EXAMEN_A1 = 12                  # 2 preguntas de cada uno de los 6 tipos
NOMBRES_A1 = [s["nombre"] for s in A1_SECS] + ["Examen final"]          # un punto del menú lateral por sección
V1 = {}                                   # estado de la etapa / examen de Avanzado 1 que se está jugando
D["ava1"] = {"sec": [0] * len(A1_SECS), "examen": {"mejor": 0, "hecho": False}}
AVA2_REQUIERE_AVA1 = True                 # <- True: Avanzado 2 se abre al aprobar el examen final de Avanzado 1


def kw(p):
    return f"w:{p}"


def _entero(x):
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def armar_avanzado1(datos):
    a = D["ava1"]
    a["sec"] = [max(0, min(ETAPAS_A1, _entero(datos.get(f"ava1_sec_{i + 1}")))) for i in range(len(A1_SECS))]
    a["examen"] = {"mejor": max(0, _entero(datos.get("ava1_examen_mejor"))), "hecho": bool(datos.get("ava1_examen_hecho"))}


def guardar_a1(i):
    guardar_perfil(**{f"ava1_sec_{i + 1}": D["ava1"]["sec"][i]})


# ---------------- Progreso y desbloqueo ----------------
def sec_hecha1(i):
    return D["ava1"]["sec"][i] >= ETAPAS_A1


def sec_libre1(i):
    return i == 0 or sec_hecha1(i - 1)


def secs_hechas1():
    return sum(sec_hecha1(i) for i in range(len(A1_SECS)))


def ava1_completo():
    return secs_hechas1() == len(A1_SECS)


def ava1_perfecto():
    """¿Examen final de Avanzado 1 aprobado? (isla completada)"""
    return D["ava1"]["examen"]["mejor"] >= minimo(PREGUNTAS_EXAMEN_A1)


def es_examen_a1(k):
    return k == len(A1_SECS)


def serie_libre_a1(k):
    return k == 0 or sec_hecha1(k - 1)


def pendiente_a1(k):
    if k <= len(A1_SECS):
        return A1_SECS[k - 1]["nombre"]
    return next((s["nombre"] for i, s in enumerate(A1_SECS) if not sec_hecha1(i)), "las secciones")


def fracs_a1():
    return [D["ava1"]["sec"][i] / ETAPAS_A1 for i in range(len(A1_SECS))]


def sub_nav_a1(k):
    if not serie_libre_a1(k):
        return "🔒 Bloqueado"
    if es_examen_a1(k):
        ex = D["ava1"]["examen"]
        return f"Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_A1}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_A1} preguntas"
    return f"{D['ava1']['sec'][k]}/{ETAPAS_A1} etapas"


def texto_progreso_a1(sec):
    if es_examen_a1(sec):
        ex = D["ava1"]["examen"]
        return f"🏆 Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_A1}" if ex["hecho"] else "🏆 Examen final"
    return f"🔤 {A1_SECS[sec]['nombre']} {D['ava1']['sec'][sec]}/{ETAPAS_A1}"


# ---------------- Mapa de Avanzado 1 ----------------
def mapa_ava1():
    cambiar_mundo("ava1")
    E["actual"] = mapa_ava1
    lim()
    W, H = dim()
    construir = M.pop("construir", False)
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(mapa_ava1)))
    pildora(W - 250, 34, texto_progreso_a1(M["sec"]), 220)
    antes = set(lienzo.find_all())
    serie_a1(0, construir and M["sec"] == 0)
    for it in set(lienzo.find_all()) - antes:
        lienzo.addtag_withtag("desliz", it)
    for k in range(1, len(A1_SECS)):
        seccion(k, lambda k=k: serie_a1(k, construir and M["sec"] == k))
    k = len(A1_SECS)
    seccion(k, lambda: serie_examen_a1(construir and M["sec"] == k))
    lienzo.move("desliz", 0, -M["sec"] * H)
    navegacion(W, H)
    volver_islas()
    fin()


def volver_islas():
    """Botón de abajo del mapa: vuelve a las islas del nivel Avanzado."""
    W, H = dim()
    btn("Volver", lambda: transicion(islas_avanzado), W / 2, H - 60, ancho=160, alto=40, secundario=True)


def serie_a1(i, anim=False):
    """Sección i del mapa: un nivel por cada una de sus 4 etapas."""
    W, H = dim()
    cx = W / 2
    s, p = A1_SECS[i], D["ava1"]["sec"][i]
    sec_ok = sec_libre1(i)
    txt(cx, 58, "Avanzado 1", 34, sombra=True)
    txt(cx, 100, f"{s['nombre']} · {s['sub']}", 15, COLOR_CREMA)
    barra_progreso(cx, p / ETAPAS_A1, f"b{i}", sid(i))
    nodos = []
    for e in range(ETAPAS_A1):
        libre = sec_ok and e <= p
        col, sim = (COLOR_TARJETA, "✓") if p > e else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
        nodos.append({"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": sec_ok and e == p,
                      "t1": f"Nivel {e + 1}", "t2": s["etapas"][e][0],
                      "cmd": (lambda e=e: transicion(lambda: iniciar_a1(i, e))) if libre else None})
    camino(nodos, sid(i), anim)


def serie_examen_a1(anim=False):
    W, H = dim()
    cx = W / 2
    k = len(A1_SECS)
    ex, libre = D["ava1"]["examen"], serie_libre_a1(k)
    txt(cx, 58, "Avanzado 1", 34, sombra=True)
    txt(cx, 100, "Examen final", 15, COLOR_CREMA)
    barra_progreso(cx, min(1.0, ex["mejor"] / PREGUNTAS_EXAMEN_A1), f"b{k}", sid(k))
    perfecto = ex["hecho"] and ava1_perfecto()
    col, sim = (COLOR_TARJETA, "🏆") if perfecto else ((COLOR_BOTON, "🏆") if libre else (GRIS, "🔒"))
    t2 = f"Mejor puntaje: {ex['mejor']}/{PREGUNTAS_EXAMEN_A1}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_A1} preguntas"
    camino([{"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": libre and not perfecto,
             "t1": "Examen final", "t2": t2, "cmd": (lambda: transicion(iniciar_examen_a1)) if libre else None}],
           sid(k), anim)


# ---------------- Preguntas ----------------
def frases1():
    from .avanzado import AVA_SECS
    return [(t, list(ws)) for s in AVA_SECS for t, ws in s["frases"]]


def letras_de(p):
    """'MAMÁ' -> ['M', 'A', 'M', 'A']: las letras que se deletrean (sin acentos ni espacios)."""
    return [c.upper() for c in norm(p)]


def palabras1():
    """Palabras de una sola seña de 3 a 6 letras (se pueden deletrear con las señas del abecedario)."""
    return [p for p in TODAS_PALABRAS if " " not in p and 3 <= len(letras_de(p)) <= 6
            and all(c in ORDEN for c in letras_de(p))]


def inicial_de(f):
    return norm(f[1][0])[0].upper()


def preg_a1(t):
    """Una pregunta de tipo t. 'c' = posición de la respuesta correcta en 'o' (opciones)."""
    fr = frases1()
    if t == "inicial":
        f = random.choice(fr)
        c = inicial_de(f)
        o = [c] + random.sample([l for l in ORDEN if l not in (c, "Ñ")], 3)
        random.shuffle(o)
        return {"t": t, "texto": f[0], "d": f[1], "o": o, "c": o.index(c), "s": 0}
    if t == "frase_letra":
        letra = random.choice(sorted({inicial_de(f) for f in fr}))
        ok = random.choice([f for f in fr if inicial_de(f) == letra])
        otras = [f for f in fr if inicial_de(f) != letra]
        d1 = random.choice(otras)
        d2 = random.choice([f for f in otras if inicial_de(f) != inicial_de(d1)])
        fs = [ok, d1, d2]
        random.shuffle(fs)
        return {"t": t, "l": letra, "o": [f[0] for f in fs], "c": fs.index(ok), "s": 0}
    if t == "deletrea":
        w = random.choice(palabras1())
        d = letras_de(w)
        o = d + random.sample([l for l in ORDEN if l not in d and l != "Ñ"], 10 - len(d))
        random.shuffle(o)
        return {"t": t, "w": w, "d": d, "o": o, "s": 0}
    if t == "cuenta":
        f = random.choice(fr)
        n = len(f[1])
        o = [n] + random.sample([x for x in range(2, 8) if x != n], 3)
        random.shuffle(o)
        return {"t": t, "texto": f[0], "d": f[1], "o": o, "c": o.index(n), "s": 1}
    if t == "frase_num":
        n = random.choice(sorted({len(f[1]) for f in fr}))
        ok = random.choice([f for f in fr if len(f[1]) == n])
        cuentas = random.sample(sorted({len(f[1]) for f in fr} - {n}), 2)        # las 3 frases tienen distinto tamaño
        fs = [ok] + [random.choice([f for f in fr if len(f[1]) == c]) for c in cuentas]
        random.shuffle(fs)
        return {"t": t, "n": n, "o": [f[0] for f in fs], "c": fs.index(ok), "s": 1}
    w = random.choice(palabras1())                                               # letras_palabra
    n = len(letras_de(w))
    o = [n] + random.sample([x for x in range(2, 9) if x != n], 3)
    random.shuffle(o)
    return {"t": "letras_palabra", "w": w, "n": n, "o": o, "c": o.index(n), "s": 1}


def respuesta_a1(q):
    """Lo que hace correcta a la pregunta (la letra, el número o la palabra); sirve para no repetirlo seguido."""
    t = q["t"]
    if t in ("inicial", "cuenta"):
        return q["o"][q["c"]]
    if t == "frase_letra":
        return q["l"]
    if t == "deletrea":
        return q["w"]
    return q["n"]


def lote_a1(tipos):
    """Preguntas de los tipos dados SIN repetir la respuesta correcta dentro del mismo tipo (otra letra, otro número,
    otra palabra cada vez) y sin que la correcta caiga dos veces seguidas en el mismo lugar."""
    qs, usadas, ant = [], set(), None
    for t in tipos:
        q = None
        for intento in range(60):
            q = preg_a1(t)
            if (t, respuesta_a1(q)) in usadas:
                continue
            if intento < 30 and ant is not None and q.get("c") is not None and q["c"] == ant:
                continue
            break
        usadas.add((t, respuesta_a1(q)))
        ant = q.get("c")
        qs.append(q)
    return qs


# ---------------- Etapas de cada sección ----------------
def iniciar_a1(i, etapa=None):
    """Entra a la etapa (nivel) 'etapa' de la sección i; sin 'etapa' retoma la que falta."""
    if not sec_libre1(i):
        return
    M["sec"] = i
    p = D["ava1"]["sec"][i]
    etapa = min(p, ETAPAS_A1 - 1) if etapa is None else min(etapa, p, ETAPAS_A1 - 1)
    V1.clear()
    V1.update(modo="leccion", s=i, repaso=etapa < p, etapa=etapa)
    preparar_etapa_a1()
    ejercicio_a1()


def preparar_etapa_a1():
    i, e = V1["s"], V1["etapa"]
    tipos, n = A1_SECS[i]["etapas"][e][1], A1_SECS[i]["n"][e]
    V1.update(k=0, ok=0, resp=None, sel=[], n=n, cola=lote_a1([tipos[j % len(tipos)] for j in range(n)]))


def progreso_a1():
    if V1["modo"] == "examen":
        return (V1["n"] - len(V1["cola"]) + (1 if V1["resp"] else 0)) / V1["n"]
    return (V1["etapa"] + min(1.0, V1["ok"] / V1["n"])) / ETAPAS_A1


# ---------------- Ejercicio ----------------
def refs_a1(q):
    """Señas que se usan en el ejercicio actual (letras o números), para el desplegable de ayuda."""
    t = q["t"]
    if t in ("inicial", "deletrea"):
        return list(q["o"])
    if t in ("cuenta", "letras_palabra"):
        return [f"#{x}" for x in q["o"]]
    fr = {f[0]: f for f in frases1()}
    if t == "frase_letra":
        return [inicial_de(fr[x]) for x in q["o"]]
    if t == "frase_num":
        return [f"#{len(fr[x][1])}" for x in q["o"]]
    return []


def ejercicio_a1():
    E["actual"] = ejercicio_a1
    lim()
    W, H = dim()
    cx = W / 2
    ex = V1["modo"] == "examen"
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_ava1))
    barra_leccion(progreso_a1())
    cw = min(900, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    q, r = V1["cola"][0], V1["resp"]
    if ex:
        txt(cx, 97, f"Pregunta {V1['n'] - len(V1['cola']) + 1} de {V1['n']}   ·   {TEMA_A1[q['t']]}", 13,
            COLOR_TEXTO_SECUNDARIO)
    else:
        s = A1_SECS[V1["s"]]
        txt(cx, 97, f"{s['nombre']}  ·  Etapa {V1['etapa'] + 1} de {ETAPAS_A1}  ·  {s['etapas'][V1['etapa']][0]}", 13,
            COLOR_TEXTO_SECUNDARIO)
    if not ex:
        ayuda(cx, cw, AYUDA_A1[q["t"]], refs_a1(q))
    DIBUJAR[q["t"]](cx, cw, H, q, r)
    if r:
        ultima = len(V1["cola"]) == 1
        retroalimentacion(r[0], "¡Correcto!" if r[0] else fallo_a1(q),
                          "Ver resultado" if ex and ultima else "Continuar", continuar_a1)
    fin()


def fallo_a1(q):
    """Texto del cartel cuando se falla: dice cuál era la respuesta."""
    t = q["t"]
    if t == "inicial":
        return f"Incorrecto. Empieza con la letra {q['o'][q['c']]}"
    if t == "cuenta":
        return f"Incorrecto. Tiene {q['o'][q['c']]} señas"
    if t == "letras_palabra":
        return f"Incorrecto. {q['w']} tiene {q['n']} letras"
    if t == "deletrea":
        return f"Incorrecto. Se deletrea {q['w']}"
    return "Incorrecto. La correcta está en verde"


def fila_senas(cx, y, claves, lado, q, r):
    """Fila de señas para elegir una: la correcta se marca en verde y la que se tocó mal, en rojo."""
    n = len(claves)
    for j, k in enumerate(claves):
        x = cx + (j - (n - 1) / 2) * (lado + 30)
        borde, anc = COLOR_BORDE_TARJETA, 2
        if r and j == q["c"]:
            borde, anc = VERDE, 6
        elif r and j == r[1]:
            borde, anc = ROJO, 6
        sena_t(k, x, y, lado, tag=f"op{j}", m=8, borde=borde, ancho=anc)
        if not r:
            clic(f"op{j}", lambda j=j: responder_a1(j))


def botones_frases(cx, cw, y0, q, r):
    """Tres frases en botones: la correcta se pone verde y la que se tocó mal, roja."""
    for j, t in enumerate(q["o"]):
        col = hov = COLOR_BOTON
        if r and j == q["c"]:
            col = hov = VERDE
        elif r and j == r[1]:
            col = hov = ROJO
        btn(t, lambda j=j: responder_a1(j), cx, y0 + 58 * j, ancho=int(min(cw - 100, 660)), alto=50, tam=12, color=col,
            color_hover=hov, color_press=hov)


def pildora_frase1(cx, y, texto, cw):
    from .avanzado import pildora_frase
    pildora_frase(cx, y, texto, cw)


def dibujar_inicial(cx, cw, H, q, r):
    instruccion(cx, "¿Con qué letra empieza esta frase?", "Lee la primera palabra de la frase y toca la seña de su letra inicial.")
    pildora_frase1(cx, 190, q["texto"], cw)
    lado = int(max(80, min(170, (cw - 60) / 4 - 38, H - 430)))
    y = 262 + lado / 2
    fila_senas(cx, y, q["o"], lado, q, r)
    txt(cx, y + lado / 2 + 38, "Toca la seña de la letra", 11, COLOR_TEXTO_SECUNDARIO)


def dibujar_frase_letra(cx, cw, H, q, r):
    instruccion(cx, "¿Qué frase empieza con esta letra?", "Reconoce la letra que muestra la mano y toca la frase cuya primera palabra empieza con ella.")
    lado = int(max(100, min(230, H * 0.27, H - 481)))
    sena_t(q["l"], cx, 168 + lado / 2, lado, m=10)
    botones_frases(cx, cw, 168 + lado + 60, q, r)


def dibujar_cuenta(cx, cw, H, q, r):
    n = len(q["d"])
    instruccion(cx, "¿Cuántas señas tiene esta frase?", "Cada recuadro es una seña (una palabra). Cuéntalos y toca la seña del número.")
    s = int(max(60, min(130, (H - 349) * 0.5, (cw - 60) / n - 18)))
    y = 168 + s / 2
    for j, w in enumerate(q["d"]):
        x = cx + (j - (n - 1) / 2) * (s + 18)
        sena_t(kw(w), x, y, s - 8, m=4)
    lado2 = int(max(64, min(130, H - 349 - s, (cw - 60) / 4 - 40)))
    txt(cx, 168 + s + 38, "Elige el número", 11, COLOR_TEXTO_SECUNDARIO)
    fila_senas(cx, 168 + s + 62 + lado2 / 2, [f"#{x}" for x in q["o"]], lado2, q, r)


def dibujar_frase_num(cx, cw, H, q, r):
    instruccion(cx, "¿Qué frase tiene este número de señas?", "Reconoce el número y toca la frase que tenga esa cantidad de palabras.")
    lado = int(max(100, min(230, H * 0.27, H - 481)))
    sena_t(f"#{q['n']}", cx, 168 + lado / 2, lado, m=10)
    botones_frases(cx, cw, 168 + lado + 60, q, r)


def dibujar_letras_palabra(cx, cw, H, q, r):
    instruccion(cx, "¿Cuántas letras tiene esta palabra?", "Piensa qué palabra es, cuenta sus letras (sin acentos) y toca la seña del número.")
    lado = int(max(90, min(200, (H - 365) * 0.55)))
    sena_t(kw(q["w"]), cx, 166 + lado / 2, lado, m=10)
    lado2 = int(max(64, min(130, H - 365 - lado, (cw - 60) / 4 - 40)))
    txt(cx, 166 + lado + 38, "Elige el número", 11, COLOR_TEXTO_SECUNDARIO)
    fila_senas(cx, 166 + lado + 62 + lado2 / 2, [f"#{x}" for x in q["o"]], lado2, q, r)


def dibujar_deletrea(cx, cw, H, q, r):
    """Seña de una palabra a la izquierda; a la derecha, casillas y señas de letras para formarla en orden."""
    d, o, sel = q["d"], q["o"], V1["sel"]
    n = len(d)
    instruccion(cx, "Deletrea la palabra con señas", "Reconoce la palabra y toca las señas de sus letras en orden, de la primera a la última.")
    xl = cx - cw / 2 + 150
    lw = int(max(110, min(200, H * 0.30)))
    sena_t(kw(q["w"]), xl, 176 + lw / 2, lw, m=8)
    txt(xl, 176 + lw + 36, f"{n} letras", 12, COLOR_TEXTO_SECUNDARIO)
    if r and not r[0]:
        txt(xl, 176 + lw + 66, "Respuesta: " + q["w"], 13, COLOR_CREMA)
    x0, x1 = cx - cw / 2 + 270, cx + cw / 2 - 30
    xr, colw = (x0 + x1) / 2, x1 - x0
    s = int(max(48, min(96, colw / n - 12)))
    ys = 190 + s / 2
    puestas = d if (r and not r[0]) else [o[i] for i in sel]          # si falló, se muestran las letras correctas en verde
    for j in range(n):
        x = xr + (j - (n - 1) / 2) * (s + 12)
        if j < len(puestas):
            sena_t(puestas[j], x, ys, s - 8, tag=f"sl{j}", m=4, borde=VERDE if r else COLOR_BOTON, ancho=5 if r else 3)
            if not r:
                clic(f"sl{j}", lambda j=j: quitar_a1(j))
        else:
            rr(x - s / 2, ys - s / 2, x + s / 2, ys + s / 2, 14, fill=COLOR_CASILLA, outline=COLOR_BORDE_TARJETA,
               width=2, dash=(6, 4))
    txt(xr, ys + s / 2 + 16, f"{len(sel)} de {n} letras" if not r else "Así se deletrea", 10, COLOR_TEXTO_SECUNDARIO)
    cols = 5
    top = ys + s / 2 + 40
    cell = int(max(50, min(112, colw / cols - 12, (H - 130 - top) / 2)))
    paso = cell + 14
    gy0 = top + cell / 2
    px1, py1 = xr - cols * paso / 2 - 4, top - 6
    px2, py2 = xr + cols * paso / 2 + 4, top + 2 * cell + 6
    lienzo.create_image((px1 + px2) / 2, (py1 + py2) / 2, image=foto_tarjeta(px2 - px1, py2 - py1, 18), tags="pantalla")
    for k, letra in enumerate(o):
        if k in sel and not r:                                       # las señas ya usadas dejan su lugar vacío
            continue
        gx = xr + ((k % cols) - (cols - 1) / 2) * paso
        gy = gy0 + (k // cols) * cell
        sena_t(letra, gx, gy, cell - 12, tag=f"g{k}", m=3)
        if not r:
            clic(f"g{k}", lambda k=k: elegir_a1(k))
    if not r:
        yb = gy0 + cell + cell / 2 + 34
        btn("Borrar", quitar_ultima_a1, xr - 100, yb, ancho=170, alto=40, secundario=True)
        btn("Comprobar", comprobar_a1, xr + 100, yb, ancho=170, alto=40)


DIBUJAR = {"inicial": dibujar_inicial, "frase_letra": dibujar_frase_letra, "cuenta": dibujar_cuenta,
           "frase_num": dibujar_frase_num, "letras_palabra": dibujar_letras_palabra, "deletrea": dibujar_deletrea}


# ---------------- Responder / continuar ----------------
def anotar_a1(ok, q):
    if V1["modo"] == "examen":
        V1["pts"] += 1 if ok else 0
        tm = V1["tema"].setdefault(A1_SECS[q["s"]]["nombre"], [0, 0])
        tm[0] += 1 if ok else 0
        tm[1] += 1
    elif ok:
        V1["ok"] += 1


def responder_a1(j):
    if V1["resp"]:
        return
    q = V1["cola"][0]
    ok = j == q["c"]
    V1["resp"] = (ok, j)
    anotar_a1(ok, q)
    ejercicio_a1()


def elegir_a1(k):
    if not V1["resp"] and len(V1["sel"]) < len(V1["cola"][0]["d"]) and k not in V1["sel"]:
        V1["sel"].append(k)
        ejercicio_a1()


def quitar_a1(j):
    if not V1["resp"] and j < len(V1["sel"]):
        del V1["sel"][j]
        ejercicio_a1()


def quitar_ultima_a1():
    if not V1["resp"] and V1["sel"]:
        V1["sel"].pop()
        ejercicio_a1()


def comprobar_a1():
    if V1["resp"]:
        return
    q = V1["cola"][0]
    if len(V1["sel"]) < len(q["d"]):
        aviso_corto(AVISO_SELECCIONA)
        return
    ok = [q["o"][i] for i in V1["sel"]] == q["d"]
    V1["resp"] = (ok, None)
    anotar_a1(ok, q)
    ejercicio_a1()


def continuar_a1():
    q = V1["cola"].pop(0)
    if V1["modo"] == "leccion" and not V1["resp"][0]:
        V1["cola"].append(preg_a1(q["t"]))                    # lo fallado vuelve al final (con otra pregunta del mismo tipo)
    V1.update(resp=None, sel=[])
    if V1["cola"]:
        nueva(ejercicio_a1)
    elif V1["modo"] == "examen":
        transicion(examen_a1_resultado)
    else:
        transicion(fin_etapa_a1)


def fin_etapa_a1():
    i, e = V1["s"], V1["etapa"]
    if not V1["repaso"]:
        D["ava1"]["sec"][i] = max(D["ava1"]["sec"][i], e + 1)
        guardar_a1(i)
    mapa_ava1()                                                         # siempre vuelve al mapa (ya estamos dentro de una transición)
    if V1["repaso"]:
        return
    if e >= ETAPAS_A1 - 1:                                              # última etapa de la sección: aviso y el mapa se queda igual
        s = A1_SECS[i]
        extra = ("🔓 ¡Se desbloqueó el Examen final!" if ava1_completo()
                 else f"🔓 Nueva sección: {A1_SECS[i + 1]['nombre']}" if i + 1 < len(A1_SECS) else "")
        aviso_corto(f"🎉 ¡Terminaste {s['nombre']}! {extra}".strip(), 640)
        confeti()
    else:
        aviso_corto(f"🎉 ¡Etapa {e + 1} de {ETAPAS_A1} completada!")


# ---------------- Examen final de Avanzado 1 ----------------
def armar_examen_a1():
    """12 preguntas: 2 de cada uno de los 6 tipos, en desorden."""
    qs = lote_a1([t for t in TEMA_A1 for _ in range(2)])
    random.shuffle(qs)
    return qs


def iniciar_examen_a1():
    if not serie_libre_a1(len(A1_SECS)):
        return
    M["sec"] = len(A1_SECS)
    qs = armar_examen_a1()
    V1.clear()
    V1.update(modo="examen", cola=qs, n=len(qs), pts=0, resp=None, sel=[], tema={}, guardado=False)
    ejercicio_a1()


def examen_a1_resultado():
    E["actual"] = examen_a1_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = V1["n"], V1["pts"]
    if not V1.get("guardado"):                                # se guarda una sola vez por intento
        V1["guardado"] = True
        mejor = max(pts, D["ava1"]["examen"]["mejor"])
        D["ava1"]["examen"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(ava1_examen_mejor=mejor, ava1_examen_hecho=True, ava1_examen_aprobado=mejor >= minimo(n))
    mejor = D["ava1"]["examen"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in V1["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO, width=560, justify="center")
    if mejor > pts:
        txt(cx, cy + 90, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    if nivel == "perfecto":
        txt(cx, cy + 90, "🏝️ ¡Completaste Avanzado 1!" + (" Se abrió Avanzado 2" if AVA2_REQUIERE_AVA1 else ""), 12,
            COLOR_CREMA)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(islas_avanzado), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", lambda: transicion(mapa_ava1), cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa_ava1())), cx - 135, yb,
                ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_examen_a1), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import guardar_perfil
from .animaciones import barra_progreso, camino, confeti, nueva, retroalimentacion, transicion
from .navegacion import navegacion, seccion
from .numeros import cambiar_mundo, sid
from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
from .islas import islas_avanzado

# -*- coding: utf-8 -*-
"""Nivel Avanzado (antes «Experto»): formar frases con las señas que se aprendieron en Conocedor.

El mapa tiene 3 secciones, una por tamaño de frase, y un examen final:
    Frases cortas (2 señas)  ·  Frases medias (3 a 4 señas)  ·  Frases largas (5 a 6 señas)  ·  Examen final
Cada sección tiene 4 etapas (niveles):
    1) Escribe la frase   -> se ven las señas (GIF) en orden y el usuario ESCRIBE la frase.
    2) Elige las señas    -> se ve la frase en texto y el usuario ELIGE las señas, en orden.
    3) Reto mixto         -> alterna las dos variantes.
    4) Reto final         -> alterna las dos variantes con una frase más.
Progreso en Firebase (progreso_usuarios/{uid}):  ava_sec_N = etapas terminadas de la sección N (0-4),
ava_examen_mejor / ava_examen_hecho / ava_examen_aprobado.
Se abre con 15/20 o más en el examen final de Conocedor y usa las mismas señas (GIF) de Conocedor.
"""
import math
import random
import tkinter as tk
from .config import (
    minimo,
    COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_CASILLA, COLOR_CREMA, COLOR_TARJETA, COLOR_TEXTO_OSCURO,
    COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, D, E, FUENTE_FAMILIA, GRIS, M, MSG_EXAMEN, P_BLANCO,
    PREGUNTAS_EXAMEN, ROJO, TODAS_PALABRAS, UMBRAL_MEDIO, USUARIO, VERDE, norm,
)
from .base import (
    AVISO_ESCRIBE, AVISO_SELECCIONA, ayuda, instruccion, aviso_corto, barra_leccion, btn, campo_texto, clic, dim, fin, foto_tarjeta,
    lienzo, lim, pildora, rr, sena_t, tarjeta, txt, ventana,
)

# =====================================================================
#   FRASES DEL NIVEL AVANZADO   <- cambia aquí las frases
# =====================================================================
# Cada frase = (texto que se ve, [señas en el orden en que se hacen]). Las señas deben ser palabras de Conocedor
# (las de CON_CATS en config.py). El texto lleva esas palabras en ese orden; puede cambiar la puntuación (comas, ¿?, !),
# los acentos y el género ("casa blanca" para CASA + BLANCO). Al escribir la frase se aceptan las dos formas: el texto
# tal cual y las palabras de las señas pegadas, sin importar mayúsculas, acentos, comas ni espacios ("hola mama" = "Hola, mamá").
AVA_SECS = [
    {"nombre": "Frases cortas", "sub": "2 señas", "n": 4, "opciones": 8, "cols": 4, "frases": [
        ("Hola, mamá", ["HOLA", "MAMÁ"]),
        ("Buenos días, abuelo", ["BUENOS DÍAS", "ABUELO"]),
        ("Gracias, papá", ["GRACIAS", "PAPÁ"]),
        ("Agua, por favor", ["AGUA", "POR FAVOR"]),
        ("Perdón, hermano", ["PERDÓN", "HERMANO"]),
        ("Nos vemos, mañana", ["NOS VEMOS", "MAÑANA"]),
        ("Cuídate, abuela", ["CUÍDATE", "ABUELA"]),
        ("Hoy, lunes", ["HOY", "LUNES"]),
        ("Disculpa, papá", ["DISCULPA", "PAPÁ"]),
        ("De nada, hermana", ["DE NADA", "HERMANA"]),
        ("Adiós, abuelo", ["ADIÓS", "ABUELO"]),
        ("Leche, por favor", ["LECHE", "POR FAVOR"]),
        ("Tortilla, por favor", ["TORTILLA", "POR FAVOR"]),
        ("Fruta, gracias", ["FRUTA", "GRACIAS"]),
        ("Silla azul", ["SILLA", "AZUL"]),
        ("Mesa blanca", ["MESA", "BLANCO"]),
        ("Hasta luego, mamá", ["HASTA LUEGO", "MAMÁ"]),
        ("Ayer, domingo", ["AYER", "DOMINGO"]),
        ("Después, nos vemos", ["DESPUÉS", "NOS VEMOS"]),
        ("Con permiso, abuela", ["CON PERMISO", "ABUELA"]),
    ]},
    {"nombre": "Frases medias", "sub": "3 a 4 señas", "n": 3, "opciones": 10, "cols": 5, "frases": [
        ("Hola, mamá, ¿cómo estás?", ["HOLA", "MAMÁ", "CÓMO ESTÁS"]),
        ("Buenos días, abuela, ¿cómo estás?", ["BUENOS DÍAS", "ABUELA", "CÓMO ESTÁS"]),
        ("Papá, pan, por favor", ["PAPÁ", "PAN", "POR FAVOR"]),
        ("Mamá, agua, por favor", ["MAMÁ", "AGUA", "POR FAVOR"]),
        ("Con permiso, papá, perdón", ["CON PERMISO", "PAPÁ", "PERDÓN"]),
        ("Buenas tardes, mamá, tortilla, por favor", ["BUENAS TARDES", "MAMÁ", "TORTILLA", "POR FAVOR"]),
        ("Hoy, lunes, nos vemos, mañana", ["HOY", "LUNES", "NOS VEMOS", "MAÑANA"]),
        ("Casa blanca, puerta azul", ["CASA", "BLANCO", "PUERTA", "AZUL"]),
        ("Leche, pan, por favor", ["LECHE", "PAN", "POR FAVOR"]),
        ("Tortilla, huevo, por favor", ["TORTILLA", "HUEVO", "POR FAVOR"]),
        ("Fruta, agua, gracias", ["FRUTA", "AGUA", "GRACIAS"]),
        ("Silla blanca, mesa negra", ["SILLA", "BLANCO", "MESA", "NEGRO"]),
        ("De nada, abuelo, adiós", ["DE NADA", "ABUELO", "ADIÓS"]),
        ("Adiós, hermana, hasta mañana", ["ADIÓS", "HERMANA", "HASTA MAÑANA"]),
        ("Viernes, sábado, domingo", ["VIERNES", "SÁBADO", "DOMINGO"]),
        ("Casa verde, puerta roja", ["CASA", "VERDE", "PUERTA", "ROJO"]),
    ]},
    {"nombre": "Frases largas", "sub": "5 a 6 señas", "n": 3, "opciones": 12, "cols": 6, "frases": [
        ("Buenos días, mamá, hoy, lunes, ¿cómo estás?", ["BUENOS DÍAS", "MAMÁ", "HOY", "LUNES", "CÓMO ESTÁS"]),
        ("Buenas tardes, hermana, leche, tortilla, por favor",
         ["BUENAS TARDES", "HERMANA", "LECHE", "TORTILLA", "POR FAVOR"]),
        ("Buenos días, mamá, agua, pan, por favor", ["BUENOS DÍAS", "MAMÁ", "AGUA", "PAN", "POR FAVOR"]),
        ("Buenas noches, mamá, cama, hasta mañana, adiós",
         ["BUENAS NOCHES", "MAMÁ", "CAMA", "HASTA MAÑANA", "ADIÓS"]),
        ("Bienvenido, hermano, casa blanca, puerta azul", ["BIENVENIDO", "HERMANO", "CASA", "BLANCO", "PUERTA", "AZUL"]),
        ("Buen viaje, papá, cuídate, hasta luego, adiós", ["BUEN VIAJE", "PAPÁ", "CUÍDATE", "HASTA LUEGO", "ADIÓS"]),
        ("Mamá, fruta, huevo, pan, leche, gracias", ["MAMÁ", "FRUTA", "HUEVO", "PAN", "LECHE", "GRACIAS"]),
        ("Hola, abuelo, mañana, viernes, nos vemos, adiós",
         ["HOLA", "ABUELO", "MAÑANA", "VIERNES", "NOS VEMOS", "ADIÓS"]),
        ("Leche, huevo, pan, tortilla, por favor", ["LECHE", "HUEVO", "PAN", "TORTILLA", "POR FAVOR"]),
        ("Sábado, nos vemos, abuelo, hasta mañana, adiós", ["SÁBADO", "NOS VEMOS", "ABUELO", "HASTA MAÑANA", "ADIÓS"]),
        ("Tortilla, huevo, leche, fruta, agua, gracias", ["TORTILLA", "HUEVO", "LECHE", "FRUTA", "AGUA", "GRACIAS"]),
        ("Viernes, hoy, nos vemos, mamá, adiós", ["VIERNES", "HOY", "NOS VEMOS", "MAMÁ", "ADIÓS"]),
        ("Semana, lunes, martes, miércoles, jueves, viernes",
         ["SEMANA", "LUNES", "MARTES", "MIÉRCOLES", "JUEVES", "VIERNES"]),
        ("Disculpa, abuelo, con permiso, papá, gracias", ["DISCULPA", "ABUELO", "CON PERMISO", "PAPÁ", "GRACIAS"]),
        ("Ayer, jueves, hoy, viernes, mañana, sábado", ["AYER", "JUEVES", "HOY", "VIERNES", "MAÑANA", "SÁBADO"]),
        ("Fruta, pan, leche, agua, mamá, gracias", ["FRUTA", "PAN", "LECHE", "AGUA", "MAMÁ", "GRACIAS"]),
    ]},
]
AYUDA_AVA = {
    "escribe": "Cada seña es una palabra: apúntalas mentalmente en orden y únelas en una frase. Suelen empezar con un "
               "saludo o una persona (mamá, abuelo…). Puedes escribir sin acentos ni mayúsculas.",
    "elige": "Lee la frase y busca la seña de cada palabra, una por una y en orden. «Por favor» o «cómo estás» son una "
             "sola seña. Con «Borrar» quitas la última.",
}
NOMBRES_ETAPA_AVA = ["Escribe la frase", "Elige las señas", "Reto mixto", "Reto final"]
ETAPAS_AVA = len(NOMBRES_ETAPA_AVA)
PREGUNTAS_EXAMEN_AVA = 12                 # examen final: 4 frases de cada tamaño (mitad escribir, mitad elegir)
TEMA_EXAMEN_AVA = {"escribe": "Escribe la frase", "elige": "Elige las señas"}
NOMBRES_AVA = [s["nombre"] for s in AVA_SECS] + ["Examen final"]      # un punto del menú lateral por sección
V = {}                                    # estado de la etapa / examen del nivel Avanzado que se está jugando
D["ava"] = {"sec": [0] * len(AVA_SECS), "examen": {"mejor": 0, "hecho": False}}   # sec[i] = etapas terminadas (0..4)


def kw(p):
    """Clave de la imagen de una palabra en IMGS (la misma que usa Conocedor)."""
    return f"w:{p}"


def _entero(x):
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def armar_avanzado(datos):
    """Lee el progreso guardado en Firebase."""
    a = D["ava"]
    a["sec"] = [max(0, min(ETAPAS_AVA, _entero(datos.get(f"ava_sec_{i + 1}")))) for i in range(len(AVA_SECS))]
    a["examen"] = {"mejor": max(0, _entero(datos.get("ava_examen_mejor"))), "hecho": bool(datos.get("ava_examen_hecho"))}
    faltan = sorted({w for s in AVA_SECS for _, ws in s["frases"] for w in ws if w not in TODAS_PALABRAS})
    if faltan:
        print("Avanzado: frases con palabras que no están en Conocedor (no tendrán seña): " + ", ".join(faltan))


def guardar_ava(i):
    guardar_perfil(**{f"ava_sec_{i + 1}": D["ava"]["sec"][i]})


# ---------------- Progreso y desbloqueo ----------------
def sec_hecha(i):
    return D["ava"]["sec"][i] >= ETAPAS_AVA


def sec_libre(i):
    return i == 0 or sec_hecha(i - 1)


def secs_hechas():
    return sum(sec_hecha(i) for i in range(len(AVA_SECS)))


def ava_completo():
    return secs_hechas() == len(AVA_SECS)


def ava_perfecto():
    """¿Examen final de Avanzado con puntuación perfecta? (nivel completado)"""
    return D["ava"]["examen"]["mejor"] >= minimo(PREGUNTAS_EXAMEN_AVA)


def es_examen_ava(k):
    return k == len(AVA_SECS)


def serie_libre_ava(k):
    """Sección k del menú lateral: una por tamaño de frase (cada una exige terminar la anterior) y al final el examen."""
    return k == 0 or sec_hecha(k - 1)


def pendiente_ava(k):
    """Nombre de la sección sin terminar que impide entrar a k (para el aviso del menú)."""
    if k <= len(AVA_SECS):
        return AVA_SECS[k - 1]["nombre"]
    return next((s["nombre"] for i, s in enumerate(AVA_SECS) if not sec_hecha(i)), "las frases")


def fracs_ava():
    """Lo que rellena la barrita del menú: el avance de cada sección."""
    return [D["ava"]["sec"][i] / ETAPAS_AVA for i in range(len(AVA_SECS))]


def sub_nav_ava(k):
    if not serie_libre_ava(k):
        return "🔒 Bloqueado"
    if es_examen_ava(k):
        ex = D["ava"]["examen"]
        return f"Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_AVA}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_AVA} preguntas"
    return f"{D['ava']['sec'][k]}/{ETAPAS_AVA} etapas"


def texto_progreso_ava(sec):
    if es_examen_ava(sec):
        ex = D["ava"]["examen"]
        return f"🏆 Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_AVA}" if ex["hecho"] else "🏆 Examen final"
    return f"💬 {AVA_SECS[sec]['nombre']} {D['ava']['sec'][sec]}/{ETAPAS_AVA}"


# ---------------- Mapa del nivel Avanzado ----------------
def mapa_ava():
    cambiar_mundo("ava")
    E["actual"] = mapa_ava
    lim()
    W, H = dim()
    construir = M.pop("construir", False)
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(mapa_ava)))
    pildora(W - 250, 34, texto_progreso_ava(M["sec"]), 220)
    antes = set(lienzo.find_all())                         # usuario y contador no se deslizan
    serie_ava(0, construir and M["sec"] == 0)
    for it in set(lienzo.find_all()) - antes:
        lienzo.addtag_withtag("desliz", it)
    for k in range(1, len(AVA_SECS)):                      # cada tamaño de frase es una sección (un punto del menú)
        seccion(k, lambda k=k: serie_ava(k, construir and M["sec"] == k))
    k = len(AVA_SECS)
    seccion(k, lambda: serie_examen_ava(construir and M["sec"] == k))
    lienzo.move("desliz", 0, -M["sec"] * H)
    navegacion(W, H)
    volver_islas()
    fin()


def serie_ava(i, anim=False):
    """Sección i del mapa = tamaño de frase i: un nivel por cada una de sus 4 etapas."""
    W, H = dim()
    cx = W / 2
    s, p = AVA_SECS[i], D["ava"]["sec"][i]
    sec_ok = sec_libre(i)
    txt(cx, 58, "Avanzado 2", 34, sombra=True)
    txt(cx, 100, f"{s['nombre']} · {s['sub']}", 15, COLOR_CREMA)
    barra_progreso(cx, p / ETAPAS_AVA, f"a{i}", sid(i))
    nodos = []
    for e in range(ETAPAS_AVA):
        libre = sec_ok and e <= p
        col, sim = (COLOR_TARJETA, "✓") if p > e else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
        nodos.append({"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": sec_ok and e == p,
                      "t1": f"Nivel {e + 1}", "t2": NOMBRES_ETAPA_AVA[e],
                      "cmd": (lambda e=e: transicion(lambda: iniciar_ava(i, e))) if libre else None})
    camino(nodos, sid(i), anim)


def serie_examen_ava(anim=False):
    W, H = dim()
    cx = W / 2
    k = len(AVA_SECS)
    ex, libre = D["ava"]["examen"], serie_libre_ava(k)
    txt(cx, 58, "Avanzado 2", 34, sombra=True)
    txt(cx, 100, "Examen final", 15, COLOR_CREMA)
    barra_progreso(cx, min(1.0, ex["mejor"] / PREGUNTAS_EXAMEN_AVA), f"a{k}", sid(k))
    perfecto = ex["hecho"] and ava_perfecto()
    col, sim = (COLOR_TARJETA, "🏆") if perfecto else ((COLOR_BOTON, "🏆") if libre else (GRIS, "🔒"))
    t2 = f"Mejor puntaje: {ex['mejor']}/{PREGUNTAS_EXAMEN_AVA}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_AVA} preguntas"
    camino([{"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": libre and not perfecto,
             "t1": "Examen final", "t2": t2, "cmd": (lambda: transicion(iniciar_examen_ava)) if libre else None}],
           sid(k), anim)


# ---------------- Preguntas ----------------
def preg_ava(t, frase, s):
    """Pregunta de tipo 'escribe' (señas -> escribir la frase) o 'elige' (frase -> elegir las señas en orden).
    s = tamaño de la frase (0 cortas, 1 medias, 2 largas)."""
    texto, ws = frase
    if t == "escribe":
        return {"t": "escribe", "texto": texto, "d": list(ws), "s": s}
    cfg = AVA_SECS[s]
    pool = [w for w in TODAS_PALABRAS if w not in ws]
    o = list(ws) + random.sample(pool, min(cfg["opciones"] - len(ws), len(pool)))
    random.shuffle(o)
    return {"t": "elige", "texto": texto, "d": list(ws), "o": o, "s": s}


def regenerar_ava(q):
    """Una pregunta fallada vuelve al final de la cola con opciones nuevas."""
    return preg_ava(q["t"], (q["texto"], q["d"]), q["s"])


def tipos_etapa(e, n):
    if e == 0:
        return ["escribe"] * n
    if e == 1:
        return ["elige"] * n
    ini = 0 if e == 2 else 1                                  # el reto final empieza por la variante contraria al mixto
    return ["escribe" if (j + ini) % 2 == 0 else "elige" for j in range(n)]


# ---------------- Etapas de cada sección ----------------
def iniciar_ava(i, etapa=None):
    """Entra a la etapa (nivel) 'etapa' de la sección i; sin 'etapa' retoma la que falta."""
    if not sec_libre(i):
        return
    M["sec"] = i
    p = D["ava"]["sec"][i]
    etapa = min(p, ETAPAS_AVA - 1) if etapa is None else min(etapa, p, ETAPAS_AVA - 1)
    repaso = etapa < p                                       # repetir una etapa ya terminada no cambia el progreso
    V.clear()
    V.update(modo="leccion", s=i, repaso=repaso, etapa=etapa)
    preparar_etapa_ava()
    ejercicio_ava()


def preparar_etapa_ava():
    i, e = V["s"], V["etapa"]
    cfg = AVA_SECS[i]
    fr = random.sample(cfg["frases"], min(cfg["n"] + (1 if e == 3 else 0), len(cfg["frases"])))   # el reto final lleva una frase más
    V.update(k=0, ok=0, resp=None, txt="", sel=[], n=len(fr),
             cola=[preg_ava(t, f, i) for t, f in zip(tipos_etapa(e, len(fr)), fr)])


def progreso_ava():
    if V["modo"] == "examen":
        return (V["n"] - len(V["cola"]) + (1 if V["resp"] else 0)) / V["n"]
    return (V["etapa"] + min(1.0, V["ok"] / V["n"])) / ETAPAS_AVA


# ---------------- Ejercicio (etapas y examen final) ----------------
def ejercicio_ava():
    """Una pantalla de ejercicio: dibuja la pregunta que toca."""
    E["actual"] = ejercicio_ava
    lim()
    W, H = dim()
    cx = W / 2
    ex = V["modo"] == "examen"
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_ava))
    barra_leccion(progreso_ava())
    cw = min(900, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    q, r = V["cola"][0], V["resp"]
    if ex:
        txt(cx, 97, f"Pregunta {V['n'] - len(V['cola']) + 1} de {V['n']}   ·   {AVA_SECS[q['s']]['nombre']}   ·   "
                     f"{TEMA_EXAMEN_AVA[q['t']]}", 13, COLOR_TEXTO_SECUNDARIO)
    else:
        txt(cx, 97, f"{AVA_SECS[V['s']]['nombre']}  ·  Etapa {V['etapa'] + 1} de {ETAPAS_AVA}  ·  "
                     f"{NOMBRES_ETAPA_AVA[V['etapa']]}", 13, COLOR_TEXTO_SECUNDARIO)
    if not ex:
        ayuda(cx, cw, AYUDA_AVA[q["t"]], [kw(w) for w in (q["d"] if q["t"] == "escribe" else q["o"])])
    if q["t"] == "escribe":
        dibujar_escribe(cx, cw, H, q, r)
    else:
        dibujar_elige(cx, cw, H, q, r)
    if r:
        ultima = len(V["cola"]) == 1
        retroalimentacion(r[0], "¡Correcto!" if r[0] else "Incorrecto. Mira la respuesta",
                          "Ver resultado" if ex and ultima else "Continuar", continuar_ava)
    fin()


def dibujar_escribe(cx, cw, H, q, r):
    """Variante 1: las señas (GIF) van en fila, en orden, y el usuario escribe la frase."""
    n = len(q["d"])
    instruccion(cx, "Mira las señas en orden y escribe la frase", "Cada seña es una palabra: léelas en orden y escribe la frase completa.")
    s = int(max(64, min(170, (cw - 60) / n - 18, H - 440)))
    y = 172 + s / 2
    for j, w in enumerate(q["d"]):
        x = cx + (j - (n - 1) / 2) * (s + 18)
        sena_t(kw(w), x, y, s - 8, m=4)
        txt(x, y + s / 2 + 20, str(j + 1), 11, COLOR_TEXTO_SECUNDARIO)
    base = y + s / 2 + 4                                       # parte baja de las señas
    txt(cx, base + 50, f"Escribe la frase ({n} señas):", 11, COLOR_TEXTO_SECUNDARIO)
    ye = base + 90
    ent = tk.Entry(lienzo, font=(FUENTE_FAMILIA, 22 if n <= 3 else 18, "bold"), justify="center", bg=P_BLANCO,
                   fg=COLOR_TEXTO_OSCURO, relief="flat", highlightthickness=3, highlightbackground=COLOR_BORDE_TARJETA,
                   highlightcolor=COLOR_BOTON, insertbackground=COLOR_TEXTO_OSCURO)
    ent.insert(0, V["txt"])
    ent.bind("<KeyRelease>", lambda e: V.__setitem__("txt", ent.get()))
    ent.bind("<Return>", lambda e: comprobar_ava())
    if r:
        ent.config(state="disabled", disabledbackground=P_BLANCO, disabledforeground=VERDE if r[0] else ROJO)
    campo_texto(cx, ye, ent, min(cw - 80, 380 + 60 * (n - 2)), 52)
    E["w"].append(ent)
    V["ent"] = ent
    if not r:
        ent.focus_set()
        ent.icursor("end")
        btn("Comprobar", comprobar_ava, cx, ye + 80)
    elif not r[0]:
        txt(cx, ye + 62, "Respuesta: " + q["texto"], 13, COLOR_CREMA, width=cw - 80, justify="center")


def pildora_frase(cx, y, texto, cw):
    """Píldora naranja con la frase; el tamaño de la letra baja si la frase es larga."""
    tam = 22 if len(texto) <= 22 else (18 if len(texto) <= 34 else 15)
    w = min(cw - 60, 70 + int(tam * 0.85) * len(texto))
    rr(cx - w / 2, y - 32, cx + w / 2, y + 32, 28, fill=COLOR_BOTON, outline="white", width=4)
    txt(cx, y, texto, tam, width=w - 30, justify="center")


def dibujar_elige(cx, cw, H, q, r):
    """Variante 2: se ve la frase en texto y el usuario elige las señas (GIF) en el orden correcto."""
    n, o = len(q["d"]), q["o"]
    sel = V["sel"] if not (r and not r[0]) else q["d"]          # si falló, se muestra el orden correcto en verde
    cols = AVA_SECS[q["s"]]["cols"]
    filas = math.ceil(len(o) / cols)
    instruccion(cx, "Arma la frase con las señas, en orden", "Lee la frase y toca las señas en el orden en que se dice.")
    pildora_frase(cx, 190, q["texto"], cw)
    libre = H - 400                                             # alto que reparten los cuadros de la frase y las opciones
    s = int(max(56, min(150, (cw - 60) / n - 14, libre * 0.34)))
    cell = int(max(54, min(130, (libre - s) / filas, (cw - 40) / cols - 20)))
    ys = 240 + s / 2
    for j in range(n):
        x = cx + (j - (n - 1) / 2) * (s + 14)
        if j < len(sel):
            borde, anc = (VERDE, 5) if r else (COLOR_BOTON, 3)
            sena_t(kw(sel[j]), x, ys, s - 8, tag=f"sl{j}", m=4, borde=borde, ancho=anc)
            if not r:
                clic(f"sl{j}", lambda j=j: quitar_ava(j))
        else:
            rr(x - s / 2, ys - s / 2, x + s / 2, ys + s / 2, 14, fill=COLOR_CASILLA, outline=COLOR_BORDE_TARJETA,
               width=2, dash=(6, 4))
    txt(cx, ys + s / 2 + 16, "Así es el orden correcto" if r and not r[0] else f"{len(sel)} de {n} señas", 10,
        COLOR_TEXTO_SECUNDARIO)
    top = ys + s / 2 + 34
    paso = cell + 20
    gy0 = top + cell / 2 + 6
    px1, py1 = cx - cols * paso / 2 - 4, gy0 - cell / 2 - 8
    px2, py2 = cx + cols * paso / 2 + 4, gy0 + (filas - 1) * cell + cell / 2 + 8
    lienzo.create_image((px1 + px2) / 2, (py1 + py2) / 2, image=foto_tarjeta(px2 - px1, py2 - py1, 18), tags="pantalla")
    for k, w in enumerate(o):
        if w in V["sel"] and not r:                              # las señas ya usadas dejan su lugar vacío
            continue
        gx = cx + ((k % cols) - (cols - 1) / 2) * paso
        gy = gy0 + (k // cols) * cell
        sena_t(kw(w), gx, gy, int(cell - 14), tag=f"g{k}", m=3)
        if not r:
            clic(f"g{k}", lambda w=w: elegir_ava(w))
    if not r:
        yb = gy0 + (filas - 1) * cell + cell / 2 + 34
        btn("Borrar", quitar_ultima_ava, cx - 130, yb, ancho=200, alto=40, secundario=True)
        btn("Comprobar", comprobar_ava, cx + 130, yb, ancho=200, alto=40)


def elegir_ava(w):
    if not V["resp"] and len(V["sel"]) < len(V["cola"][0]["d"]) and w not in V["sel"]:
        V["sel"].append(w)
        ejercicio_ava()


def quitar_ava(j):
    if not V["resp"] and j < len(V["sel"]):
        del V["sel"][j]
        ejercicio_ava()


def quitar_ultima_ava():
    if not V["resp"] and V["sel"]:
        V["sel"].pop()
        ejercicio_ava()


# ---------------- Responder / continuar ----------------
def anotar_ava(ok, q):
    if V["modo"] == "examen":
        V["pts"] += 1 if ok else 0
        tm = V["tema"].setdefault(AVA_SECS[q["s"]]["nombre"], [0, 0])
        tm[0] += 1 if ok else 0
        tm[1] += 1
    elif ok:
        V["ok"] += 1


def comprobar_ava():
    if V["resp"]:
        return
    q = V["cola"][0]
    if q["t"] == "escribe":
        t = V["ent"].get().strip()
        V["txt"] = t
        if not t:
            aviso_corto(AVISO_ESCRIBE)
            return
        ok = norm(t) in (norm(q["texto"]), norm("".join(q["d"])))   # sin importar acentos, mayúsculas, comas ni espacios
    else:
        if len(V["sel"]) < len(q["d"]):
            aviso_corto(AVISO_SELECCIONA)
            return
        ok = V["sel"] == q["d"]
    V["resp"] = (ok, None)
    anotar_ava(ok, q)
    ejercicio_ava()


def continuar_ava():
    q = V["cola"].pop(0)
    if V["modo"] == "leccion" and not V["resp"][0]:
        V["cola"].append(regenerar_ava(q))                    # lo fallado vuelve al final
    V.update(resp=None, txt="", sel=[])
    if V["cola"]:
        nueva(ejercicio_ava)
    elif V["modo"] == "examen":
        transicion(examen_ava_resultado)
    else:
        transicion(fin_etapa_ava)


def fin_etapa_ava():
    i, e = V["s"], V["etapa"]
    if not V["repaso"]:                                       # sube el progreso y se guarda en Firebase
        D["ava"]["sec"][i] = max(D["ava"]["sec"][i], e + 1)
        guardar_ava(i)
    mapa_ava()                                                         # siempre vuelve al mapa (ya estamos dentro de una transición)
    if V["repaso"]:
        return
    if e >= ETAPAS_AVA - 1:                                            # última etapa de la sección: aviso y el mapa se queda igual
        s = AVA_SECS[i]
        extra = ("🔓 ¡Se desbloqueó el Examen final!" if ava_completo()
                 else f"🔓 Nueva sección: {AVA_SECS[i + 1]['nombre']}" if i + 1 < len(AVA_SECS) else "")
        aviso_corto(f"🎉 ¡Terminaste {s['nombre']}! {extra}".strip(), 640)
        confeti()
    else:
        aviso_corto(f"🎉 ¡Etapa {e + 1} de {ETAPAS_AVA} completada!")


# ---------------- Examen final de Avanzado ----------------
def armar_examen_ava():
    """12 preguntas: 4 frases cortas, 4 medias y 4 largas; de cada tamaño, 2 para escribir y 2 para elegir."""
    qs = []
    for i, cfg in enumerate(AVA_SECS):
        tipos = ["escribe", "escribe", "elige", "elige"]
        random.shuffle(tipos)
        qs += [preg_ava(t, f, i) for t, f in zip(tipos, random.sample(cfg["frases"], 4))]
    random.shuffle(qs)
    return qs


def iniciar_examen_ava():
    if not serie_libre_ava(len(AVA_SECS)):
        return
    M["sec"] = len(AVA_SECS)
    qs = armar_examen_ava()
    V.clear()
    V.update(modo="examen", cola=qs, n=len(qs), pts=0, resp=None, txt="", sel=[], tema={}, guardado=False)
    ejercicio_ava()


def examen_ava_resultado():
    E["actual"] = examen_ava_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = V["n"], V["pts"]
    if not V.get("guardado"):                                 # se guarda una sola vez por intento
        V["guardado"] = True
        mejor = max(pts, D["ava"]["examen"]["mejor"])
        D["ava"]["examen"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(ava_examen_mejor=mejor, ava_examen_hecho=True, ava_examen_aprobado=mejor >= minimo(n))
    mejor = D["ava"]["examen"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in V["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO, width=560, justify="center")
    if mejor > pts:
        txt(cx, cy + 90, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    if nivel == "perfecto":
        txt(cx, cy + 90, "🏝️ ¡Completaste Avanzado 2!", 12, COLOR_CREMA)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(islas_avanzado), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", lambda: transicion(mapa_ava), cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar frases", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa_ava())),
                cx - 135, yb, ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_examen_ava), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import guardar_perfil
from .animaciones import barra_progreso, camino, confeti, nueva, retroalimentacion, transicion
from .navegacion import navegacion, seccion
from .numeros import cambiar_mundo, sid
from .abecedario import botones_mapa
from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
from .islas import islas_avanzado
from .avanzado1 import volver_islas

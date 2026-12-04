# -*- coding: utf-8 -*-
"""Nivel Conocedor: mapa de 9 categorías (5 etapas cada una) y examen final.

Etapas de cada categoría:  1) Aprende las señas + opción múltiple   2) Elige la seña correcta
                           3) Escribe la palabra   4) Empareja (4 señas con 4 palabras)   5) Arma la frase
Progreso en Firebase (progreso_usuarios/{uid}):  con_cat_N = etapas terminadas (0-5),
con_examen_mejor / con_examen_hecho / con_examen_aprobado.
"""
import math
import os
import random
import threading
import urllib.request
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont
from .config import (
    minimo,
    CACHE, CAT_DE, COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_BOTON_HOVER, COLOR_CASILLA, COLOR_CREMA, COLOR_TARJETA,
    COLOR_TEXTO_OSCURO, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, CON_CATS, C, D, E, EJ_CON, EMPAREJA_RONDAS,
    ETAPAS_CON, FRASES_ETAPA, FUENTE_FAMILIA, GRIS, IMGS, M, MSG_EXAMEN, NOMBRES_CON, NOMBRES_ETAPA_CON, P_BLANCO,
    P_BARRA, P_CELESTE, P_CELESTE_CLARO, P_HIELO, P_PETROLEO, PREGUNTAS_EXAMEN, PREGUNTAS_EXAMEN_CON, ROJO, TEMA_EXAMEN_CON, TODAS_FRASES,
    TODAS_PALABRAS, UMBRAL_MEDIO, USUARIO, VERDE, norm,
)
from .base import (
    AVISO_ESCRIBE, AVISO_SELECCIONA, Animada, ayuda, instruccion, aviso_corto, barra_leccion, btn, campo_texto, clic, dim, fin, foto_tarjeta,
    lienzo, lim, pildora, pildora_cifra, rr, sena, sena_t, tarjeta, txt, ventana,
)


def kw(p):
    """Clave de la imagen de una palabra en IMGS."""
    return f"w:{p}"


# ---------------- Imágenes y carga desde Firebase ----------------
def imagen_pendiente_con(p):
    """Imagen provisional para una palabra que aún no tiene seña en Firebase (muestra la palabra)."""
    img = Image.new("RGB", (300, 300), P_HIELO)
    dr = ImageDraw.Draw(img)
    lineas = p.split()
    fuente = chica = None
    for nombre in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        for tam in (60, 48, 40, 32, 26, 20):
            try:
                f = ImageFont.truetype(nombre, tam)
            except Exception:
                break
            if max(dr.textbbox((0, 0), l, font=f)[2] for l in lineas) <= 270:
                fuente = f
                break
        if fuente:
            chica = ImageFont.truetype(nombre, 22)
            break
    if fuente is None:
        fuente = chica = ImageFont.load_default()
    alto = fuente.size + 10 if hasattr(fuente, "size") else 20
    y = 135 - alto * (len(lineas) - 1) / 2
    for l in lineas:
        x1, y1, x2, y2 = dr.textbbox((0, 0), l, font=fuente)
        dr.text((150 - (x2 - x1) / 2 - x1, y - (y2 - y1) / 2 - y1), l, fill=P_PETROLEO, font=fuente)
        y += alto
    x1, y1, x2, y2 = dr.textbbox((0, 0), "seña pendiente", font=chica)
    dr.text((150 - (x2 - x1) / 2 - x1, 262 - (y2 - y1) / 2 - y1), "seña pendiente", fill=P_BARRA, font=chica)
    return img


MAX_FOTOGRAMAS = 60                                   # una seña animada se reduce a como mucho estos fotogramas


def abrir_imagen(ruta):
    """Abre una imagen del disco: si tiene varios fotogramas (APNG / GIF / WebP animado) devuelve una Animada."""
    img = Image.open(ruta)
    n = getattr(img, "n_frames", 1)
    if n <= 1:
        return img.convert("RGB")
    paso = max(1, math.ceil(n / MAX_FOTOGRAMAS))
    frames, dur = [], []
    acum = 0.0
    for i in range(n):
        img.seek(i)
        acum += max(0.02, (img.info.get("duration") or 40) / 1000)
        if i % paso == 0:
            frames.append(img.convert("RGBA"))
            dur.append(acum)
            acum = 0.0
    if dur:
        dur[0] += acum                                 # el sobrante del final se suma al primer fotograma
    return Animada(frames, dur)


def bajar_imagen_con(p, url):
    try:
        os.makedirs(CACHE, exist_ok=True)
        ruta = os.path.join(CACHE, f"palabra_{norm(p)}.img")
        descargar_cache(ruta, url, p)                 # se vuelve a bajar solo si cambió la URL en Firebase
        img = abrir_imagen(ruta)
    except Exception as e:
        print(f"No se pudo cargar la imagen de «{p}»: {e}")
        img = imagen_pendiente_con(p)
    IMGS[kw(p)] = img


def leer_vocab_con():
    """Documentos de 'videos' (señas animadas, tienen prioridad), 'senas' y 'juego_img' (se filtran después por nombre)."""
    docs = []
    for col in ("videos", "senas", "juego_img"):
        try:
            docs += [d.to_dict() for d in db.collection(col).get()]
        except Exception as e:
            print(f"No se pudo leer la colección {col}: {e}")
    return docs


def _entero(x):
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def armar_conocedor(docs, datos):
    urls = {}
    for x in docs:
        x = {str(k).strip().lower(): v for k, v in (x or {}).items()}       # tolera mayúsculas/espacios en los campos
        u = next((str(x[f]).strip() for f in ("imagenurl", "url", "gifurl", "videourl") if x.get(f)), "")
        k = norm(x.get("nombre", ""))
        if k and u:
            urls.setdefault(k, u)
    c = D["con"]
    c["cat"] = [max(0, min(ETAPAS_CON, _entero(datos.get(f"con_cat_{i + 1}")))) for i in range(len(CON_CATS))]
    c["examen"] = {"mejor": max(0, _entero(datos.get("con_examen_mejor"))), "hecho": bool(datos.get("con_examen_hecho"))}
    faltan = [p for p in TODAS_PALABRAS if norm(p) not in urls]
    if faltan:
        print("Palabras de Conocedor sin imagen en Firebase (se muestra una provisional): " + ", ".join(faltan))
    for p in TODAS_PALABRAS:
        if norm(p) in urls:
            threading.Thread(target=bajar_imagen_con, args=(p, urls[norm(p)]), daemon=True).start()
        else:
            IMGS[kw(p)] = imagen_pendiente_con(p)


def guardar_con(i):
    guardar_perfil(**{f"con_cat_{i + 1}": D["con"]["cat"][i]})


# ---------------- Progreso y desbloqueo ----------------
def cat_hecha(i):
    return D["con"]["cat"][i] >= ETAPAS_CON


def cat_libre(i):
    return i == 0 or cat_hecha(i - 1)


def cats_hechas():
    return sum(cat_hecha(i) for i in range(len(CON_CATS)))


def con_completo():
    return cats_hechas() == len(CON_CATS)


def con_perfecto():
    """¿Examen final de Conocedor con puntuación perfecta? (abre el nivel Experto)"""
    return D["con"]["examen"]["mejor"] >= minimo(PREGUNTAS_EXAMEN_CON)


def es_examen_con(k):
    return k == len(CON_CATS)


def serie_libre_con(k):
    """Sección k del menú lateral: una por categoría (cada una exige terminar la anterior) y al final el examen."""
    return k == 0 or cat_hecha(k - 1)


def fracs_con():
    """Lo que rellena la barrita del menú: el avance de cada categoría."""
    return [D["con"]["cat"][i] / ETAPAS_CON for i in range(len(CON_CATS))]


def sub_nav_con(k):
    if not serie_libre_con(k):
        return "🔒 Bloqueado"
    if es_examen_con(k):
        ex = D["con"]["examen"]
        return f"Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_CON}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_CON} preguntas"
    return f"{D['con']['cat'][k]}/{ETAPAS_CON} etapas"


def texto_progreso_con(sec):
    if es_examen_con(sec):
        ex = D["con"]["examen"]
        return f"🏆 Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_CON}" if ex["hecho"] else "🏆 Examen final"
    return f"📚 {CON_CATS[sec]['nombre']} {D['con']['cat'][sec]}/{ETAPAS_CON}"


# ---------------- Mapa del nivel Conocedor ----------------
def mapa_con():
    cambiar_mundo("con")
    E["actual"] = mapa_con
    lim()
    W, H = dim()
    construir = M.pop("construir", False)
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(mapa_con)))
    pildora(W - 250, 34, texto_progreso_con(M["sec"]), 220)
    antes = set(lienzo.find_all())                         # usuario y contador no se deslizan
    serie_cat(0, construir and M["sec"] == 0)
    for it in set(lienzo.find_all()) - antes:
        lienzo.addtag_withtag("desliz", it)
    for k in range(1, len(CON_CATS)):                      # cada categoría es una sección (un punto del menú) hacia abajo
        seccion(k, lambda k=k: serie_cat(k, construir and M["sec"] == k))
    k = len(CON_CATS)
    seccion(k, lambda: serie_examen_con(construir and M["sec"] == k))
    lienzo.move("desliz", 0, -M["sec"] * H)
    navegacion(W, H)
    botones_mapa()
    fin()


def serie_cat(i, anim=False):
    """Sección i del mapa = categoría i: un nivel por cada una de sus 5 etapas."""
    W, H = dim()
    cx = W / 2
    cat, p = CON_CATS[i], D["con"]["cat"][i]
    sec_libre = cat_libre(i)
    txt(cx, 58, "Conocedor", 34, sombra=True)
    txt(cx, 100, cat["nombre"], 15, COLOR_CREMA)
    barra_progreso(cx, p / ETAPAS_CON, f"c{i}", sid(i))
    nodos = []
    for e in range(ETAPAS_CON):
        libre = sec_libre and e <= p
        col, sim = (COLOR_TARJETA, "✓") if p > e else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
        nodos.append({"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": sec_libre and e == p,
                      "t1": f"Nivel {e + 1}", "t2": NOMBRES_ETAPA_CON[e],
                      "cmd": (lambda e=e: transicion(lambda: iniciar_cat(i, e))) if libre else None})
    camino(nodos, sid(i), anim)


def serie_examen_con(anim=False):
    W, H = dim()
    cx = W / 2
    k = len(CON_CATS)
    ex, libre = D["con"]["examen"], serie_libre_con(k)
    txt(cx, 58, "Conocedor", 34, sombra=True)
    txt(cx, 100, "Examen final", 15, COLOR_CREMA)
    barra_progreso(cx, min(1.0, ex["mejor"] / PREGUNTAS_EXAMEN_CON), f"c{k}", sid(k))
    perfecto = ex["hecho"] and con_perfecto()
    col, sim = (COLOR_TARJETA, "🏆") if perfecto else ((COLOR_BOTON, "🏆") if libre else (GRIS, "🔒"))
    t2 = f"Mejor puntaje: {ex['mejor']}/{PREGUNTAS_EXAMEN_CON}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_CON} preguntas"
    camino([{"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": libre and not perfecto,
             "t1": "Examen final", "t2": t2, "cmd": (lambda: transicion(iniciar_examen_con)) if libre else None}],
           sid(k), anim)


# ---------------- Preguntas ----------------
def preg(t, p, ci):
    """Pregunta de tipo 'ver' (seña -> palabra), 'elegir' (palabra -> seña) o 'escribe' sobre la palabra p."""
    if t in ("ver", "elegir"):
        o = random.sample([w for w in CON_CATS[ci]["palabras"] if w != p], 3) + [p]
        random.shuffle(o)
        return {"t": t, "d": p, "o": o, "c": o.index(p)}
    return {"t": "escribe", "d": p}


def preg_frase(texto, lista, ci):
    """Frase para armar: las señas correctas más algunas de relleno (de esa categoría y las anteriores)."""
    pool = [w for c in CON_CATS[:ci + 1] for w in c["palabras"] if w not in lista]
    o = list(lista) + random.sample(pool, min(8 - len(lista), len(pool)))
    random.shuffle(o)
    return {"t": "frase", "texto": texto, "d": list(lista), "o": o, "ci": ci}


def regenerar(q):
    """Una pregunta fallada vuelve al final de la cola con opciones nuevas."""
    if q["t"] == "frase":
        return preg_frase(q["texto"], q["d"], q["ci"])
    return preg(q["t"], q["d"], CAT_DE[q["d"]])


def nueva_ronda(i):
    """4 señas y 4 palabras para emparejar (procura no repetir las de la ronda anterior)."""
    pals = CON_CATS[i]["palabras"]
    usadas = C.setdefault("usadas", set())
    libres = [w for w in pals if w not in usadas]
    if len(libres) >= 4:
        pick = random.sample(libres, 4)
    else:
        pick = libres + random.sample([w for w in pals if w not in libres], 4 - len(libres))
    usadas.update(pick)
    s, p = pick[:], pick[:]
    random.shuffle(s)
    while p == s:
        random.shuffle(p)
    return {"s": s, "p": p, "hechos": set(), "sel": None, "mal": set(), "err": 0}


# ---------------- Categoría: etapas ----------------
def iniciar_cat(i, etapa=None):
    """Entra a la etapa (nivel) 'etapa' de la categoría i; sin 'etapa' retoma la que falta."""
    if not cat_libre(i):
        return
    M["sec"] = i
    p = D["con"]["cat"][i]
    etapa = min(p, ETAPAS_CON - 1) if etapa is None else min(etapa, p, ETAPAS_CON - 1)
    repaso = etapa < p                                       # repetir una etapa ya terminada no cambia el progreso
    C.clear()
    C.update(modo="leccion", i=i, repaso=repaso, etapa=etapa)
    preparar_etapa()
    ejercicio_con()


def preparar_etapa():
    i, e = C["i"], C["etapa"]
    pals = CON_CATS[i]["palabras"]
    C.update(fase="quiz", k=0, ok=0, resp=None, txt="", sel=[], par=None, ronda=0, usadas=set())
    if e == 0:
        C.update(fase="estudio", resto=list(pals), n=len(pals),
                 cola=[preg("ver", p, i) for p in random.sample(pals, len(pals))])
    elif e in (1, 2):
        ws = random.sample(pals, min(EJ_CON, len(pals)))
        C.update(n=len(ws), cola=[preg("elegir" if e == 1 else "escribe", p, i) for p in ws])
    elif e == 3:
        C.update(n=EMPAREJA_RONDAS, cola=[{"t": "empareja"}])
        C["par"] = nueva_ronda(i)
    else:
        fr = random.sample(CON_CATS[i]["frases"], min(FRASES_ETAPA, len(CON_CATS[i]["frases"])))
        C.update(n=len(fr), cola=[preg_frase(t, ps, i) for t, ps in fr])


def progreso_con():
    if C["modo"] == "examen":
        return (C["n"] - len(C["cola"]) + (1 if C["resp"] else 0)) / C["n"]
    e, n = C["etapa"], C["n"]
    if C["fase"] == "estudio":
        f = C["k"] / (2 * n)
    elif e == 0:
        f = (n + C["ok"]) / (2 * n)
    elif e == 3:
        f = (C["ronda"] + len(C["par"]["hechos"]) / 4) / n
    else:
        f = C["ok"] / n
    return (e + min(1.0, f)) / ETAPAS_CON


def fallo_con(q):
    x = " + ".join(q["d"]) if q["t"] == "frase" else q["d"]
    msg = f"Incorrecto. Era {x}"
    return msg if len(msg) <= 34 else f"Era: {x}"


AYUDA_CON = {
    "estudio": "Imita la seña mientras la ves: las manos también tienen memoria. Fíjate en la forma de la mano, en el "
               "movimiento y en dónde se hace (cara, pecho o a un lado).",
    "ver": "Descarta primero las palabras que no encajan. Fíjate en cuántas veces se mueve la mano y en su posición.",
    "elegir": "Lee la palabra y recuerda su seña ANTES de mirar las opciones; luego compara el movimiento de cada una.",
    "escribe": "Escribe solo la palabra; no importan las mayúsculas ni los acentos. Si dudas, piensa en el tema de la "
               "categoría (familia, colores, saludos…).",
    "frase": "La frase se hace en el mismo orden en que se lee. Empieza por la primera palabra y sigue de izquierda a "
             "derecha. Con «Borrar» quitas la última seña.",
    "empareja": "Empieza por las señas que ya conoces bien: al descartarlas, las que quedan son más fáciles de adivinar.",
}


def refs_con(q):
    """Señas que se usan en el ejercicio actual (para el desplegable de ayuda). En el estudio no hay: sale el consejo."""
    if C["fase"] == "estudio":
        return []
    t = q["t"]
    if t in ("ver", "elegir", "frase"):
        return [kw(w) for w in q["o"]]
    if t == "escribe":
        return [kw(w) for w in CON_CATS[C["i"]]["palabras"]]
    if t == "empareja":
        return [kw(w) for w in C["par"]["s"]]
    return []


def ejercicio_con():
    """Una pantalla de ejercicio (etapas de las categorías y examen final): dibuja la pregunta que toca."""
    E["actual"] = ejercicio_con
    lim()
    W, H = dim()
    cx = W / 2
    ex = C["modo"] == "examen"
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_con))
    barra_leccion(progreso_con())
    cw = min(900, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    q, r = C["cola"][0], C["resp"]
    t = q["t"]
    if ex:
        txt(cx, 97, f"Pregunta {C['n'] - len(C['cola']) + 1} de {C['n']}   ·   {TEMA_EXAMEN_CON[t]}", 13,
            COLOR_TEXTO_SECUNDARIO)
    else:
        extra = f"  ·  {C['k'] + 1} de {C['n']}" if C["fase"] == "estudio" else ""
        txt(cx, 97, f"{CON_CATS[C['i']]['nombre']}  ·  Etapa {C['etapa'] + 1} de {ETAPAS_CON}  ·  "
                     f"{NOMBRES_ETAPA_CON[C['etapa']]}{extra}", 13, COLOR_TEXTO_SECUNDARIO)

    if not ex:
        ayuda(cx, cw, AYUDA_CON["estudio" if C["fase"] == "estudio" else t], refs_con(q))
    if C["fase"] == "estudio":
        dibujar_estudio(cx, H)
    elif t == "empareja":
        dibujar_empareja(cx, H)
    elif t == "ver":                                         # seña -> elegir la palabra (opción múltiple)
        d = q["d"]
        lado = int(min(280, H * 0.33))
        instruccion(cx, "¿Qué dice esta seña?", "Mira la seña (se repite sola) y toca la palabra que significa.")
        sena(kw(d), cx, 160 + lado / 2, lado)
        y0 = 210 + lado
        for j, o in enumerate(q["o"]):
            col, hov = COLOR_BOTON, COLOR_BOTON_HOVER
            if r and j == q["c"]:
                col = hov = VERDE
            elif r and j == r[1]:
                col = hov = ROJO
            btn(o, lambda j=j: responder_con(j), cx + (-150 if j % 2 == 0 else 150), y0 + 56 * (j // 2),
                ancho=280, alto=50, tam=14, color=col, color_hover=hov, color_press=hov)
    elif t == "elegir":                                      # palabra -> elegir la seña
        instruccion(cx, "¿Cuál es la seña de esta palabra?", "Lee la palabra y toca la seña que corresponde.")
        pildora_cifra(cx, 190, q["d"], 28, 70)
        s = int(max(70, min(150, (H - 400 - 26) / 2)))
        for j, o in enumerate(q["o"]):
            borde, anc = COLOR_BORDE_TARJETA, 2
            if r and j == q["c"]:
                borde, anc = VERDE, 6
            elif r and j == r[1]:
                borde, anc = ROJO, 6
            gx = cx + (-1 if j % 2 == 0 else 1) * (s / 2 + 16)
            gy = 240 + s / 2 + 10 + (j // 2) * (s + 24)
            sena_t(kw(o), gx, gy, s - 16, tag=f"op{j}", m=8, borde=borde, ancho=anc)
            if not r:
                clic(f"op{j}", lambda j=j: responder_con(j))
    elif t == "escribe":                                     # seña -> escribir la palabra
        lado = int(max(120, min(220, H * 0.26)))
        instruccion(cx, "¿Qué palabra es esta seña?", "Mira la seña y escribe la palabra; no importan mayúsculas ni acentos.")
        sena(kw(q["d"]), cx, 174 + lado / 2, lado)
        ye = 269 + lado
        txt(cx, ye - 48, "Escribe la palabra:", 11, COLOR_TEXTO_SECUNDARIO)
        ent = tk.Entry(lienzo, font=(FUENTE_FAMILIA, 22, "bold"), justify="center", bg=P_BLANCO, fg=COLOR_TEXTO_OSCURO,
                       relief="flat", highlightthickness=3, highlightbackground=COLOR_BORDE_TARJETA,
                       highlightcolor=COLOR_BOTON, insertbackground=COLOR_TEXTO_OSCURO)
        ent.insert(0, C["txt"])
        ent.bind("<KeyRelease>", lambda e: C.__setitem__("txt", ent.get()))
        ent.bind("<Return>", lambda e: comprobar_con())
        if r:
            ent.config(state="disabled", disabledbackground=P_BLANCO, disabledforeground=VERDE if r[0] else ROJO)
        campo_texto(cx, ye, ent, 380, 52)
        E["w"].append(ent)
        C["ent"] = ent
        if not r:
            ent.focus_set()
            ent.icursor("end")
            btn("Comprobar", comprobar_con, cx, ye + 80)
    else:                                                    # frase: acomodar las señas en orden
        dibujar_frase(cx, cw, H, q, r)

    if r:
        ultima = len(C["cola"]) == 1
        retroalimentacion(r[0], "¡Correcto!" if r[0] else fallo_con(q),
                          "Ver resultado" if ex and ultima else "Continuar", continuar_con)
    fin()


def dibujar_estudio(cx, H):
    p = C["resto"][C["k"]]
    lado = int(min(280, H * 0.33))
    instruccion(cx, "Aprende la seña de esta palabra", "Mira la seña varias veces y practícala con tus manos antes de continuar.")
    sena(kw(p), cx, 160 + lado / 2, lado)
    pildora_cifra(cx, 160 + lado + 62, p, 26, 72)
    ultimo = C["k"] == C["n"] - 1
    btn("¡A practicar!" if ultimo else "Siguiente", avanzar_estudio_con, cx, H - 90, pulso=True)


def avanzar_estudio_con():
    if C["k"] < C["n"] - 1:
        C["k"] += 1
    else:
        C["fase"] = "quiz"
    nueva(ejercicio_con)


def dibujar_frase(cx, cw, H, q, r):
    sel, n = C["sel"], len(q["d"])
    instruccion(cx, "Arma esta frase con las señas, en orden", "Toca las señas en el orden en que se dice la frase.")
    pildora_cifra(cx, 190, q["texto"], 22, 64)
    cols = 4
    filas = math.ceil(len(q["o"]) / cols)
    libre = H - 400                                           # alto que reparten los cuadros de las señas y la rejilla
    s = int(max(64, min(170, (cw - 80) / n - 16, libre * 0.38)))                          # cuadros de la frase (grandes)
    cell = int(max(60, min(150, (libre - s) / filas, (cw - 40) / cols - 24)))              # cuadros de las opciones
    ys = 240 + s / 2
    for j in range(n):
        x = cx + (j - (n - 1) / 2) * (s + 16)
        if j < len(sel):
            sena_t(kw(sel[j]), x, ys, s - 8, tag=f"sl{j}", m=4, borde=COLOR_BOTON, ancho=3)
            if not r:
                clic(f"sl{j}", lambda j=j: quitar_con(j))
        else:
            rr(x - s / 2, ys - s / 2, x + s / 2, ys + s / 2, 14, fill=COLOR_CASILLA, outline=COLOR_BORDE_TARJETA,
               width=2, dash=(6, 4))
    txt(cx, ys + s / 2 + 16, f"{len(sel)} de {n} señas", 10, COLOR_TEXTO_SECUNDARIO)
    top = ys + s / 2 + 34
    paso = cell + 24
    gy0 = top + cell / 2 + 6
    px1, py1 = cx - cols * paso / 2 - 4, gy0 - cell / 2 - 8
    px2, py2 = cx + cols * paso / 2 + 4, gy0 + (filas - 1) * cell + cell / 2 + 8
    lienzo.create_image((px1 + px2) / 2, (py1 + py2) / 2, image=foto_tarjeta(px2 - px1, py2 - py1, 18), tags="pantalla")
    for k, w in enumerate(q["o"]):
        if w in sel:                                          # las señas ya usadas dejan su lugar vacío
            continue
        gx = cx + ((k % cols) - (cols - 1) / 2) * paso
        gy = gy0 + (k // cols) * cell
        sena_t(kw(w), gx, gy, int(cell - 14), tag=f"g{k}", m=3)
        if not r:
            clic(f"g{k}", lambda w=w: elegir_con(w))
    if not r:
        yb = gy0 + (filas - 1) * cell + cell / 2 + 34
        btn("Borrar", quitar_ultima_con, cx - 130, yb, ancho=200, alto=40, secundario=True)
        btn("Comprobar", comprobar_con, cx + 130, yb, ancho=200, alto=40)


def elegir_con(w):
    if not C["resp"] and len(C["sel"]) < len(C["cola"][0]["d"]) and w not in C["sel"]:
        C["sel"].append(w)
        ejercicio_con()


def quitar_con(j):
    if not C["resp"] and j < len(C["sel"]):
        del C["sel"][j]
        ejercicio_con()


def quitar_ultima_con():
    if not C["resp"] and C["sel"]:
        C["sel"].pop()
        ejercicio_con()


# ---------------- Etapa 4: Empareja ----------------
PAR_COLORES = [COLOR_BOTON, P_CELESTE, P_PETROLEO, P_CELESTE_CLARO]       # un color de la paleta para cada pareja


def color_par(w):
    """Color de la pareja ya formada (None si todavía no se une)."""
    i = C["par"].setdefault("col", {}).get(w)
    return None if i is None else PAR_COLORES[i % len(PAR_COLORES)]


def borde_par(lado, w):
    par = C["par"]
    if (lado, w) in par["mal"]:
        return ROJO, 5
    if w in par["hechos"]:
        return color_par(w), 5
    if par["sel"] == (lado, w):
        return PAR_COLORES[len(par["hechos"]) % len(PAR_COLORES)], 5      # ya lleva el color que tendrá su pareja
    return COLOR_BORDE_TARJETA, 2


def sombra_par(x1, y1, x2, y2, color):
    """Sombreado de color debajo de una tarjeta marcada."""
    rr(x1 - 4, y1 + 1, x2 + 4, y2 + 10, 18, fill=color, outline="")


def linea_punteada(x1, y1, x2, y2, color):
    """Línea de puntitos redondos (con borde blanco para que se vea sobre cualquier color) y un punto más grande en
    cada punta. Se dibuja punto por punto, así se ve igual en cualquier computadora."""
    largo = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(largo / 15))
    for i in range(1, n):
        x, y = x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n
        lienzo.create_oval(x - 4, y - 4, x + 4, y + 4, fill=color, outline=P_BLANCO, width=1.5, tags=("pantalla", "punto"))
    for x, y in ((x1, y1), (x2, y2)):
        lienzo.create_oval(x - 7, y - 7, x + 7, y + 7, fill=color, outline=P_BLANCO, width=2, tags=("pantalla", "punto"))


def dibujar_empareja(cx, H):
    par = C["par"]
    instruccion(cx, "Empareja cada seña con su palabra", "Toca una seña y luego su palabra: si coinciden, quedan emparejadas.")
    pitch = int(max(80, min(130, (H - 250) / 4)))
    s = pitch - 22
    y0 = 172 + pitch / 2
    xs, xp = cx - 200, cx + 190
    ys = {w: y0 + j * pitch for j, w in enumerate(par["s"])}
    yp = {w: y0 + j * pitch for j, w in enumerate(par["p"])}
    for w in par["s"]:                                             # primero las líneas: las tarjetas quedan encima
        if w in par["hechos"]:
            linea_punteada(xs + s / 2 - 4, ys[w], xp - 150 + 4, yp[w], color_par(w))
    ms = next((w for l, w in par["mal"] if l == "s"), None)          # la pareja equivocada, en rojo un instante
    mp = next((w for l, w in par["mal"] if l == "p"), None)
    if ms is not None and mp is not None:
        linea_punteada(xs + s / 2 - 4, ys[ms], xp - 150 + 4, yp[mp], ROJO)
    for j, w in enumerate(par["s"]):
        borde, anc = borde_par("s", w)
        if anc > 2:
            sombra_par(xs - s / 2, ys[w] - s / 2, xs + s / 2, ys[w] + s / 2, borde)
        sena_t(kw(w), xs, ys[w], s - 12, tag=f"ps{j}", m=6, borde=borde, ancho=anc)
        if w not in par["hechos"]:
            clic(f"ps{j}", lambda w=w: tocar_par("s", w))
    for j, w in enumerate(par["p"]):
        y = yp[w]
        borde, anc = borde_par("p", w)
        tag = f"pp{j}"
        if anc > 2:
            sombra_par(xp - 150, y - 28, xp + 150, y + 28, borde)
        card = rr(xp - 150, y - 28, xp + 150, y + 28, 18, fill=COLOR_CASILLA, outline=borde, width=anc)
        lienzo.addtag_withtag(tag, card)
        lienzo.addtag_withtag(tag, txt(xp, y, w, 14, COLOR_TEXTO_OSCURO))
        if w not in par["hechos"]:
            clic(tag, lambda w=w: tocar_par("p", w))


def tocar_par(lado, w):
    par = C["par"]
    if par["mal"] or w in par["hechos"]:
        return
    if par["sel"] is None or par["sel"][0] == lado:           # primera selección (o cambia la de ese lado)
        par["sel"] = (lado, w)
        ejercicio_con()
        return
    a, par["sel"] = par["sel"], None
    sw, pw = (w, a[1]) if lado == "s" else (a[1], w)
    if sw == pw:                                              # pareja correcta
        par.setdefault("col", {})[sw] = len(par["hechos"])      # se queda con su color de la paleta
        par["hechos"].add(sw)
        ejercicio_con()
        if len(par["hechos"]) == 4:
            tok = E["tok"]
            ventana.after(700, lambda: tok == E["tok"] and ronda_lista())
    else:                                                     # incorrecta: se marca en rojo un instante
        par["err"] += 1
        par["mal"] = {a, (lado, w)}
        ejercicio_con()
        tok = E["tok"]
        ventana.after(500, lambda: tok == E["tok"] and quitar_mal())


def quitar_mal():
    C["par"]["mal"] = set()
    ejercicio_con()


def ronda_lista():
    C["ronda"] += 1
    if C["ronda"] < C["n"]:
        C["par"] = nueva_ronda(C["i"])
        nueva(ejercicio_con)
    else:
        transicion(fin_etapa)


# ---------------- Responder / continuar ----------------
def anotar(ok, q):
    if C["modo"] == "examen":
        C["pts"] += 1 if ok else 0
        tm = C["tema"].setdefault(TEMA_EXAMEN_CON[q["t"]], [0, 0])
        tm[0] += 1 if ok else 0
        tm[1] += 1
    elif ok:
        C["ok"] += 1


def responder_con(j):
    if C["resp"]:
        return
    q = C["cola"][0]
    ok = j == q["c"]
    C["resp"] = (ok, j)
    anotar(ok, q)
    ejercicio_con()


def comprobar_con():
    if C["resp"]:
        return
    q = C["cola"][0]
    if q["t"] == "escribe":
        t = C["ent"].get().strip()
        C["txt"] = t
        if not t:
            aviso_corto(AVISO_ESCRIBE)
            return
        ok = norm(t) == norm(q["d"])
    else:
        if len(C["sel"]) < len(q["d"]):
            aviso_corto(AVISO_SELECCIONA)
            return
        ok = C["sel"] == q["d"]
    C["resp"] = (ok, None)
    anotar(ok, q)
    ejercicio_con()


def continuar_con():
    q = C["cola"].pop(0)
    if C["modo"] == "leccion" and not C["resp"][0]:
        C["cola"].append(regenerar(q))                        # lo fallado vuelve al final
    C.update(resp=None, txt="", sel=[])
    if C["cola"]:
        nueva(ejercicio_con)
    elif C["modo"] == "examen":
        transicion(examen_con_resultado)
    else:
        transicion(fin_etapa)


def fin_etapa():
    i, e = C["i"], C["etapa"]
    if not C["repaso"]:                                       # sube el progreso y se guarda en Firebase
        D["con"]["cat"][i] = max(D["con"]["cat"][i], e + 1)
        guardar_con(i)
    if C["repaso"]:                                           # repaso de una etapa ya hecha: de vuelta al mapa
        mapa_con()
    elif e >= ETAPAS_CON - 1:
        completado_cat(i)
    else:
        mapa_con()                                                     # vuelve al mapa (ya estamos dentro de una transición)
        aviso_corto(f"🎉 ¡Etapa {e + 1} de {ETAPAS_CON} completada!")


def completado_cat(i):
    E["actual"] = lambda: completado_cat(i)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    cat = CON_CATS[i]
    tarjeta(cx, cy, 580, 340, opaca=True)
    txt(cx, cy - 115, "🎉", 54, fam="Segoe UI Emoji")
    txt(cx, cy - 35, f"¡Terminaste {cat['nombre']}!", 22, COLOR_TEXTO_TITULO)
    txt(cx, cy + 10, "Señas: " + "  ·  ".join(cat["palabras"]), 11, COLOR_TEXTO_SECUNDARIO, width=520, justify="center")
    if not C.get("repaso"):
        if con_completo():
            txt(cx, cy + 62, "🔓 ¡Se desbloqueó el Examen final!", 12, COLOR_TEXTO_SECUNDARIO)
        elif i + 1 < len(CON_CATS):
            txt(cx, cy + 62, f"🔓 ¡Nueva categoría desbloqueada: {CON_CATS[i + 1]['nombre']}!", 12, COLOR_TEXTO_SECUNDARIO)
    sig = len(CON_CATS) if con_completo() else min(i + 1, len(CON_CATS) - 1)      # el mapa baja a la siguiente sección
    btn("Continuar", lambda: transicion(lambda: (M.update(sec=sig, construir=True), mapa_con())), cx, cy + 120,
        pulso=True)
    fin()
    confeti()


# ---------------- Examen final de Conocedor ----------------
def armar_examen_con():
    """20 preguntas de todas las categorías: 7 opción múltiple, 5 elegir la seña, 4 escribir y 4 frases."""
    pal = random.sample(TODAS_PALABRAS, 16)
    tipos = ["ver"] * 7 + ["elegir"] * 5 + ["escribe"] * 4
    qs = [preg(t, p, CAT_DE[p]) for t, p in zip(tipos, pal)]
    qs += [preg_frase(*f) for f in random.sample(TODAS_FRASES, 4)]
    random.shuffle(qs)
    return qs


def iniciar_examen_con():
    if not serie_libre_con(len(CON_CATS)):
        return
    M["sec"] = len(CON_CATS)
    preg_ = armar_examen_con()
    C.clear()
    C.update(modo="examen", fase="quiz", cola=preg_, n=len(preg_), pts=0, resp=None, txt="", sel=[], tema={},
             guardado=False)
    ejercicio_con()


def examen_con_resultado():
    E["actual"] = examen_con_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = C["n"], C["pts"]
    if not C.get("guardado"):                                 # se guarda una sola vez por intento
        C["guardado"] = True
        mejor = max(pts, D["con"]["examen"]["mejor"])
        D["con"]["examen"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(con_examen_mejor=mejor, con_examen_hecho=True, con_examen_aprobado=mejor >= minimo(n))
    mejor = D["con"]["examen"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in C["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO, width=560, justify="center")
    if mejor > pts:
        txt(cx, cy + 90, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(seleccion_nivel), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", lambda: transicion(mapa_con), cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar categorías", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa_con())),
                cx - 135, yb, ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_examen_con), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()
        if not C.get("aviso"):
            tok = E["tok"]

            def mostrar():
                if tok == E["tok"] and not C.get("aviso"):
                    C["aviso"] = True
                    aviso_desbloqueo([("🎓 Ir a niveles", lambda: transicion(seleccion_nivel)), ("Seguir aquí", None)],
                                     mensaje="Has desbloqueado el nivel Avanzado.")
            ventana.after(1100, mostrar)


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import db, guardar_perfil
from .animaciones import aviso_desbloqueo, barra_progreso, camino, confeti, nueva, retroalimentacion, transicion
from .navegacion import navegacion, seccion
from .numeros import cambiar_mundo, sid
from .abecedario import botones_mapa
from .avatares import AV_IMGS, avatar_seleccion, descargar_cache, foto_avatar
from .pantallas_inicio import seleccion_nivel

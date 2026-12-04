# -*- coding: utf-8 -*-
"""Números: Aprende, Escribe la cifra, Arma el número y examen final."""
import os
import math
import random
import re
import threading
import urllib.request
import unicodedata
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont
from .config import (
    minimo,
    COLOR_CASILLA, COLOR_TEXTO_OSCURO, P_BARRA, P_BLANCO, P_HIELO, P_PETROLEO,
    AVISO_EXAMEN_SOLO_SI_APRUEBA, CACHE, CAMPO_NUM, COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_BOTON_HOVER,
    COLOR_CREMA, COLOR_TARJETA, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, D, DIFICULTAD, E, EJ_POR_SUBNIVEL, EXAMEN_NUM_APRENDE,
    FUENTE_FAMILIA, GRIS, GRUPOS_NUM, IMGS, M, MODOS_NUM, MSG_EXAMEN, MUNDO, NAVI, NE, NM, NOMBRES_NUM, NSEC, CON_CATS,
    NUM_PALABRA, PREGUNTAS_EXAMEN, PREGUNTAS_EXAMEN_NUM, ROJO, SUB_APRENDE, TEMA_EXAMEN_NUM, TIPOS_NUM,
    UMBRAL_MEDIO, USUARIO, VERDE, VOCAB, XN,
)
from .base import (
    AVISO_ESCRIBE, AVISO_SELECCIONA, instruccion, aviso_corto, barra_leccion, btn, campo_texto, clic, dim, fin, foto_tarjeta, lienzo, lim, pildora, pildora_cifra, rr, sena,
    sena_t, tarjeta, txt, ventana,
)


# ---------------- Números: datos y utilidades ----------------
def sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _clave(t):
    return re.sub(r"[^a-z0-9]", "", sin_acentos(str(t)).lower())


NUM_BUSCA = {_clave(p): v for v, p in NUM_PALABRA.items()}
NUM_BUSCA.update({"ciento": 100, "cientos": 100, "diezyseis": 16, "diezysiete": 17, "diezyocho": 18, "diezynueve": 19})
SOLO_DIGITOS = (ventana.register(lambda s: s == "" or (s.isdigit() and len(s) <= 4)), "%P")


def nombre_a_valor(nombre):
    """'Dieciséis ' -> 16, 'Número 7' -> 7, '300' -> 300, 'Ciento' -> 100. None si no se reconoce."""
    t = _clave(nombre)
    m = re.search(r"\d+", t)
    if m:
        v = int(m.group())
        return v if v in NUM_PALABRA else None
    return NUM_BUSCA.get(re.sub(r"^numero", "", t))


def senas_de(n):
    """Señas con las que se arma un número:  347 -> [300, 40, 7]   215 -> [200, 15]   105 -> [100, 5]   0 -> [0]"""
    if n == 0:
        return [0]
    r, c, resto = [], n // 100 * 100, n % 100
    if c:
        r.append(c)
    if 10 <= resto <= 19:
        r.append(resto)
    else:
        if resto // 10:
            r.append(resto // 10 * 10)
        if resto % 10:
            r.append(resto % 10)
    return r


def entero(x):
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def imagen_pendiente(v):
    """Imagen provisional para un número que aún no tiene seña en Firebase (muestra la cifra)."""
    img = Image.new("RGB", (300, 300), P_HIELO)
    dr = ImageDraw.Draw(img)
    grande = chica = None
    for f in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            grande, chica = ImageFont.truetype(f, 120 if v < 100 else 96), ImageFont.truetype(f, 24)
            break
        except Exception:
            pass
    if grande is None:
        grande = chica = ImageFont.load_default()
    for texto, fuente, y, col in ((str(v), grande, 135, P_PETROLEO), ("seña pendiente", chica, 245, P_BARRA)):
        x1, y1, x2, y2 = dr.textbbox((0, 0), texto, font=fuente)
        dr.text((150 - (x2 - x1) / 2 - x1, y - (y2 - y1) / 2 - y1), texto, fill=col, font=fuente)
    return img


def bajar_imagen_num(v, url):
    try:                                                       # primero el GIF del número (senas_app/gifs_numeros.py)
        from .gifs_numeros import cargar_gif
        gif = cargar_gif(v)
        if gif is not None:
            IMGS[f"#{v}"] = gif
            return
    except Exception as e:
        print(f"No se pudo usar el GIF del número {v}: {e}")
    try:
        os.makedirs(CACHE, exist_ok=True)
        ruta = os.path.join(CACHE, f"numero_{v}.img")
        descargar_cache(ruta, url, f"número {v}")     # se vuelve a bajar solo si cambió la URL en Firebase
        img = abrir_imagen(ruta)                       # imagen fija o GIF/PNG animado
    except Exception as e:
        print(f"No se pudo cargar la imagen del número {v}: {e}")
        img = imagen_pendiente(v)
    IMGS[f"#{v}"] = img                       # las señas de números se guardan como "#0", "#16", "#300"...


def armar_numeros(docs, datos):
    urls = {}
    for x in docs:
        v = nombre_a_valor(x.get("nombre", ""))
        u = x.get("imagenUrl") or x.get("url") or x.get("gifUrl") or x.get("videoUrl")
        if v is not None and u:
            urls.setdefault(v, u)
    try:                                                       # los números con GIF cuentan como disponibles
        from .gifs_numeros import GIFS as _gifs
        for _v, _u in _gifs.items():
            urls.setdefault(_v, _u)
    except Exception as e:
        print(f"No se pudieron leer los GIF de números: {e}")
    faltan = [v for v in VOCAB if v not in urls]
    if faltan:
        print("Números sin imagen en Firebase (se muestra una provisional): " + ", ".join(map(str, faltan)))
    d = D["num"]
    d["urls"] = urls
    for modo in MODOS_NUM:
        d[modo] = [max(0, min(tope_sub(modo, i), entero(datos.get(f"{CAMPO_NUM[modo]}{i + 1}"))))
                   for i in range(n_sub(modo))]
    d["examen"] = {"mejor": max(0, entero(datos.get("num_examen_mejor"))), "hecho": bool(datos.get("num_examen_hecho"))}
    for v in VOCAB:
        if v in urls:
            threading.Thread(target=bajar_imagen_num, args=(v, urls[v]), daemon=True).start()
        else:
            IMGS[f"#{v}"] = imagen_pendiente(v)


def guardar_num(modo, i):
    guardar_perfil(**{f"{CAMPO_NUM[modo]}{i + 1}": D["num"][modo][i]})


# ---- progreso y desbloqueo ----
def n_sub(modo):
    return len(SUB_APRENDE) if modo == "apr" else len(DIFICULTAD)


def tope_sub(modo, i):
    return len(SUB_APRENDE[i][2]) if modo == "apr" else EJ_POR_SUBNIVEL


def sub_hecho(modo, i):
    return D["num"][modo][i] >= tope_sub(modo, i)


def modo_completo(modo):
    return all(sub_hecho(modo, i) for i in range(n_sub(modo)))


def sub_libre(modo, i):
    return i == 0 or sub_hecho(modo, i - 1)


def serie_libre_num(k):
    """Aprende siempre está libre; cada sección siguiente (y el examen) exige terminar TODAS las anteriores."""
    return all(modo_completo(m) for m in MODOS_NUM[:k])


def pendiente_num(k):
    return next((NOMBRES_NUM[j] for j, m in enumerate(MODOS_NUM[:k]) if not modo_completo(m)), NOMBRES_NUM[0])


def frac_modo(modo):
    tot = sum(tope_sub(modo, i) for i in range(n_sub(modo)))
    return sum(D["num"][modo]) / tot if tot else 0.0


def subs_hechos(modo):
    return sum(sub_hecho(modo, i) for i in range(n_sub(modo)))


def fracs_num():
    return [frac_modo(m) for m in MODOS_NUM]


def sub_nav_num(k):
    if not serie_libre_num(k):
        return "🔒 Bloqueado"
    if k == 3:
        ex = D["num"]["examen"]
        return f"Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_NUM}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_NUM} preguntas"
    m = MODOS_NUM[k]
    return f"{subs_hechos(m)}/{n_sub(m)} subniveles"


def texto_progreso_num(sec):
    if sec == 0:
        tot = sum(len(g) for _, _, g in SUB_APRENDE)
        return f"🔢 {sum(D['num']['apr'])}/{tot} números"
    if sec == 3:
        ex = D["num"]["examen"]
        return f"🏆 Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN_NUM}" if ex["hecho"] else "🏆 Examen final"
    m = MODOS_NUM[sec]
    return f"{'✍️' if m == 'esc' else '🧩'} {subs_hechos(m)}/{n_sub(m)} subniveles"


# ---- cambio entre el mundo del abecedario y el de números (cada uno recuerda su sección) ----
def es_num():
    return MUNDO["k"] == "num"


def es_con():
    return MUNDO["k"] == "con"


def es_ava():
    return MUNDO["k"] == "ava"


def es_a3():
    return MUNDO["k"] == "ava3"


def es_a1():
    return MUNDO["k"] == "ava1"


def nsec():
    """Cuántas secciones tiene el mapa que se está viendo (Abecedario y Números: 4; Conocedor: una por categoría + examen)."""
    return len(CON_CATS) + 1 if es_con() else (len(AVA_SECS) + 1 if es_ava() else (len(A1_SECS) + 1 if es_a1() else (2 if es_a3() else NSEC)))


def sid(k):
    """Id del camino / barra / avatar de la sección k (los de cada mundo no chocan entre sí)."""
    return 10 + k if es_num() else (20 + k if es_con() else (40 + k if es_ava() else (50 + k if es_a1() else (60 + k if es_a3() else k))))


def mapa_actual():
    return mapa_num if es_num() else (mapa_con if es_con() else (mapa_ava if es_ava() else (mapa_ava1 if es_a1() else (mapa_ava3 if es_a3() else mapa))))


def en_mapa():
    return E["actual"] is mapa_actual()


def cambiar_mundo(k):
    if MUNDO["k"] == k:
        return
    M["sec_" + MUNDO["k"]] = M["sec"]
    MUNDO["k"] = k
    M["sec"] = M.get("sec_" + k, 0)
    M["nav_f"] = M["nav_esc"] = None
    NAVI["d"], NAVI["fl"] = [], []                 # el menú lateral vuelve a entrar con su animación


def entrar_numeros():
    M["construir"] = True
    mapa_num()


def ir_abecedario():
    M["construir"] = True
    mapa()


# ---------------- Números: mapa con 4 secciones (Aprende / Escribe / Arma / Examen) ----------------
def mapa_num():
    cambiar_mundo("num")
    E["actual"] = mapa_num
    lim()
    W, H = dim()
    cx = W / 2
    construir = M.pop("construir", False)
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(mapa_num)))
    pildora(W - 250, 34, texto_progreso_num(M["sec"]), 220)
    antes = set(lienzo.find_all())                         # usuario y contador no se deslizan
    serie_num("apr", 0, construir and M["sec"] == 0)
    for it in set(lienzo.find_all()) - antes:
        lienzo.addtag_withtag("desliz", it)
    seccion(1, lambda: serie_num("esc", 1, construir and M["sec"] == 1))
    seccion(2, lambda: serie_num("arm", 2, construir and M["sec"] == 2))
    seccion(3, lambda: serie_examen_num(construir and M["sec"] == 3))
    lienzo.move("desliz", 0, -M["sec"] * H)
    navegacion(W, H)
    botones_mapa(lambda: cambio_seccion(ir_abecedario, "🔤", "Abecedario", -1), "🔤 Abecedario", general=True)
    fin()


def serie_num(modo, k, anim=False):
    W, H = dim()
    cx = W / 2
    txt(cx, 58, "Números", 34, sombra=True)
    txt(cx, 100, NOMBRES_NUM[k] if k else "Aprende números", 15, COLOR_CREMA)
    barra_progreso(cx, frac_modo(modo), f"n{k}", sid(k))
    subs = SUB_APRENDE if modo == "apr" else DIFICULTAD
    N, prog = len(subs), D["num"][modo]
    actual = next((i for i in range(N) if not sub_hecho(modo, i)), None)
    sec_libre = serie_libre_num(k)
    nodos = []
    for i, (et, _, _) in enumerate(subs):
        p, n = prog[i], tope_sub(modo, i)
        libre = sec_libre and sub_libre(modo, i)
        col, sim = (COLOR_TARJETA, "✓") if p >= n else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
        if modo == "apr":
            cmd = lambda i=i: transicion(lambda: iniciar_nivel_num(i))
        else:
            cmd = lambda i=i: transicion(lambda: iniciar_sub_num(modo, i))
        nodos.append({"col": col, "sim": sim, "libre": libre, "frac": p / n, "actual": sec_libre and i == actual,
                      "t1": f"Subnivel {i + 1}", "t2": f"{et}   ({p}/{n})", "cmd": cmd if libre else None})
    camino(nodos, sid(k), anim)


def serie_examen_num(anim=False):
    W, H = dim()
    cx = W / 2
    ex, libre = D["num"]["examen"], serie_libre_num(3)
    txt(cx, 58, "Números", 34, sombra=True)
    txt(cx, 100, "Examen final", 15, COLOR_CREMA)
    barra_progreso(cx, min(1.0, ex["mejor"] / PREGUNTAS_EXAMEN_NUM), "n3", sid(3))
    perfecto = ex["hecho"] and ex["mejor"] >= minimo(PREGUNTAS_EXAMEN_NUM)
    col, sim = (COLOR_TARJETA, "🏆") if perfecto else ((COLOR_BOTON, "🏆") if libre else (GRIS, "🔒"))
    t2 = f"Mejor puntaje: {ex['mejor']}/{PREGUNTAS_EXAMEN_NUM}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN_NUM} preguntas"
    camino([{"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": libre and not perfecto,
             "t1": "Examen final", "t2": t2, "cmd": (lambda: transicion(iniciar_examen_num)) if libre else None}],
           sid(3), anim)


# ---------------- Sección 1 · Aprende números (estudio + ejercicios variados) ----------------
def iniciar_nivel_num(i):
    if not sub_libre("apr", i):
        return
    M["sec"] = 0
    g, p = SUB_APRENDE[i][2], D["num"]["apr"][i]
    repaso = p >= len(g)
    resto = list(g) if repaso else list(g[p:])
    NM.clear()
    NM.update(i=i, resto=resto, n=len(resto), fase="estudio", k=0, ok=0, resp=None, opc=[], tipo=None,
              cola=random.sample(resto, len(resto)), repaso=repaso)
    leccion_num()


def preparar_num():
    """Elige las opciones (del subnivel actual y los anteriores) y un tipo de ejercicio distinto al anterior."""
    v = NM["cola"][0]
    propios = [x for x in SUB_APRENDE[NM["i"]][2] if x != v]
    previos = [x for _, _, g in SUB_APRENDE[:NM["i"]] for x in g]
    pool = propios + previos if len(propios) < 3 else propios
    o = random.sample(pool, min(3, len(pool))) + [v]
    random.shuffle(o)
    tipos = [t for t in TIPOS_NUM if t != NM.get("tipo")] or TIPOS_NUM
    NM["tipo"], NM["opc"] = random.choice(tipos), o


def leccion_num():
    E["actual"] = leccion_num
    lim()
    W, H = dim()
    cx = W / 2
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_num))
    barra_leccion((NM["k"] if NM["fase"] == "estudio" else NM["n"] + NM["ok"]) / (2 * NM["n"]))
    tarjeta(cx, (66 + H - 30) / 2, min(700, W - 80), H - 96, opaca=True)

    if NM["fase"] == "estudio":
        v = NM["resto"][NM["k"]]
        lado = int(min(300, H * 0.36))
        instruccion(cx, "Aprende la seña de este número", "Observa bien la mano y repítela con la tuya antes de continuar.")
        sena(f"#{v}", cx, 162 + lado / 2, lado)
        by = 162 + lado + 62
        w = 70 + 24 * len(str(v))                                # la cifra va en una píldora
        px = cx - 90
        rr(px - w / 2, by - 36, px + w / 2, by + 36, 30, fill=COLOR_BOTON, outline="white", width=4)
        txt(px, by, str(v), 34)
        txt(px + w / 2 + 22, by, NUM_PALABRA[v], 26, COLOR_TEXTO_TITULO, anchor="w")
        ultimo = NM["k"] == NM["n"] - 1
        btn("¡A practicar!" if ultimo else "Siguiente", avanzar_estudio_num, cx, H - 90, pulso=True)
    else:
        v = NM["cola"][0]
        if not NM["opc"]:
            preparar_num()
        r, tipo = NM["resp"], NM["tipo"]
        if tipo == "num_sena":                                   # ves la cifra y eliges la seña
            instruccion(cx, "¿Cuál es la seña de este número?", "Mira el número y toca la seña que lo representa.")
            pildora_cifra(cx, 185, v, 36, 74)
            s = int(max(70, min(160, (H - 370 - 26) / 2)))
            for j, o in enumerate(NM["opc"]):
                gx = cx + (-1 if j % 2 == 0 else 1) * (s / 2 + 16)
                gy = 244 + s / 2 + 10 + (j // 2) * (s + 24)
                borde, ancho = COLOR_BORDE_TARJETA, 2
                if r and o == v:
                    borde, ancho = VERDE, 6
                elif r and o == r[1]:
                    borde, ancho = ROJO, 6
                sena_t(f"#{o}", gx, gy, s - 16, tag=f"op{j}", m=8, borde=borde, ancho=ancho)
                clic(f"op{j}", lambda o=o: responder_num(o))
        else:
            lado = int(min(280, H * 0.33))
            if tipo == "sena_num":                                # mismo formato que los ejercicios del abecedario
                instruccion(cx, "¿Qué número es esta seña?", "Mira la mano y toca el número que representa.")
            else:
                instruccion(cx, "¿Cómo se escribe este número?", "Mira la mano y toca el nombre del número que representa.")
            sena(f"#{v}", cx, 162 + lado / 2, lado)
            y0 = 210 + lado
            for j, o in enumerate(NM["opc"]):
                col, hov = COLOR_BOTON, COLOR_BOTON_HOVER
                if r and o == v:
                    col = hov = VERDE
                elif r and o == r[1]:
                    col = hov = ROJO
                etiqueta = str(o) if tipo == "sena_num" else NUM_PALABRA[o]
                btn(etiqueta, lambda o=o: responder_num(o), cx + (-130 if j % 2 == 0 else 130), y0 + 56 * (j // 2),
                    ancho=240, alto=50, tam=18 if tipo == "sena_num" else 15, color=col, color_hover=hov,
                    color_press=hov)
        if r:
            retroalimentacion(r[0], "¡Correcto!" if r[0] else f"Incorrecto. Era el {v} ({NUM_PALABRA[v]})",
                              "Continuar", siguiente_num)
    fin()


def avanzar_estudio_num():
    if NM["k"] < NM["n"] - 1:
        NM["k"] += 1
    else:
        NM["fase"] = "quiz"
    nueva(leccion_num)


def responder_num(o):
    if NM["resp"]:
        return
    v = NM["cola"][0]
    NM["resp"] = (o == v, o)
    if o == v:
        NM["ok"] += 1
        if not NM["repaso"]:                       # sube el progreso y se guarda en Firebase
            D["num"]["apr"][NM["i"]] += 1
            guardar_num("apr", NM["i"])
    leccion_num()


def siguiente_num():
    ok = NM["resp"][0]
    item = NM["cola"].pop(0)
    if not ok:
        NM["cola"].append(item)                    # el número fallado vuelve al final
    NM["resp"], NM["opc"] = None, []
    nueva(leccion_num) if NM["cola"] else transicion(lambda: completado_sub_num("apr", NM["i"]))


# ---------------- Secciones 2 y 3 · Escribe la cifra / Arma el número ----------------
def iniciar_sub_num(modo, i):
    k = MODOS_NUM.index(modo)
    if not (serie_libre_num(k) and sub_libre(modo, i)):
        return
    M["sec"] = k
    p = D["num"][modo][i]
    repaso = p >= EJ_POR_SUBNIVEL
    faltan = EJ_POR_SUBNIVEL if repaso else EJ_POR_SUBNIVEL - p
    pool = DIFICULTAD[i][2]
    NE.clear()
    NE.update(modo=modo, i=i, cola=random.sample(pool, min(faltan, len(pool))), ok=0, resp=None, txt="", sel=[],
              repaso=repaso)
    NE["n"] = len(NE["cola"])
    ejercicio_num()


def ejercicio_num():
    E["actual"] = ejercicio_num
    lim()
    W, H = dim()
    cx = W / 2
    modo, r, v = NE["modo"], NE["resp"], NE["cola"][0]
    partes = senas_de(v)
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_num))
    barra_leccion(NE["ok"] / NE["n"])
    cw = min(900, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    txt(cx, 97, f"Subnivel {NE['i'] + 1}  ·  {DIFICULTAD[NE['i']][1]}", 13, COLOR_TEXTO_SECUNDARIO)

    if modo == "esc":                                   # --- ver las señas y escribir la cifra
        m = len(partes)
        lado = int(max(90, min(210, H * 0.28, (cw - 100) / m - 40)))
        instruccion(cx, "¿Qué número forman estas señas?", "Cada seña es una cifra: léelas de izquierda a derecha y escribe el número.")
        ys = 160 + lado / 2 + 14
        for j, s in enumerate(partes):
            sena_t(f"#{s}", cx + (j - (m - 1) / 2) * (lado + 40), ys, lado, m=12)
        ye = ys + lado / 2 + 95
        txt(cx, ye - 48, "Escribe la cifra con números:", 11, COLOR_TEXTO_SECUNDARIO)
        ent = tk.Entry(lienzo, font=(FUENTE_FAMILIA, 24, "bold"), justify="center", bg=P_BLANCO, fg=COLOR_TEXTO_OSCURO,
                       relief="flat", highlightthickness=3, highlightbackground=COLOR_BORDE_TARJETA,
                       highlightcolor=COLOR_BOTON, insertbackground=COLOR_TEXTO_OSCURO,
                       validate="key", validatecommand=SOLO_DIGITOS)
        ent.insert(0, NE["txt"])
        ent.bind("<KeyRelease>", lambda e: NE.__setitem__("txt", ent.get()))
        ent.bind("<Return>", lambda e: comprobar_num())
        if r is not None:
            ent.config(state="disabled", disabledbackground=P_BLANCO, disabledforeground=COLOR_TEXTO_OSCURO)
        campo_texto(cx, ye, ent, 240, 56)
        E["w"].append(ent)
        NE["ent"] = ent
        if r is None:
            ent.focus_set()
            ent.icursor("end")
            btn("Comprobar", comprobar_num, cx, ye + 80)
    else:                                               # --- ver la cifra y elegir sus señas en el panel
        sel, m = NE["sel"], len(partes)
        instruccion(cx, "Arma este número con las señas, en orden", "Toca la seña de cada cifra en orden, de izquierda a derecha.")
        pildora_cifra(cx, 182, v)
        s, ys = 74, 262
        for j in range(m):
            sx = cx + (j - (m - 1) / 2) * (s + 16)
            if j < len(sel):
                sena_t(f"#{sel[j]}", sx, ys, s - 8, tag=f"sl{j}", m=4, borde=COLOR_BOTON, ancho=3)
                if r is None:
                    clic(f"sl{j}", lambda j=j: quitar_num(j))
            else:
                rr(sx - s / 2, ys - s / 2, sx + s / 2, ys + s / 2, 14, fill=COLOR_CASILLA, outline=COLOR_BORDE_TARJETA,
                   width=2, dash=(6, 4))
        txt(cx, ys + s / 2 + 16, f"{len(sel)} de {m} señas", 10, COLOR_TEXTO_SECUNDARIO)
        top = ys + s / 2 + 34
        cell = int(max(46, min(80, (cw - 150) / 10, (H - top - 110) / 4)))
        etq = 92                                        # columna con el nombre de cada fila
        gw = etq + 10 * cell
        gy0 = top + cell / 2 + 6
        lienzo.create_image(cx, gy0 - cell / 2 + 2 * cell, image=foto_tarjeta(gw + 24, 4 * cell + 16, 18),
                            tags="pantalla")
        for f, (nom, vals) in enumerate(GRUPOS_NUM):
            gy = gy0 + f * cell
            txt(cx - gw / 2 + etq / 2, gy, nom, 10, COLOR_TEXTO_TITULO)
            x0 = cx - gw / 2 + etq + (10 - len(vals)) / 2 * cell
            for c, val in enumerate(vals):
                sena_t(f"#{val}", x0 + c * cell + cell / 2, gy, int(cell - 14), tag=f"g{val}", m=3)
                if r is None:
                    clic(f"g{val}", lambda val=val: elegir_num(val))
        if r is None:
            yb = gy0 + 3 * cell + cell / 2 + 34
            btn("Borrar", quitar_ultima_num, cx - 130, yb, ancho=200, alto=40, secundario=True)
            btn("Comprobar", comprobar_num, cx + 130, yb, ancho=200, alto=40)

    if r is not None:
        if r:
            msg = "¡Correcto!"
        elif modo == "esc":
            msg = f"Incorrecto. Era el {v}"
        else:
            msg = "Incorrecto. Era " + " + ".join(map(str, partes))
        retroalimentacion(r, msg, "Continuar", continuar_num)
    fin()


def elegir_num(val):
    if NE["resp"] is None and len(NE["sel"]) < len(senas_de(NE["cola"][0])):
        NE["sel"].append(val)
        ejercicio_num()


def quitar_num(j):
    if NE["resp"] is None and j < len(NE["sel"]):
        del NE["sel"][j]
        ejercicio_num()


def quitar_ultima_num():
    if NE["resp"] is None and NE["sel"]:
        NE["sel"].pop()
        ejercicio_num()


def comprobar_num():
    if NE["resp"] is not None:
        return
    v = NE["cola"][0]
    if NE["modo"] == "esc":
        t = NE["ent"].get().strip()
        NE["txt"] = t
        if not t:
            aviso_corto(AVISO_ESCRIBE)
            return
        ok = int(t) == v
    else:
        if len(NE["sel"]) < len(senas_de(v)):
            aviso_corto(AVISO_SELECCIONA)
            return
        ok = NE["sel"] == senas_de(v)
    NE["resp"] = ok
    if ok:
        NE["ok"] += 1
        if not NE["repaso"]:
            prog = D["num"][NE["modo"]]
            prog[NE["i"]] = min(EJ_POR_SUBNIVEL, prog[NE["i"]] + 1)
            guardar_num(NE["modo"], NE["i"])
    ejercicio_num()


def continuar_num():
    v = NE["cola"].pop(0)
    if not NE["resp"]:                                  # fallaste: llega otro número del mismo subnivel
        pool = [x for x in DIFICULTAD[NE["i"]][2] if x != v and x not in NE["cola"]] or [v]
        NE["cola"].append(random.choice(pool))
    NE.update(resp=None, txt="", sel=[])
    if NE["cola"]:
        nueva(ejercicio_num)
    else:
        transicion(lambda: completado_sub_num(NE["modo"], NE["i"]))


def completado_sub_num(modo, i):
    E["actual"] = lambda: completado_sub_num(modo, i)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    k = MODOS_NUM.index(modo)
    repaso = (NM if modo == "apr" else NE).get("repaso")
    tarjeta(cx, cy, 580, 340, opaca=True)
    txt(cx, cy - 115, "🎉", 54, fam="Segoe UI Emoji")
    if modo_completo(modo) and i == n_sub(modo) - 1:
        titulo = f"¡Terminaste {NOMBRES_NUM[k] if k else 'Aprende números'}!"
    else:
        titulo = f"¡Subnivel {i + 1} completado!"
    txt(cx, cy - 35, titulo, 22, COLOR_TEXTO_TITULO)
    if modo == "apr":
        det = "Números: " + "  ".join(map(str, SUB_APRENDE[i][2]))
    else:
        det = f"{DIFICULTAD[i][0]}  ·  {DIFICULTAD[i][1]}"
    txt(cx, cy + 10, det, 13, COLOR_TEXTO_SECUNDARIO)
    if not repaso:
        if i + 1 < n_sub(modo):
            txt(cx, cy + 50, "🔓 ¡Nuevo subnivel desbloqueado!", 12, COLOR_TEXTO_SECUNDARIO)
        elif modo_completo(modo):
            txt(cx, cy + 50, f"🔓 ¡Se desbloqueó {NOMBRES_NUM[k + 1]}!", 12, COLOR_TEXTO_SECUNDARIO)
    btn("Continuar", lambda: transicion(mapa_num), cx, cy + 110, pulso=True)
    fin()
    confeti()


# ---------------- Sección 4 · Examen final de números ----------------
def grupo_de(v):
    return next(vals for _, vals in GRUPOS_NUM if v in vals)


def opciones_vocab(v):
    """3 señas/cifras del mismo grupo que v (unidades, decenas, 11-19 o centenas) + la correcta."""
    o = random.sample([x for x in grupo_de(v) if x != v], 3) + [v]
    random.shuffle(o)
    return o


def parecidos(v, pool, n):
    """Números que se arman con casi las mismas señas que v (sirven de respuesta incorrecta creíble)."""
    sv = senas_de(v)
    cand = [x for x in pool if x != v and len(senas_de(x)) == len(sv)
            and len(set(senas_de(x)) & set(sv)) >= len(sv) - 1]
    if len(cand) < n:
        cand = [x for x in pool if x != v]
    return random.sample(cand, min(n, len(cand)))


def armar_examen_num():
    """Aprende (seña -> cifra y cifra -> seña), luego un número de cada subnivel de Escribe la cifra
    y otro de cada subnivel de Arma el número (de menor a mayor dificultad)."""
    apr = []
    for j, v in enumerate(random.sample(VOCAB, EXAMEN_NUM_APRENDE)):
        o = opciones_vocab(v)
        apr.append({"t": "ver" if j < EXAMEN_NUM_APRENDE // 2 else "elegir", "d": v, "o": o, "c": o.index(v)})
    random.shuffle(apr)
    esc, arm = [], []
    for _, _, pool in DIFICULTAD:
        a, b = random.sample(pool, 2)
        esc.append({"t": "escribe", "d": a})
        o = [b] + parecidos(b, pool, 2)
        random.shuffle(o)
        arm.append({"t": "arma", "d": b, "o": o, "c": o.index(b)})
    return apr + esc + arm


def iniciar_examen_num():
    if not serie_libre_num(3):
        return
    M["sec"] = 3
    XN.clear()
    XN.update(k=0, pts=0, preg=armar_examen_num(), resp=None, tema={}, guardado=False, txt="")
    examen_num_pregunta()


def examen_num_pregunta():
    E["actual"] = examen_num_pregunta
    lim()
    W, H = dim()
    cx = W / 2
    k, preg, r = XN["k"], XN["preg"], XN["resp"]
    n, q = len(preg), preg[k]
    t, d = q["t"], q["d"]
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa_num))
    barra_leccion((k + (1 if r else 0)) / n)
    cw = min(760, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    txt(cx, 97, f"Pregunta {k + 1} de {n}   ·   {TEMA_EXAMEN_NUM[t]}", 13, COLOR_TEXTO_SECUNDARIO)

    dibujar_preg_num(q, r, cx, cw, H, XN, responder_exn, comprobar_exn)

    if r:
        retroalimentacion(r[0], "¡Correcto!" if r[0] else fallo_num(q), "Ver resultado" if k == n - 1 else "Continuar",
                          siguiente_exn)
    fin()


def dibujar_preg_num(q, r, cx, cw, H, S, responder, comprobar):
    """Dibuja el contenido de una pregunta del examen de números (la usan el examen de Números y el general).
    q = pregunta, r = respuesta dada (ok, elección) o None, S = estado con 'txt' y 'ent' (cuadro de texto)."""
    t, d = q["t"], q["d"]
    def marco(j):
        if r and j == q.get("c"):
            return VERDE, 5
        if r and j == r[1]:
            return ROJO, 5
        return COLOR_BORDE_TARJETA, 2

    if t == "ver":                                          # seña -> cifra
        lado = int(min(250, H * 0.29))
        instruccion(cx, "¿Qué número es esta seña?", "Mira la mano y toca el número que representa.")
        sena(f"#{d}", cx, 160 + lado / 2, lado)
        y0 = 160 + lado + 58
        for j, o in enumerate(q["o"]):
            col = hov = VERDE if r and j == q["c"] else (ROJO if r and j == r[1] else None)
            btn(str(o), lambda j=j: responder(j), cx + (-130 if j % 2 == 0 else 130), y0 + 56 * (j // 2),
                ancho=240, alto=50, tam=18, color=col or COLOR_BOTON, color_hover=hov or COLOR_BOTON_HOVER,
                color_press=hov or COLOR_BOTON_HOVER)
    elif t == "elegir":                                     # cifra -> seña
        instruccion(cx, "¿Cuál es la seña de este número?", "Mira el número y toca la seña que lo representa.")
        pildora_cifra(cx, 192, d)
        s = int(max(70, min(150, (H - 400) / 2)))
        for j, o in enumerate(q["o"]):
            borde, anc = marco(j)
            gx = cx + (-1 if j % 2 == 0 else 1) * (s / 2 + 16)
            gy = 240 + s / 2 + 10 + (j // 2) * (s + 24)
            sena_t(f"#{o}", gx, gy, s - 16, tag=f"op{j}", m=8, borde=borde, ancho=anc)
            if not r:
                clic(f"op{j}", lambda j=j: responder(j))
    elif t == "escribe":                                    # secuencia de señas -> escribir la cifra
        partes = senas_de(d)
        m = len(partes)
        lado = int(max(80, min(170, H * 0.24, (cw - 100) / m - 40)))
        instruccion(cx, "Escribe la cifra que forman estas señas", "Cada seña es una cifra: escribe el número completo con dígitos.")
        ys = 166 + lado / 2
        for j, s in enumerate(partes):
            sena_t(f"#{s}", cx + (j - (m - 1) / 2) * (lado + 40), ys, lado, m=10)
        ye = ys + lado / 2 + 70
        ent = tk.Entry(lienzo, font=(FUENTE_FAMILIA, 24, "bold"), justify="center", bg=P_BLANCO, fg=COLOR_TEXTO_OSCURO,
                       relief="flat", highlightthickness=3, highlightbackground=COLOR_BORDE_TARJETA,
                       highlightcolor=COLOR_BOTON, insertbackground=COLOR_TEXTO_OSCURO,
                       validate="key", validatecommand=SOLO_DIGITOS)
        ent.insert(0, S["txt"])
        ent.bind("<KeyRelease>", lambda e: S.__setitem__("txt", ent.get()))
        ent.bind("<Return>", lambda e: comprobar())
        if r:
            ent.config(state="disabled", disabledbackground=P_BLANCO,
                       disabledforeground=VERDE if r[0] else ROJO)
        campo_texto(cx, ye, ent, 240, 56)
        E["w"].append(ent)
        S["ent"] = ent
        if not r:
            ent.focus_set()
            ent.icursor("end")
            btn("Comprobar", comprobar, cx, ye + 76)
    else:                                                   # arma: elegir la secuencia de señas correcta
        instruccion(cx, "¿Con qué señas se arma este número, en orden?", "Toca la seña de cada cifra en orden, de izquierda a derecha.")
        pildora_cifra(cx, 192, d)
        mo = len(q["o"])
        rh = int(max(70, min(120, (H - 380) / mo)))
        for j, w in enumerate(q["o"]):
            partes = senas_de(w)
            yc, nl = 246 + rh * j + rh / 2, len(partes)
            lado = int(max(30, min(84, rh - 30)))
            borde, anc = marco(j)
            tg = f"op{j}"
            card = rr(cx - (cw - 100) / 2, yc - rh / 2 + 5, cx + (cw - 100) / 2, yc + rh / 2 - 5, 18,
                      fill=COLOR_CASILLA, outline=borde, width=anc)
            lienzo.addtag_withtag(tg, card)
            for i2, s in enumerate(partes):
                sena_t(f"#{s}", cx + (i2 - (nl - 1) / 2) * (lado + 22), yc, lado, tag=tg, m=3)
            if not r:
                clic(tg, lambda j=j: responder(j))


def fallo_num(q):
    return f"Incorrecto. Era el {q['d']}" if q["t"] in ("ver", "escribe") else "Incorrecto. La correcta está en verde"


def anotar_exn(ok, eleccion):
    q = XN["preg"][XN["k"]]
    XN["resp"] = (ok, eleccion)
    XN["pts"] += 1 if ok else 0
    tm = XN["tema"].setdefault(TEMA_EXAMEN_NUM[q["t"]], [0, 0])
    tm[0] += 1 if ok else 0
    tm[1] += 1
    examen_num_pregunta()


def responder_exn(j):
    if not XN["resp"]:
        anotar_exn(j == XN["preg"][XN["k"]]["c"], j)


def comprobar_exn():
    if XN["resp"]:
        return
    t = XN["ent"].get().strip()
    XN["txt"] = t
    if t:
        anotar_exn(int(t) == XN["preg"][XN["k"]]["d"], t)
    else:
        aviso_corto(AVISO_ESCRIBE)


def siguiente_exn():
    XN["k"] += 1
    XN.update(resp=None, txt="")
    if XN["k"] < len(XN["preg"]):
        nueva(examen_num_pregunta)
    else:
        transicion(examen_num_resultado)


def examen_num_resultado():
    E["actual"] = examen_num_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = len(XN["preg"]), XN["pts"]
    if not XN.get("guardado"):                               # se guarda una sola vez por intento
        XN["guardado"] = True
        mejor = max(pts, D["num"]["examen"]["mejor"])
        D["num"]["examen"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(num_examen_mejor=mejor, num_examen_hecho=True, num_examen_aprobado=mejor >= minimo(n))
    mejor = D["num"]["examen"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in XN["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO)
    if mejor > pts:
        txt(cx, cy + 76, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(mapa_num), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", lambda: transicion(mapa_num), cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar lecciones", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa_num())),
                cx - 135, yb, ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_examen_num), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()
    if (nivel == "perfecto" or not AVISO_EXAMEN_SOLO_SI_APRUEBA) and not XN.get("aviso"):
        tok = E["tok"]

        def mostrar():
            if tok == E["tok"] and not XN.get("aviso"):
                XN["aviso"] = True
                aviso_desbloqueo([("Continuar", None)])
        ventana.after(1100, mostrar)


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import guardar_perfil
from .animaciones import (
    aviso_desbloqueo, barra_progreso, camino, cambio_seccion, confeti, nueva, retroalimentacion, transicion,
)
from .navegacion import navegacion, seccion
from .abecedario import botones_mapa, mapa
from .conocedor import abrir_imagen, mapa_con
from .avanzado import AVA_SECS, mapa_ava
from .avanzado1 import A1_SECS, mapa_ava1
from .avanzado3 import mapa_ava3
from .avatares import AV_IMGS, avatar_seleccion, descargar_cache, foto_avatar
from .pantallas_inicio import bienvenida

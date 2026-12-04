# -*- coding: utf-8 -*-
"""Abecedario: mapa, lecciones, Forma palabras, Identifica la palabra y examen final."""
import math
import random
import threading
import tkinter as tk
from tkinter import font as tkfont
from .config import (
    minimo,
    COLOR_CASILLA, COLOR_TEXTO_OSCURO, P_BLANCO,
    AVISO_EXAMEN_SOLO_SI_APRUEBA, CFG, COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_BOTON_HOVER, COLOR_CREMA, COLOR_TARJETA, COLOR_TEXTO_SECUNDARIO,
    COLOR_TEXTO_TITULO, D, E, EXAMEN_PALABRAS, FUENTE_FAMILIA, GRIS, L, M, MSG_EXAMEN, NOMBRE_LETRA, P,
    PREGUNTAS_EXAMEN, ROJO, SEC, SUBTITULO_ABC, TEMA_EXAMEN, UID, UMBRAL_MEDIO, USUARIO, VERDE, X,
)
from .base import (
    AVISO_ESCRIBE, AVISO_SELECCIONA, instruccion, aviso_corto, barra_leccion, btn, campo_texto, clic, dim, fin, foto_tarjeta, lienzo, lim, pildora, pildora_cifra, rr, sena,
    sena_t, tarjeta, txt, ventana,
)

TIPOS_ABC = ["sena_letra", "letra_sena"]           # seña -> letra / letra -> seña (como en Números)
NOMBRES_ABC = ["Abecedario", "Palabras", "Identificar", "Examen final"]


# ---------------- Pantalla 2: Mapa de niveles ----------------
def desbloqueado(i):
    return i == 0 or D["prog"][i - 1] >= len(D["niveles"][i - 1])


def texto_progreso(sec):
    """Texto del contador de arriba a la derecha según el modo de juego que se está viendo."""
    if sec == 1:
        return f"🧩 {sum(D['pal']['prog'])}/{len(D['pal']['lista'])} palabras"
    if sec == 2:
        return f"🔍 {sum(D['ide']['prog'])}/{len(D['ide']['lista'])} identificadas"
    if sec == 3:
        ex = D["examen"]
        return f"🏆 Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN}" if ex["hecho"] else "🏆 Examen final"
    return f"⭐ {sum(D['prog'])}/{len(D['senas'])} letras"


def mapa():
    cambiar_mundo("abc")
    E["actual"] = mapa
    lim()
    W, H = dim()
    cx = W / 2
    antes = set(lienzo.find_all())
    construir = M.pop("construir", False)          # True justo después de bajar a otra serie
    N, hechas, total = len(D["niveles"]), sum(D["prog"]), len(D["senas"])
    txt(cx, 58, "Abecedario", 34, sombra=True)
    txt(cx, 100, SUBTITULO_ABC, 15, COLOR_CREMA)
    barra_progreso(cx, hechas / total if total else 0, "abc", 0)
    a = set(lienzo.find_all())
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(mapa)))
    pildora(W - 250, 34, texto_progreso(M["sec"]), 220)       # cambia según el modo: letras / palabras / identificadas
    fijos = set(lienzo.find_all()) - a          # usuario y contador no se deslizan

    if N:
        actual = next((i for i in range(N) if D["prog"][i] < len(D["niveles"][i])), None)
        nodos = []
        for i in range(N):
            niv, p = D["niveles"][i], D["prog"][i]
            n = len(niv)
            libre = desbloqueado(i)
            col, sim = (COLOR_TARJETA, "✓") if p >= n else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
            nodos.append({"col": col, "sim": sim, "libre": libre, "frac": p / n, "actual": i == actual,
                          "t1": f"Nivel {i + 1}", "t2": f"{niv[0][0]} – {niv[-1][0]}   ({p}/{n})",
                          "cmd": (lambda i=i: transicion(lambda: iniciar_nivel(i))) if libre else None})
        camino(nodos, 0, construir and M["sec"] == 0)
    for it in set(lienzo.find_all()) - antes - fijos:           # serie 1 (abecedario): solo se etiqueta
        lienzo.addtag_withtag("desliz", it)
    seccion(1, lambda: serie_palabras("pal", "Forma palabras", "palabras descifradas", construir and M["sec"] == 1))
    seccion(2, lambda: serie_palabras("ide", "Identifica la palabra", "palabras identificadas", construir and M["sec"] == 2))
    seccion(3, lambda: serie_examen(construir and M["sec"] == 3))
    lienzo.move("desliz", 0, -M["sec"] * H)
    navegacion(W, H)
    botones_mapa(lambda: cambio_seccion(entrar_numeros, "🔢", "Números", 1), "🔢 Números", general=True)
    fin()


def botones_mapa(cambiar=None, texto="", general=False):
    """Botones de abajo del mapa, juntos y centrados: "Volver" (a la pantalla de niveles), el de cambiar de sección
    (Abecedario <-> Números) y, en Principiante, el del examen general."""
    W, H = dim()
    sep = 20
    items = [("Volver", lambda: transicion(seleccion_nivel), 160, True)]
    if cambiar:
        items.append((texto, cambiar, 190, False))
    if general:
        items.append(("🏆 Examen general", abrir_general, 230, False))
    x = W / 2 - (sum(a for _, _, a, _ in items) + sep * (len(items) - 1)) / 2
    for nombre, cmd, a, sec in items:
        btn(nombre, cmd, x + a / 2, H - 60, ancho=a, alto=40, secundario=sec)
        x += a + sep


# ---------------- Pantalla 3: Lección (estudio + quiz) ----------------
def iniciar_nivel(i):
    niv, p = D["niveles"][i], D["prog"][i]
    repaso = p >= len(niv)
    resto = niv if repaso else niv[p:]
    L.clear()
    L.update(i=i, resto=resto, n=len(resto), fase="estudio", k=0, ok=0, resp=None, opc=[], tipo=None,
             cola=random.sample(resto, len(resto)), repaso=repaso)
    leccion()


def opciones(letra):
    pool = [l for niv in D["niveles"][:L["i"] + 1] for l, _ in niv if l != letra]
    if len(pool) < 3:
        pool = [l for l, _ in D["senas"] if l != letra]
    o = random.sample(pool, min(3, len(pool))) + [letra]
    random.shuffle(o)
    return o


def preparar_abc():
    """Elige las opciones y un tipo de ejercicio distinto al anterior (igual que en Aprende números)."""
    L["opc"] = opciones(L["cola"][0][0])
    L["tipo"] = random.choice([t for t in TIPOS_ABC if t != L.get("tipo")] or TIPOS_ABC)


def leccion():
    E["actual"] = leccion
    lim()
    W, H = dim()
    cx = W / 2
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa))
    barra_leccion((L["k"] if L["fase"] == "estudio" else L["n"] + L["ok"]) / (2 * L["n"]))
    tarjeta(cx, (66 + H - 30) / 2, min(700, W - 80), H - 96, opaca=True)

    if L["fase"] == "estudio":
        letra = L["resto"][L["k"]][0]
        lado = int(min(300, H * 0.36))
        instruccion(cx, "Aprende la seña de esta letra", "Observa cómo se coloca la mano y repítela con la tuya antes de continuar.")
        sena(letra, cx, 162 + lado / 2, lado)
        by = 162 + lado + 62
        nombre = f"Letra «{NOMBRE_LETRA.get(letra, letra.lower())}»"
        w = 70 + 24 * len(letra)                                 # la letra va en una píldora (como la cifra)
        total = w + 22 + tkfont.Font(family=FUENTE_FAMILIA, size=26, weight="bold").measure(nombre)
        px = cx - total / 2 + w / 2
        rr(px - w / 2, by - 36, px + w / 2, by + 36, 30, fill=COLOR_BOTON, outline="white", width=4)
        txt(px, by, letra, 34)
        txt(px + w / 2 + 22, by, nombre, 26, COLOR_TEXTO_TITULO, anchor="w")
        ultimo = L["k"] == L["n"] - 1
        btn("¡A practicar!" if ultimo else "Siguiente", avanzar_estudio, cx, H - 90, pulso=True)
    else:
        letra = L["cola"][0][0]
        if not L["opc"]:
            preparar_abc()
        r, tipo = L["resp"], L["tipo"]
        if tipo == "letra_sena":                                 # ves la letra y eliges la seña
            instruccion(cx, "¿Cuál es la seña de esta letra?", "Mira la letra y toca la imagen de la mano que la representa.")
            pildora_cifra(cx, 185, letra, 36, 74)
            s = int(max(70, min(160, (H - 370 - 26) / 2)))
            for j, o in enumerate(L["opc"]):
                gx = cx + (-1 if j % 2 == 0 else 1) * (s / 2 + 16)
                gy = 244 + s / 2 + 10 + (j // 2) * (s + 24)
                borde, ancho = COLOR_BORDE_TARJETA, 2
                if r and o == letra:
                    borde, ancho = VERDE, 6
                elif r and o == r[1]:
                    borde, ancho = ROJO, 6
                sena_t(o, gx, gy, s - 16, tag=f"op{j}", m=8, borde=borde, ancho=ancho)
                clic(f"op{j}", lambda o=o: responder(o))
        else:                                                    # ves la seña y eliges la letra
            lado = int(min(280, H * 0.33))
            instruccion(cx, "¿Qué letra es esta seña?", "Mira la mano y toca la letra que representa.")
            sena(letra, cx, 162 + lado / 2, lado)
            y0 = 210 + lado
            for j, o in enumerate(L["opc"]):
                col, hov = COLOR_BOTON, COLOR_BOTON_HOVER
                if r and o == letra:
                    col = hov = VERDE
                elif r and o == r[1]:
                    col = hov = ROJO
                btn(o, lambda o=o: responder(o), cx + (-130 if j % 2 == 0 else 130), y0 + 56 * (j // 2),
                    ancho=240, alto=50, tam=18, color=col, color_hover=hov, color_press=hov)
        if r:
            retroalimentacion(r[0], "¡Correcto!" if r[0] else f"Incorrecto. Era la letra {letra}", "Continuar", siguiente)
    fin()


def avanzar_estudio():
    if L["k"] < L["n"] - 1:
        L["k"] += 1
    else:
        L["fase"] = "quiz"
    nueva(leccion)


def responder(o):
    if L["resp"]:
        return
    letra = L["cola"][0][0]
    L["resp"] = (o == letra, o)
    if o == letra:
        L["ok"] += 1
        if not L["repaso"]:                       # sube el progreso y se guarda en Firebase
            D["prog"][L["i"]] += 1
            guardar(L["i"])
    leccion()


def siguiente():
    ok = L["resp"][0]
    item = L["cola"].pop(0)
    if not ok:
        L["cola"].append(item)                    # la letra fallada vuelve al final
    L["resp"], L["opc"] = None, []
    nueva(leccion) if L["cola"] else transicion(lambda: completado(L["i"]))


# ---------------- Pantalla 4: Nivel completado ----------------
def completado(i):
    E["actual"] = lambda: completado(i)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    todo = all(p >= len(n) for p, n in zip(D["prog"], D["niveles"]))
    tarjeta(cx, cy, 580, 340, opaca=True)
    txt(cx, cy - 115, "🎉", 54, fam="Segoe UI Emoji")
    txt(cx, cy - 35, "¡Terminaste el abecedario!" if todo else f"¡Nivel {i + 1} completado!", 22, COLOR_TEXTO_TITULO)
    txt(cx, cy + 10, "Letras: " + " ".join(l for l, _ in D["niveles"][i]), 14, COLOR_TEXTO_SECUNDARIO)
    if not L.get("repaso"):
        if i + 1 < len(D["niveles"]):
            txt(cx, cy + 50, "🔓 ¡Nuevo nivel desbloqueado!", 12, COLOR_TEXTO_SECUNDARIO)
        elif todo:
            txt(cx, cy + 50, f"🔓 ¡Se desbloqueó {NOMBRES_ABC[1]}!", 12, COLOR_TEXTO_SECUNDARIO)
    btn("Continuar", lambda: transicion(mapa), cx, cy + 110, pulso=True)
    fin()
    confeti()



# ---------------- Series 2 y 3: niveles de palabras ----------------
def serie_palabras(modo, titulo, sufijo, anim=False):
    W, H = dim()
    cx = W / 2
    lista, prog = D[modo]["lista"], D[modo]["prog"]
    N, hechas = len(lista), sum(D[modo]["prog"])
    txt(cx, 58, "Abecedario", 34, sombra=True)
    txt(cx, 100, titulo, 15, COLOR_CREMA)          # subtítulo: "Forma palabras" / "Identifica la palabra"
    if not N:
        txt(cx, H / 2, "Aún no hay palabras disponibles", 14, COLOR_CREMA)
        return
    barra_progreso(cx, hechas / N, modo, SEC[modo])
    actual = next((i for i in range(N) if not prog[i]), None)
    nodos = []
    for i in range(N):
        p = prog[i]
        libre = i == 0 or bool(prog[i - 1])
        col, sim = (COLOR_TARJETA, "✓") if p else ((COLOR_BOTON, "★") if libre else (GRIS, "🔒"))
        nodos.append({"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": i == actual,
                      "t1": f"Nivel {i + 1}", "t2": f"{len(lista[i])} letras   ({p}/1)",
                      "cmd": (lambda i=i: transicion(lambda: palabra_inicio(modo, i))) if libre else None})
    camino(nodos, SEC[modo], anim)


def guardar_serie(modo, i):
    if not (UID and db):
        return
    campo = f"{CFG[modo]['campo']}{i + 1}"
    def tarea():
        try:
            db.collection("progreso_usuarios").document(UID).set({campo: 1}, merge=True)
        except Exception as e:
            print(f"No se pudo guardar el progreso: {e}")
    threading.Thread(target=tarea, daemon=True).start()

def palabra_inicio(modo, i):
    if not serie_libre(SEC[modo]):                    # defensa extra: no se entra a un subnivel bloqueado
        return
    M["sec"] = SEC[modo]
    P.clear()
    P.update(modo=modo, i=i, txt="", sel=[], resp=None)
    palabra()


def palabra():
    E["actual"] = palabra
    lim()
    W, H = dim()
    cx = W / 2
    modo, i, r = P["modo"], P["i"], P["resp"]
    lista = D[modo]["lista"]
    w = lista[i]
    n = len(w)
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa))
    barra_leccion(sum(D[modo]["prog"]) / len(lista))
    cw = min(900, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    serie = "Forma palabras" if modo == "pal" else "Identifica la palabra"
    txt(cx, 97, f"Nivel {i + 1}  ·  {serie}  ·  {n} letras", 13, COLOR_TEXTO_SECUNDARIO)

    if modo == "pal":                                   # --- serie 2: ver las señas y escribir la palabra
        lado = int(max(60, min(150, (cw - 100) / n - 34, H * 0.2)))
        instruccion(cx, "¿Qué palabra forman estas señas?", "Cada seña es una letra: léelas de izquierda a derecha para descubrir la palabra.")
        ys = 160 + lado / 2 + 14
        for j, ch in enumerate(w):
            sena_t(ch, cx + (j - (n - 1) / 2) * (lado + 34), ys, lado, m=12)
        ye = ys + lado / 2 + 95
        txt(cx, ye - 48, "Escribe la palabra:", 11, COLOR_TEXTO_SECUNDARIO)
        ent = tk.Entry(lienzo, font=(FUENTE_FAMILIA, 22, "bold"), justify="center", bg=P_BLANCO, fg=COLOR_TEXTO_OSCURO,
                       relief="flat", highlightthickness=3, highlightbackground=COLOR_BORDE_TARJETA,
                       highlightcolor=COLOR_BOTON, insertbackground=COLOR_TEXTO_OSCURO)
        ent.insert(0, P["txt"])
        ent.bind("<KeyRelease>", lambda e: P.__setitem__("txt", ent.get()))
        ent.bind("<Return>", lambda e: comprobar())
        if r is not None:
            ent.config(state="disabled", disabledbackground=P_BLANCO, disabledforeground=COLOR_TEXTO_OSCURO)
        campo_texto(cx, ye, ent, 380, 52)
        E["w"].append(ent)
        P["ent"] = ent
        if r is None:
            ent.focus_set()
            ent.icursor("end")
            btn("Comprobar", comprobar, cx, ye + 80)
    else:                                               # --- serie 3: elegir las señas en orden
        sel = P["sel"]
        instruccion(cx, "Arma esta palabra con las señas, en orden", "Toca las señas de sus letras en orden, de la primera a la última.")
        pildora_cifra(cx, 182, " ".join(w))
        s = int(max(44, min(74, (cw - 80) / n - 16)))
        ys = 262
        for j in range(n):
            x = cx + (j - (n - 1) / 2) * (s + 16)
            if j < len(sel):
                sena_t(sel[j], x, ys, s - 8, tag=f"sl{j}", m=4, borde=COLOR_BOTON, ancho=3)
                if r is None:
                    clic(f"sl{j}", lambda j=j: quitar(j))
            else:
                rr(x - s / 2, ys - s / 2, x + s / 2, ys + s / 2, 14, fill=COLOR_CASILLA, outline=COLOR_BORDE_TARJETA,
                   width=2, dash=(6, 4))
        txt(cx, ys + s / 2 + 16, f"{len(sel)} de {n} señas", 10, COLOR_TEXTO_SECUNDARIO)
        cols = 9
        filas = math.ceil(len(D["senas"]) / cols)
        top = ys + s / 2 + 34
        cell = int(max(46, min(90, (cw - 60) / cols, (H - top - 110) / max(1, filas))))
        gy0 = top + cell / 2 + 6
        px1, py1 = cx - cols * cell / 2 - 10, gy0 - cell / 2 - 8
        px2, py2 = cx + cols * cell / 2 + 10, gy0 + (filas - 1) * cell + cell / 2 + 8
        lienzo.create_image((px1 + px2) / 2, (py1 + py2) / 2, image=foto_tarjeta(px2 - px1, py2 - py1, 18),
                            tags="pantalla")
        for k, (l, _) in enumerate(D["senas"]):
            gx = cx + ((k % cols) - (cols - 1) / 2) * cell
            gy = gy0 + (k // cols) * cell
            sena_t(l, gx, gy, int(cell - 14), tag=f"g{k}", m=3)
            if r is None:
                clic(f"g{k}", lambda l=l: elegir(l))
        if r is None:
            yb = gy0 + (filas - 1) * cell + cell / 2 + 34
            btn("Borrar", quitar_ultima, cx - 130, yb, ancho=200, alto=40, secundario=True)
            btn("Comprobar", comprobar, cx + 130, yb, ancho=200, alto=40)

    if r is not None:
        if r:
            msg = "¡Correcto!"
        elif modo == "pal":
            msg = f"Incorrecto. Era {w}"
        else:
            msg = "Incorrecto. Era " + " + ".join(w)
        retroalimentacion(r, msg, "Continuar" if r else "Reintentar", continuar)
    fin()


def elegir(letra):
    if P["resp"] is None and len(P["sel"]) < len(D[P["modo"]]["lista"][P["i"]]):
        P["sel"].append(letra)
        palabra()


def quitar(j):
    if P["resp"] is None and j < len(P["sel"]):
        del P["sel"][j]
        palabra()


def quitar_ultima():
    if P["resp"] is None and P["sel"]:
        P["sel"].pop()
        palabra()


def comprobar():
    modo, i = P["modo"], P["i"]
    if P["resp"] is not None:
        return
    w = D[modo]["lista"][i]
    if modo == "pal":
        P["txt"] = P["ent"].get()
        t = P["txt"].strip().upper()
    else:
        if len(P["sel"]) < len(w):
            aviso_corto(AVISO_SELECCIONA)
            return
        t = "".join(P["sel"])
    if not t:
        aviso_corto(AVISO_ESCRIBE)
        return
    P["resp"] = (t == w)
    if P["resp"] and not D[modo]["prog"][i]:
        D[modo]["prog"][i] = 1
        guardar_serie(modo, i)
    palabra()


def continuar():
    modo = P["modo"]
    if P["resp"]:                                       # correcta -> siguiente palabra
        sig = P["i"] + 1
        if sig < len(D[modo]["lista"]):
            nueva(lambda: palabra_inicio(modo, sig))
        else:
            transicion(lambda: serie_completada(modo))
    else:                                               # incorrecta -> volver a intentar
        P.update(resp=None, txt="", sel=[])
        nueva(palabra)


def serie_completada(modo):
    E["actual"] = lambda: serie_completada(modo)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    k = SEC[modo]
    tarjeta(cx, cy, 580, 340, opaca=True)
    txt(cx, cy - 115, "🎉", 54, fam="Segoe UI Emoji")
    txt(cx, cy - 35, f"¡Terminaste {'Forma palabras' if modo == 'pal' else 'Identifica la palabra'}!", 22,
        COLOR_TEXTO_TITULO)
    txt(cx, cy + 10, "Palabras: " + "  ".join(D[modo]["lista"]), 13, COLOR_TEXTO_SECUNDARIO)
    if serie_libre(k + 1):
        txt(cx, cy + 50, f"🔓 ¡Se desbloqueó {NOMBRES_ABC[k + 1]}!", 12, COLOR_TEXTO_SECUNDARIO)
    btn("Continuar", lambda: transicion(mapa), cx, cy + 110, pulso=True)
    fin()
    confeti()


# ---------------- Examen final: 20 preguntas de los 3 subniveles (con palabras nuevas) ----------------
def serie_examen(anim=False):
    """Sección 4 del mapa: un solo nodo (🏆) que se desbloquea al terminar los tres subniveles."""
    W, H = dim()
    cx = W / 2
    ex, libre = D["examen"], serie_libre(3)
    txt(cx, 58, "Abecedario", 34, sombra=True)
    txt(cx, 100, "Examen final", 15, COLOR_CREMA)
    barra_progreso(cx, min(1.0, ex["mejor"] / PREGUNTAS_EXAMEN), "exa", 3)
    perfecto = ex["hecho"] and ex["mejor"] >= minimo(PREGUNTAS_EXAMEN)
    col, sim = (COLOR_TARJETA, "🏆") if perfecto else ((COLOR_BOTON, "🏆") if libre else (GRIS, "🔒"))
    t2 = f"Mejor puntaje: {ex['mejor']}/{PREGUNTAS_EXAMEN}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN} preguntas"
    nodos = [{"col": col, "sim": sim, "libre": libre, "frac": 0, "actual": libre and not perfecto,
              "t1": "Examen final", "t2": t2,
              "cmd": (lambda: transicion(iniciar_examen)) if libre else None}]
    camino(nodos, 3, anim)


def mutar(w, letras):
    """Palabra parecida a w (cambia una letra o intercambia dos): sirve de respuesta incorrecta creíble."""
    for _ in range(40):
        l = list(w)
        if len(l) > 1 and random.random() < 0.5:
            i, j = random.sample(range(len(l)), 2)
            l[i], l[j] = l[j], l[i]
        else:
            i = random.randrange(len(l))
            l[i] = random.choice([c for c in letras if c != l[i]])
        m = "".join(l)
        if m != w:
            return m
    return w + letras[0]


def distractores(w, n, letras):
    res = []
    for _ in range(80):
        if len(res) >= n:
            break
        m = mutar(w, letras)
        if m != w and m not in res:
            res.append(m)
    return res


def armar_examen():
    """20 preguntas: 8 del abecedario (seña -> letra y letra -> seña), 6 de palabras (señas -> palabra) y
    6 de identificar (palabra -> secuencia de señas). Las palabras son nuevas, distintas a las de los niveles."""
    letras = [l for l, _ in D["senas"]]
    usadas = set(D["pal"]["lista"]) | set(D["ide"]["lista"])
    pool = [w for w in EXAMEN_PALABRAS if w not in usadas and all(ch in letras for ch in w)]
    random.shuffle(pool)
    mitad = min(6, len(pool) // 2)
    pal_w, ide_w = pool[:mitad], pool[mitad:2 * mitad]
    n_let = min(PREGUNTAS_EXAMEN - len(pal_w) - len(ide_w), len(letras))
    ls, n1 = random.sample(letras, n_let), n_let // 2
    abc = []
    for j, l in enumerate(ls):
        o = random.sample([x for x in letras if x != l], min(3, len(letras) - 1)) + [l]
        random.shuffle(o)
        abc.append({"t": "letra" if j < n1 else "sena", "d": l, "o": o, "c": o.index(l)})
    random.shuffle(abc)
    pal, ide = [], []
    for w in pal_w:
        o = [w] + distractores(w, 3, letras)
        random.shuffle(o)
        pal.append({"t": "palabra", "d": w, "o": o, "c": o.index(w)})
    for w in ide_w:
        o = [w] + distractores(w, 2, letras)
        random.shuffle(o)
        ide.append({"t": "deletreo", "d": w, "o": o, "c": o.index(w)})
    return abc + pal + ide


def iniciar_examen():
    if not serie_libre(3):
        return
    M["sec"] = 3
    X.clear()
    X.update(k=0, pts=0, preg=armar_examen(), resp=None, tema={}, guardado=False)
    examen_pregunta()


def examen_pregunta():
    E["actual"] = examen_pregunta
    lim()
    W, H = dim()
    cx = W / 2
    k, preg, r = X["k"], X["preg"], X["resp"]
    n, q = len(preg), preg[X["k"]]
    t, d = q["t"], q["d"]
    x = txt(45, 45, "✕", 20)
    clic(x, lambda: transicion(mapa))
    barra_leccion((k + (1 if r else 0)) / n)
    cw = min(760, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    txt(cx, 97, f"Pregunta {k + 1} de {n}   ·   {TEMA_EXAMEN[t]}", 13, COLOR_TEXTO_SECUNDARIO)

    dibujar_preg_abc(q, r, cx, cw, H, responder_ex)

    if r:
        retroalimentacion(r[0], "¡Correcto!" if r[0] else fallo_abc(q),
                          "Ver resultado" if k == n - 1 else "Continuar", siguiente_ex)
    fin()


def dibujar_preg_abc(q, r, cx, cw, H, responder):
    """Dibuja el contenido de una pregunta del examen del abecedario (la usan este examen y el examen general).
    q = pregunta, r = respuesta dada (ok, elección) o None, responder(j) = qué hacer al elegir la opción j."""
    t, d = q["t"], q["d"]
    if t in ("letra", "palabra"):
        if t == "letra":
            lado = int(min(250, H * 0.29))
            instruccion(cx, "¿Qué letra es esta seña?", "Mira la mano y toca la letra que representa.")
            sena(d, cx, 160 + lado / 2, lado)
            base = 160 + lado
        else:
            nl = len(d)
            lado = int(max(50, min(110, (cw - 100) / nl - 30, H * 0.15)))
            instruccion(cx, "¿Qué palabra forman estas señas?", "Cada seña es una letra: léelas de izquierda a derecha para descubrir la palabra.")
            ys = 166 + lado / 2
            for j, ch in enumerate(d):
                sena_t(ch, cx + (j - (nl - 1) / 2) * (lado + 30), ys, lado, m=10)
            base = ys + lado / 2 + 10
        y0 = base + 58
        for j, o in enumerate(q["o"]):
            col, hov = COLOR_BOTON, COLOR_BOTON_HOVER
            if r and j == q["c"]:
                col = hov = VERDE
            elif r and j == r[1]:
                col = hov = ROJO
            btn(o, (lambda j=j: responder(j)), cx + (-130 if j % 2 == 0 else 130), y0 + 56 * (j // 2),
                ancho=240, alto=50, tam=18 if t == "letra" else 16, color=col, color_hover=hov, color_press=hov)
    elif t == "sena":
        instruccion(cx, "¿Cuál de estas señas representa esta letra?", "Toca la mano que corresponde a la letra mostrada.")
        txt(cx, 188, f"Letra  {d}", 34, COLOR_TEXTO_TITULO)
        rh = int(max(90, min(150, (H - 390) / 2)))
        lado, sep = rh - 34, rh - 34 + 70
        for j, l in enumerate(q["o"]):
            borde, anc = COLOR_BORDE_TARJETA, 2
            if r and j == q["c"]:
                borde, anc = VERDE, 5
            elif r and j == r[1]:
                borde, anc = ROJO, 5
            tg = f"op{j}"
            sena_t(l, cx + (-sep / 2 if j % 2 == 0 else sep / 2), 232 + rh * (j // 2) + rh / 2, lado, tag=tg,
                   m=8, borde=borde, ancho=anc)
            if not r:
                clic(tg, lambda j=j: responder(j))
    else:                                                   # deletreo: elegir la secuencia de señas correcta
        instruccion(cx, "¿Qué señas deletrean esta palabra, en orden?", "Toca las señas de sus letras en orden, de la primera a la última.")
        txt(cx, 184, " ".join(d), 32, COLOR_TEXTO_TITULO)
        m = len(q["o"])
        rh = int(max(70, min(110, (H - 380) / m)))
        for j, w in enumerate(q["o"]):
            yc, nl = 216 + rh * j + rh / 2, len(w)
            lado = int(max(30, min(66, rh - 30, (cw - 140) / nl - 16)))
            borde, anc = COLOR_BORDE_TARJETA, 2
            if r and j == q["c"]:
                borde, anc = VERDE, 5
            elif r and j == r[1]:
                borde, anc = ROJO, 5
            tg = f"op{j}"
            card = rr(cx - (cw - 100) / 2, yc - rh / 2 + 5, cx + (cw - 100) / 2, yc + rh / 2 - 5, 18,
                      fill=COLOR_CASILLA, outline=borde, width=anc)
            lienzo.addtag_withtag(tg, card)
            for i2, ch in enumerate(w):
                sena_t(ch, cx + (i2 - (nl - 1) / 2) * (lado + 16), yc, lado, tag=tg, m=3)
            if not r:
                clic(tg, lambda j=j: responder(j))


def fallo_abc(q):
    fallo = {"letra": f"Incorrecto. La seña era la letra {q['d']}", "palabra": f"Incorrecto. La palabra era {q['d']}"}
    return fallo.get(q["t"], "Incorrecto. La correcta está en verde")


def responder_ex(j):
    if X["resp"]:
        return
    q = X["preg"][X["k"]]
    ok = j == q["c"]
    X["resp"] = (ok, j)
    X["pts"] += 1 if ok else 0
    tm = X["tema"].setdefault(TEMA_EXAMEN[q["t"]], [0, 0])
    tm[0] += 1 if ok else 0
    tm[1] += 1
    examen_pregunta()


def siguiente_ex():
    X["k"] += 1
    X["resp"] = None
    if X["k"] < len(X["preg"]):
        nueva(examen_pregunta)
    else:
        transicion(examen_resultado)


def examen_resultado():
    E["actual"] = examen_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = len(X["preg"]), X["pts"]
    if not X.get("guardado"):                               # se guarda una sola vez por intento
        X["guardado"] = True
        mejor = max(pts, D["examen"]["mejor"])
        D["examen"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(examen_final_mejor=mejor, examen_final_hecho=True, examen_final_aprobado=mejor >= minimo(n))
    mejor = D["examen"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in X["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO)
    if mejor > pts:
        txt(cx, cy + 76, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(mapa), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", lambda: transicion(mapa), cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar lecciones", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa())),
                cx - 135, yb, ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_examen), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()
    if (nivel == "perfecto" or not AVISO_EXAMEN_SOLO_SI_APRUEBA) and not X.get("aviso"):
        tok = E["tok"]

        def mostrar():
            if tok == E["tok"] and not X.get("aviso"):
                X["aviso"] = True
                aviso_desbloqueo([("🔢 Ir a Números", lambda: cambio_seccion(entrar_numeros, "🔢", "Números", 1)),
                                  ("Continuar", None)])
        ventana.after(1100, mostrar)


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import db, guardar, guardar_perfil
from .animaciones import (
    aviso_desbloqueo, barra_progreso, camino, cambio_seccion, confeti, nueva, retroalimentacion, transicion,
)
from .navegacion import navegacion, seccion, serie_libre
from .numeros import cambiar_mundo, entrar_numeros
from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
from .pantallas_inicio import seleccion_nivel
from .general import abrir_general

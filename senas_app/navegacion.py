# -*- coding: utf-8 -*-
"""Menú lateral y deslizamiento entre secciones del mapa (sirve para Abecedario y Números)."""
import math
import time
from .config import (
    COLOR_BARRA,
    COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_CREMA, COLOR_TEXTO_CLARO, D, E, FUENTE_FAMILIA, GRIS, M, NAVI,
    CON_CATS, NOMBRES_CON, NOMBRES_NUM, PREGUNTAS_EXAMEN,
)
from .base import aviso_corto, clic, dim, lienzo, txt, ventana


# ---------------- Mapa: deslizamiento entre series ----------------
def seccion(k, fn):
    """Dibuja una serie completa y la coloca k pantallas más abajo."""
    H = dim()[1]
    a = set(lienzo.find_all())
    fn()
    for it in set(lienzo.find_all()) - a:
        lienzo.addtag_withtag("desliz", it)
        lienzo.move(it, 0, k * H)


def abc_completo():
    niv = D["niveles"]
    return bool(niv) and all(D["prog"][i] >= len(niv[i]) for i in range(len(niv)))


def serie_completa(modo):
    return all(D[modo]["prog"])


def serie_libre(k):
    """Cada subnivel exige haber terminado TODOS los niveles del anterior:
    Palabras -> tras el abecedario completo; Identificar -> además, tras todas las palabras."""
    if es_num():
        return serie_libre_num(k)
    if es_con():
        return serie_libre_con(k)
    if es_ava():
        return serie_libre_ava(k)
    if es_a1():
        return serie_libre_a1(k)
    if es_a3():
        return serie_libre_a3(k)
    if k <= 0:
        return True
    if not abc_completo():
        return False
    if k == 1:
        return True
    if not serie_completa("pal"):
        return False
    return k == 2 or serie_completa("ide")


def pendiente_antes_de(k):
    """Nombre del primer subnivel sin terminar que impide entrar a k (para el aviso)."""
    if es_num():
        return pendiente_num(k)
    if es_ava():
        return pendiente_ava(k)
    if es_a1():
        return pendiente_a1(k)
    if es_a3():
        return pendiente_a3(k)
    if es_con():
        return CON_CATS[k - 1]["nombre"] if k <= len(CON_CATS) else next(
            (c["nombre"] for i, c in enumerate(CON_CATS) if not cat_hecha(i)), "las categorías")
    if not abc_completo():
        return "el abecedario"
    return "Palabras" if not serie_completa("pal") else "Identificar"


def fracs_nav():
    """Progreso (0..1) de cada serie: es lo que rellena la barrita del menú."""
    if es_num():
        return fracs_num()
    if es_con():
        return fracs_con()
    if es_ava():
        return fracs_ava()
    if es_a1():
        return fracs_a1()
    if es_a3():
        return fracs_a3()
    f = [sum(D["prog"]) / len(D["senas"]) if D["senas"] else 0.0]
    for m in ("pal", "ide"):
        n = len(D[m]["lista"])
        f.append(sum(D[m]["prog"]) / n if n else 0.0)
    return f


def sub_nav(k):
    if es_num():
        return sub_nav_num(k)
    if es_con():
        return sub_nav_con(k)
    if es_ava():
        return sub_nav_ava(k)
    if es_a1():
        return sub_nav_a1(k)
    if es_a3():
        return sub_nav_a3(k)
    if not serie_libre(k):
        return "🔒 Bloqueado"
    if k == 0:
        return f"{sum(D['prog'])}/{len(D['senas'])} letras"
    if k == 3:
        ex = D["examen"]
        return f"Mejor: {ex['mejor']}/{PREGUNTAS_EXAMEN}" if ex["hecho"] else f"{PREGUNTAS_EXAMEN} preguntas"
    m = "pal" if k == 1 else "ide"
    return f"{sum(D[m]['prog'])}/{len(D[m]['lista'])} palabras"


def dim_nav(s):
    """Tamaños según qué tan 'seleccionado' está un punto (0 = chico, 1 = grande): radio, letra, letra pequeña."""
    return 9 + 7 * s, int(round(11 + 5 * s)), int(round(8 + 2 * s))


def navegacion(W, H):
    """Menú de la derecha para cambiar de serie (también rueda del ratón y flechas del teclado).
    - La barrita se va rellenando con tu progreso: cada tramo (de un punto al siguiente) es el avance de esa serie.
    - El punto elegido crece y los demás se encogen (animado).
    - Las series bloqueadas muestran 🔒 y se sacuden al tocarlas."""
    n = nsec()                                            # 4 secciones en Abecedario / Números, 10 en Conocedor
    x, sp = W - 56, min(72, (H - 260) / (n - 1))          # con muchos puntos se juntan para caber
    nombres = NOMBRES_NUM if es_num() else (NOMBRES_CON if es_con() else (NOMBRES_AVA if es_ava() else NOMBRES_A1 if es_a1() else NOMBRES_A3 if es_a3() else
                                            ["Abecedario", "Palabras", "Identificar", "Examen final"]))
    ys = [H / 2 - (n - 1) / 2 * sp + k * sp for k in range(n)]
    largos = [sp] * (n - 1)
    ahora = time.monotonic()
    entrada = not M.get("nav_vivo")                       # True al llegar desde otra pantalla
    est = "hidden" if entrada else "normal"
    obj = fracs_nav()
    ini = (list(M.get("nav_f") or []) + [0.0] * n)[:n - 1]   # de dónde parte el relleno (lo último que se mostró)
    M["nav_f"] = obj
    if entrada or not M.get("nav_esc") or len(M["nav_esc"]) != n:
        esc = [1.0 if k == M["sec"] else 0.0 for k in range(n)]
    else:
        esc = list(M["nav_esc"])
    M["nav_esc"] = esc
    lienzo.create_line(x, ys[0], x, ys[-1], width=5, capstyle="round", fill=COLOR_BORDE_TARJETA, tags="pantalla")
    segs = []
    for k in range(n - 1):
        sid = lienzo.create_line(x, ys[k], x, ys[k], width=5, capstyle="round", fill=COLOR_BARRA, tags="pantalla",
                                 state="hidden")
        segs.append({"id": sid, "y": ys[k], "len": largos[k], "a": ini[k], "b": obj[k]})
    ym = ys[-1]
    N = NAVI
    N.update(x=x, seg=segs, ys=ys, tf=ahora + (0.45 if entrada else 0.05),
             ent=entrada, tent=ahora, flv=not entrada)
    N["d"], N["fl"] = [], []
    for k in range(n):
        y, act, libre = ys[k], k == M["sec"], serie_libre(k)
        r0, ft, fs = dim_nav(esc[k])
        tg = ("pantalla", f"nav{k}")
        ring = lienzo.create_oval(x - r0 - 8, y - r0 - 8, x + r0 + 8, y + r0 + 8, outline=COLOR_CREMA, width=3,
                                  tags=("pantalla", "pulso"), state="hidden")
        rip = lienzo.create_oval(x - r0, y - r0, x + r0, y + r0, outline="white", width=3, tags="pantalla",
                                 state="hidden")
        t = lienzo.create_text(x - r0 - 17, y - 8, text=nombres[k], anchor="e",
                               fill=COLOR_TEXTO_CLARO if act else COLOR_CREMA, font=(FUENTE_FAMILIA, ft, "bold"),
                               tags=tg, state=est)
        sub = lienzo.create_text(x - r0 - 17, y + 10, text=sub_nav(k), anchor="e", fill=COLOR_CREMA,
                                 font=(FUENTE_FAMILIA, fs, "bold"), tags=tg, state=est)
        d = lienzo.create_oval(x - r0, y - r0, x + r0, y + r0, outline="white", width=3, tags=tg, state=est,
                               fill=COLOR_BOTON if act else (COLOR_CREMA if libre else GRIS))
        clic(f"nav{k}", lambda k=k: ir_a(k))
        o = {"d": d, "t": t, "sub": sub, "ring": ring, "rip": rip, "y": y, "v": 0.0, "vo": 0.0,
             "vis": not entrada, "pop": None, "act": act, "libre": libre, "s": esc[k],
             "so": 1.0 if act else 0.0, "ft": ft, "fs": fs, "sh0": None, "ring_on": False}
        N["d"].append(o)

        def dentro(e, o=o):
            lienzo.itemconfig(o["t"], fill=COLOR_TEXTO_CLARO)
            o["vo"] = 1.0

        def fuera(e, o=o):
            lienzo.itemconfig(o["t"], fill=COLOR_TEXTO_CLARO if o["act"] else COLOR_CREMA)
            o["vo"] = 0.0
        lienzo.tag_bind(f"nav{k}", "<Enter>", dentro, add="+")
        lienzo.tag_bind(f"nav{k}", "<Leave>", fuera, add="+")
    if M["sec"] > 0:
        f = txt(x, ys[0] - 50, "▲", 18)
        clic(f, lambda: ir_a(M["sec"] - 1))
        lienzo.itemconfig(f, state=est)
        N["fl"].append((f, ys[0] - 50, -1))
    if M["sec"] < n - 1 and serie_libre(M["sec"] + 1):         # la flecha ▼ solo aparece si la siguiente serie está libre
        f = txt(x, ym + 44, "▼", 18)
        clic(f, lambda: ir_a(M["sec"] + 1))
        lienzo.itemconfig(f, state=est)
        N["fl"].append((f, ym + 44, 1))


def nav_sel(k):
    """Cambia la serie seleccionada del menú al instante: el nuevo punto crece y el anterior se encoge."""
    ahora = time.monotonic()
    for j, o in enumerate(NAVI["d"]):
        a = j == k
        if a != o["act"]:
            o["act"], o["so"] = a, 1.0 if a else 0.0
            if a:
                o["pop"] = ahora
            if lienzo.coords(o["d"]):
                lienzo.itemconfig(o["d"], fill=COLOR_BOTON if a else (COLOR_CREMA if o["libre"] else GRIS))
                lienzo.itemconfig(o["t"], fill=COLOR_TEXTO_CLARO if a else COLOR_CREMA)


def nav_bloqueado(k):
    """Serie bloqueada: el punto se sacude y sale un aviso unos segundos."""
    if NAVI["d"]:
        NAVI["d"][k]["sh0"] = time.monotonic()
    aviso_corto(f"🔒 Termina todos los niveles de {pendiente_antes_de(k)} para continuar")


def tick_nav():
    N = NAVI
    if not N["d"]:
        return
    ahora, x0, tt = time.monotonic(), N["x"], E["t"]
    u = max(0.0, min(1.0, (ahora - N["tf"]) / 0.9))          # la barrita se rellena hasta tu progreso
    u = 1 - (1 - u) ** 3
    for k, sg in enumerate(N["seg"]):
        f = sg["a"] + (sg["b"] - sg["a"]) * u
        if not lienzo.coords(sg["id"]):
            return
        lienzo.coords(sg["id"], x0, sg["y"], x0, sg["y"] + sg["len"] * f)
        lienzo.itemconfig(sg["id"], state="normal" if f > 0.003 else "hidden")
    for k, o in enumerate(N["d"]):
        e_ = 1.0
        if N["ent"]:                                           # entra desde la derecha, uno tras otro
            ti = ahora - N["tent"] - 0.1 * k
            e_ = ease_back(max(0.0, min(1.0, ti / 0.5)))
            if not o["vis"] and ti >= 0:
                o["vis"] = True
                for it in (o["d"], o["t"], o["sub"]):
                    lienzo.itemconfig(it, state="normal")
        ds = o["so"] - o["s"]                                  # encoge / agranda suavemente
        o["s"] = o["so"] if abs(ds) < 0.01 else o["s"] + ds * 0.2
        if len(M["nav_esc"]) == len(N["d"]):
            M["nav_esc"][k] = o["s"]
        d = o["vo"] - o["v"]
        o["v"] = o["vo"] if abs(d) < 0.004 else o["v"] + d * 0.3
        pop = 0.0
        if o["pop"] is not None:                               # el punto recién elegido "brinca"
            pu = (ahora - o["pop"]) / 0.5
            if pu >= 1:
                o["pop"] = None
            else:
                pop = 0.3 * math.sin(math.pi * pu)
        dx = 0.0
        if o["sh0"] is not None:                               # serie bloqueada: pequeño "temblor"
            ts = ahora - o["sh0"]
            if ts > 0.6:
                o["sh0"] = None
            else:
                dx = 6 * math.sin(ts * 45) * math.exp(-ts * 5)
        r0, ft, fs = dim_nav(o["s"])
        x, yy, v = x0 + 90 * (1 - e_) + dx, o["y"], o["v"]
        r = r0 * (1 + pop) + 5 * v
        if not lienzo.coords(o["d"]):
            return
        lienzo.coords(o["d"], x - r, yy - r, x + r, yy + r)
        lx = x0 + 260 * (1 - e_) - r0 - 17 - 10 * v + dx        # la etiqueta se corre al pasar el cursor
        lienzo.coords(o["t"], lx, yy - 5 - 3 * o["s"])
        lienzo.coords(o["sub"], lx, yy + 9 + 3 * o["s"])
        if ft != o["ft"]:
            o["ft"] = ft
            lienzo.itemconfig(o["t"], font=(FUENTE_FAMILIA, ft, "bold"))
        if fs != o["fs"]:
            o["fs"] = fs
            lienzo.itemconfig(o["sub"], font=(FUENTE_FAMILIA, fs, "bold"))
        on = o["act"] and o["vis"]
        if on != o["ring_on"]:
            o["ring_on"] = on
            for it in (o["ring"], o["rip"]):
                lienzo.itemconfig(it, state="disabled" if on else "hidden")
        if on:
            RR = r0 + 8
            lienzo.coords(o["ring"], x - RR, yy - RR, x + RR, yy + RR)
            ph = (tt % 50) / 50.0                                # onda que se expande desde el punto activo
            R = r0 + 4 + 20 * ph
            lienzo.coords(o["rip"], x - R, yy - R, x + R, yy + R)
            lienzo.itemconfig(o["rip"], width=max(1, int(4 * (1 - ph))))
    if N["ent"] and not N["flv"] and ahora > N["tent"] + 0.4:
        N["flv"] = True
        for it, _, _ in N["fl"]:
            lienzo.itemconfig(it, state="normal")
    for it, by, sg in N["fl"]:                                   # flechas ▲▼ rebotando
        if lienzo.coords(it):
            lienzo.coords(it, x0, by + sg * (2 + 5 * abs(math.sin(tt * 0.1))))


def ir_a(k):
    k = max(0, min(nsec() - 1, k))
    if M["anim"] or k == M["sec"] or not en_mapa():
        return
    if not serie_libre(k):                           # bloqueado hasta terminar el abecedario
        nav_bloqueado(k)
        return
    H, tok = dim()[1], E["tok"]
    lienzo.itemconfig(f"cam{sid(k)}", state="hidden")      # el camino del destino se irá generando al llegar
    total, pasos, prev = (M["sec"] - k) * H, 24, [0.0]
    M["sec"], M["anim"] = k, True
    nav_sel(k)

    def paso(n=1):
        if tok != E["tok"]:
            M["anim"] = False
            return
        t = n / pasos
        pos = total * (1 - (1 - t) ** 3)
        lienzo.move("desliz", 0, pos - prev[0])
        prev[0] = pos
        if n < pasos:
            ventana.after(16, lambda: paso(n + 1))
        else:
            M["anim"] = False
            M["construir"] = True
            mapa_actual()()
    paso()


def rueda(e):
    ahora = time.monotonic()
    if en_mapa() and ahora - M["t"] > 0.45:
        M["t"] = ahora
        ir_a(M["sec"] + (-1 if e.delta > 0 else 1))


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .animaciones import ease_back
from .numeros import en_mapa, es_a1, es_a3, es_ava, es_con, es_num, fracs_num, mapa_actual, nsec, pendiente_num, serie_libre_num, sid, sub_nav_num
from .conocedor import cat_hecha, fracs_con, serie_libre_con, sub_nav_con
from .avanzado import NOMBRES_AVA, fracs_ava, pendiente_ava, serie_libre_ava, sub_nav_ava
from .avanzado1 import NOMBRES_A1, fracs_a1, pendiente_a1, serie_libre_a1, sub_nav_a1
from .avanzado3 import NOMBRES_A3, fracs_a3, pendiente_a3, serie_libre_a3, sub_nav_a3

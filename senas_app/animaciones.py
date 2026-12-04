# -*- coding: utf-8 -*-
"""Camino de niveles, avatar, carteles de correcto/incorrecto, confeti, transiciones y bucle de animación."""
import math
import random
import time
from tkinter import font as tkfont
from PIL import Image, ImageTk
from .config import (
    AVT, BARRAS, BTNS, COLOR_BARRA, COLOR_BARRA_FONDO, COLOR_BOTON, COLOR_CREMA, COLOR_SOMBRA,
    COLOR_TARJETA_SOLIDA, COLORES_CONFETI, D, E, FUENTE_FAMILIA, M, NAVI, NODOS, P_BOTON, P_CELESTE_CLARO,
    P_NARANJA, P_PETROLEO, PART, RETRO, ROJO, TR, VERDE, rgb,
)
from .base import (
    FONDO, OPACA_CACHE, btn, clic, crear_imagen_tarjeta, dim, fin, foto_tarjeta, generar_degradado, item_fondo,
    lienzo, tick_botones, tick_senas, txt, ventana,
)


fondo_tk = None
# ---------------- Camino de niveles: nodos con hover y animación de construcción ----------------
STEP, POP = 0.36, 0.40          # segundos entre un nodo y el siguiente / duración de la aparición de cada nodo


def ease_back(t):
    c = 1.7
    t -= 1
    return 1 + (c + 1) * t ** 3 + c * t ** 2


def puntos(N, W, H):
    gap = min(170, (W - 240) / max(1, N - 1))
    cx = W / 2
    if N > 6:                                 # caminos largos (números): se corren a la izquierda del menú lateral
        gap = min(gap, (W - 500) / (N - 1))
        cx -= 55
    x0 = cx - gap * (N - 1) / 2
    return [(x0 + i * gap, H / 2 + (-45 if i % 2 else 45)) for i in range(N)]


def etiquetar(fn, tags, estado):
    """Ejecuta fn() (que dibuja textos) y marca lo creado con 'tags' y el estado dado."""
    a = set(lienzo.find_all())
    fn()
    nuevos = list(set(lienzo.find_all()) - a)
    for it in nuevos:
        for t in tags:
            lienzo.addtag_withtag(t, it)
        lienzo.itemconfig(it, state=estado)
    return nuevos


def hover_nodo(o, dentro):
    o["obj"] = (1.0 if o["libre"] else 0.35) if dentro else 0.0
    if dentro and not o["libre"]:
        o["sh0"] = time.monotonic()               # nivel bloqueado: pequeño "temblor"


def camino(nodos, sec, anim=False):
    """Dibuja una serie de niveles. Con anim=True el camino se va generando: nodo, tramo, nodo, tramo..."""
    W, H = dim()
    pts = puntos(len(nodos), W, H)
    ct = f"cam{sec}"
    tg = ("pantalla", ct)
    est_deco = "hidden" if anim else "disabled"
    est_cuerpo = "hidden" if anim else "normal"
    segs = []
    for a, b in zip(pts, pts[1:]):
        it = lienzo.create_line(*a, *(a if anim else b), width=6, fill=COLOR_CREMA, dash=(10, 8), tags=tg,
                                state="hidden" if anim else "normal")
        segs.append({"id": it, "dx": b[0] - a[0], "dy": b[1] - a[1], "f": 0.0 if anim else 1.0})
    lista = []
    for nd, (x, y) in zip(nodos, pts):
        sombra = lienzo.create_oval(x - 43, y - 39, x + 53, y + 57, fill=COLOR_SOMBRA, outline="", tags=tg, state=est_deco)
        anillo = None
        if nd["actual"]:
            anillo = lienzo.create_oval(x - 66, y - 66, x + 66, y + 66, outline=COLOR_CREMA, width=4,
                                        tags=tg + ("pulso",), state=est_deco)
        halo = lienzo.create_oval(x - 60, y - 60, x + 60, y + 60, outline="white", width=3, tags=tg, state="hidden")
        cuerpo = lienzo.create_oval(x - 48, y - 48, x + 48, y + 48, fill=nd["col"], outline="white", width=5,
                                    tags=tg, state=est_cuerpo)
        arco = None
        if 0 < nd["frac"] < 1:
            arco = lienzo.create_arc(x - 54, y - 54, x + 54, y + 54, start=90, extent=-360 * nd["frac"], style="arc",
                                     width=6, outline="white", tags=tg, state=est_deco)
        icono = lienzo.create_text(x, y, text=nd["sim"], fill="white", font=("Segoe UI Emoji", 26, "bold"),
                                   tags=tg, state=est_deco)
        est_et = "hidden" if anim else "normal"

        def etiquetas(x=x, y=y, nd=nd):
            txt(x, y + 78, nd["t1"], 13, sombra=True)
            txt(x, y + 100, nd["t2"], 9, COLOR_CREMA)
            if nd["actual"]:
                txt(x, y - (150 if D["avatar"] in AV_FULL else 86), "¡Sigue aquí!", 11, COLOR_CREMA)
        etq = etiquetar(etiquetas, ("pantalla", ct), est_et)
        o = {"cuerpo": cuerpo, "sombra": sombra, "anillo": anillo, "halo": halo, "arco": arco, "icono": icono,
             "etq": etq, "libre": nd["libre"], "s": 0.0 if anim else 1.0, "v": 0.0, "obj": 0.0, "dx": 0.0, "dy": 0.0,
             "sh0": None, "vis": not anim, "ve": not anim, "hv": False, "dirty": False}
        if nd["cmd"]:
            clic(cuerpo, nd["cmd"])
        lienzo.tag_bind(cuerpo, "<Enter>", lambda e, o=o: hover_nodo(o, True), add="+")
        lienzo.tag_bind(cuerpo, "<Leave>", lambda e, o=o: hover_nodo(o, False), add="+")
        lista.append(o)
        NODOS.append(o)
    avatar_camino(pts, nodos, sec, anim)
    if anim:
        M["cons"] = {"t0": time.monotonic(), "nodos": lista, "segs": segs}


def aplicar_nodo(o, ahora):
    c = lienzo.coords(o["cuerpo"])
    if not c:
        return
    s, v = o["s"], o["v"]
    dx = 0.0
    if o["sh0"] is not None:
        t = ahora - o["sh0"]
        if t > 0.6:
            o["sh0"] = None
        else:
            dx = 6 * math.sin(t * 45) * math.exp(-t * 5)
    dy = -8 * v if o["libre"] else 0.0
    x = (c[0] + c[2]) / 2 - o["dx"] + dx
    y = (c[1] + c[3]) / 2 - o["dy"] + dy
    o["dx"], o["dy"] = dx, dy
    k = max(s, 0.0) * (1 + 0.14 * v)
    r = 48 * k
    lienzo.coords(o["cuerpo"], x - r, y - r, x + r, y + r)
    so, sy = (5 + 5 * v) * s, (9 + 8 * v) * s
    lienzo.coords(o["sombra"], x - r + so, y - r + sy, x + r + so, y + r + sy)
    if o["anillo"]:
        R = 66 * k
        lienzo.coords(o["anillo"], x - R, y - R, x + R, y + R)
    if o["arco"]:
        R = 54 * k
        lienzo.coords(o["arco"], x - R, y - R, x + R, y + R)
    lienzo.coords(o["icono"], x, y)
    lienzo.itemconfig(o["icono"], font=("Segoe UI Emoji", max(1, int(26 * k)), "bold"))
    vis = s > 0.03
    if vis != o["vis"]:
        o["vis"] = vis
        lienzo.itemconfig(o["cuerpo"], state="normal" if vis else "hidden")
        for it in (o["sombra"], o["anillo"], o["arco"], o["icono"]):
            if it:
                lienzo.itemconfig(it, state="disabled" if vis else "hidden")
    ve = s >= 0.55
    if ve != o["ve"]:
        o["ve"] = ve
        for it in o["etq"]:
            lienzo.itemconfig(it, state="normal" if ve else "hidden")
    hv = vis and v > 0.03
    if hv:
        R = (54 + 20 * v) * s
        lienzo.coords(o["halo"], x - R, y - R, x + R, y + R)
    if hv != o["hv"]:
        o["hv"] = hv
        lienzo.itemconfig(o["halo"], state="disabled" if hv else "hidden")


def tick_nodos():
    ahora = time.monotonic()
    cons = M.get("cons")
    if cons:
        el = ahora - cons["t0"]
        for i, o in enumerate(cons["nodos"]):
            t = (el - i * STEP) / POP
            s = 0.0 if t <= 0 else ease_back(min(1.0, t))
            if s != o["s"]:
                o["s"], o["dirty"] = s, True
        for i, sg in enumerate(cons["segs"]):
            f = max(0.0, min(1.0, (el - i * STEP - 0.05) / (STEP * 0.85)))
            f = 1 - (1 - f) ** 2
            if f != sg["f"]:
                sg["f"] = f
                c = lienzo.coords(sg["id"])
                if c:
                    lienzo.coords(sg["id"], c[0], c[1], c[0] + sg["dx"] * f, c[1] + sg["dy"] * f)
                    lienzo.itemconfig(sg["id"], state="normal" if f > 0 else "hidden")
        if el > (len(cons["nodos"]) - 1) * STEP + POP + 0.15:
            M["cons"] = None
    for o in NODOS:
        if abs(o["obj"] - o["v"]) > 0.003:
            o["v"] += (o["obj"] - o["v"]) * 0.3
            o["dirty"] = True
        elif o["v"] != o["obj"]:
            o["v"], o["dirty"] = o["obj"], True
        if o["dirty"] or o["sh0"] is not None:
            o["dirty"] = False
            aplicar_nodo(o, ahora)


# ---------------- Avatar en la barra de progreso y en el camino ----------------
def ease_bounce(t):
    if t < 1 / 2.75:
        return 7.5625 * t * t
    if t < 2 / 2.75:
        t -= 1.5 / 2.75
        return 7.5625 * t * t + 0.75
    if t < 2.5 / 2.75:
        t -= 2.25 / 2.75
        return 7.5625 * t * t + 0.9375
    t -= 2.625 / 2.75
    return 7.5625 * t * t + 0.984375


def barra_progreso(cx, f, clave, sec):
    """Barra superior: los ojitos del avatar van avanzando por ella hasta el progreso actual."""
    y, ancho, ct = 135, 400, f"cam{sec}"
    lienzo.create_line(cx - 200, y, cx + 200, y, width=14, capstyle="round", fill=COLOR_BARRA_FONDO, tags="pantalla")
    activa = sid(M["sec"]) == sec
    prev = M["barra"].get(clave) if activa else None
    f0 = f if (not activa or (prev is not None and prev >= f)) else (prev or 0.0)
    if activa:
        M["barra"][clave] = f
    fill = lienzo.create_line(cx - 200, y, cx - 200 + ancho * f0, y, width=14, capstyle="round", fill=COLOR_BARRA,
                              tags=("pantalla", ct), state="normal" if f0 > 0 else "hidden")
    av = ring = None
    if D["avatar"] in AV_IMGS:
        x = cx - 200 + ancho * f0
        av = lienzo.create_image(x, y, image=foto_avatar(D["avatar"], 44), tags=("pantalla", ct), state="disabled")
        ring = lienzo.create_oval(x - 23, y - 23, x + 23, y + 23, outline="white", width=3, tags=("pantalla", ct),
                                  state="disabled")
    BARRAS.append({"fill": fill, "av": av, "ring": ring, "f0": f0, "f1": f, "w": ancho,
                   "t0": time.monotonic() + 0.35, "done": f0 == f})


def tick_barras():
    ahora = time.monotonic()
    for b in BARRAS:
        if b["done"]:
            continue
        t = (ahora - b["t0"]) / 0.9
        if t < 0:
            continue
        u = 1 - (1 - min(1.0, t)) ** 3
        f = b["f0"] + (b["f1"] - b["f0"]) * u
        c = lienzo.coords(b["fill"])
        if not c:
            continue
        x, y = c[0] + b["w"] * f, c[1]
        lienzo.coords(b["fill"], c[0], c[1], x, y)
        lienzo.itemconfig(b["fill"], state="normal" if f > 0 else "hidden")
        hop = -9 * math.sin(math.pi * min(1.0, t))
        if b["av"]:
            lienzo.coords(b["av"], x, y + hop)
            lienzo.coords(b["ring"], x - 23, y + hop - 23, x + 23, y + hop + 23)
        if t >= 1:
            b["done"] = True


def avatar_camino(pts, nodos, sec, anim):
    """Avatar de cuerpo completo parado sobre el nivel actual; brinca de un nivel al siguiente al avanzar."""
    n = D["avatar"]
    if n not in AV_FULL or not nodos:
        return
    tg = ("pantalla", f"cam{sec}")
    dest = next((i for i, d in enumerate(nodos) if d["actual"]), len(nodos) - 1)
    activa = sid(M["sec"]) == sec
    prev = M["avpos"].get(sec) if activa else None
    if activa:
        M["avpos"][sec] = dest
    base = [(x, y - 38) for x, y in pts]
    ahora = time.monotonic()
    ini, seq, t0 = dest, [], ahora
    if activa and (prev is None or anim):            # anim = acabas de cambiar de subnivel: ¡siempre cae y rebota!
        modo, t0 = "caida", ahora + ((len(nodos) - 1) * STEP + POP + 0.1 if anim else 0.3)
    elif activa and prev < dest:
        modo, ini, t0 = "salto", min(prev, len(nodos) - 1), ahora + 0.5
        seq = list(range(ini + 1, dest + 1))
    else:
        modo = "quieto"
    est = "hidden" if modo == "caida" else "disabled"
    x0, y0 = pts[0]
    ref = lienzo.create_line(x0, y0, x0, y0, tags=tg, state="hidden")
    gx, gy = base[ini]
    sombra = lienzo.create_oval(gx - 26, gy - 5, gx + 26, gy + 5, fill=COLOR_SOMBRA, outline="", stipple="gray50",
                                tags=tg, state=est)
    img = lienzo.create_image(gx, gy, image=foto_completo(n, 96), anchor="s", tags=tg, state=est)
    AVT.append({"ref": ref, "rx": x0, "ry": y0, "img": img, "sombra": sombra, "base": base, "modo": modo,
                "ini": ini, "dest": dest, "seq": seq, "t0": t0, "vis": modo != "caida", "lan": 0})


def tick_avatares():
    ahora = time.monotonic()
    for a in AVT:
        c = lienzo.coords(a["ref"])
        if not c:
            continue
        ox, oy = c[0] - a["rx"], c[1] - a["ry"]
        base, modo, air, sc = a["base"], a["modo"], 0.0, 1.0
        if modo == "caida":
            t = (ahora - a["t0"]) / 0.9
            if t < 0:
                continue
            if not a["vis"]:
                a["vis"] = True
                lienzo.itemconfig(a["img"], state="disabled")
                lienzo.itemconfig(a["sombra"], state="disabled")
            sc = ease_bounce(min(1.0, t))
            x, gy = base[a["dest"]]
            y = gy - 260 * (1 - sc)
            if t >= 1:
                a["modo"] = "quieto"
        elif modo == "salto":
            t = (ahora - a["t0"]) / 0.55
            x, gy = base[a["ini"]]
            y = gy
            if t >= 0:
                k = int(t)
                aterr = min(k, len(a["seq"]))
                if aterr > a["lan"]:                              # aterrizó en un nivel: ¡confeti!
                    a["lan"] = aterr
                    lx, ly = base[a["seq"][aterr - 1]]
                    rafaga(lx + ox, ly + oy - 50, 90 if aterr == len(a["seq"]) else 32)
                if k >= len(a["seq"]):
                    x, gy = base[a["dest"]]
                    y = gy
                    a["modo"] = "quieto"
                else:
                    u = t - k
                    src = base[a["ini"] if k == 0 else a["seq"][k - 1]]
                    dst = base[a["seq"][k]]
                    x, gy = src[0] + (dst[0] - src[0]) * u, src[1] + (dst[1] - src[1]) * u
                    air = math.sin(math.pi * u)
                    y = gy - 80 * air
        else:
            x, gy = base[a["dest"]]
            y = gy - 3 * abs(math.sin(E["t"] * 0.08))
        sw = 26 * (1 - 0.4 * air) * sc
        lienzo.coords(a["img"], x + ox, y + oy)
        lienzo.coords(a["sombra"], x + ox - sw, gy + oy - sw / 5, x + ox + sw, gy + oy + sw / 5)


# ---------------- Cartel animado de correcto / incorrecto ----------------
ESPERA_CORRECTO = 2000          # ms que se queda el aviso «¡Correcto!» antes de pasar solo a lo siguiente


def retroalimentacion(ok, texto, texto_btn, cmd):
    """Cartel de correcto/incorrecto DENTRO del recuadro de la pregunta (sube con rebote, insignia ✓ con lluvia de
    estrellas o ✗ que se sacude).
    - Correcto: sin botón; a los 2 segundos pasa solo a lo siguiente (tocar el cartel lo adelanta).
    - Incorrecto: se queda con su botón para que el usuario lea la respuesta y continúe cuando quiera."""
    W, H = dim()
    pw = int(min(640, W - 160))
    cx, cy = W / 2, H - 77                                    # la tarjeta de las preguntas termina en H-30
    col = VERDE if ok else ROJO
    color_rgb = rgb(col)
    tg = ("pantalla", "retro")
    bx = cx - pw / 2 + 52
    panel = lienzo.create_image(cx, cy, image=foto_tarjeta(pw, 70, 26, color_rgb, 235, (255, 255, 255, 110)), tags=tg)
    badge = lienzo.create_oval(bx - 24, cy - 24, bx + 24, cy + 24, fill="white", outline="", tags=tg)
    simb = lienzo.create_text(bx, cy, text="✓" if ok else "✗", fill=col, font=("Segoe UI Symbol", 22, "bold"), tags=tg)
    letrero = lienzo.create_text(bx + 42, cy, text=texto, anchor="w", fill="white",
                                 font=(FUENTE_FAMILIA, 16 if len(texto) <= 30 else 13, "bold"), tags=tg)
    if ok:
        est = {"hecho": False, "tok": E["tok"]}

        def seguir():
            if est["hecho"] or est["tok"] != E["tok"]:        # ya se pasó, o la pantalla cambió (✕, etc.)
                return
            est["hecho"] = True
            cmd()

        lienzo.addtag_withtag("retro_ok", panel)
        lienzo.addtag_withtag("retro_ok", letrero)
        clic("retro_ok", seguir)
        ventana.after(ESPERA_CORRECTO, seguir)
    else:
        lienzo.addtag_withtag("retro", btn(texto_btn, cmd, cx + pw / 2 - 90, cy, ancho=130, alto=38, tam=10,
                                           entrada=False))
    lienzo.move("retro", 0, 170)                               # empieza fuera de pantalla y sube
    RETRO.append({"ok": ok, "t0": time.monotonic(), "off": 170.0, "dx": 0.0, "badge": badge, "simb": simb,
                  "sacudir": (panel, badge, simb, letrero), "part": [], "lanzado": False, "done": False})


def tick_retro():
    ahora = time.monotonic()
    for r in RETRO:
        if r["done"]:
            continue
        t = ahora - r["t0"]
        off = 170 * (1 - ease_back(min(1.0, t / 0.55)))
        lienzo.move("retro", 0, off - r["off"])
        r["off"] = off
        c = lienzo.coords(r["badge"])
        if not c:
            continue
        x, y = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        pop = ease_back(max(0.0, min(1.0, (t - 0.2) / 0.45)))
        R = 24 * pop
        lienzo.coords(r["badge"], x - R, y - R, x + R, y + R)
        lienzo.coords(r["simb"], x, y)
        lienzo.itemconfig(r["simb"], font=("Segoe UI Symbol", max(1, int(22 * pop)), "bold"))
        if r["ok"]:
            if t >= 0.45 and not r["lanzado"]:                   # lluvia de estrellas desde la insignia
                r["lanzado"] = True
                for _ in range(18):
                    it = lienzo.create_text(x, y, text=random.choice(["⭐", "✨", "🎉", "⭐"]),
                                            font=("Segoe UI Emoji", random.randint(14, 24)), fill=P_NARANJA, tags="pantalla")
                    r["part"].append([it, random.uniform(-260, 260), random.uniform(-460, -200)])
            dt = 1 / 30
            for pt in r["part"][:]:
                lienzo.move(pt[0], pt[1] * dt, pt[2] * dt)
                pt[2] += 900 * dt
                if lienzo.coords(pt[0]) and lienzo.coords(pt[0])[1] > y + 260 or t > 2.0:
                    lienzo.delete(pt[0])
                    r["part"].remove(pt)
        else:                                                    # incorrecto: el cartel se sacude
            dx = 9 * math.sin((t - 0.3) * 40) * math.exp(-(t - 0.3) * 5) if 0.3 <= t < 1.3 else 0.0
            for it in r["sacudir"]:
                lienzo.move(it, dx - r["dx"], 0)
            r["dx"] = dx
        if t > 2.0 and not r["part"]:
            r["done"] = True


# ---------------- Confeti en ráfaga (al aterrizar el avatar) ----------------
COL_CONF = COLORES_CONFETI


def rafaga(x, y, n=40, onda=True):
    """Confeti que sale disparado en abanico hacia arriba desde (x, y), gira y cae con gravedad.
    También lanza una onda circular que se expande."""
    ahora = time.monotonic()
    if onda:
        it = lienzo.create_oval(x - 8, y - 8, x + 8, y + 8, outline="white", width=4, tags="pantalla")
        PART.append({"k": "onda", "it": it, "x": x, "y": y, "t0": ahora})
    for _ in range(n):
        ang = random.uniform(math.radians(-155), math.radians(-25))
        vel = random.uniform(260, 640)
        forma = random.choice(("r", "r", "o", "e"))
        tam = random.randint(6, 11)
        col = random.choice(COL_CONF)
        if forma == "e":
            it = lienzo.create_text(x, y, text=random.choice(("⭐", "✨")), fill=P_NARANJA,
                                    font=("Segoe UI Emoji", random.randint(11, 18)), tags="pantalla")
        elif forma == "r":
            it = lienzo.create_rectangle(x, y, x + tam, y + tam, fill=col, outline="", tags="pantalla")
        else:
            it = lienzo.create_oval(x, y, x + tam, y + tam, fill=col, outline="", tags="pantalla")
        PART.append({"k": "p", "it": it, "f": forma, "x": x, "y": y, "vx": math.cos(ang) * vel,
                     "vy": math.sin(ang) * vel, "g": random.uniform(900, 1300), "t0": ahora,
                     "vida": random.uniform(1.2, 2.0), "tam": tam, "giro": random.uniform(0, math.tau),
                     "vg": random.uniform(-9, 9)})


def tick_particulas():
    if not PART:
        return
    ahora, alto = time.monotonic(), dim()[1]
    for p in PART[:]:
        t = ahora - p["t0"]
        c = lienzo.coords(p["it"])
        if not c:
            PART.remove(p)
            continue
        if p["k"] == "onda":
            u = t / 0.55
            if u >= 1:
                lienzo.delete(p["it"])
                PART.remove(p)
                continue
            R = 8 + 90 * (1 - (1 - u) ** 2)
            lienzo.coords(p["it"], p["x"] - R, p["y"] - R, p["x"] + R, p["y"] + R)
            lienzo.itemconfig(p["it"], width=max(1, int(5 * (1 - u))))
            continue
        x = p["x"] + p["vx"] * (1 - math.exp(-2 * t)) / 2         # con un poco de resistencia del aire
        y = p["y"] + p["vy"] * t + 0.5 * p["g"] * t * t
        if t > p["vida"] or y > alto + 30:
            lienzo.delete(p["it"])
            PART.remove(p)
            continue
        if p["f"] == "e":
            lienzo.coords(p["it"], x, y)
            continue
        f = 1.0 if t < p["vida"] * 0.7 else max(0.1, 1 - (t - p["vida"] * 0.7) / (p["vida"] * 0.3))
        m = p["tam"] * f
        w = m * abs(math.cos(p["giro"] + p["vg"] * t))             # el papelito "voltea" al girar
        if p["f"] == "r":
            lienzo.coords(p["it"], x - w / 2 - 0.5, y - m / 2, x + w / 2 + 0.5, y + m / 2)
        else:
            lienzo.coords(p["it"], x - m / 2, y - m / 2, x + m / 2, y + m / 2)


# ---------------- Transiciones entre pantallas ----------------
def pts_iris(W, H, cx, cy, R):
    """Rectángulo de pantalla completa con un agujero circular de radio R (se une con un hilo de área cero)."""
    p = [0, 0, W, 0, W, H, 0, H, 0, 0]
    if R > 1:
        p += [cx + R, cy]
        for i in range(1, 49):
            a = math.tau * i / 48
            p += [cx + R * math.cos(a), cy + R * math.sin(a)]
    return p


def transicion(fn, dur=0.26):
    """Cortina en iris: un círculo se cierra sobre la pantalla (aparece la manita 🤟), por detrás se cambia a la
    pantalla nueva (fn) y el círculo se abre revelándola. Ignora clics mientras dura."""
    if TR["activa"]:
        return
    W, H = dim()
    if W < 50 or H < 50:
        fn()
        return
    TR["activa"] = True
    lienzo.itemconfig("campo", state="hidden")              # el cuadro de texto no puede quedar debajo de la cortina
    cx, cy = W / 2, H / 2
    Rmax = math.hypot(cx, cy) + 12
    cort = lienzo.create_polygon(pts_iris(W, H, cx, cy, Rmax), fill=P_PETROLEO, outline="", tags="trans")
    aro = lienzo.create_oval(cx - Rmax, cy - Rmax, cx + Rmax, cy + Rmax, outline=COLOR_CREMA, width=5, tags="trans")
    marca = lienzo.create_text(cx, cy, text="🤟", font=("Segoe UI Emoji", 10), tags="trans", state="hidden")
    lienzo.tag_raise("trans")
    est = {"fase": 0, "t0": time.monotonic()}

    def poner(R):
        lienzo.coords(cort, *pts_iris(W, H, cx, cy, R))
        lienzo.coords(aro, cx - R, cy - R, cx + R, cy + R)
        lienzo.itemconfig(aro, state="normal" if 2 < R < Rmax - 2 else "hidden")

    def paso():
        ahora = time.monotonic()
        t = ahora - est["t0"]
        if est["fase"] == 0:                                    # 1) se cierra
            u = min(1.0, t / dur)
            poner(Rmax * (1 - u * u))
            if u >= 1.0:
                est.update(fase=1, t0=ahora)
                lienzo.itemconfig(marca, state="normal")
                M["entrada_btn"] = True
                try:
                    fn()                                        # 2) cambio de pantalla, oculto por la cortina
                except Exception:
                    lienzo.delete("trans")
                    TR["activa"] = False
                    lienzo.itemconfig("campo", state="normal")
                    raise
                finally:
                    M["entrada_btn"] = False
                lienzo.tag_raise("trans")
        elif est["fase"] == 1:                                  # la manita "pop"
            u = min(1.0, t / 0.16)
            lienzo.itemconfig(marca, font=("Segoe UI Emoji", max(1, int(10 + 54 * ease_back(u)))))
            if u >= 1.0:
                est.update(fase=2, t0=ahora)
        else:                                                   # 3) se abre
            u = min(1.0, t / (dur * 1.2))
            poner(Rmax * (1 - (1 - u) ** 2))
            if u < 0.4:
                lienzo.itemconfig(marca, font=("Segoe UI Emoji", max(1, int(64 * (1 - u / 0.4)))))
            else:
                lienzo.itemconfig(marca, state="hidden")
            if u >= 1.0:
                lienzo.delete("trans")
                TR["activa"] = False
                lienzo.itemconfig("campo", state="normal")      # ahora sí aparece el cuadro de texto
                return
        ventana.after(16, paso)
    paso()


def aparecer(dy=26, dur=0.26):
    """Entrada suave dentro de una misma sección (siguiente pregunta / palabra): todo sube y se asienta."""
    tok = E["tok"]
    its = list(lienzo.find_withtag("pantalla"))
    for it in its:
        lienzo.move(it, 0, dy)
    est = {"t0": time.monotonic(), "r": float(dy)}

    def paso():
        if tok != E["tok"]:
            return
        u = min(1.0, (time.monotonic() - est["t0"]) / dur)
        r = dy * (1 - u) ** 3
        for it in its:
            lienzo.move(it, 0, r - est["r"])
        est["r"] = r
        if u < 1.0:
            ventana.after(16, paso)
    paso()


def nueva(fn, deslizar=True):
    """Dibuja una pantalla nueva con animación de entrada: los botones brotan y el contenido sube suavemente."""
    M["entrada_btn"] = True
    try:
        fn()
    finally:
        M["entrada_btn"] = False
    if deslizar:
        aparecer()


def retrasar(seg):
    """Pospone 'seg' segundos las animaciones de entrada de la pantalla recién dibujada
    (botones que brotan, camino que se construye, barra, avatar y menú lateral)."""
    if M.get("cons"):
        M["cons"]["t0"] += seg
    for lista in (BARRAS, AVT, BTNS):
        for o in lista:
            if "t0" in o:
                o["t0"] += seg
    if NAVI["d"]:
        NAVI["tent"] += seg
        NAVI["tf"] += seg


def cambio_seccion(fn, emoji, nombre, direc=1, dur_sal=0.32, dur_ent=0.6):
    """Cambio dinámico entre Abecedario y Números:
    1) la pantalla actual sale deslizándose de lado y entra un letrero con el nombre de la sección destino,
    2) detrás del letrero se dibuja la sección nueva (fn) fuera de la pantalla,
    3) la sección nueva entra deslizándose, el letrero se va y luego brotan botones, camino, avatar y menú.
    direc = 1: hacia la derecha (Abecedario -> Números);  -1: hacia la izquierda (Números -> Abecedario)."""
    if TR["activa"]:
        return
    W, H = dim()
    if W < 50 or H < 50:
        fn()
        return
    TR["activa"], M["anim"] = True, True
    lienzo.itemconfig("campo", state="hidden")
    NAVI["d"], NAVI["fl"] = [], []                        # el menú lateral actual se va deslizando con lo demás
    cx, cy = W / 2, H / 2
    f_tit = tkfont.Font(family=FUENTE_FAMILIA, size=32, weight="bold")
    tw = f_tit.measure(nombre)
    bw, bh = int(tw + 64 + 22 + 110), 120
    ph = ImageTk.PhotoImage(crear_imagen_tarjeta(bw, bh, 44, 245, rgb(P_NARANJA), (255, 255, 255, 170)))
    lejos = W / 2 + bw                                    # distancia para que el letrero quede fuera de la pantalla
    x_emo = -bw / 2 + 55 + 32                             # posiciones relativas al centro del letrero
    x_tit = x_emo + 32 + 22
    banner = lienzo.create_image(0, 0, image=ph, tags="trans")
    sombra = lienzo.create_text(0, 0, text=nombre, anchor="w", fill=P_BOTON, font=f_tit, tags="trans")
    tit = lienzo.create_text(0, 0, text=nombre, anchor="w", fill="white", font=f_tit, tags="trans")
    emo = lienzo.create_text(0, 0, text=emoji, font=("Segoe UI Emoji", 34), tags="trans")
    estelas = [lienzo.create_line(0, 0, 0, 0, width=w, capstyle="round", fill=COLOR_CREMA, tags="trans")
               for w in (6, 4, 3)]
    est = {"fase": 0, "t0": time.monotonic(), "dx": 0.0, "tok": None, "ph": ph}

    def letrero(x, y, esc=1.0, rapidez=0.0):
        lienzo.coords(banner, x, y)
        lienzo.coords(sombra, x + x_tit + 2, y + 3)
        lienzo.coords(tit, x + x_tit, y)
        lienzo.coords(emo, x + x_emo, y)
        lienzo.itemconfig(emo, font=("Segoe UI Emoji", max(1, int(34 * esc))))
        for k, it in enumerate(estelas):                   # líneas de velocidad detrás del letrero
            ly = y + (k - 1) * 34
            largo = 260 * rapidez * (1 - 0.25 * k)
            cola = x + direc * (bw / 2 + 10 + 30 * k)
            lienzo.coords(it, cola, ly, cola + direc * largo, ly)
            lienzo.itemconfig(it, state="disabled" if largo > 4 else "hidden")

    def mover_pantalla(dx):
        lienzo.move("pantalla", dx - est["dx"], 0)
        est["dx"] = dx

    letrero(cx + direc * lejos, cy)
    lienzo.tag_raise("trans")

    def paso():
        ahora = time.monotonic()
        t = ahora - est["t0"]
        if est["fase"] == 0:                               # 1) sale la pantalla actual, entra el letrero
            u = min(1.0, t / dur_sal)
            mover_pantalla(-direc * W * u ** 3)
            e_ = ease_back(u)
            letrero(cx + direc * lejos * (1 - e_), cy, rapidez=1 - u)
            if u >= 1.0:
                M["entrada_btn"] = True
                try:
                    fn()                                   # 2) se dibuja la sección nueva...
                except Exception:
                    lienzo.delete("trans")
                    TR["activa"], M["anim"] = False, False
                    raise
                finally:
                    M["entrada_btn"] = False
                est["dx"] = 0.0
                mover_pantalla(direc * W)                  # ...fuera de la pantalla
                retrasar(0.12 + dur_ent * 0.7)
                est.update(fase=1, t0=ahora, tok=E["tok"])
                lienzo.tag_raise("trans")
        elif est["fase"] == 1:                             # el letrero "late" un instante
            u = min(1.0, t / 0.16)
            letrero(cx, cy - 6 * math.sin(math.pi * u), 1 + 0.35 * math.sin(math.pi * u))
            if u >= 1.0:
                est.update(fase=2, t0=ahora)
        else:                                              # 3) entra la sección nueva, sale el letrero
            u = min(1.0, t / dur_ent)
            if est["tok"] == E["tok"]:                     # (si la ventana se redibujó, ya está en su lugar)
                mover_pantalla(direc * W * (1 - u) ** 3)
            letrero(cx - direc * lejos * u ** 2, cy, rapidez=min(1.0, u * 3))
            if u >= 1.0:
                lienzo.delete("trans")
                TR["activa"], M["anim"] = False, False
                lienzo.itemconfig("campo", state="normal")
                return
        ventana.after(16, paso)
    paso()


def aviso_desbloqueo(acciones, titulo="¡Felicidades!", mensaje="Has desbloqueado una nueva sección.", emoji="🔓"):
    """Ventanita encima de la pantalla: oscurece el fondo, la tarjeta cae con rebote, el candado "brota" con
    confeti y aparecen los botones. acciones = [(texto, comando o None)]; None solo cierra el aviso."""
    W, H = dim()
    if W < 50 or H < 50:
        return
    cx, cy = W / 2, H / 2
    tok = E["tok"]
    tg = ("pantalla", "aviso")
    velo = ImageTk.PhotoImage(Image.new("RGBA", (W, H), rgb(P_PETROLEO, 185)))
    E["refs"].append(velo)
    fondo = lienzo.create_image(0, 0, anchor="nw", image=velo, tags=tg)
    lienzo.tag_bind(fondo, "<Button-1>", lambda e: "break")              # el velo no deja tocar lo de abajo
    lienzo.tag_bind(fondo, "<Enter>", lambda e: lienzo.config(cursor=""))
    cw, ch = 520, 330
    tc = ("pantalla", "aviso", "aviso_c")
    card = ImageTk.PhotoImage(crear_imagen_tarjeta(cw, ch, 34, 250, rgb(COLOR_TARJETA_SOLIDA), rgb(P_CELESTE_CLARO, 230)))
    E["refs"].append(card)
    lienzo.create_image(cx, cy, image=card, tags=tc)
    halo = lienzo.create_oval(cx - 46, cy - 156, cx + 46, cy - 64, fill=COLOR_BOTON, outline="white", width=4,
                              tags=tc)
    candado = lienzo.create_text(cx, cy - 110, text=emoji, font=("Segoe UI Emoji", 1), tags=tc)
    lienzo.create_text(cx + 2, cy - 17, text=titulo, fill=COLOR_SOMBRA, font=(FUENTE_FAMILIA, 30, "bold"), tags=tc)
    lienzo.create_text(cx, cy - 20, text=titulo, fill="white", font=(FUENTE_FAMILIA, 30, "bold"), tags=tc)
    lienzo.create_text(cx, cy + 35, text=mensaje, fill=COLOR_CREMA, font=(FUENTE_FAMILIA, 15, "bold"), tags=tc,
                       width=cw - 60, justify="center")
    est = {"cerrando": False}

    def cerrar(cmd):
        if est["cerrando"]:
            return
        est["cerrando"] = True
        t0, prev = time.monotonic(), [0.0]

        def salir():
            if tok != E["tok"]:
                return
            u = min(1.0, (time.monotonic() - t0) / 0.25)
            dy = -(H / 2 + ch) * u * u
            lienzo.move("aviso_c", 0, dy - prev[0])
            prev[0] = dy
            if u < 1.0:
                ventana.after(16, salir)
            else:
                lienzo.delete("aviso")
                if cmd:
                    cmd()
        salir()

    n = len(acciones)
    for j, (texto, cmd) in enumerate(acciones):
        bx = cx + (j - (n - 1) / 2) * 230
        b = btn(texto, lambda cmd=cmd: cerrar(cmd), bx, cy + 110, ancho=210, alto=44, entrada=False)
        lienzo.addtag_withtag("aviso", b)
        lienzo.addtag_withtag("aviso_c", b)
    lienzo.tag_raise("aviso_c")
    caida = H / 2 + ch
    lienzo.move("aviso_c", 0, -caida)                       # empieza arriba, fuera de la pantalla
    t0, prev = time.monotonic(), [-caida]
    lanzado = [False]

    def paso():
        if tok != E["tok"] or est["cerrando"] or not lienzo.coords(candado):
            return
        t = time.monotonic() - t0
        dy = -caida * (1 - ease_bounce(min(1.0, t / 0.75)))
        lienzo.move("aviso_c", 0, dy - prev[0])
        prev[0] = dy
        pop = ease_back(max(0.0, min(1.0, (t - 0.7) / 0.45)))          # el candado brota al aterrizar
        lienzo.itemconfig(candado, font=("Segoe UI Emoji", max(1, int(40 * pop))))
        c = lienzo.coords(halo)
        if c:
            hx, hy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
            R = 46 * (1 + 0.06 * math.sin(t * 5)) if t > 1.15 else 46
            lienzo.coords(halo, hx - R, hy - R, hx + R, hy + R)
            if t >= 0.75 and not lanzado[0]:
                lanzado[0] = True
                rafaga(hx, hy, 70)
                confeti()
        ventana.after(16 if t < 1.5 else 33, paso)
    paso()


# ---------------- Emojis flotantes (igual que el login) ----------------
EMOJIS = ["🤟", "✌️", "☝️", "🖐️", "👌", "👏", "👍", "👋"]


class SenaFlotante:
    def __init__(self, canvas, ancho, alto):
        self.canvas = canvas
        self.reiniciar(ancho, alto, True)
        self.tam = random.choice([26, 32, 40, 48])
        self.item = canvas.create_text(self.x, self.y, text=self.emoji, fill="white",
                                       font=("Segoe UI Emoji", self.tam), tags="sena")

    def reiniciar(self, ancho, alto, inicial=False):
        self.x0 = random.uniform(0, ancho)
        self.y = random.uniform(0, alto) if inicial else alto + random.uniform(20, 120)
        self.vel, self.amp = random.uniform(0.4, 1.3), random.uniform(15, 45)
        self.freq, self.fase = random.uniform(0.015, 0.04), random.uniform(0, math.tau)
        self.t, self.x = random.uniform(0, 1000), self.x0
        self.emoji = random.choice(EMOJIS)

    def actualizar(self, ancho, alto):
        self.t += 1
        self.y -= self.vel
        self.x = self.x0 + self.amp * math.sin(self.t * self.freq + self.fase)
        if self.y < -80:
            self.reiniciar(ancho, alto)
            self.canvas.itemconfig(self.item, text=self.emoji)
        self.canvas.coords(self.item, self.x, self.y)


senas_flot, ultimo_tam = [], (0, 0)
CONF = []


def confeti():
    W, H = dim()
    for _ in range(80):
        x, y = random.uniform(0, W), random.uniform(-H * 0.6, 0)
        c = random.choice(COLORES_CONFETI)
        it = lienzo.create_rectangle(x, y, x + random.randint(6, 12), y + random.randint(8, 16), fill=c, outline="", tags="pantalla")
        CONF.append([it, random.uniform(2, 5), random.uniform(-1.5, 1.5)])


def animar():
    ancho, alto = dim()
    if ancho > 50 and alto > 50:
        if not senas_flot:
            senas_flot.extend(SenaFlotante(lienzo, ancho, alto) for _ in range(45))
            fin()
        for s in senas_flot:
            s.actualizar(ancho, alto)
        E["t"] = E.get("t", 0) + 1
        lienzo.itemconfig("pulso", width=3 + 3 * abs(math.sin(E["t"] * 0.08)))
        tick_nodos()
        tick_barras()
        tick_avatares()
        tick_retro()
        tick_botones()
        tick_senas()
        tick_nav()
        tick_particulas()
        for c in CONF[:]:
            co = lienzo.coords(c[0])
            if not co or co[1] > alto:
                lienzo.delete(c[0])
                CONF.remove(c)
            else:
                lienzo.move(c[0], c[2], c[1])
    ventana.after(33, animar)


def al_redimensionar(e):
    global fondo_tk, ultimo_tam
    if (e.width, e.height) == ultimo_tam:
        return
    ultimo_tam = (e.width, e.height)
    FONDO["img"] = generar_degradado(e.width, e.height)
    fondo_tk = ImageTk.PhotoImage(FONDO["img"])
    OPACA_CACHE.clear()
    lienzo.itemconfig(item_fondo, image=fondo_tk)
    if E["job"]:
        ventana.after_cancel(E["job"])
    E["job"] = ventana.after(150, lambda: E["actual"] and E["actual"]())


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .navegacion import tick_nav
from .numeros import sid
from .avatares import AV_FULL, AV_IMGS, foto_avatar, foto_completo

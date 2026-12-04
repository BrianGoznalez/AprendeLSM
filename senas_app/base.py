# -*- coding: utf-8 -*-
"""Ventana principal, fondo y piezas de dibujo (textos, tarjetas, botones animados, señas)."""
import math
import random
import time
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk, ImageDraw, ImageFilter
from .config import (
    ANIMS, ESTRELLAS, MUNDOS,
    ANIM_ENTRADA_BOTONES, AVT, BOTONES_PULSO, BARRAS, BTNS, COLOR_BARRA, COLOR_BARRA_FONDO, COLOR_BORDE_TARJETA,
    COLOR_BOTON, COLOR_BOTON_2, COLOR_BOTON_2_HOVER, COLOR_BOTON_HOVER, COLOR_CREMA, COLOR_FONDO, COLOR_PILDORA, COLOR_TEXTO_SECUNDARIO,
    COLOR_SOMBRA, COLOR_TARJETA, COLOR_TARJETA_SOLIDA, COLOR_TEXTO_CLARO, COLOR_TEXTO_OSCURO, E, FUENTE_FAMILIA,
    IMGS, M, NAVI, NODOS, P_AZUL_2, P_BLANCO, P_CELESTE, P_CELESTE_CLARO, P_HIELO, P_NARANJA, RETRO, TEAL_CLARO,
    TEAL_MEDIO, TEAL_PROFUNDO, TR, rgb as hex_rgb,
)


# ---------------- Ventana, fondo y widgets (estilo del login) ----------------
ventana = tk.Tk()
ventana.title("Lenguaje de Señas - Aprende el abecedario")
try:
    ventana.state("zoomed")
except Exception:
    ventana.attributes("-fullscreen", True)
ventana.bind("<Escape>", lambda e: ventana.attributes("-fullscreen", False))
ventana.configure(bg=COLOR_FONDO)
lienzo = tk.Canvas(ventana, bg=COLOR_FONDO, highlightthickness=0, bd=0)
lienzo.pack(fill="both", expand=True)


def mezcla(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def generar_degradado(ancho, alto):
    gw, gh = 96, 60
    pq = Image.new("RGB", (gw, gh))
    px = pq.load()
    for j in range(gh):
        v = j / (gh - 1)
        for i in range(gw):
            u = i / (gw - 1)
            t = u * 0.35 + v * 0.65
            base = mezcla(TEAL_CLARO, TEAL_MEDIO, t / 0.5) if t < 0.5 else mezcla(TEAL_MEDIO, TEAL_PROFUNDO, (t - 0.5) / 0.5)
            px[i, j] = base                      # solo tonos azul/teal (sin el degradado naranja de la esquina)
    return pq.resize((max(1, ancho), max(1, alto)), Image.Resampling.BICUBIC)


FONDO = {"img": None}                        # copia PIL del degradado (para tarjetas opacas)
item_fondo = lienzo.create_image(0, 0, anchor="nw", tags="bg")


class BotonRedondeado(tk.Canvas):
    def __init__(self, parent, texto, comando, ancho=220, alto=44, tam=11, color=COLOR_BOTON,
                 color_hover=COLOR_BOTON_HOVER, color_press=COLOR_BOTON_HOVER,
                 color_borde=P_NARANJA, color_sombra=P_AZUL_2, color_brillo=P_HIELO, bg_padre=COLOR_TARJETA):
        super().__init__(parent, width=ancho, height=alto, bg=bg_padre, highlightthickness=0, bd=0, cursor="hand2")
        self.ancho, self.alto, self.comando = ancho, alto, comando
        self.color, self.color_hover, self.color_press = color, color_hover, color_press
        self._rect(2, 4, ancho - 2, alto - 1, 18, fill=color_sombra, outline="")
        self.cuerpo = self._rect(2, 2, ancho - 2, alto - 4, 18, fill=color, outline=color_borde, width=1)
        self.create_line(22, 5, ancho - 22, 5, fill=color_brillo, width=1)
        self.create_text(ancho / 2, (alto - 2) / 2, text=texto, fill="white",
                         font=tkfont.Font(family=FUENTE_FAMILIA, size=tam, weight="bold"))
        self.bind("<Enter>", lambda e: self.itemconfig(self.cuerpo, fill=self.color_hover))
        self.bind("<Leave>", lambda e: self.itemconfig(self.cuerpo, fill=self.color))
        self.bind("<ButtonPress-1>", lambda e: self.itemconfig(self.cuerpo, fill=self.color_press))
        self.bind("<ButtonRelease-1>", self._soltar)

    def _rect(self, x1, y1, x2, y2, r, **kw):
        p = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
             x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(p, smooth=True, **kw)

    def _soltar(self, e):
        dentro = 0 <= e.x <= self.ancho and 0 <= e.y <= self.alto
        self.itemconfig(self.cuerpo, fill=self.color_hover if dentro else self.color)
        if dentro and self.comando:
            self.comando()


# ---------------- Helpers de dibujo ----------------
def dim():
    return lienzo.winfo_width(), lienzo.winfo_height()


def lim():
    E["tok"] += 1
    E.pop("marca", None)
    E.pop("marca_y", None)
    lienzo.delete("pantalla")
    for w in E["w"]:
        w.destroy()
    E["w"], E["refs"] = [], []
    NODOS.clear()
    BTNS.clear()
    M["nav_vivo"] = bool(NAVI["d"])       # ¿la pantalla anterior tenía menú lateral?
    NAVI["d"], NAVI["fl"] = [], []
    BARRAS.clear()
    AVT.clear()
    RETRO.clear()
    ANIMS.clear()
    MUNDOS.clear()
    ESTRELLAS.clear()
    M["cons"] = None


FIJOS = {"ayuda_btn", "ayuda_b", "retro", "retro_ok"}          # lo que NO se mueve al centrar el contenido


def centrar_contenido():
    """Centra verticalmente, dentro de la tarjeta, todo lo que se dibujó DESPUÉS del encabezado (instruccion):
    queda debajo del título y arriba del cartel de correcto / incorrecto, sin chocar con ninguno."""
    m = E.pop("marca", None)
    if m is None:
        return
    arriba = E.pop("marca_y", 160)
    abajo = dim()[1] - 118
    def caja(i):                                              # los botones que aparecen con animación están ocultos: se miden por sus coordenadas
        if lienzo.itemcget(i, "state") != "hidden":
            return lienzo.bbox(i)
        c = lienzo.coords(i)
        return (min(c[0::2]), min(c[1::2]), max(c[0::2]), max(c[1::2])) if len(c) >= 2 else None

    items = [i for i in lienzo.find_withtag("pantalla") if i > m and not (set(lienzo.gettags(i)) & FIJOS)]
    H = dim()[1]
    movibles = []
    for i in items:                                           # lo que está pegado abajo (botón Siguiente, etc.) se queda donde está
        c = caja(i)
        if c and c[1] < H - 118:
            movibles.append((i, c))
    if not movibles:
        return
    items = [i for i, _ in movibles]
    y1, y2 = min(c[1] for _, c in movibles), max(c[3] for _, c in movibles)
    dy = (arriba + abajo) / 2 - (y1 + y2) / 2 if y2 - y1 <= abajo - arriba else max(0.0, arriba - y1)   # muy alto: no se sube nunca
    if abs(dy) >= 1:
        for i in items:
            lienzo.move(i, 0, dy)


def fin():                                   # fondo y emojis siempre detrás de la pantalla
    centrar_contenido()
    lienzo.tag_lower("sena")
    lienzo.tag_lower("bg")


def txt(x, y, t, tam=12, color=COLOR_TEXTO_CLARO, fam=FUENTE_FAMILIA, sombra=False, **kw):
    if sombra:
        lienzo.create_text(x + 2, y + 3, text=t, fill=COLOR_SOMBRA, font=(fam, tam, "bold"), tags="pantalla", **kw)
    return lienzo.create_text(x, y, text=t, fill=color, font=(fam, tam, "bold"), tags="pantalla", **kw)


def clic(item, cmd):
    lienzo.tag_bind(item, "<Button-1>", lambda e: None if TR["activa"] else cmd())   # sin clics durante transiciones
    lienzo.tag_bind(item, "<Enter>", lambda e: lienzo.config(cursor="hand2"))
    lienzo.tag_bind(item, "<Leave>", lambda e: lienzo.config(cursor=""))


def campo_texto(x, y, ent, w, h):
    """Coloca un cuadro de texto en el lienzo. Los widgets de Tk siempre quedan ENCIMA de lo dibujado (incluida la
    cortina de transición), así que al entrar a una pantalla nueva el cuadro se mantiene oculto y aparece al final,
    junto con lo demás, en vez de verse antes que todo."""
    oculto = TR["activa"] or bool(M.get("entrada_btn"))
    lienzo.create_window(x, y, window=ent, width=w, height=h, tags=("pantalla", "campo"),
                         state="hidden" if oculto else "normal")
    if oculto and not TR["activa"]:                 # pantalla nueva sin cortina (siguiente pregunta): breve espera
        tok = E["tok"]
        ventana.after(220, lambda: tok == E["tok"] and lienzo.itemconfig("campo", state="normal"))


def rr(x1, y1, x2, y2, r=30, **kw):
    p = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
         x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    kw.setdefault("tags", "pantalla")
    return lienzo.create_polygon(p, smooth=True, **kw)


ALPHA_TARJETA = 110                          # opacidad de la tarjeta estilo login (0 = invisible, 255 = sólida)


BORDE_TARJETA = hex_rgb(P_CELESTE_CLARO, 110)  # borde tenue: celeste claro semitransparente


def crear_imagen_tarjeta(ancho, alto, radio=30, alpha=ALPHA_TARJETA, rgb=hex_rgb(P_CELESTE), borde=BORDE_TARJETA):
    """Rectángulo redondeado RGBA: relleno translúcido y borde fino y suave (igual que la tarjeta del login)."""
    k = 4 if ancho * alto < 200000 else 2  # supermuestreo para bordes suaves
    img = Image.new("RGBA", (ancho * k, alto * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        (2 * k, 2 * k, (ancho - 2) * k, (alto - 2) * k), radius=radio * k,
        fill=rgb + (alpha,),
        outline=borde, width=max(1, int(1.5 * k))
    )
    img = img.filter(ImageFilter.GaussianBlur(0.6 * k))          # difumina ligeramente el contorno
    return img.resize((ancho, alto), Image.Resampling.LANCZOS)


TARJ_CACHE = {}


def foto_tarjeta(w, h, radio=30, rgb=hex_rgb(P_CELESTE), alpha=ALPHA_TARJETA, borde=BORDE_TARJETA):
    """PhotoImage de la tarjeta translúcida; se guarda en caché porque crearla es lo más lento."""
    clave = (int(w), int(h), radio, rgb, alpha, borde)
    if clave not in TARJ_CACHE:
        if len(TARJ_CACHE) > 14:
            TARJ_CACHE.clear()
        TARJ_CACHE[clave] = ImageTk.PhotoImage(crear_imagen_tarjeta(int(w), int(h), radio, alpha, rgb, borde))
    return TARJ_CACHE[clave]


OPACA_CACHE = {}                             # (se conserva por compatibilidad con al_redimensionar)


def foto_tarjeta_opaca(cx, cy, w, h, radio=30):
    """Tarjeta para niveles y preguntas: color sólido de la paleta (#3C828C) con borde celeste fino,
    así el fondo animado no interfiere con lo que hay que resolver."""
    return foto_tarjeta(w, h, radio, hex_rgb(COLOR_TARJETA_SOLIDA), 255, hex_rgb(P_CELESTE, 170))


def tarjeta(cx, cy, w, h, estilo_login=True, opaca=False):
    """Todas las tarjetas de la app usan el estilo del login (translúcida, borde fino).
    opaca=True: se usa en niveles y preguntas para que el fondo animado no interfiera con lo que hay que resolver."""
    if opaca:
        E["cw"] = w                                           # ancho de la tarjeta de la actividad (lo usa instruccion)
    if estilo_login:
        foto = foto_tarjeta_opaca(cx, cy, w, h) if opaca else foto_tarjeta(w, h)
        lienzo.create_image(cx, cy, image=foto, tags="pantalla")
        return
    x1, y1, x2, y2 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    rr(x1 + 6, y1 + 12, x2 + 6, y2 + 12, fill=COLOR_SOMBRA, outline="")
    rr(x1, y1, x2, y2, fill=COLOR_TARJETA, outline=P_BLANCO, width=4)
    rr(x1 + 10, y1 + 10, x2 - 10, y2 - 10, 24, fill="", outline=P_CELESTE_CLARO, width=2)


def pildora(x, y, texto, w=190):
    rr(x, y - 18, x + w, y + 18, 18, fill=COLOR_PILDORA, outline=COLOR_CREMA, width=2)
    txt(x + w / 2, y, texto, 11)


def instruccion(cx, titulo, detalle=None, ancho=820):
    """Encabezado de cada actividad: la instrucción en grande y, debajo, una línea que explica cómo resolverla."""
    cw = E.get("cw", 700)
    ids = [txt(cx, 119, titulo, 19, COLOR_TEXTO_SECUNDARIO, width=int(cw - 90), justify="center")]
    if detalle:
        ids.append(txt(cx, 141, detalle, 12, COLOR_CREMA, width=int(min(ancho, cw - 110)), justify="center"))
    cajas = [c for c in (lienzo.bbox(i) for i in ids) if c]
    E["marca_y"] = (max(c[3] for c in cajas) if cajas else 150) + 16       # el contenido empieza debajo del encabezado
    E["marca"] = max(lienzo.find_all())                                      # y todo lo posterior se centra (ver fin)


def etiqueta_sena(k):
    """Nombre legible de la clave de una seña: 'w:POR FAVOR' -> 'POR FAVOR', '#7' -> '7', 'K' -> 'K'."""
    k = str(k)
    return k[2:] if k.startswith("w:") else k[1:] if k.startswith("#") else k


def ayuda(cx, cw, texto, refs=None):
    """Botón 💡 en la esquina de la tarjeta de la pregunta. Al tocarlo se despliega la ayuda:
    - con 'refs' (claves de señas): las señas con las que se resuelve ESTE ejercicio, cada una con su nombre;
    - sin 'refs': un consejo corto (texto)."""
    x, y = cx + cw / 2 - 42, 104
    tg = ("pantalla", "ayuda_btn")
    lienzo.create_oval(x - 17, y - 17, x + 17, y + 17, fill=COLOR_BOTON, outline="white", width=2, tags=tg)
    lienzo.create_text(x, y, text="💡", font=("Segoe UI Emoji", 13), tags=tg)
    claves = sorted(dict.fromkeys(refs or []), key=lambda k: etiqueta_sena(k).lower())     # sin repetir y en orden alfabético

    def cerrar():
        lienzo.delete("ayuda_b")

    def alternar():
        if lienzo.find_withtag("ayuda_b"):
            cerrar()
            return
        tb = ("pantalla", "ayuda_b")
        if claves:
            maxw = int(min(cw - 50, 600))
            cols = min(len(claves), 5 if maxw >= 560 else 4 if maxw >= 460 else 3)
            lado = int(max(40, min(64, (maxw - 40) / cols - 50)))
            paso = lado + 50
            w = cols * paso + 40
            filas = -(-len(claves) // cols)
            h = 84 + filas * (lado + 52)
            bx = min(x + 22 - w / 2, cx + cw / 2 - 12 - w / 2)
            bx = max(bx, cx - cw / 2 + 12 + w / 2)
            by = y + 24 + h / 2
            lienzo.create_image(bx, by, image=foto_tarjeta(w, h, 20, hex_rgb(COLOR_TARJETA_SOLIDA), 255,
                                                           hex_rgb(P_CELESTE_CLARO, 230)), tags=tb)
            lienzo.create_text(bx, by - h / 2 + 24, text="💡 Ayuda · las señas de este ejercicio", fill=COLOR_CREMA,
                               font=(FUENTE_FAMILIA, 12, "bold"), tags=tb)
            for j, k in enumerate(claves):
                gx = bx + ((j % cols) - (cols - 1) / 2) * paso
                gy = by - h / 2 + 54 + lado / 2 + 6 + (j // cols) * (lado + 52)
                sena_t(k, gx, gy, lado, tag="ayuda_b", m=3)
                lienzo.create_text(gx, gy + lado / 2 + 22, text=etiqueta_sena(k), fill=COLOR_TEXTO_CLARO, width=paso - 12,
                                   justify="center", font=(FUENTE_FAMILIA, 9, "bold"), tags=tb)
        else:
            w = int(min(450, cw - 70))
            lineas = -(-len(texto) // max(10, int((w - 72) / 7.6)))
            h = 76 + 20 * lineas
            bx, by = x + 22 - w / 2, y + 24 + h / 2                     # el borde derecho queda bajo el botón
            lienzo.create_image(bx, by, image=foto_tarjeta(w, h, 20, hex_rgb(COLOR_TARJETA_SOLIDA), 255,
                                                           hex_rgb(P_CELESTE_CLARO, 230)), tags=tb)
            lienzo.create_text(bx - w / 2 + 34, by - h / 2 + 28, text="💡 Ayuda", anchor="w", fill=COLOR_CREMA,
                               font=(FUENTE_FAMILIA, 12, "bold"), tags=tb)
            lienzo.create_text(bx - w / 2 + 34, by - h / 2 + 54, text=texto, anchor="nw", fill=COLOR_TEXTO_CLARO,
                               width=w - 68, font=(FUENTE_FAMILIA, 11, "bold"), tags=tb)
        lienzo.tag_raise("ayuda_b")
        clic("ayuda_b", cerrar)

    clic("ayuda_btn", alternar)


AVISO_ESCRIBE = "Escribe una respuesta antes de comprobar"
AVISO_SELECCIONA = "Selecciona una respuesta antes de comprobar"


def aviso_corto(texto, w=580, seg=2.4):
    """Pequeño aviso abajo de la pantalla que se quita solo (el mismo de los niveles bloqueados)."""
    W, H = dim()
    lienzo.delete("toast")
    a = set(lienzo.find_all())
    pildora(W / 2 - w / 2, H - 118, texto, w)
    for it in set(lienzo.find_all()) - a:
        lienzo.addtag_withtag("toast", it)
    M["toast_n"] = M.get("toast_n", 0) + 1
    n, tok = M["toast_n"], E["tok"]
    ventana.after(int(seg * 1000), lambda: n == M["toast_n"] and tok == E["tok"] and lienzo.delete("toast"))


def pts_rr(x1, y1, x2, y2, r):
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


def btn(t, cmd, x, y, ancho=240, alto=42, bg=None, tam=11, color=COLOR_BOTON, color_hover=COLOR_BOTON_HOVER,
        color_press=COLOR_BOTON_HOVER, color_borde=P_NARANJA, color_sombra=P_AZUL_2, color_brillo=P_HIELO,
        pulso=None, entrada=None, secundario=False):
    """Botón redondeado animado (dibujado sobre el lienzo).
    - Al aparecer en una pantalla nueva "brota" con rebote (escalonado).
    - Al pasar el cursor se eleva, crece un poco y le cruza un destello.
    - Al presionarlo se hunde.
    - "Respira" con un halo, igual que el botón de la bienvenida (pulso=None usa BOTONES_PULSO de config)."""
    if pulso is None:
        pulso = BOTONES_PULSO
    if secundario:                                   # botón secundario (Volver, Borrar): azul de la paleta
        color, color_hover, color_press = COLOR_BOTON_2, COLOR_BOTON_2_HOVER, COLOR_BOTON_2_HOVER
        color_borde, color_brillo = P_CELESTE, P_CELESTE
    if entrada is None:
        entrada = ANIM_ENTRADA_BOTONES and bool(M.get("entrada_btn"))
    ox, oy = x - ancho / 2, y - alto / 2
    tag = f"btn{len(lienzo.find_all())}_{random.randint(0, 10**6)}"
    tg = ("pantalla", tag)
    est0 = "hidden" if entrada else "normal"
    estd = "hidden" if entrada else "disabled"
    halo = None
    if pulso:
        halo = rr(ox, oy, ox + ancho, oy + alto - 2, 20, fill="", outline=COLOR_CREMA, width=3,
                  tags=tg + ("pulso",), state="hidden")
    sombra = rr(ox + 2, oy + 4, ox + ancho - 2, oy + alto - 1, 18, fill=color_sombra, outline="", tags=tg, state=est0)
    cuerpo = rr(ox + 2, oy + 2, ox + ancho - 2, oy + alto - 4, 18, fill=color, outline=color_borde, width=1,
                tags=tg, state=est0)
    brillo = lienzo.create_line(ox + 22, oy + 5, ox + ancho - 22, oy + 5, fill=color_brillo, width=1, tags=tg,
                                state=estd)
    destello = lienzo.create_line(ox + 22, oy + 5, ox + 22, oy + 5, fill="white", width=3, capstyle="round",
                                  tags=tg, state="hidden")
    texto = lienzo.create_text(x, oy + (alto - 2) / 2, text=t, fill="white", font=(FUENTE_FAMILIA, tam, "bold"),
                               tags=tg, state=estd)          # el clic lo recibe el cuerpo del botón
    ref = lienzo.create_line(x, y, x, y, tags=tg, state="hidden")   # viaja con el botón (p. ej. cuando sube el cartel)
    o = {"ref": ref, "w": ancho, "h": alto, "tam": tam, "fs": tam, "sombra": sombra, "cuerpo": cuerpo,
         "brillo": brillo, "destello": destello, "texto": texto, "halo": halo, "hv": False,
         "s": 0.0 if entrada else 1.0, "v": 0.0, "vo": 0.0, "p": 0.0, "po": 0.0, "ds": None, "sal": -1.0,
         "ent": not entrada, "vis": not entrada, "dirty": bool(entrada),
         "t0": time.monotonic() + 0.05 + 0.07 * len(BTNS)}
    BTNS.append(o)
    est = {"dentro": False}

    def entrar(e):
        est["dentro"] = True
        lienzo.itemconfig(cuerpo, fill=color_hover)
        lienzo.config(cursor="hand2")
        ahora = time.monotonic()
        o["vo"] = 1.0
        if ahora - o["sal"] > 0.08:                   # (evita repetir el destello al cruzar sombra <-> cuerpo)
            o["ds"] = ahora

    def salir(e):
        est["dentro"] = False
        lienzo.itemconfig(cuerpo, fill=color)
        lienzo.config(cursor="")
        o["vo"], o["po"], o["sal"] = 0.0, 0.0, time.monotonic()

    def presionar(e):
        lienzo.itemconfig(cuerpo, fill=color_press)
        o["po"] = 1.0

    def soltar(e):
        lienzo.itemconfig(cuerpo, fill=color_hover if est["dentro"] else color)
        o["po"] = 0.0
        if est["dentro"] and cmd and not TR["activa"]:
            lienzo.config(cursor="")
            cmd()
    lienzo.tag_bind(tag, "<Enter>", entrar)
    lienzo.tag_bind(tag, "<Leave>", salir)
    lienzo.tag_bind(tag, "<ButtonPress-1>", presionar)
    lienzo.tag_bind(tag, "<ButtonRelease-1>", soltar)
    return tag


def aplicar_boton(o, ahora):
    c = lienzo.coords(o["ref"])
    if not c:
        return
    cx, cy = c[0], c[1]
    s, v, p = o["s"], o["v"], o["p"]
    k = max(s, 0.0) * (1 + 0.05 * v - 0.04 * p)             # entrada + crece al hover - se hunde al presionar
    lift = -3 * v + 2 * p
    hw, hh = (o["w"] / 2 - 2) * k, (o["h"] - 6) / 2 * k
    by, r = cy - 1 + lift, 18 * k
    lienzo.coords(o["cuerpo"], *pts_rr(cx - hw, by - hh, cx + hw, by + hh, r))
    sh = (o["h"] - 5) / 2 * k
    lienzo.coords(o["sombra"], *pts_rr(cx - hw, cy + 1.5 + v - sh, cx + hw, cy + 1.5 + v + sh, r))
    lienzo.coords(o["texto"], cx, by)
    yb = by - hh + 3 * k
    lienzo.coords(o["brillo"], cx - hw + 20 * k, yb, cx + hw - 20 * k, yb)
    fs = o["tam"] if o["ent"] else max(1, int(o["tam"] * max(s, 0.0)))
    if fs != o["fs"]:
        o["fs"] = fs
        lienzo.itemconfig(o["texto"], font=(FUENTE_FAMILIA, fs, "bold"))
    vis = s > 0.03
    if vis != o["vis"]:
        o["vis"] = vis
        lienzo.itemconfig(o["cuerpo"], state="normal" if vis else "hidden")
        lienzo.itemconfig(o["sombra"], state="normal" if vis else "hidden")
        lienzo.itemconfig(o["brillo"], state="disabled" if vis else "hidden")
        lienzo.itemconfig(o["texto"], state="disabled" if vis else "hidden")
    if o["ds"] is not None:                                   # destello que cruza el botón
        u = (ahora - o["ds"]) / 0.5
        if u >= 1:
            o["ds"] = None
            lienzo.itemconfig(o["destello"], state="hidden")
        else:
            xs = cx - hw + 14 + max(1.0, 2 * hw - 56) * u
            lienzo.coords(o["destello"], xs, yb, xs + 26, yb)
            lienzo.itemconfig(o["destello"], state="disabled")
    if o["halo"]:                                             # halo que respira (solo cuando no hay hover)
        mostrar = o["ent"] and v < 0.05
        if mostrar:
            e = 3 + 3 * abs(math.sin(E["t"] * 0.08))
            lienzo.coords(o["halo"], *pts_rr(cx - hw - e, by - hh - e, cx + hw + e, by + hh + e, 18 + e))
        if mostrar != o["hv"]:
            o["hv"] = mostrar
            lienzo.itemconfig(o["halo"], state="disabled" if mostrar else "hidden")


def tick_botones():
    ahora = time.monotonic()
    for o in BTNS:
        cam = o["dirty"]
        if not o["ent"]:                                      # aparición con rebote
            u = (ahora - o["t0"]) / 0.38
            if u >= 0:
                if u >= 1:
                    o["ent"] = True
                s = ease_back(min(1.0, u))
                if s != o["s"]:
                    o["s"], cam = s, True
        for k, ko, vel in (("v", "vo", 0.3), ("p", "po", 0.5)):   # hover / presión suavizados
            d = o[ko] - o[k]
            if abs(d) > 0.004:
                o[k] += d * vel
                cam = True
            elif d:
                o[k] = o[ko]
                cam = True
        if cam or o["ds"] is not None or o["halo"]:
            o["dirty"] = False
            aplicar_boton(o, ahora)


def barra_leccion(f):
    """Barra de avance de arriba en lecciones, ejercicios y exámenes (igual en Abecedario y Números)."""
    W = dim()[0]
    lienzo.create_line(100, 45, W - 100, 45, width=16, capstyle="round", fill=COLOR_BARRA_FONDO, tags="pantalla")
    if f > 0:
        lienzo.create_line(100, 45, 100 + (W - 200) * min(1.0, f), 45, width=16, capstyle="round",
                           fill=COLOR_BARRA, tags="pantalla")


def pildora_cifra(cx, y, v, tam=34, alto=64):
    """Píldora naranja con una letra, palabra o cifra grande (misma pieza en Abecedario y Números)."""
    w = 60 + int(tam * 0.8) * len(str(v))
    rr(cx - w / 2, y - alto / 2, cx + w / 2, y + alto / 2, 28, fill=COLOR_BOTON, outline="white", width=4)
    txt(cx, y, str(v), tam)


class Animada:
    """Seña en movimiento (video en bucle): lista de fotogramas PIL RGBA y su duración en segundos."""

    def __init__(self, frames, duraciones):
        self.frames = frames
        self.dur = duraciones
        self._ph = {}                                   # lado -> lista de PhotoImage ya preparadas

    def fotos(self, lado):
        if lado not in self._ph:
            fs = []
            for f in self.frames:
                c = f.copy()
                c.thumbnail((lado, lado))
                fs.append(ImageTk.PhotoImage(c))
            self._ph[lado] = fs
        return self._ph[lado]


def dibujar_animada(an, x, y, lado, tags):
    """Dibuja una seña animada y la registra para que tick_senas la vaya reproduciendo en bucle."""
    fs = an.fotos(lado)
    item = lienzo.create_image(x, y, image=fs[0], tags=tags)
    ANIMS.append({"item": item, "an": an, "fs": fs, "i": 0, "t": time.time() + an.dur[0]})


def tick_senas():
    """Avanza los fotogramas de las señas animadas (se llama en cada vuelta de animar)."""
    ahora = time.time()
    for a in ANIMS:
        if ahora >= a["t"]:
            a["i"] = (a["i"] + 1) % len(a["fs"])
            lienzo.itemconfig(a["item"], image=a["fs"][a["i"]])
            a["t"] = ahora + a["an"].dur[a["i"]]


def sena(letra, x, y, lado):
    """Dibuja la imagen de la seña (espera a que termine de descargarse si hace falta)."""
    tok = E["tok"]
    r = rr(x - lado / 2 - 12, y - lado / 2 - 12, x + lado / 2 + 12, y + lado / 2 + 12, 20,
           fill=P_BLANCO, outline=COLOR_BORDE_TARJETA, width=2)
    y0 = lienzo.coords(r)[1]

    def poner():
        if tok != E["tok"]:
            return
        yy = y + lienzo.coords(r)[1] - y0                      # sigue al marco si la pantalla se centró
        im = IMGS.get(letra)
        if im is None:
            t = txt(x, yy, "Cargando seña…", 12, COLOR_TEXTO_OSCURO)
            ventana.after(300, lambda: (lienzo.delete(t), poner()))
            return
        if isinstance(im, Animada):
            dibujar_animada(im, x, yy, lado, "pantalla")
            return
        c = im.copy()
        c.thumbnail((lado, lado))
        ph = ImageTk.PhotoImage(c)
        E["refs"].append(ph)
        lienzo.create_image(x, yy, image=ph, tags="pantalla")
    poner()



def sena_t(letra, x, y, lado, tag=None, m=4, borde=COLOR_BORDE_TARJETA, ancho=2):
    """Seña con marco blanco; si se da 'tag', se puede hacer clic en ella."""
    tok = E["tok"]
    r = rr(x - lado / 2 - m, y - lado / 2 - m, x + lado / 2 + m, y + lado / 2 + m, 14,
           fill=P_BLANCO, outline=borde, width=ancho)
    if m < 9:                                                  # relleno mínimo entre la imagen y el borde del marco
        lado, m = lado + 2 * m - 18, 9
    tags = ("pantalla",) + ((tag,) if tag else ())
    if tag:
        lienzo.addtag_withtag(tag, r)
    y0 = lienzo.coords(r)[1]

    def poner():
        if tok != E["tok"]:
            return
        yy = y + lienzo.coords(r)[1] - y0                      # sigue al marco si la pantalla se centró
        im = IMGS.get(letra)
        if im is None:
            ventana.after(300, poner)
            return
        if isinstance(im, Animada):
            dibujar_animada(im, x, yy, lado, tags)
            return
        c = im.copy()
        c.thumbnail((lado, lado))
        ph = ImageTk.PhotoImage(c)
        E["refs"].append(ph)
        lienzo.create_image(x, yy, image=ph, tags=tags)
    poner()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .animaciones import ease_back

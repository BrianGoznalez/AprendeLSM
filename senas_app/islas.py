# -*- coding: utf-8 -*-
"""Islas del nivel Avanzado: al entrar al mundo Avanzado se eligen dos islas flotantes (Avanzado 1 y Avanzado 2).

Mismo estilo que los mundos del selector de niveles: se dibujan con código (Pillow, sin imágenes), usan solo colores de la
paleta de la app, llevan contorno blanco, halo, pegatinas redondas con símbolos y objetos en 3D que flotan encima.
- Avanzado 1 (celeste): letras y números dentro de frases.   - Avanzado 2 (naranja): formar frases con señas.
Las islas se mecen suavemente (solo se mueven las imágenes, no se vuelven a dibujar).
"""
import math
import time
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk
from .config import (
    COLOR_CREMA, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, D, E, M, P_AZUL_2, P_BLANCO, P_BOTON, P_CELESTE,
    P_CELESTE_CLARO, P_BARRA, P_NARANJA, P_PETROLEO, P_TURQUESA, USUARIO, rgb,
)
from .base import aviso_corto, btn, clic, dim, fin, lienzo, lim, pildora, txt, ventana
from .mundos import _burbuja, _casa, _color, _corazon, _dialogo, _estrella, _glifo, _mezcla, estrellas

CW, CH, OY = 1.5, 1.22, 0.14                       # lienzo de cada isla (en anchos) y bajada del césped; deja sitio al halo
EY = OY + 0.29 - CH / 2                          # centro del césped respecto al centro de la imagen (en anchos)
S = 2                                                   # las islas se dibujan al doble y se reducen (bordes suaves)
ISLAS = {"tok": None, "items": []}                      # imágenes que se mecen (se descartan al cambiar de pantalla)
_FOTOS = {}                                             # PhotoImage ya hechos (dibujar una isla tarda un poco)
_t0 = time.monotonic()

# Colores del césped de cada isla (de arriba a abajo) y del halo
TOPE = {"a1": (P_CELESTE_CLARO, P_CELESTE, P_TURQUESA), "a2": (_mezcla(P_BOTON, P_BLANCO, 0.45), P_BOTON, P_NARANJA),
        "a3": (_mezcla(P_TURQUESA, P_BLANCO, 0.55), _mezcla(P_TURQUESA, P_BOTON, 0.45), _mezcla(P_BOTON, P_PETROLEO, 0.5))}
HALO = {"a1": P_CELESTE, "a2": P_NARANJA, "a3": _mezcla(P_TURQUESA, P_BOTON, 0.5)}


# ---------------- Dibujo de una isla ----------------
def _rgba(c, a):
    """Color con transparencia: acepta un hex de la paleta o una tupla RGB ya mezclada."""
    return tuple(c) + (a,) if isinstance(c, tuple) else rgb(c, a)


def _grad_v(w, h, paradas):
    g = Image.new("L", (1, h))
    g.putdata([int(255 * y / max(1, h - 1)) for y in range(h)])
    return _color(g.resize((w, h)), paradas)


def _pegatina(fn, col, r):
    """Pegatina redonda con un símbolo, aplastada para que parezca apoyada sobre la isla."""
    t = int(r * 2.2)
    im = Image.new("RGBA", (t, t), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = t / 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=rgb(P_BLANCO), outline=rgb(P_PETROLEO), width=max(2, int(r * 0.11)))
    fn(d, c, c, r * 0.56, rgb(col))
    return im.resize((t, max(4, int(t * 0.62))), Image.LANCZOS)


def _gris(img):
    """Isla bloqueada: apagada, teñida del gris de la app (igual que los mundos bloqueados)."""
    a = img.getchannel("A")
    g = _color(img.convert("RGB").convert("L"), [(0, P_PETROLEO), (0.5, P_BARRA), (1, P_CELESTE_CLARO)]).convert("RGBA")
    g.putalpha(a)
    return g


PEGATINAS = {
    "a1": [(_glifo("A"), P_PETROLEO), (_glifo("1"), P_BOTON), (_glifo("B"), P_PETROLEO), (_glifo("2"), P_BOTON),
           (_glifo("C"), P_PETROLEO)],
    "a2": [(_dialogo, P_PETROLEO), (_estrella, P_NARANJA), (_burbuja, P_PETROLEO), (_glifo("¡!"), P_NARANJA),
           (_estrella, P_PETROLEO)],
    "a3": [(_dialogo, P_PETROLEO), (_corazon, P_NARANJA), (_burbuja, P_PETROLEO), (_casa, P_NARANJA),
           (_dialogo, P_NARANJA)],
}
SITIOS = [(-0.60, 0.04), (-0.22, -0.44), (0.30, -0.34), (0.66, 0.06), (0.10, 0.48)]      # sobre el césped (fracción de rx, ry)


def dibujar_isla(clave, w, bloqueado=False):
    """Imagen RGBA de una isla de w px de ancho (lienzo de 1.3w x 1.05w con sitio para el halo)."""
    cw, ch = int(w * CW), int(w * CH)
    A, B = cw * S, ch * S
    u = w * S
    cx0, ey, rx, ry = A / 2, (OY + 0.29) * u, 0.48 * u, 0.17 * u
    ytip = ey + 0.55 * u
    pet = rgb(P_PETROLEO)
    img = Image.new("RGBA", (A, B), (0, 0, 0, 0))
    # --- cuerpo de roca (cono redondeado) ---
    izq = []
    for i in range(41):
        t = i / 40
        izq.append((cx0 - rx * (1 - t ** 1.4) ** 0.85, ey + t * (ytip - ey)))
    cuerpo = izq + [(2 * cx0 - x, y) for x, y in reversed(izq)]
    mc = Image.new("L", (A, B), 0)
    ImageDraw.Draw(mc).polygon(cuerpo, fill=255)
    roca = _grad_v(A, B, [(0.28, _mezcla(P_PETROLEO, P_CELESTE, 0.30)), (0.55, P_PETROLEO), (0.84, P_AZUL_2)])
    img.paste(roca.convert("RGBA"), mask=mc)
    d = ImageDraw.Draw(img)
    claro = _mezcla(P_PETROLEO, P_CELESTE_CLARO, 0.35)
    for t in (0.22, 0.45, 0.68):                                          # capas de la roca, estilo caricatura
        hw = rx * (1 - t ** 1.4) ** 0.85
        y = ey + t * (ytip - ey)
        d.arc((cx0 - hw, y - 0.05 * u, cx0 + hw, y + 0.05 * u), 0, 180, fill=claro, width=max(2, int(0.012 * u)))
    for fx, t, r in ((-0.30, 0.34, 0.022), (0.25, 0.58, 0.028), (-0.08, 0.80, 0.018), (0.34, 0.30, 0.016)):   # piedritas
        px, py = cx0 + fx * u, ey + t * (ytip - ey) + 0.04 * u
        d.ellipse((px - r * u, py - r * u * 0.7, px + r * u, py + r * u * 0.7), fill=_mezcla(P_PETROLEO, P_AZUL_2, 0.6))
    # --- césped (elipse con degradado) ---
    me = Image.new("L", (A, B), 0)
    box = (cx0 - rx, ey - ry, cx0 + rx, ey + ry)
    ImageDraw.Draw(me).ellipse(box, fill=255)
    c0, c1, c2 = TOPE[clave]
    cima = _grad_v(A, B, [((ey - ry) / B, c0), ((ey) / B, c1), ((ey + ry) / B, c2)])
    img.paste(cima.convert("RGBA"), mask=me)
    veta = Image.new("RGBA", (A, B), (0, 0, 0, 0))                          # aro interior más claro
    ImageDraw.Draw(veta).ellipse((cx0 - rx * 0.86, ey - ry * 0.78, cx0 + rx * 0.86, ey + ry * 0.74), fill=rgb(P_BLANCO, 46))
    img.alpha_composite(veta)
    d = ImageDraw.Draw(img)
    d.ellipse(box, outline=pet, width=max(2, int(0.013 * u)))
    for (fx, fy), (fn, col) in zip(SITIOS, PEGATINAS[clave]):               # pegatinas sobre el césped
        p = _pegatina(fn, col, 0.085 * u)
        img.alpha_composite(p, (int(cx0 + fx * rx * 0.78 - p.width / 2), int(ey + fy * ry * 0.74 - p.height / 2)))
    for k in range(9):                                                      # chispitas
        a = k * 2.4
        sx, sy = cx0 + math.cos(a) * rx * (0.4 + 0.5 * ((k * 7) % 10) / 10), ey + math.sin(a) * ry * 0.8
        d.ellipse((sx - 0.006 * u, sy - 0.006 * u, sx + 0.006 * u, sy + 0.006 * u), fill=rgb(P_BLANCO, 220))
    if bloqueado:
        img = _gris(img)
    # --- contorno blanco alrededor de toda la isla ---
    alfa = img.getchannel("A")
    anillo = ImageChops.subtract(alfa.filter(ImageFilter.MaxFilter(13)), alfa)
    cont = Image.new("RGBA", (A, B), rgb(P_BLANCO) + (0,))
    cont.putalpha(anillo.point(lambda v: int(v * (0.55 if bloqueado else 1.0))))
    # --- halo suave ---
    halo = Image.new("RGBA", (A, B), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((cx0 - 0.60 * u, ey - 0.26 * u, cx0 + 0.60 * u, ey + 0.58 * u),
                                 fill=_rgba(HALO[clave], 40 if bloqueado else 105))
    halo = halo.filter(ImageFilter.GaussianBlur(0.075 * u))
    halo.alpha_composite(cont)
    halo.alpha_composite(img)
    return halo.resize((cw, ch), Image.LANCZOS)


def sombra_isla(w):
    """Sombra suave en el piso, debajo de la isla (se queda quieta mientras la isla se mece)."""
    a, b = int(w * 0.70), int(w * 0.16)
    im = Image.new("RGBA", (a + 40, b + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((20, 20, 20 + a, 20 + b), fill=rgb(P_AZUL_2, 85))
    return im.filter(ImageFilter.GaussianBlur(9))


def dibujar_bloque(fn, col, tam, bloqueado=False):
    """Objeto en 3D (un bloque con relieve y un símbolo) que flota sobre la isla."""
    s = 3
    t = tam * s
    ex, m = int(t * 0.14), int(t * 0.08)
    a = t + ex + 2 * m
    im = Image.new("RGBA", (a, a), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lado = _mezcla(P_PETROLEO, P_AZUL_2, 0.5)
    for i in range(ex, 0, -1):                                                # costado del bloque (capas desplazadas)
        d.rounded_rectangle((m + i, m + i, m + i + t, m + i + t), int(t * 0.22), fill=lado)
    d.rounded_rectangle((m, m, m + t, m + t), int(t * 0.22), fill=rgb(P_BLANCO), outline=rgb(P_PETROLEO),
                        width=max(3, int(t * 0.05)))
    fn(d, m + t / 2, m + t / 2, t * 0.26, rgb(col))
    if bloqueado:
        im = _gris(im)
    return im.resize((a // s, a // s), Image.LANCZOS)


# Objetos que flotan sobre cada isla: (símbolo, color, tamaño en w, dx en w, dy en w sobre el césped, amplitud, periodo, fase)
BLOQUES = {
    "a1": [(_glifo("A"), P_PETROLEO, 0.17, -0.33, -0.30, 7, 3.2, 0.0), (_glifo("7"), P_BOTON, 0.15, 0.34, -0.36, 8, 2.7, 1.7),
           (_glifo("B"), P_BOTON, 0.13, 0.02, -0.46, 6, 3.6, 3.1)],
    "a2": [(_dialogo, P_PETROLEO, 0.18, -0.33, -0.30, 7, 3.0, 0.4), (_glifo("¡!"), P_NARANJA, 0.14, 0.35, -0.34, 8, 2.8, 2.2),
           (_estrella, P_PETROLEO, 0.14, 0.02, -0.47, 6, 3.4, 3.8)],
    "a3": [(_dialogo, P_PETROLEO, 0.18, -0.33, -0.30, 7, 3.1, 1.1), (_corazon, P_NARANJA, 0.14, 0.35, -0.34, 8, 2.9, 2.6),
           (_burbuja, P_PETROLEO, 0.14, 0.02, -0.47, 6, 3.5, 0.2)],
}


def _foto(clave, w, bloqueado, tipo, args=None):
    k = (clave, w, bloqueado, tipo, args)
    if k not in _FOTOS:
        if tipo == "isla":
            pil = dibujar_isla(clave, w, bloqueado)
        elif tipo == "sombra":
            pil = sombra_isla(w)
        else:
            fn, col, tam = args
            pil = dibujar_bloque(fn, col, tam, bloqueado)
        _FOTOS[k] = ImageTk.PhotoImage(pil)
    return _FOTOS[k]


def poner_isla(clave, x, y, w, bloqueado, tag):
    """Pone una isla (con su sombra y sus objetos flotantes) en el lienzo; todo responde al clic del tag."""
    tg = ("pantalla", tag)
    sh = lienzo.create_image(x, y + 0.43 * w, image=_foto(clave, int(w), bloqueado, "sombra"), tags=tg)
    it = lienzo.create_image(x, y, image=_foto(clave, int(w), bloqueado, "isla"), tags=tg)
    ISLAS["items"].append({"item": it, "x": x, "y": y, "amp": 3 if bloqueado else 7, "per": 4.2, "ph": 0.0})
    ey = y + EY * w                                                        # centro del césped
    for fn, col, tam, dx, dy, amp, per, ph in BLOQUES[clave]:
        px, py = x + dx * w, ey + dy * w
        b = lienzo.create_image(px, py, image=_foto(clave, int(w), bloqueado, "bloque", (fn, col, max(18, int(tam * w)))),
                                tags=tg)
        ISLAS["items"].append({"item": b, "x": px, "y": py, "amp": amp * (0.4 if bloqueado else 1), "per": per, "ph": ph})
    del sh


def tick_islas():
    if ISLAS["tok"] != E["tok"]:                                           # otra pantalla: ya no hay islas
        ISLAS["items"].clear()
        ISLAS["tok"] = E["tok"]
        return
    t = time.monotonic() - _t0
    for o in ISLAS["items"]:
        lienzo.coords(o["item"], o["x"], o["y"] + o["amp"] * math.sin(2 * math.pi * t / o["per"] + o["ph"]))


def _bucle():
    try:
        tick_islas()
    finally:
        ventana.after(40, _bucle)


# ---------------- Progreso del nivel Avanzado ----------------
def ava2_libre():
    from .avanzado1 import AVA2_REQUIERE_AVA1, ava1_perfecto
    return (not AVA2_REQUIERE_AVA1) or ava1_perfecto()


def ava3_libre():
    from .avanzado import ava_perfecto
    from .avanzado3 import AVA3_REQUIERE_AVA2
    return (not AVA3_REQUIERE_AVA2) or ava_perfecto()


def islas_hechas():
    from .avanzado import ava_perfecto
    from .avanzado1 import ava1_perfecto
    from .avanzado3 import ava3_perfecto
    return int(ava1_perfecto()) + int(ava_perfecto()) + int(ava3_perfecto())


def avanzado_completo():
    return islas_hechas() == 3


def estado_isla(k):
    from .avanzado import AVA_SECS, ava_perfecto, secs_hechas
    from .avanzado1 import A1_SECS, ava1_perfecto, secs_hechas1
    from .avanzado3 import N_ETAPAS_A3, ava3_perfecto, etapas_hechas3
    if k == 0:
        return "✓ Isla completada" if ava1_perfecto() else f"{secs_hechas1()}/{len(A1_SECS)} secciones"
    if k == 1:
        if not ava2_libre():
            return "🔒 Aprueba el examen de Avanzado 1"
        return "✓ Isla completada" if ava_perfecto() else f"{secs_hechas()}/{len(AVA_SECS)} secciones"
    if not ava3_libre():
        return "🔒 Aprueba el examen de Avanzado 2"
    return "✓ Isla completada" if ava3_perfecto() else f"{etapas_hechas3()}/{N_ETAPAS_A3} etapas"


ISLAS_INFO = [
    {"clave": "a1", "nombre": "Avanzado 1", "sub": "Letras y números en frases",
     "desc": "Relaciona las frases con el abecedario y los números: letra inicial, deletreo y cuenta de señas."},
    {"clave": "a2", "nombre": "Avanzado 2", "sub": "Forma frases",
     "desc": "Escribe la frase que ves en señas, elige las señas de la frase que lees y supera el reto mixto."},
    {"clave": "a3", "nombre": "Avanzado 3", "sub": "Conversaciones",
     "desc": "Escucha y mira lo que te dicen en señas y contesta con los GIFs, como en una charla de verdad."},
]
AVISOS_BLOQUEO = {1: "🔒 Aprueba el examen final de Avanzado 1 (15/20) para abrir Avanzado 2",
                  2: "🔒 Aprueba el examen final de Avanzado 2 (15/20) para abrir Avanzado 3"}


def entrar_isla(k):
    M["nivel_sel"] = "experto"
    M["construir"] = True
    if k == 0:
        from .avanzado1 import mapa_ava1
        mapa_ava1()
    elif k == 1:
        from .avanzado import mapa_ava
        mapa_ava()
    else:
        from .avanzado3 import mapa_ava3
        mapa_ava3()


# ---------------- Pantalla: elegir isla ----------------
def islas_avanzado():
    E["actual"] = islas_avanzado
    lim()
    ISLAS["tok"] = E["tok"]
    ISLAS["items"].clear()
    M["nivel_sel"] = "experto"
    M.pop("construir", None)
    W, H = dim()
    cx = W / 2
    txt(cx, 62, "Avanzado", 34, sombra=True)
    txt(cx, 104, "🎓 ¡Completaste el nivel Avanzado!" if avanzado_completo()
        else "Elige una isla · Aprueba el examen final de cada isla para abrir la siguiente", 14, COLOR_CREMA)
    pildora(55, 34, USUARIO, 190)
    from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(islas_avanzado)))
    w = int(max(110, min(300, W * 0.215, (H - 375) / 1.35)))
    ytop = 120 + 0.18 * w
    sp = min(W * 0.315, (W - 40) / 3)
    xs = [cx - sp, cx, cx + sp]
    ycs = [ytop + CH / 2 * w + d * w for d in (0.0, 0.12, 0.0)]            # la isla del centro, un poco más abajo
    estrellas(W, H, [(x, y, w * 0.70) for x, y in zip(xs, ycs)])
    # caminos punteados entre las islas (como los caminos del mapa)
    for k in range(2):
        ax, ay = xs[k] + w * 0.50, ycs[k] + EY * w + 0.05 * w
        bx, by = xs[k + 1] - w * 0.50, ycs[k + 1] + EY * w + 0.05 * w
        n = max(4, int((bx - ax) / 18))
        for i in range(1, n):
            t = i / n
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t - math.sin(math.pi * t) * w * 0.08
            lienzo.create_oval(px - 3.2, py - 3.2, px + 3.2, py + 3.2, fill="white", outline="", tags="pantalla")
    libres = [True, ava2_libre(), ava3_libre()]
    ytxt = max(ycs) + 0.44 * w + 16
    tw = int(min(300, W * 0.29))
    for k, info in enumerate(ISLAS_INFO):
        tag = f"isla_{k}"
        poner_isla(info["clave"], xs[k], ycs[k], w, not libres[k], tag)
        accion = (lambda k=k: transicion(lambda: entrar_isla(k))) if libres[k] else (
            lambda k=k: aviso_corto(AVISOS_BLOQUEO[k], 700))
        clic(tag, accion)
        if not libres[k]:
            txt(xs[k], ycs[k] + EY * w, "🔒", int(max(16, w * 0.16)), fam="Segoe UI Emoji")
        txt(xs[k], ytxt, info["nombre"], 24, COLOR_TEXTO_TITULO, sombra=True)
        txt(xs[k], ytxt + 28, info["sub"], 12, COLOR_CREMA)
        txt(xs[k], ytxt + 50, info["desc"], 10, COLOR_TEXTO_SECUNDARIO, width=tw, justify="center", anchor="n")
        txt(xs[k], ytxt + 100, estado_isla(k), 10, COLOR_CREMA, width=tw, justify="center", anchor="n")
        if libres[k]:
            btn("Entrar", accion, xs[k], ytxt + 144, ancho=200, alto=42, pulso=True)
        else:
            btn("Bloqueado", accion, xs[k], ytxt + 144, ancho=200, alto=42, secundario=True, pulso=False)
    btn("Volver", lambda: transicion(seleccion_nivel), cx, H - 42, ancho=170, alto=38, secundario=True, pulso=False)
    fin()


ventana.after(400, _bucle)

# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .animaciones import transicion
from .pantallas_inicio import seleccion_nivel

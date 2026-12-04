# -*- coding: utf-8 -*-
"""Mundos del selector de nivel: tres planetas generados con código (sin imágenes) que giran sobre su eje.

- Se dibujan con Pillow: una textura "plana" (océanos, nubes, bandas, cráteres) se envuelve en una esfera con una malla
  (Image.MESH) y cada fotograma solo desplaza la textura, así que girar es barato.
- Colores sacados de la paleta de la app (turquesa, celeste, hielo, naranja y verde).
- Tienen su propio bucle (cada 15 ms al cambiar de mundo, cada 50 ms al girar tranquilos): giran, titilan las estrellas y
  se mueven en el cambio de mundo.
- Todos los colores salen de la paleta de la app (turquesa, petróleo, celeste, hielo, naranja); solo se mezclan entre sí.
"""
import math
import random
import time
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageTk
from .config import (
    E, ESTRELLAS, MUNDOS, P_AZUL, P_AZUL_2, P_BARRA, P_BLANCO, P_BOTON, P_CELESTE, P_CELESTE_CLARO, P_HIELO, P_NARANJA,
    P_PETROLEO, P_TARJETA, P_TURQUESA, rgb,
)
from .base import lienzo, ventana

TEX_W, TEX_H = 1024, 512            # tamaño de la textura de cada mundo (da una vuelta completa en TEX_W)
INCLINACION = math.radians(17)      # inclinación del eje, como en un planeta de verdad
LUZ = (-0.55, -0.50, 0.67)          # de dónde llega la luz (arriba a la izquierda)
ANG = {}                            # ángulo de giro de cada mundo (se conserva al redibujar la pantalla)
VEL = {"principiante": 13.0, "conocedor": 10.0, "experto": 16.0, "practica": 12.0}          # grados por segundo
HALO = {"principiante": P_CELESTE, "conocedor": P_CELESTE_CLARO, "experto": P_NARANJA, "practica": P_BLANCO}
TEX, _CACHE, GIRO = {}, {}, {}
_ultimo = {"t": 0.0}


# ---------------- Texturas ----------------
def _ruido(w, h, cx, cy, rnd):
    """Ruido suave que cierra por los lados (al girar no se ve la costura)."""
    base = Image.new("L", (cx, cy))
    base.putdata([rnd.randrange(256) for _ in range(cx * cy)])
    tri = Image.new("L", (cx * 3, cy))
    for i in range(3):
        tri.paste(base, (i * cx, 0))
    return tri.resize((w * 3, h), Image.BICUBIC).crop((w, 0, w * 2, h))


def _fbm(w, h, cx, cy, octavas, rnd):
    acc, tot, amp = None, 0.0, 1.0
    for o in range(octavas):
        n = _ruido(w, h, cx * 2 ** o, max(1, cy * 2 ** o), rnd)
        acc = n if acc is None else Image.blend(acc, n, amp / (tot + amp))
        tot += amp
        amp *= 0.55
    from PIL import ImageOps
    return ImageOps.autocontrast(acc, cutoff=2)


def _color(L, paradas):
    """Pinta una imagen en gris con un degradado: paradas = [(0..1, '#hex' o (r,g,b)), ...]."""
    pts = [(p, rgb(c) if isinstance(c, str) else c) for p, c in paradas]
    luts = [[], [], []]
    for v in range(256):
        t = v / 255
        for i in range(1, len(pts)):
            if t <= pts[i][0] or i == len(pts) - 1:
                (p0, c0), (p1, c1) = pts[i - 1], pts[i]
                u = 0 if p1 == p0 else max(0.0, min(1.0, (t - p0) / (p1 - p0)))
                for k in range(3):
                    luts[k].append(int(c0[k] + (c1[k] - c0[k]) * u))
                break
    return Image.merge("RGB", [L.point(luts[k]) for k in range(3)])


def _suave(L, a, b):
    """Máscara suave: 0 por debajo de a, 255 por encima de b."""
    return L.point(lambda v: int(255 * max(0.0, min(1.0, (v - a) / float(b - a)))))


def _latitud():
    """Degradado vertical: 0 en el ecuador y 255 en los polos."""
    g = Image.new("L", (1, TEX_H))
    g.putdata([int(255 * abs((y + 0.5) / TEX_H - 0.5) * 2) for y in range(TEX_H)])
    return g.resize((TEX_W, TEX_H))


def _casquetes(img, rnd, a, b, color):
    ruido = _fbm(TEX_W, TEX_H, 6, 2, 4, rnd).point(lambda v: int(v * 0.35))
    lat = ImageChops.add(_latitud(), ruido, 1.0, -45)
    img.paste(Image.new("RGB", img.size, color), mask=_suave(lat, a, b))


def _mezcla(a, b, t):
    """Color intermedio entre dos colores de la paleta."""
    a, b = rgb(a), rgb(b)
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


# ---- Estilo de la app: planetas "de caricatura" con pegatinas redondas (como los nodos del mapa) ----
_FUENTES = {}


def _fuente(tam):
    """Letra gruesa para los símbolos (la misma idea que usa la app: Arial negrita o similar)."""
    if tam not in _FUENTES:
        f = None
        for n in ("arialbd.ttf", "Arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
            try:
                f = ImageFont.truetype(n, tam)
                break
            except Exception:
                continue
        _FUENTES[tam] = f or ImageFont.load_default()
    return _FUENTES[tam]


def _vgrad(paradas):
    """Textura con un degradado vertical entre colores de la paleta."""
    g = Image.new("L", (1, TEX_H))
    g.putdata([int(255 * y / (TEX_H - 1)) for y in range(TEX_H)])
    return _color(g.resize((TEX_W, TEX_H)), paradas)


def _glifo(texto):
    def f(d, x, y, u, c):
        d.text((x, y), texto, font=_fuente(int(u * 1.9)), fill=c, anchor="mm")
    return f


def _corazon(d, x, y, u, c):
    for dx in (-0.5, 0.5):
        d.ellipse((x + (dx - 0.55) * u, y - 0.85 * u, x + (dx + 0.55) * u, y + 0.25 * u), fill=c)
    d.polygon([(x - 1.02 * u, y - 0.15 * u), (x + 1.02 * u, y - 0.15 * u), (x, y + 0.95 * u)], fill=c)


def _casa(d, x, y, u, c):
    d.polygon([(x - 1.05 * u, y - 0.05 * u), (x, y - 0.95 * u), (x + 1.05 * u, y - 0.05 * u)], fill=c)
    d.rectangle((x - 0.75 * u, y - 0.05 * u, x + 0.75 * u, y + 0.85 * u), fill=c)
    d.rectangle((x - 0.2 * u, y + 0.3 * u, x + 0.2 * u, y + 0.85 * u), fill=rgb(P_BLANCO))


def _manzana(d, x, y, u, c):
    d.ellipse((x - 0.82 * u, y - 0.6 * u, x + 0.82 * u, y + 0.95 * u), fill=c)
    d.ellipse((x + 0.02 * u, y - 1.0 * u, x + 0.6 * u, y - 0.45 * u), fill=rgb(P_TURQUESA))
    d.line((x, y - 0.55 * u, x - 0.05 * u, y - 0.9 * u), fill=rgb(P_PETROLEO), width=max(2, int(u * 0.1)))


def _sol(d, x, y, u, c):
    d.ellipse((x - 0.5 * u, y - 0.5 * u, x + 0.5 * u, y + 0.5 * u), fill=c)
    for k in range(8):
        a = k * math.pi / 4
        d.line((x + 0.72 * u * math.cos(a), y + 0.72 * u * math.sin(a), x + 1.0 * u * math.cos(a),
                y + 1.0 * u * math.sin(a)), fill=c, width=max(3, int(u * 0.16)))


def _calendario(d, x, y, u, c):
    d.rounded_rectangle((x - 0.9 * u, y - 0.8 * u, x + 0.9 * u, y + 0.9 * u), int(u * 0.2), outline=c,
                        width=max(3, int(u * 0.13)))
    d.rectangle((x - 0.9 * u, y - 0.8 * u, x + 0.9 * u, y - 0.3 * u), fill=c)
    for i in range(3):
        for j in range(2):
            d.rectangle((x + (-0.6 + i * 0.45) * u, y + (0.0 + j * 0.42) * u, x + (-0.35 + i * 0.45) * u,
                         y + (0.25 + j * 0.42) * u), fill=c)


def _reloj(d, x, y, u, c):
    d.ellipse((x - 0.9 * u, y - 0.9 * u, x + 0.9 * u, y + 0.9 * u), outline=c, width=max(3, int(u * 0.14)))
    w = max(3, int(u * 0.13))
    d.line((x, y, x, y - 0.55 * u), fill=c, width=w)
    d.line((x, y, x + 0.42 * u, y + 0.2 * u), fill=c, width=w)


def _paleta(d, x, y, u, c):
    for dx, dy, col in ((-0.5, -0.3, P_NARANJA), (0.5, -0.3, P_CELESTE), (0.0, 0.5, P_TURQUESA)):
        d.ellipse((x + (dx - 0.48) * u, y + (dy - 0.48) * u, x + (dx + 0.48) * u, y + (dy + 0.48) * u), fill=rgb(col),
                  outline=rgb(P_PETROLEO), width=max(2, int(u * 0.07)))


def _burbuja(d, x, y, u, c, puntos=True):
    d.rounded_rectangle((x - u, y - 0.8 * u, x + u, y + 0.4 * u), int(u * 0.45), fill=c)
    d.polygon([(x - 0.6 * u, y + 0.35 * u), (x - 0.75 * u, y + 0.95 * u), (x - 0.05 * u, y + 0.35 * u)], fill=c)
    if puntos:
        for k in (-0.45, 0, 0.45):
            d.ellipse((x + k * u - 0.13 * u, y - 0.28 * u - 0.13 * u, x + k * u + 0.13 * u, y - 0.28 * u + 0.13 * u),
                      fill=rgb(P_BLANCO))


def _dialogo(d, x, y, u, c):
    _burbuja(d, x - 0.28 * u, y - 0.3 * u, u * 0.72, c, False)
    _burbuja(d, x + 0.32 * u, y + 0.3 * u, u * 0.72, rgb(P_BOTON), False)


def _estrella(d, x, y, u, c):
    pts = []
    for k in range(10):
        r = u * (1.0 if k % 2 == 0 else 0.42)
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((x + r * math.cos(a), y + r * math.sin(a) + 0.08 * u))
    d.polygon(pts, fill=c)


def _copa(d, x, y, u, c):
    w = max(3, int(u * 0.14))
    for s in (-1, 1):
        d.ellipse((x + s * 0.95 * u - 0.38 * u, y - 0.65 * u, x + s * 0.95 * u + 0.38 * u, y + 0.0), outline=c, width=w)
    d.polygon([(x - 0.72 * u, y - 0.85 * u), (x + 0.72 * u, y - 0.85 * u), (x + 0.5 * u, y + 0.15 * u),
               (x - 0.5 * u, y + 0.15 * u)], fill=c)
    d.rectangle((x - 0.12 * u, y + 0.1 * u, x + 0.12 * u, y + 0.55 * u), fill=c)
    d.rectangle((x - 0.5 * u, y + 0.55 * u, x + 0.5 * u, y + 0.88 * u), fill=c)


def _pegatinas(img, rnd, fig, base_brillo):
    """Pega en la textura círculos blancos con un símbolo (como los nodos del mapa) y chispitas."""
    S, R = 2, 38                                                   # se dibuja al doble y se reduce: bordes suaves
    capa = Image.new("RGBA", (TEX_W * S, TEX_H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for _ in range(46):                                            # chispitas
        x, y, r = rnd.uniform(0, TEX_W), rnd.uniform(30, TEX_H - 30), rnd.choice((2, 3, 4))
        for dx in (-TEX_W, 0, TEX_W):
            d.ellipse(((x + dx - r) * S, (y - r) * S, (x + dx + r) * S, (y + r) * S), fill=rgb(P_BLANCO, 200))
    sep = TEX_W / 6
    n = 0
    for fila, (y, desfase) in enumerate(((148, 0.0), (256, 0.5), (364, 0.0))):
        for k in range(6):
            x = (k + desfase + 0.25) * sep
            dibujo, col = fig[n % len(fig)]
            n += 1
            for dx in (-TEX_W, 0, TEX_W):
                cx, cy = (x + dx) * S, y * S
                d.ellipse((cx - R * S, cy - R * S, cx + R * S, cy + R * S), fill=rgb(P_BLANCO), outline=rgb(P_PETROLEO),
                          width=5 * S)
                dibujo(d, cx, cy, R * S * 0.56, rgb(col))
    capa = capa.resize((TEX_W, TEX_H), Image.LANCZOS)
    for y0, y1 in base_brillo:                                     # franjas más claras, planas
        franja = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(franja).rectangle((0, y0, TEX_W, y1), fill=rgb(P_BLANCO, 38))
        img.paste(franja, mask=franja.getchannel("A"))
    img.paste(capa, mask=capa.getchannel("A"))
    return img


def _tierra(rnd):
    """Principiante: mundo celeste con letras y números."""
    img = _vgrad([(0, P_CELESTE_CLARO), (0.5, P_CELESTE), (1, P_TURQUESA)])
    fig = [(_glifo("A"), P_PETROLEO), (_glifo("1"), P_BOTON), (_glifo("B"), P_PETROLEO), (_glifo("2"), P_BOTON),
           (_glifo("C"), P_PETROLEO), (_glifo("3"), P_BOTON), (_glifo("D"), P_PETROLEO), (_glifo("4"), P_BOTON),
           (_glifo("E"), P_PETROLEO), (_glifo("5"), P_BOTON), (_glifo("F"), P_PETROLEO), (_glifo("6"), P_BOTON),
           (_glifo("G"), P_PETROLEO), (_glifo("7"), P_BOTON), (_glifo("H"), P_PETROLEO)]
    return _pegatinas(img, rnd, fig, ((60, 86), (430, 452)))


def _conocedor(rnd):
    """Conocedor: mundo turquesa con un símbolo por categoría (saludos, familia, hogar, colores, comida, días, tiempo)."""
    img = _vgrad([(0, P_CELESTE), (0.5, P_TURQUESA), (1, P_PETROLEO)])
    fig = [(_burbuja, P_PETROLEO), (_corazon, P_NARANJA), (_casa, P_PETROLEO), (_paleta, P_PETROLEO),
           (_manzana, P_NARANJA), (_calendario, P_PETROLEO), (_reloj, P_NARANJA), (_burbuja, P_NARANJA),
           (_sol, P_BOTON), (_casa, P_NARANJA), (_corazon, P_PETROLEO), (_manzana, P_PETROLEO),
           (_reloj, P_PETROLEO), (_calendario, P_NARANJA), (_paleta, P_NARANJA)]
    return _pegatinas(img, rnd, fig, ((60, 86), (430, 452)))


def _experto(rnd):
    """Experto: mundo naranja con frases, diálogos, estrellas y trofeos."""
    img = _vgrad([(0, _mezcla(P_BOTON, P_BLANCO, 0.45)), (0.5, P_BOTON), (1, P_NARANJA)])
    fig = [(_dialogo, P_PETROLEO), (_estrella, P_NARANJA), (_copa, P_PETROLEO), (_glifo("¡!"), P_PETROLEO),
           (_burbuja, P_PETROLEO), (_estrella, P_PETROLEO), (_glifo("¿?"), P_NARANJA), (_copa, P_NARANJA),
           (_dialogo, P_NARANJA), (_glifo("..."), P_PETROLEO), (_estrella, P_NARANJA), (_burbuja, P_NARANJA),
           (_copa, P_PETROLEO), (_glifo("¡!"), P_NARANJA), (_dialogo, P_PETROLEO)]
    return _pegatinas(img, rnd, fig, ((60, 86), (430, 452)))


def _practica(rnd):
    """Práctica: mundo azul profundo con estrellas, copas, diálogos y palomitas (retos y logros)."""
    img = _vgrad([(0, P_CELESTE), (0.5, P_AZUL_2), (1, P_PETROLEO)])
    fig = [(_estrella, P_NARANJA), (_glifo("%"), P_PETROLEO), (_copa, P_NARANJA), (_glifo("✓"), P_BOTON),
           (_estrella, P_PETROLEO), (_dialogo, P_PETROLEO), (_glifo("100"), P_NARANJA), (_corazon, P_NARANJA),
           (_copa, P_PETROLEO), (_glifo("✓"), P_PETROLEO), (_estrella, P_BOTON), (_glifo("%"), P_NARANJA),
           (_burbuja, P_PETROLEO), (_corazon, P_PETROLEO), (_dialogo, P_NARANJA)]
    return _pegatinas(img, rnd, fig, ((60, 86), (430, 452)))


def textura(clave):
    """Textura del mundo (se crea la primera vez y se guarda; mide 3 veces el ancho para poder 'enrollarla')."""
    if clave not in TEX:
        rnd = random.Random({"principiante": 7, "conocedor": 21, "experto": 5, "practica": 33}[clave])
        plana = {"principiante": _tierra, "conocedor": _conocedor, "experto": _experto, "practica": _practica}[clave](rnd)
        tri = Image.new("RGB", (TEX_W * 3, TEX_H))
        for i in range(3):
            tri.paste(plana, (i * TEX_W, 0))
        TEX[clave] = tri
    return TEX[clave]


# ---------------- Esfera ----------------
def _sombra_base():
    """Luz y brillo de borde de una esfera de 256 px (se escala al tamaño que haga falta)."""
    n = 256
    luz = Image.new("L", (n, n))
    borde = Image.new("L", (n, n))
    lx, ly, lz = LUZ
    m = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / m, ly / m, lz / m
    pl, pb = [], []
    for j in range(n):
        y = (j + 0.5) / n * 2 - 1
        for i in range(n):
            x = (i + 0.5) / n * 2 - 1
            r2 = x * x + y * y
            if r2 >= 1:
                pl.append(0)
                pb.append(0)
                continue
            z = math.sqrt(1 - r2)
            d = max(0.0, x * lx + y * ly + z * lz)
            t = max(0.0, min(1.0, (d - 0.05) / 0.42))
            pl.append(int(255 * (0.66 + 0.34 * t * t * (3 - 2 * t))))          # sombra plana y suave, estilo caricatura
            pb.append(0)
    luz.putdata(pl)
    borde.putdata(pb)
    return luz, borde


def _por_tamano(clave, d, bloqueado):
    """Sombreado, brillo de borde, máscara y halo para un diámetro d (con caché)."""
    k = (clave, d, bloqueado)
    if k in _CACHE:
        return _CACHE[k]
    if len(_CACHE) > 80:
        _CACHE.clear()
    if "base" not in _CACHE:
        _CACHE["base"] = _sombra_base()
    luz0, borde0 = _CACHE["base"]
    luz = luz0.resize((d, d), Image.BILINEAR).convert("RGB")
    t = rgb(HALO[clave])
    k_b = 0.35 if bloqueado else 0.75
    borde = Image.merge("RGB", [borde0.resize((d, d), Image.BILINEAR).point(lambda v, c=t[i]: int(v * c / 255 * k_b))
                                for i in range(3)])
    mascara = Image.new("L", (d * 3, d * 3), 0)
    ImageDraw.Draw(mascara).ellipse((1, 1, d * 3 - 2, d * 3 - 2), fill=255)
    mascara = mascara.resize((d, d), Image.LANCZOS)
    g = Image.radial_gradient("L").resize((256, 256))
    alfa = g.point(lambda v: 0 if v >= 178 else (95 if v < 118 else int(95 * (1 - (v - 118) / 60.0) ** 2.2)))   # en el eje el degradado llega a 180
    if bloqueado:
        alfa = alfa.point(lambda v: v // 3)
    halo = Image.new("RGBA", (256, 256), t + (0,))
    halo.putalpha(alfa)
    dh = int(d * 1.5)
    ancho = max(3, int(d * 0.03))                                   # contorno blanco, como los botones y nodos de la app
    anillo = Image.new("L", (d * 3, d * 3), 0)
    da = ImageDraw.Draw(anillo)
    da.ellipse((1, 1, d * 3 - 2, d * 3 - 2), fill=255)
    da.ellipse((ancho * 3, ancho * 3, d * 3 - ancho * 3, d * 3 - ancho * 3), fill=0)
    anillo = anillo.resize((d, d), Image.LANCZOS)
    contorno = Image.new("RGBA", (d, d), rgb(P_BLANCO) + (0,))
    contorno.putalpha(anillo.point(lambda v: v * (0.55 if bloqueado else 1.0)))
    if not bloqueado:                                               # brillo: una mancha clara arriba a la izquierda
        bw, bh = max(6, int(d * 0.20)), max(3, int(d * 0.065))
        brillo = Image.new("L", (bw * 3, bh * 3), 0)
        ImageDraw.Draw(brillo).ellipse((0, 0, bw * 3 - 1, bh * 3 - 1), fill=125)
        brillo = brillo.resize((bw, bh), Image.LANCZOS).rotate(35, expand=True, resample=Image.BILINEAR)
        capa = Image.new("L", (d, d), 0)
        capa.paste(brillo, (int(d * 0.13), int(d * 0.19)))
        contorno.putalpha(ImageChops.lighter(contorno.getchannel("A"), capa))
    _CACHE[k] = (luz, borde, mascara, halo.resize((dh, dh), Image.BILINEAR), contorno)
    return _CACHE[k]


def _malla(d, ang):
    """Malla que envuelve la textura en una esfera de diámetro d girada 'ang' radianes."""
    celda = max(6, d // 36)
    n = max(1, round(d / celda))
    ca, sa = math.cos(INCLINACION), math.sin(INCLINACION)
    ang = ang % (2 * math.pi)

    def fuente(i, j):
        px, py = (i / n) * 2 - 1, (j / n) * 2 - 1
        r = math.hypot(px, py)
        if r > 0.998:
            px, py = px * 0.998 / r, py * 0.998 / r
        pz = math.sqrt(max(0.0, 1 - px * px - py * py))
        y2, z2 = py * ca - pz * sa, py * sa + pz * ca              # inclina el eje
        lat = math.asin(max(-1.0, min(1.0, y2)))
        lon = math.atan2(px, z2)
        return ((lon + ang) / (2 * math.pi) + 1) * TEX_W, (lat / math.pi + 0.5) * TEX_H

    pts = [[fuente(i, j) for i in range(n + 1)] for j in range(n + 1)]
    malla = []
    for j in range(n):
        for i in range(n):
            x0, y0, x1, y1 = round(i * d / n), round(j * d / n), round((i + 1) * d / n), round((j + 1) * d / n)
            a, b, c, e = pts[j][i], pts[j + 1][i], pts[j + 1][i + 1], pts[j][i + 1]
            malla.append(((x0, y0, x1, y1), (a[0], a[1], b[0], b[1], c[0], c[1], e[0], e[1])))
    return malla


def dibujar_esfera(clave, d, ang, bloqueado=False):
    """Imagen RGBA de un mundo de diámetro d, girado ang radianes."""
    luz, borde, mascara, _, contorno = _por_tamano(clave, d, bloqueado)
    esf = textura(clave).transform((d, d), Image.MESH, _malla(d, ang), Image.BILINEAR)
    if bloqueado:                                                  # mundo bloqueado: apagado, teñido del gris de la app
        esf = _color(esf.convert("L"), [(0, P_PETROLEO), (0.5, P_BARRA), (1, P_CELESTE_CLARO)])
    esf = ImageChops.multiply(esf, luz)
    esf = ImageChops.screen(esf, borde).convert("RGBA")
    esf.putalpha(mascara)
    esf.alpha_composite(contorno)
    return esf


# ---------------- Mundo en el lienzo ----------------
class Mundo:
    """Un mundo en el lienzo: una sola imagen (halo + esfera) que se vuelve a pintar al girar."""

    def __init__(self, clave, x, y, d, bloqueado, tag_clic=None):
        self.clave, self.x, self.y, self.d, self.bloqueado = clave, x, y, int(d), bloqueado
        self.ph = self.snap = None
        self.item = lienzo.create_image(x, y, tags=("pantalla", "mundo") + ((tag_clic,) if tag_clic else ()))
        self.pintar()

    def _combinado(self, d, ang):
        esf = dibujar_esfera(self.clave, d, ang, self.bloqueado)
        comb = _por_tamano(self.clave, d, self.bloqueado)[3].copy()
        o = (comb.width - d) // 2
        comb.alpha_composite(esf, (o, o))
        return comb

    def _poner(self, comb):
        if self.ph is None or self.ph.width() != comb.width:
            self.ph = ImageTk.PhotoImage(comb)
            lienzo.itemconfig(self.item, image=self.ph)
        else:
            self.ph.paste(comb)
        lienzo.coords(self.item, self.x, self.y)

    def pintar(self):
        self._poner(self._combinado(max(24, int(self.d)), math.radians(ANG.get(self.clave, 0.0))))

    def foto(self, d_max):
        """Foto del mundo al tamaño más grande que tendrá en el cambio: durante el movimiento solo se escala."""
        self.snap = self._combinado(max(24, int(d_max)), math.radians(ANG.get(self.clave, 0.0)))
        self.snap_d = max(24, int(d_max))

    def escalar(self):
        s = max(12, int(self.snap.width * self.d / self.snap_d))
        self._poner(self.snap.resize((s, s), Image.BILINEAR))


def crear_mundo(clave, x, y, d, bloqueado, tag_clic=None):
    m = Mundo(clave, x, y, d, bloqueado, tag_clic)
    MUNDOS.append(m)
    return m


def estrellas(W, H, evitar=()):
    """Estrellitas que titilan; 'evitar' = lista de (x, y, radio) donde no deben salir."""
    rnd = random.Random(11)
    for _ in range(70):
        x, y = rnd.uniform(10, W - 10), rnd.uniform(120, H - 10)
        if any(math.hypot(x - ex, y - ey) < er for ex, ey, er in evitar):
            continue
        r = rnd.choice((1.2, 1.6, 2.0, 2.6))
        item = lienzo.create_oval(x - r, y - r, x + r, y + r, fill=P_BLANCO, outline="", tags=("pantalla", "estrella"))
        ESTRELLAS.append(item)


def _suavizar(t):
    return t * t * t * (t * (t * 6 - 15) + 10)               # arranca y frena con suavidad


def girar(destinos, dur, al_terminar):   # dur en segundos
    """Mueve los mundos a sus nuevos sitios: destinos = {clave: (x, y, d)}. Durante el movimiento no se vuelve a
    dibujar la esfera: se toma una foto de cada mundo y solo se escala y se mueve (por eso va fluido)."""
    GIRO.clear()
    for m in MUNDOS:
        if m.clave in destinos:
            m.foto(max(m.d, destinos[m.clave][2]))
    GIRO.update(t0=time.monotonic(), dur=dur, fin=al_terminar, tok=E["tok"], orden=None,
                orig={m.clave: (m.x, m.y, m.d) for m in MUNDOS}, dest=destinos)


def girando():
    return bool(GIRO)


def tick_mundos():
    """Un paso: giro tranquilo de los mundos, cambio de mundo y titilar de estrellas."""
    if not MUNDOS and not ESTRELLAS:
        GIRO.clear()
        return
    ahora = time.monotonic()
    dt = min(ahora - _ultimo["t"], 0.2)
    _ultimo["t"] = ahora
    if GIRO and GIRO["tok"] != E["tok"]:
        GIRO.clear()
    if GIRO:
        k = _suavizar(min(1.0, (ahora - GIRO["t0"]) / GIRO["dur"]))
        for m in MUNDOS:
            if m.clave in GIRO["dest"]:
                (x0, y0, d0), (x1, y1, d1) = GIRO["orig"][m.clave], GIRO["dest"][m.clave]
                m.x, m.y, m.d = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, d0 + (d1 - d0) * k
                m.escalar()
        orden = tuple(m.clave for m in sorted(MUNDOS, key=lambda m: m.d))        # el más grande siempre al frente
        if orden != GIRO["orden"]:
            GIRO["orden"] = orden
            for c in orden:
                lienzo.tag_raise(f"mundo_{c}")
        if ahora - GIRO["t0"] >= GIRO["dur"]:
            fin = GIRO["fin"]
            GIRO.clear()
            fin()
            return
    else:
        for m in MUNDOS:
            ANG[m.clave] = (ANG.get(m.clave, 0.0) + VEL[m.clave] * dt * (0.4 if m.bloqueado else 1.0)) % 360
            m.pintar()
    if ESTRELLAS and random.random() < 0.5:
        lienzo.itemconfig(random.choice(ESTRELLAS), fill=random.choice((P_BLANCO, P_CELESTE_CLARO, P_HIELO, P_CELESTE)))


def _bucle():
    try:
        tick_mundos()
    finally:
        ventana.after(15 if GIRO else 50, _bucle)       # rápido solo mientras cambian de lugar


ventana.after(300, _bucle)

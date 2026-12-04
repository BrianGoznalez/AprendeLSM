# -*- coding: utf-8 -*-
"""Avatares: carga, descarga y pantalla para elegir avatar."""
import os
import math
import re
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageTk, ImageDraw, ImageChops, ImageFilter
from .config import (
    AQUI, COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, D, E, M, UID,
)
from .base import btn, clic, dim, fin, lienzo, lim, tarjeta, txt


# ---------------- Avatares ----------------
AV_DIR = os.path.join(AQUI, "avatares")          # archivos: avatar_<nombre>.png
AV_IMGS = {}
AV_CACHE = os.path.join(AQUI, "cache_avatares")


def preparar_avatar(ruta):
    im = Image.open(ruta).convert("RGBA")
    fondo = Image.new("RGBA", im.size, "white")
    fondo.alpha_composite(im)
    rgb = fondo.convert("RGB")
    bbox = ImageChops.difference(rgb, Image.new("RGB", im.size, "white")).getbbox() or (0, 0) + im.size
    c = rgb.crop(bbox)
    lado = int(math.hypot(*c.size) * 1.03)        # cabe completo dentro del círculo
    cuadro = Image.new("RGB", (lado, lado), "white")
    cuadro.paste(c, ((lado - c.width) // 2, (lado - c.height) // 2))
    return cuadro


def foto_avatar(a, tam):
    im = AV_IMGS[a].resize((tam, tam), Image.Resampling.LANCZOS).convert("RGBA")
    m = Image.new("L", (tam * 4, tam * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, tam * 4 - 1, tam * 4 - 1), fill=255)
    im.putalpha(m.resize((tam, tam), Image.Resampling.LANCZOS))
    ph = ImageTk.PhotoImage(im)
    E["refs"].append(ph)
    return ph


if os.path.isdir(AV_DIR):
    for f in sorted(os.listdir(AV_DIR)):
        m = re.match(r"avatar_(.+)\.png$", f, re.I)
        if m:
            try:
                AV_IMGS[m.group(1).lower()] = preparar_avatar(os.path.join(AV_DIR, f))
            except Exception as e:
                print(f"No se pudo cargar {f}: {e}")


def avatares_en_linea():
    """Lee la colección 'avatares' (nombre, imagenUrl) de Firebase y descarga las imágenes.
    Si no hay internet usa la copia guardada; los avatares de la carpeta local siempre quedan de respaldo."""
    try:
        docs = db.collection("avatares").get()
    except Exception as e:
        print(f"No se pudo leer la colección avatares: {e}")
        return
    os.makedirs(AV_CACHE, exist_ok=True)
    trabajos = []
    for d in docs:
        x = {str(k).strip(): v for k, v in d.to_dict().items()}      # tolera espacios en los nombres de campo
        n, u = str(x.get("nombre", "")).strip().lower(), str(x.get("imagenUrl", "")).strip()
        if n and u:
            trabajos.append((n, u, os.path.join(AV_CACHE, re.sub(r"\W", "_", n) + ".img")))

    def uno(t):
        n, u, ruta = t
        descargar_cache(ruta, u, n)
        if os.path.exists(ruta):
            try:
                AV_IMGS[n] = preparar_avatar(ruta)
            except Exception as e:
                print(f"Avatar {n} inválido: {e}")
    with ThreadPoolExecutor(max_workers=6) as ex:                    # descargas en paralelo
        list(ex.map(uno, trabajos))


def descargar_cache(ruta, url, nombre=""):
    """Descarga 'url' en 'ruta' solo si no está ya en disco con esa misma URL. Devuelve True si bajó algo nuevo."""
    marca = ruta + ".url"
    try:
        if os.path.exists(ruta) and os.path.exists(marca) and open(marca, encoding="utf-8").read() == url:
            return False                                             # ya está en caché: no hace falta internet
    except Exception:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            datos = r.read()
        with open(ruta, "wb") as f:
            f.write(datos)
        with open(marca, "w", encoding="utf-8") as f:
            f.write(url)
        return True
    except Exception as e:
        print(f"No se pudo descargar {nombre or url}: {e}")
        return False


AV_FULL = {}                                        # avatares de cuerpo completo (fondo transparente)


def preparar_completo(ruta):
    im = Image.open(ruta).convert("RGBA")
    im.thumbnail((420, 420), Image.Resampling.LANCZOS)
    if im.getchannel("A").getextrema()[0] < 250:        # ya trae transparencia
        rgba = im
    else:                                               # quita el fondo blanco conectado a las esquinas
        rgb = im.convert("RGB")
        marc = rgb.copy()
        w, h = marc.size
        for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
            ImageDraw.floodfill(marc, p, (255, 0, 255), thresh=28)
        fondo = ImageChops.difference(marc, rgb).convert("L").point(lambda v: 255 if v else 0)
        mk = ImageChops.invert(fondo).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
        rgba = rgb.convert("RGBA")
        rgba.putalpha(mk)
    bbox = rgba.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    return rgba.crop(bbox) if bbox else rgba


def foto_completo(n, alto):
    im = AV_FULL[n]
    w = max(1, round(im.width * alto / im.height))
    ph = ImageTk.PhotoImage(im.resize((w, alto), Image.Resampling.LANCZOS))
    E["refs"].append(ph)
    return ph


def avatares_completos_en_linea():
    """Lee la colección 'avatar_completo' (nombre, imagenURL) y deja AV_FULL[nombre] listo.
    Si no hay internet usa la copia guardada en cache_avatares."""
    M["avpos"].clear()
    M["barra"].clear()
    os.makedirs(AV_CACHE, exist_ok=True)
    try:
        docs = db.collection("avatar_completo").get()
    except Exception as e:
        print(f"No se pudo leer la colección avatar_completo: {e}")
        docs = []
    trabajos = []
    for d in docs:
        x = {str(k).strip().lower(): v for k, v in d.to_dict().items()}      # tolera mayúsculas/espacios en los campos
        n, u = str(x.get("nombre", "")).strip().lower(), str(x.get("imagenurl", "")).strip()
        if n and u:
            trabajos.append((n, u, os.path.join(AV_CACHE, "full_" + re.sub(r"\W", "_", n) + ".img")))

    def uno(t):
        n, u, ruta = t
        nuevo = descargar_cache(ruta, u, f"avatar completo {n}")
        # el recorte de fondo es lo más lento: se guarda ya procesado (PNG) y solo se rehace si la imagen cambió
        listo = ruta + ".png"
        try:
            if not nuevo and os.path.exists(listo):
                AV_FULL[n] = Image.open(listo).convert("RGBA")
                AV_FULL[n].load()
                return
        except Exception:
            pass
        if os.path.exists(ruta):
            try:
                AV_FULL[n] = preparar_completo(ruta)
                AV_FULL[n].save(listo)
            except Exception as e:
                print(f"Avatar completo {n} inválido: {e}")
    with ThreadPoolExecutor(max_workers=6) as ex:                            # en paralelo
        list(ex.map(uno, trabajos))
    for f in sorted(os.listdir(AV_CACHE)):                                   # respaldo sin internet: lo que ya esté guardado
        m = re.match(r"full_(.+)\.img$", f)
        if m and m.group(1) not in AV_FULL:
            try:
                AV_FULL[m.group(1)] = preparar_completo(os.path.join(AV_CACHE, f))
            except Exception as e:
                print(f"Avatar completo {f} inválido: {e}")


def guardar_avatar(a):
    D["avatar"] = a
    if not (UID and db):
        return
    def tarea():
        try:
            db.collection("usuarios").document(UID).set({"avatar": a}, merge=True)
        except Exception as e:
            print(f"No se pudo guardar el avatar: {e}")
    threading.Thread(target=tarea, daemon=True).start()


def avatar_seleccion(volver, sel=None):
    ids = list(AV_IMGS)
    sel = sel or D["avatar"] or ids[0]
    E["actual"] = lambda: avatar_seleccion(volver, sel)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    cols = min(3, len(ids))
    filas = math.ceil(len(ids) / cols)
    ch = filas * 165 + 190
    top = cy + 25 - ch / 2
    txt(cx, top - 45, "¡Elige tu avatar!", 30, sombra=True)
    tarjeta(cx, cy + 25, cols * 160 + 100, ch)
    txt(cx, top + 38, "Así te verán en tu aventura", 11, COLOR_TEXTO_SECUNDARIO)
    for k, a in enumerate(ids):
        gx = cx + ((k % cols) - (cols - 1) / 2) * 160
        gy = top + 147 + (k // cols) * 165
        t = f"av{k}"
        lienzo.create_oval(gx - 66, gy - 66, gx + 66, gy + 66, fill="white", tags=("pantalla", t),
                           outline=COLOR_BOTON if a == sel else COLOR_BORDE_TARJETA, width=7 if a == sel else 2)
        lienzo.create_image(gx, gy, image=foto_avatar(a, 116), tags=("pantalla", t))
        txt(gx, gy + 82, a.capitalize(), 10, COLOR_TEXTO_TITULO)
        clic(t, lambda a=a: avatar_seleccion(volver, a))
    btn("Confirmar", lambda: (guardar_avatar(sel), transicion(volver)), cx, top + ch - 50, pulso=True)
    fin()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import db
from .animaciones import transicion

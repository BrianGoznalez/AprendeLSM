# -*- coding: utf-8 -*-
"""GIF de las letras del abecedario (reemplazan a las imágenes fijas de Firebase).

Para agregar más letras, solo añade una línea al diccionario GIFS (la letra en mayúscula).
Las letras que NO estén aquí siguen usando la imagen de Firebase, como antes. Si un GIF no se puede
descargar, también se usa la imagen de Firebase.
Los GIF se guardan en cache_senas/: se vuelven a bajar solo si cambias el link.
"""
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from .config import CACHE

# Link directo de GitHub (el mismo archivo que el link «blob/...?raw=true», pero sin redirección)
BASE = "https://raw.githubusercontent.com/BrianGoznalez/videos-/main/abecedario/{}.gif"
BASE_ALTERNO = "https://github.com/BrianGoznalez/videos-/blob/main/abecedario/{}.gif?raw=true"

def enlace(base, letra):
    """Link de una letra (la Ñ se escribe como %C3%91 para que el link sea válido)."""
    return base.format(urllib.parse.quote(letra))


GIFS = {letra: enlace(BASE, letra) for letra in "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"}
# Si una letra tiene otro link:   GIFS["K"] = "https://.../K.gif"
# Para quitar el GIF de una letra y volver a su imagen de Firebase:   GIFS.pop("K")

_TURNO = threading.Lock()          # se baja una letra a la vez: GitHub responde 503 si le piden muchas juntas
INTENTOS = 5


def _bajar(ruta, url, nombre, alterno=None):
    marca = ruta + ".url"
    try:
        if os.path.exists(ruta) and os.path.exists(marca) and open(marca, encoding="utf-8").read() == url:
            return True                                              # ya está en caché
    except Exception:
        pass
    ultimo = None
    for intento in range(INTENTOS):
        for u in ([url] + ([alterno] if alterno and intento % 2 else [])):
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    datos = r.read()
                with open(ruta, "wb") as f:
                    f.write(datos)
                with open(marca, "w", encoding="utf-8") as f:
                    f.write(url)
                return True
            except urllib.error.HTTPError as e:
                ultimo = e
                if e.code in (403, 404, 410):                        # el archivo no existe: reintentar no sirve
                    print(f"No se pudo descargar {nombre}: {e}")
                    return os.path.exists(ruta)
            except Exception as e:
                ultimo = e
        time.sleep(1.5 * (intento + 1))                              # espera un poco más en cada reintento
    print(f"No se pudo descargar {nombre}: {ultimo}")
    return os.path.exists(ruta)                                      # si hay una copia vieja, se usa


def cargar_gif(letra):
    """Devuelve la seña animada de la letra, o None si no hay GIF para ella (o no se pudo bajar)."""
    url = GIFS.get(letra)
    if not url:
        return None
    from .conocedor import abrir_imagen
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, f"abc_gif_{ord(letra)}.img")
    alterno = enlace(BASE_ALTERNO, letra) if url == enlace(BASE, letra) else None
    with _TURNO:
        ok = _bajar(ruta, url, f"GIF de la letra {letra}", alterno)
    if not ok:
        return None
    return abrir_imagen(ruta)                       # GIF -> Animada; si solo tuviera un cuadro, imagen fija

# -*- coding: utf-8 -*-
"""GIF de las señas de números (reemplazan a las imágenes de Firebase).

Los archivos están en el repositorio de GitHub, carpeta «numeros»: 0.gif, 1.gif ... 16.gif ... 300.gif ... 900.gif.
Para quitar el GIF de un número y volver a su imagen de Firebase:   GIFS.pop(16)
Si un GIF no existe o no se puede bajar, se usa la imagen de Firebase (o la provisional).
"""
import os
from .config import CACHE, VOCAB

BASE = "https://raw.githubusercontent.com/BrianGoznalez/videos-/main/numeros/{}.gif"
BASE_ALTERNO = "https://github.com/BrianGoznalez/videos-/blob/main/numeros/{}.gif?raw=true"

GIFS = {v: BASE.format(v) for v in VOCAB}


def cargar_gif(v):
    """Seña animada del número v (int), o None si no hay GIF para él o no se pudo bajar."""
    url = GIFS.get(v)
    if not url:
        return None
    from .conocedor import abrir_imagen
    from .gifs_abecedario import _TURNO, _bajar
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, f"numero_gif_{v}.img")
    alterno = BASE_ALTERNO.format(v) if url == BASE.format(v) else None
    with _TURNO:                                    # una descarga a la vez (GitHub responde 503 si le piden muchas juntas)
        ok = _bajar(ruta, url, f"GIF del número {v}", alterno)
    return abrir_imagen(ruta) if ok else None

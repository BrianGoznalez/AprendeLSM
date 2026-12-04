# -*- coding: utf-8 -*-
"""Hace que las señas de números usen los GIF de senas_app/gifs_numeros.py.

Uso (en la carpeta de la app):   python aplicar_gifs_numeros.py
Guarda copia de numeros.py en respaldo_practica/numeros_antes_gifs.py. Se puede ejecutar más de una vez.
"""
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.join(AQUI, "senas_app", "numeros.py")
CAMBIOS = [
    ('''def bajar_imagen_num(v, url):
    try:
''', '''def bajar_imagen_num(v, url):
    try:                                                       # primero el GIF del número (senas_app/gifs_numeros.py)
        from .gifs_numeros import cargar_gif
        gif = cargar_gif(v)
        if gif is not None:
            IMGS[f"#{v}"] = gif
            return
    except Exception as e:
        print(f"No se pudo usar el GIF del número {v}: {e}")
    try:
'''),
    ('''    faltan = [v for v in VOCAB if v not in urls]
''', '''    try:                                                       # los números con GIF cuentan como disponibles
        from .gifs_numeros import GIFS as _gifs
        for _v, _u in _gifs.items():
            urls.setdefault(_v, _u)
    except Exception as e:
        print(f"No se pudieron leer los GIF de números: {e}")
    faltan = [v for v in VOCAB if v not in urls]
'''),
]


def main():
    if not os.path.isfile(ARCH) or not os.path.isfile(os.path.join(AQUI, "senas_app", "gifs_numeros.py")):
        sys.exit("Falta senas_app/numeros.py o senas_app/gifs_numeros.py. Ejecuta esto desde la carpeta de la app.")
    with open(ARCH, encoding="utf-8") as f:
        t = f.read()
    if "gifs_numeros" in t:
        print("Ya estaba aplicado.")
        return
    for viejo, _ in CAMBIOS:
        if t.count(viejo) != 1:
            sys.exit("El código de numeros.py no es el esperado. No se modificó nada.")
    os.makedirs(os.path.join(AQUI, "respaldo_practica"), exist_ok=True)
    shutil.copy2(ARCH, os.path.join(AQUI, "respaldo_practica", "numeros_antes_gifs.py"))
    for viejo, nuevo in CAMBIOS:
        t = t.replace(viejo, nuevo)
    with open(ARCH, "w", encoding="utf-8", newline="") as f:
        f.write(t)
    print("Listo: los números con GIF en gifs_numeros.py ya se usan en la app.")


if __name__ == "__main__":
    main()

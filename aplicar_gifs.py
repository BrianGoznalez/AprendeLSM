# -*- coding: utf-8 -*-
"""Hace que las letras del abecedario usen los GIF de senas_app/gifs_abecedario.py.

Uso (en la carpeta de la app):   python aplicar_gifs.py
Guarda copia de datos.py en respaldo_practica/datos_antes_gifs.py. Se puede ejecutar más de una vez.
"""
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.join(AQUI, "senas_app", "datos.py")
VIEJO = '''def bajar_imagen(letra, url):
    try:
'''
NUEVO = '''def bajar_imagen(letra, url):
    try:                                                       # primero el GIF de la letra (senas_app/gifs_abecedario.py)
        from .gifs_abecedario import cargar_gif
        gif = cargar_gif(letra)
        if gif is not None:
            IMGS[letra] = gif
            return
    except Exception as e:
        print(f"No se pudo usar el GIF de {letra}: {e}")
    try:
'''


def main():
    if not os.path.isfile(ARCH) or not os.path.isfile(os.path.join(AQUI, "senas_app", "gifs_abecedario.py")):
        sys.exit("Falta senas_app/datos.py o senas_app/gifs_abecedario.py. Ejecuta esto desde la carpeta de la app.")
    with open(ARCH, encoding="utf-8") as f:
        t = f.read()
    if "gifs_abecedario" in t:
        print("Ya estaba aplicado.")
        return
    if t.count(VIEJO) != 1:
        sys.exit("El código de datos.py no es el esperado. No se modificó nada.")
    os.makedirs(os.path.join(AQUI, "respaldo_practica"), exist_ok=True)
    shutil.copy2(ARCH, os.path.join(AQUI, "respaldo_practica", "datos_antes_gifs.py"))
    with open(ARCH, "w", encoding="utf-8", newline="") as f:
        f.write(t.replace(VIEJO, NUEVO))
    print("Listo: las letras con GIF en gifs_abecedario.py ya se usan en la app.")


if __name__ == "__main__":
    main()

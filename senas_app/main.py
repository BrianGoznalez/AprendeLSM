# -*- coding: utf-8 -*-
"""Arranque de la app: conecta eventos, carga datos y abre el bucle principal."""
import threading
from .config import D, M
from .base import lienzo, ventana


def iniciar():
    """Conecta teclado / ratón, arranca la carga de datos y el bucle de animación (una sola vez)."""
    lienzo.bind("<Configure>", al_redimensionar)
    ventana.bind("<MouseWheel>", rueda)
    ventana.bind("<Down>", lambda e: en_mapa() and ir_a(M["sec"] + 1))
    ventana.bind("<Up>", lambda e: en_mapa() and ir_a(M["sec"] - 1))
    if db:
        threading.Thread(target=cargar_datos, daemon=True).start()
    else:
        D["error"] = "sin conexión"
    ventana.after(250, inicio)
    ventana.after(300, animar)
    ventana.mainloop()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import cargar_datos, db
from .animaciones import al_redimensionar, animar
from .navegacion import ir_a, rueda
from .numeros import en_mapa
from .pantallas_inicio import inicio

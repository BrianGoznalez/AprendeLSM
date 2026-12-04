# -*- coding: utf-8 -*-
"""Paquete de la app de Lengua de Señas (abecedario y números).

Módulos:
  config            ajustes, paleta y estado compartido (D, M, E...)
  datos             Firebase: conexión, carga y guardado del progreso
  base              ventana, fondo y piezas de dibujo (textos, tarjetas, botones, señas)
  animaciones       camino de niveles, avatar, carteles, confeti, transiciones y bucle de animación
  navegacion        menú lateral y deslizamiento entre secciones
  abecedario        mapa, lecciones, palabras y examen del abecedario
  numeros           Aprende / Escribe la cifra / Arma el número / examen de números
  conocedor         nivel Conocedor: 9 categorías (5 etapas cada una) y examen final
  general           examen general de Principiante y candados de los niveles
  avatares          avatares y pantalla para elegirlos
  pantallas_inicio  bienvenida, selector de nivel, prueba de nivel
  main              arranque (iniciar)

Se carga primero 'base': desde ahí se cargan todos los módulos UNA sola vez y en un orden seguro
(una sola ventana, un solo bucle de animación, una sola conexión a Firebase).
"""
from . import base  # noqa: F401  (no quitar: fija el orden de carga de los módulos)

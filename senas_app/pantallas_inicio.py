# -*- coding: utf-8 -*-
"""Pantallas de entrada: bienvenida, inicio, prueba de nivel (diagnóstico) y 'próximamente'."""
import os
import sys
import random
import subprocess
from .config import (
    minimo,
    P_BLANCO,
    AQUI, COLOR_BORDE_TARJETA, COLOR_BOTON, COLOR_CREMA, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, CON_CATS, D, E,
    ES_NUEVO, GRIS, LETRAS_POR_NIVEL, M, NIVELES_USUARIO, PREGUNTAS_EXAMEN_CON, PREGUNTAS_GENERAL, Q, USUARIO,
)
from .base import aviso_corto, barra_leccion, btn, clic, dim, fin, lienzo, lim, pildora, tarjeta, txt, ventana


# ---------------- Pantalla 1: Bienvenida ----------------
def cerrar_sesion():
    subprocess.Popen([sys.executable, os.path.join(AQUI, "app_login_registro.py")])
    ventana.destroy()


def bienvenida():
    E["actual"] = bienvenida
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    txt(cx, cy - 235, f"¡Bienvenido, {USUARIO}!" if ES_NUEVO else f"¡Hola de nuevo, {USUARIO}!", 34, sombra=True)
    txt(cx, cy - 195, "Aprende, practica y conéctate con la seña", 12, COLOR_CREMA)
    tarjeta(cx, cy + 15, 560, 350, estilo_login=True)
    lienzo.create_oval(cx - 58, cy - 130, cx + 58, cy - 14, fill=P_BLANCO, outline=COLOR_BOTON, width=5, tags="pantalla")
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(cx, cy - 72, image=foto_avatar(D["avatar"], 104), tags="pantalla")
    else:
        txt(cx, cy - 72, "🤟", 54, fam="Segoe UI Emoji")
    if ES_NUEVO:
        msg = (f"Aquí aprenderás el abecedario de la Lengua de Señas Mexicana.\n"
               f"En cada nivel verás {LETRAS_POR_NIVEL} señas nuevas y después\n"
               f"responderás un reto corto para practicarlas.\n"
               f"También podrás formar palabras con las señas.")
    else:
        msg = ("Continúa donde te quedaste: retoma tus niveles del\n"
               "abecedario, forma palabras con las señas y practica\n"
               "con retos para identificarlas.")
    txt(cx, cy + 52, msg, 11, COLOR_TEXTO_TITULO, justify="center")      # centrado entre el avatar y el botón
    st = txt(cx, H - 35, "Cargando tu progreso…", 10, COLOR_CREMA)

    def empezar():
        if D["listo"]:
            transicion(ir_a_inicio)
        else:
            lienzo.itemconfig(st, text="Cargando datos, espera un momento…")

    btn("Empezar" if ES_NUEVO else "Continuar", empezar, cx, cy + 140, pulso=True)
    sal = txt(cx, cy + 225, "Cerrar sesión", 10, COLOR_CREMA)
    clic(sal, cerrar_sesion)

    tok = E["tok"]
    def vigilar():
        if tok != E["tok"]:
            return
        if D["listo"]:
            lienzo.itemconfig(st, text="✔ Listo para empezar")
        elif "error" in D:
            lienzo.itemconfig(st, text="⚠️ Error de conexión con Firebase")
        else:
            ventana.after(300, vigilar)
    vigilar()
    fin()


def inicio():                                       # nuevo usuario sin avatar -> elegir avatar -> bienvenida
    if D["listo"] and not D["avatar"] and AV_IMGS:
        nueva(lambda: avatar_seleccion(bienvenida))       # los botones brotan también en la primera pantalla
    elif D["listo"] or "error" in D:
        nueva(bienvenida)
    else:
        E["actual"] = None
        lim()
        W, H = dim()
        txt(W / 2, H / 2, "Cargando…", 18)
        fin()
        ventana.after(250, inicio)


def destino(nivel):                       # tras la prueba de nivel: pantalla para elegir nivel (los candados mandan)
    seleccion_nivel()


def ir_a_inicio():
    if not D["perfil"]["hecho"] and sum(D["prog"]) == 0:
        diag_intro()
    else:
        seleccion_nivel()


# ---------------- Pantalla de inicio: elegir nivel ----------------
DESC_NIVEL = {
    "principiante": "Abecedario y números en la Lengua de Señas Mexicana, con examen final general.",
    "conocedor": "Saludos, despedidas, cortesía, familia, hogar, colores, comida, días y tiempo.",
    "experto": "Tres islas: letras y números en frases, formar frases y conversaciones con audio y señas.",
    "practica": "Un diccionario con todas las señas y un minijuego: haz la seña frente a la cámara y mira tu precisión.",
}
NIVELES_ORDEN = ["principiante", "conocedor", "experto", "practica"]


def estado_nivel(nivel, libre):
    """Línea de estado de cada tarjeta de nivel."""
    if nivel == "practica":
        return "Practica con la cámara" if libre else "🔒 Termina el nivel Avanzado para abrirlo"
    if nivel == "principiante":
        if principiante_perfecto():
            return "✓ Nivel completado"
        ex = D["general"]
        return f"Examen general: mejor {ex['mejor']}/{PREGUNTAS_GENERAL}" if ex["hecho"] else "Examen general pendiente"
    if nivel == "conocedor":
        if not libre:
            return f"🔒 Saca {minimo(PREGUNTAS_GENERAL)}/{PREGUNTAS_GENERAL} o más en el examen general de Principiante"
        return "✓ Nivel completado" if con_perfecto() else f"{cats_hechas()}/{len(CON_CATS)} categorías"
    if not libre:
        return f"🔒 Saca {minimo(PREGUNTAS_EXAMEN_CON)}/{PREGUNTAS_EXAMEN_CON} o más en el examen final de Conocedor"
    return "✓ Nivel completado" if avanzado_completo() else f"{islas_hechas()}/3 islas"


def entrar_nivel(nivel):
    M["nivel_sel"] = nivel                          # al volver, este mundo sigue siendo el grande
    M["construir"] = True                          # el camino del mapa se va generando al entrar
    if nivel == "principiante":
        mapa()
    elif nivel == "conocedor":
        mapa_con()
    elif nivel == "experto":
        islas_avanzado()
    else:
        practica_diccionario()


def nivel_inicial():
    """El mundo grande al entrar: el nivel más avanzado que ya tienes abierto."""
    if nivel_libre("experto"):
        return "experto"
    return "conocedor" if nivel_libre("conocedor") else "principiante"


def lugares(W, H, actual):
    """Los 4 mundos en rombo: el actual grande abajo, el de atrás arriba (en la misma línea vertical) y el anterior y el
    siguiente a los lados, a media altura. Al girar, cada mundo pasa al siguiente vértice del rombo."""
    i = NIVELES_ORDEN.index(actual)
    n = len(NIVELES_ORDEN)
    d1 = max(120, min(0.32 * W, 330, (H - 385) / 1.38))
    dt, dm = d1 * 0.38, d1 * 0.50
    yt = 195 + dt / 2                                      # centro del mundo de arriba (bien debajo del título)
    y1 = yt + dt / 2 + 12 + d1 / 2                         # centro del mundo grande
    ym = (yt + y1) / 2                                     # los laterales, a media altura
    sep = max(d1 * 0.95, W * 0.27)
    return {actual: (W / 2, y1, d1),
            NIVELES_ORDEN[(i + 2) % n]: (W / 2, yt, dt),               # el de atrás: arriba, alineado con el grande
            NIVELES_ORDEN[(i + 1) % n]: (W / 2 + sep, ym, dm),         # el siguiente: a la derecha
            NIVELES_ORDEN[(i - 1) % n]: (W / 2 - sep, ym, dm)}, d1, y1   # el anterior: a la izquierda

def girar_a(nivel):
    """Toca un mundo pequeño o mediano: pasa a ser el grande (los demás se acomodan)."""
    if girando() or nivel == M.get("nivel_sel"):
        return
    antes = M.get("nivel_sel") or nivel_inicial()
    M["nivel_sel"] = nivel
    seleccion_nivel(desde=antes)


def seleccion_nivel(desde=None):
    """Pantalla de inicio: tres mundos que giran (Principiante, Conocedor, Avanzado). El del nivel en que estás es el
    grande; toca otro para traerlo al frente. Cada nivel se abre con 15/20 o más en el examen final del anterior."""
    E["actual"] = seleccion_nivel
    lim()
    W, H = dim()
    cx = W / 2
    actual = M.get("nivel_sel")
    if actual not in NIVELES_ORDEN:
        actual = M["nivel_sel"] = nivel_inicial()
    txt(cx, 62, "Elige tu nivel", 34, sombra=True)
    txt(cx, 104, "Toca un mundo para verlo · Saca 15/20 o más en el examen final de cada nivel para abrir el siguiente", 12,
        COLOR_CREMA)
    pildora(55, 34, USUARIO, 190)
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(seleccion_nivel)))
    sitios, d1, y1 = lugares(W, H, desde or actual)
    estrellas(W, H, [(x, y, d / 2 + 14) for x, y, d in sitios.values()])
    for nivel in sorted(NIVELES_ORDEN, key=lambda n: sitios[n][2]):      # primero los pequeños: el grande queda al frente
        x, y, d = sitios[nivel]
        libre = nivel_libre(nivel)
        grande = nivel == (desde or actual)
        tag = f"mundo_{nivel}"
        crear_mundo(nivel, x, y, d, not libre, tag)
        if grande and not desde:
            clic(tag, (lambda n=nivel: transicion(lambda: entrar_nivel(n))) if libre
                 else (lambda n=nivel: aviso_corto(estado_nivel(n, False), 640)))
        else:
            clic(tag, lambda n=nivel: girar_a(n))
        if desde:
            continue
        if not libre:
            txt(x, y, "🔒", int(max(16, d * 0.22)), fam="Segoe UI Emoji")
        if not grande:
            ya = y - d / 2 - 18 if y < y1 - d1 * 0.3 else y + d / 2 + 20      # el de arriba lleva su nombre encima
            txt(x, ya, f"{NIVELES_ORDEN.index(nivel) + 1}. {NIVELES_USUARIO[nivel][1]}", 14,
                COLOR_TEXTO_TITULO, sombra=True)
    if desde:
        girar(lugares(W, H, actual)[0], 0.85, seleccion_nivel)
    else:
        libre = nivel_libre(actual)
        estado = estado_nivel(actual, libre)
        y = y1 + d1 / 2 + 22
        txt(cx, y + 6, f"{NIVELES_ORDEN.index(actual) + 1}. {NIVELES_USUARIO[actual][1]}", 24, COLOR_TEXTO_TITULO,
            sombra=True)
        txt(cx, y + 34, DESC_NIVEL[actual], 11, COLOR_TEXTO_SECUNDARIO, width=380, justify="center", anchor="n")
        txt(cx, y + 78, estado, 10, COLOR_CREMA, width=380, justify="center", anchor="n")
        if libre:
            btn("Entrar", lambda: transicion(lambda: entrar_nivel(actual)), cx, y + 124, ancho=240, alto=42, pulso=True)
        else:
            btn("Bloqueado", lambda: aviso_corto(estado, 640), cx, y + 124, ancho=240, alto=42, secundario=True,
                pulso=False)
    btn("Volver", lambda: transicion(bienvenida), 95, H - 40, ancho=130, alto=36, secundario=True, pulso=False)
    fin()


def diag_intro():
    E["actual"] = diag_intro
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    txt(cx, cy - 215, "Prueba de conocimientos", 30, sombra=True)
    tarjeta(cx, cy, 580, 320, opaca=True)
    txt(cx, cy - 95, "🧠", 54, fam="Segoe UI Emoji")
    txt(cx, cy - 5, f"Responderás {len(D['preguntas'])} preguntas de opción múltiple sobre la\nLengua de Señas Mexicana (LSM). No tiene calificación:\nsolo sirve para ubicarte como Principiante, Conocedor o\nAvanzado. Si la omites, empezarás como Principiante.",
        11, COLOR_TEXTO_SECUNDARIO, justify="center")
    btn("Comenzar prueba", lambda: transicion(iniciar_diag), cx, cy + 100)
    om = txt(cx, cy + 195, "Omitir prueba", 10, COLOR_CREMA)
    clic(om, lambda: terminar_diag("principiante", None))
    fin()


def preparar_q():
    Q["ord"] = random.sample(range(len(D["preguntas"][Q["k"]]["opciones"])), len(D["preguntas"][Q["k"]]["opciones"]))


def iniciar_diag():
    Q.update(k=0, pts=0)
    preparar_q()
    diag_pregunta()


def diag_pregunta():
    E["actual"] = diag_pregunta
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, q = len(D["preguntas"]), D["preguntas"][Q["k"]]
    barra_leccion(Q["k"] / n)
    tarjeta(cx, cy + 20, 640, 120 + 60 * len(Q["ord"]) + 120, opaca=True)
    top = cy + 20 - (120 + 60 * len(Q["ord"]) + 120) / 2
    txt(cx, top + 40, f"Pregunta {Q['k'] + 1} de {n}", 10, COLOR_TEXTO_SECUNDARIO)
    txt(cx, top + 95, q["pregunta"], 16, COLOR_TEXTO_TITULO, width=540, justify="center")
    for j, i in enumerate(Q["ord"]):
        btn(q["opciones"][i], lambda i=i: responder_diag(i), cx, top + 175 + 60 * j, ancho=520, alto=48)
    fin()


def responder_diag(i):
    if i == int(D["preguntas"][Q["k"]].get("correcta", 0)):
        Q["pts"] += 1
    Q["k"] += 1
    n = len(D["preguntas"])
    if Q["k"] < n:
        preparar_q()
        nueva(diag_pregunta)
    else:
        terminar_diag(nivel_por_aciertos(Q["pts"], n), Q["pts"])      # 0-3 principiante · 4-7 conocedor · 8-10 experto


def terminar_diag(nivel, pts):
    D["perfil"] = {"hecho": True, "nivel": nivel}
    campos = {"diagnostico_hecho": True, "nivel_usuario": nivel}
    if pts is not None:
        campos["diagnostico_puntaje"] = pts
    campos.update(saltar_a_nivel(nivel))       # Conocedor / Experto: lo anterior se marca como completado
    guardar_perfil(**campos)
    transicion(lambda: diag_resultado(nivel, pts))


def diag_resultado(nivel, pts):
    E["actual"] = lambda: diag_resultado(nivel, pts)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    ico, nom = NIVELES_USUARIO[nivel]
    tarjeta(cx, cy, 580, 340)
    txt(cx, cy - 115, ico, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 40, f"Tu nivel: {nom}", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy + 10, f"Acertaste {pts} de {len(D['preguntas'])}" if pts is not None else "Prueba omitida", 13, COLOR_TEXTO_SECUNDARIO)
    aviso = {"conocedor": "Ya sabes lo básico: Principiante quedó completado\ny se desbloqueó el nivel Conocedor 🔓",
             "experto": "Ya sabes mucho: Principiante y Conocedor quedaron completados\ny se desbloqueó el nivel Avanzado 🔓"}
    if nivel in aviso:
        txt(cx, cy + 55, aviso[nivel], 12, COLOR_CREMA, justify="center")
    btn("Continuar", lambda: transicion(lambda: destino(nivel)), cx, cy + 110, pulso=True)
    fin()
    if pts:
        confeti()


def proximamente(nivel):
    E["actual"] = lambda: proximamente(nivel)
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    ico, nom = NIVELES_USUARIO[nivel]
    tarjeta(cx, cy, 580, 340)
    txt(cx, cy - 110, ico, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 35, f"Nivel {nom}", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy + 20, "Esta sección está en construcción 🚧\nMientras tanto, repasa los otros niveles.", 12,
        COLOR_TEXTO_SECUNDARIO, justify="center")
    btn("Volver a niveles", lambda: transicion(seleccion_nivel), cx, cy + 105)
    fin()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import guardar_perfil
from .animaciones import confeti, nueva, transicion
from .abecedario import mapa
from .conocedor import cats_hechas, con_perfecto, mapa_con
from .islas import avanzado_completo, islas_avanzado, islas_hechas
from .general import nivel_libre, nivel_por_aciertos, principiante_perfecto, saltar_a_nivel
from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
from .mundos import crear_mundo, estrellas, girando, girar
from .practica import practica_diccionario

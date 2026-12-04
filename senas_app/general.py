# -*- coding: utf-8 -*-
"""Examen general de Principiante (preguntas de Abecedario y de Números) y candados de los niveles.

- El examen general se abre al terminar todas las lecciones de Abecedario y de Números.
- Conocedor se abre con 15/20 o más en el examen general; Avanzado, con 15/20 o más en el examen final de Conocedor.
"""
import math
import random
from .config import (
    minimo,
    CAMPO_NUM, CFG, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, CON_CATS, D, E, ETAPAS_CON, G, GENERAL_ABC, GENERAL_NUM,
    M, MODOS_NUM, MSG_EXAMEN, NIVELES_ABIERTOS, PREGUNTAS_EXAMEN, PREGUNTAS_EXAMEN_CON, PREGUNTAS_EXAMEN_NUM,
    PREGUNTAS_GENERAL, UMBRAL_MEDIO,
)
from .base import AVISO_ESCRIBE, aviso_corto, barra_leccion, btn, clic, dim, fin, lim, tarjeta, txt, ventana


# ---------------- Candados ----------------
def principiante_perfecto():
    """¿Examen general con puntuación perfecta? (abre el nivel Conocedor)"""
    return D["general"]["mejor"] >= minimo(PREGUNTAS_GENERAL)


def nivel_libre(nivel):
    if nivel == "practica":
        from .practica import practica_libre
        return practica_libre()
    if NIVELES_ABIERTOS or nivel == "principiante":
        return True
    if nivel == "conocedor":
        return principiante_perfecto()
    return con_perfecto()


# ---------------- Prueba de nivel: a qué nivel entra el usuario nuevo ----------------
def nivel_por_aciertos(pts, n):
    """0-3 aciertos: Principiante · 4-7: Conocedor · 8-10: Experto (si la prueba no tiene 10 preguntas, se escala a 10)."""
    p = round(pts * 10 / n) if n else 0
    return "principiante" if p <= 3 else ("conocedor" if p <= 7 else "experto")


def saltar_a_nivel(nivel):
    """El usuario ya sabe lo básico: marca como COMPLETADO todo lo que queda por debajo de 'nivel'
    (Principiante para Conocedor; Principiante y Conocedor para Experto), lo deja en D y devuelve los campos
    de progreso_usuarios que hay que guardar en Firebase."""
    campos = {}
    if nivel in ("conocedor", "experto"):                        # --- Principiante completo ---
        for i, niv in enumerate(D["niveles"]):                   # abecedario
            D["prog"][i] = len(niv)
            campos[f"abecedario_nivel_{i + 1}"] = len(niv)
        for m, c in CFG.items():                                 # palabras e identificar
            D[m]["prog"] = [1] * len(D[m]["lista"])
            campos.update({f"{c['campo']}{i + 1}": 1 for i in range(len(D[m]["lista"]))})
        for modo in MODOS_NUM:                                   # números
            for i in range(n_sub(modo)):
                D["num"][modo][i] = tope_sub(modo, i)
                campos[f"{CAMPO_NUM[modo]}{i + 1}"] = tope_sub(modo, i)
        D["examen"] = {"mejor": PREGUNTAS_EXAMEN, "hecho": True}
        D["num"]["examen"] = {"mejor": PREGUNTAS_EXAMEN_NUM, "hecho": True}
        D["general"] = {"mejor": PREGUNTAS_GENERAL, "hecho": True}
        campos.update(examen_final_mejor=PREGUNTAS_EXAMEN, examen_final_hecho=True, examen_final_aprobado=True,
                      num_examen_mejor=PREGUNTAS_EXAMEN_NUM, num_examen_hecho=True, num_examen_aprobado=True,
                      general_mejor=PREGUNTAS_GENERAL, general_hecho=True, general_aprobado=True)
    if nivel == "experto":                                       # --- Conocedor completo ---
        D["con"]["cat"] = [ETAPAS_CON] * len(CON_CATS)
        D["con"]["examen"] = {"mejor": PREGUNTAS_EXAMEN_CON, "hecho": True}
        campos.update({f"con_cat_{i + 1}": ETAPAS_CON for i in range(len(CON_CATS))})
        campos.update(con_examen_mejor=PREGUNTAS_EXAMEN_CON, con_examen_hecho=True, con_examen_aprobado=True)
    return campos


def general_libre():
    """El examen general se abre al terminar todo el contenido de Abecedario y de Números."""
    if NIVELES_ABIERTOS:
        return True
    abc = abc_completo() and serie_completa("pal") and serie_completa("ide")
    return abc and serie_libre_num(3)


def abrir_general():
    if not general_libre():
        aviso_corto("🔒 Termina Abecedario y Números para abrir el examen general")
        return
    transicion(iniciar_general)


# ---------------- Examen general ----------------
def armar_general():
    """20 preguntas: 10 del examen del abecedario y 10 del examen de números, mezcladas."""
    a, n = armar_examen(), armar_examen_num()
    qs = [dict(q, mundo="abc") for q in random.sample(a, min(GENERAL_ABC, len(a)))]
    qs += [dict(q, mundo="num") for q in random.sample(n, min(GENERAL_NUM, len(n)))]
    random.shuffle(qs)
    return qs


def iniciar_general():
    if not general_libre():
        return
    G.clear()
    G.update(k=0, pts=0, preg=armar_general(), resp=None, tema={}, guardado=False, txt="")
    examen_general_pregunta()


def volver_mapa():
    transicion(lambda: mapa_actual()())


def examen_general_pregunta():
    E["actual"] = examen_general_pregunta
    lim()
    W, H = dim()
    cx = W / 2
    k, preg, r = G["k"], G["preg"], G["resp"]
    n, q = len(preg), preg[G["k"]]
    abc = q["mundo"] == "abc"
    x = txt(45, 45, "✕", 20)
    clic(x, volver_mapa)
    barra_leccion((k + (1 if r else 0)) / n)
    cw = min(760, W - 80)
    tarjeta(cx, (66 + H - 30) / 2, cw, H - 96, opaca=True)
    txt(cx, 97, f"Pregunta {k + 1} de {n}   ·   {'Abecedario' if abc else 'Números'}", 13, COLOR_TEXTO_SECUNDARIO)
    if abc:
        dibujar_preg_abc(q, r, cx, cw, H, responder_general)
    else:
        dibujar_preg_num(q, r, cx, cw, H, G, responder_general, comprobar_general)
    if r:
        retroalimentacion(r[0], "¡Correcto!" if r[0] else (fallo_abc(q) if abc else fallo_num(q)),
                          "Ver resultado" if k == n - 1 else "Continuar", siguiente_general)
    fin()


def anotar_general(ok, eleccion):
    q = G["preg"][G["k"]]
    G["resp"] = (ok, eleccion)
    G["pts"] += 1 if ok else 0
    tm = G["tema"].setdefault("Abecedario" if q["mundo"] == "abc" else "Números", [0, 0])
    tm[0] += 1 if ok else 0
    tm[1] += 1
    examen_general_pregunta()


def responder_general(j):
    if not G["resp"]:
        anotar_general(j == G["preg"][G["k"]]["c"], j)


def comprobar_general():
    if G["resp"]:
        return
    t = G["ent"].get().strip()
    G["txt"] = t
    if t:
        anotar_general(int(t) == G["preg"][G["k"]]["d"], t)
    else:
        aviso_corto(AVISO_ESCRIBE)


def siguiente_general():
    G["k"] += 1
    G.update(resp=None, txt="")
    if G["k"] < len(G["preg"]):
        nueva(examen_general_pregunta)
    else:
        transicion(general_resultado)


def general_resultado():
    E["actual"] = general_resultado
    lim()
    W, H = dim()
    cx, cy = W / 2, H / 2
    n, pts = len(G["preg"]), G["pts"]
    if not G.get("guardado"):                               # se guarda una sola vez por intento
        G["guardado"] = True
        mejor = max(pts, D["general"]["mejor"])
        D["general"] = {"mejor": mejor, "hecho": True}
        guardar_perfil(general_mejor=mejor, general_hecho=True, general_aprobado=mejor >= minimo(n))
    mejor = D["general"]["mejor"]
    umbral = math.ceil(UMBRAL_MEDIO * n / PREGUNTAS_EXAMEN)
    nivel = "perfecto" if pts >= minimo(n) else ("medio" if pts >= umbral else "malo")
    emoji = {"perfecto": "🏆", "medio": "👍", "malo": "📚"}[nivel]
    tarjeta(cx, cy, 640, 460, opaca=True)
    txt(cx, cy - 170, emoji, 54, fam="Segoe UI Emoji")
    txt(cx, cy - 100, f"{pts} de {n} aciertos", 26, COLOR_TEXTO_TITULO)
    txt(cx, cy - 35, MSG_EXAMEN[nivel], 14, COLOR_TEXTO_TITULO, width=520, justify="center")
    partes = [f"{nom} {a}/{b}" for nom, (a, b) in G["tema"].items()]
    txt(cx, cy + 50, "   ·   ".join(partes), 10, COLOR_TEXTO_SECUNDARIO)
    if mejor > pts:
        txt(cx, cy + 76, f"Tu mejor puntaje: {mejor}/{n}", 10, COLOR_TEXTO_SECUNDARIO)
    yb = cy + 150
    if nivel == "perfecto":
        btn("Continuar", lambda: transicion(seleccion_nivel), cx, yb, ancho=240, pulso=True)
    else:
        if nivel == "medio":
            btn("Volver al mapa", volver_mapa, cx - 135, yb, ancho=240, secundario=True)
        else:
            btn("Repasar lecciones", lambda: transicion(lambda: (M.update(sec=0, construir=True), mapa_actual()())),
                cx - 135, yb, ancho=240, secundario=True)
        btn("Intentar de nuevo", lambda: transicion(iniciar_general), cx + 135, yb, ancho=240, pulso=True)
    fin()
    if nivel == "perfecto":
        confeti()
        if not G.get("aviso"):
            tok = E["tok"]

            def mostrar():
                if tok == E["tok"] and not G.get("aviso"):
                    G["aviso"] = True
                    aviso_desbloqueo([("📘 Ir a Conocedor", lambda: transicion(lambda: (M.update(construir=True),
                                                                                       mapa_con()))),
                                      ("Seguir aquí", None)], mensaje="Has desbloqueado el nivel Conocedor.")
            ventana.after(1100, mostrar)


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .datos import guardar_perfil
from .animaciones import aviso_desbloqueo, confeti, nueva, retroalimentacion, transicion
from .navegacion import abc_completo, serie_completa
from .numeros import armar_examen_num, dibujar_preg_num, fallo_num, mapa_actual, n_sub, serie_libre_num, tope_sub
from .abecedario import armar_examen, dibujar_preg_abc, fallo_abc
from .conocedor import con_perfecto, mapa_con
from .pantallas_inicio import seleccion_nivel

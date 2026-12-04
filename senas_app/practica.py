# -*- coding: utf-8 -*-
"""«¡Vamos a Practicar!»: diccionario de señas por categorías y práctica con la cámara (MediaPipe).

1) Diccionario: todas las señas que ya están en Firebase, en desplegables por categoría
   (Abecedario, Números, Saludos, Despedidas, Cortesía, Familia, Cosas del hogar, Colores, Comida, Días y Tiempo).
2) Práctica: pantalla dividida. Izquierda: la seña (GIF o imagen) y el porcentaje de precisión. Derecha: tu cámara con
   los puntos de MediaPipe. El porcentaje sube o baja según qué tan parecida sea tu seña a la de la app.

MediaPipe NO corre dentro de la app: se lanza el proceso practica_camara.py con el Python de «venv_camara» (MediaPipe y
Firebase necesitan versiones distintas de protobuf). Ver instalar_camara.bat. El cálculo del porcentaje está en
practica_puntaje.py (carpeta del proyecto).
"""
import atexit
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
from PIL import Image, ImageTk
from .config import (
    AQUI, COLOR_BARRA, COLOR_BARRA_FONDO, COLOR_CREMA, COLOR_FONDO, COLOR_TARJETA_SOLIDA, COLOR_TEXTO_CLARO, COLOR_TEXTO_OSCURO,
    COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_TITULO, CON_CATS, D, E, FUENTE_FAMILIA, GRIS, IMGS, M, NUM_PALABRA, P_AZUL_2,
    P_BARRA, P_BLANCO, P_CELESTE, P_CELESTE_CLARO, P_PETROLEO, ROJO, USUARIO, VERDE, VOCAB, norm,
)
from .base import Animada, FONDO, aviso_corto, btn, clic, dim, fin, lienzo, lim, pildora, rr, sena, tarjeta, txt, ventana

# ---------------- Ajustes ----------------
PRACTICA_REQUIERE_AVANZADO = False     # True: «¡Vamos a Practicar!» se abre al terminar el nivel Avanzado
CAMARA_INDICE = 0                      # 0 = la cámara principal; prueba con 1 si se abre otra
UMBRAL_LOGRO = 75                      # % a partir del cual la seña se considera bien hecha
MAX_CUADROS_REF = 40                   # fotogramas de la seña que se mandan a analizar
ICONOS = {"Abecedario": "🔤", "Números": "🔢", "Saludos": "👋", "Despedidas": "🚶", "Cortesía": "🙏", "Familia": "👪",
          "Cosas del hogar": "🏠", "Colores": "🎨", "Comida": "🍎", "Días": "📅", "Tiempo": "⏰"}

# ---------------- Medidas del diccionario ----------------
TW, TH, GAP = 116, 132, 10             # tarjeta de cada seña
HC = 54                                # alto del encabezado de cada categoría
ARRIBA_TOPE = 132                      # el contenido se desliza entre esta altura…
ABAJO_TOPE = 84                        # …y este margen inferior

PR = {"abiertas": set(), "scroll": 0.0, "mini": {}, "pend": {}, "proc": None, "dir": None, "nuevo": None,
      "estado": "", "ref": None, "error": None, "vivo": 0.0, "vigilando": False, "lock": threading.Lock()}


def practica_libre():
    """¿Está abierta la sección de práctica? (por defecto sí; con PRACTICA_REQUIERE_AVANZADO, al terminar Avanzado)."""
    if not PRACTICA_REQUIERE_AVANZADO:
        return True
    from .islas import avanzado_completo
    return avanzado_completo()


# ---------------- Qué señas hay ----------------
def _es_pendiente(p, img):
    """¿Es la imagen provisional («seña pendiente») que la app pone cuando una palabra aún no está en Firebase?"""
    if isinstance(img, Animada) or not isinstance(img, Image.Image) or img.size != (300, 300):
        return False
    if p not in PR["pend"]:
        try:
            from .conocedor import imagen_pendiente_con
            PR["pend"][p] = img.tobytes() == imagen_pendiente_con(p).tobytes()
        except Exception:
            PR["pend"][p] = False
    return PR["pend"][p]


def categorias():
    """[{nombre, icono, senas: [{clave, nombre, sub}]}] solo con las señas que ya están cargadas desde Firebase."""
    cats = []
    letras = [{"clave": l, "nombre": l, "sub": ""} for l, _ in D.get("senas", []) if l in IMGS]
    cats.append({"nombre": "Abecedario", "icono": ICONOS["Abecedario"], "senas": letras})
    urls = D["num"].get("urls", {})
    nums = [{"clave": f"#{v}", "nombre": str(v), "sub": NUM_PALABRA.get(v, "")} for v in VOCAB
            if v in urls and f"#{v}" in IMGS]
    cats.append({"nombre": "Números", "icono": ICONOS["Números"], "senas": nums})
    for c in CON_CATS:
        ss = []
        for p in c["palabras"]:
            k = f"w:{p}"
            if k in IMGS and not _es_pendiente(p, IMGS[k]):
                ss.append({"clave": k, "nombre": p.capitalize(), "sub": ""})
        cats.append({"nombre": c["nombre"], "icono": ICONOS.get(c["nombre"], "✋"), "senas": ss})
    return cats


def cuadros_pil(img):
    """Seña (imagen fija o animada) -> lista de (imagen PIL RGB sobre fondo blanco, segundos que dura)."""
    frames, dur = (img.frames, img.dur) if isinstance(img, Animada) else ([img], [0.0])
    sal = []
    for f, d in zip(frames, dur):
        f = f.convert("RGBA")
        fondo = Image.new("RGBA", f.size, (255, 255, 255, 255))
        fondo.alpha_composite(f)
        sal.append((fondo.convert("RGB"), d))
    return sal


def _cuadro_miniatura(img):
    """Imagen para la miniatura. En un GIF el primer cuadro suele ser la persona en reposo: se toma el cuadro que más
    se aleja de ese reposo (donde está haciendo la seña)."""
    if not isinstance(img, Animada) or len(img.frames) < 3:
        return cuadros_pil(img)[0][0]
    from PIL import ImageChops, ImageStat
    chicos = [f.convert("L").resize((48, 48)) for f in img.frames]
    k = max(range(len(chicos)), key=lambda i: ImageStat.Stat(ImageChops.difference(chicos[0], chicos[i])).mean[0])
    f = img.frames[k].convert("RGBA")
    fondo = Image.new("RGBA", f.size, (255, 255, 255, 255))
    fondo.alpha_composite(f)
    return fondo.convert("RGB")


def _miniatura(clave, lado):
    k = (clave, lado)
    if k not in PR["mini"]:
        img = IMGS.get(clave)
        if img is None:
            return None
        try:
            primero = _cuadro_miniatura(img)
            primero.thumbnail((lado, lado))
            PR["mini"][k] = ImageTk.PhotoImage(primero)
        except Exception as e:
            print(f"No se pudo hacer la miniatura de {clave}: {e}")
            return None
    return PR["mini"][k]


# ---------------- Pantalla 1: diccionario ----------------
def _distribucion(cats, W):
    """Posiciones (relativas al inicio del contenido) de cada encabezado y su panel de señas."""
    wc = int(min(W - 120, 960))
    cols = max(1, int((wc - 24 + GAP) // (TW + GAP)))
    y, pos = 0, []
    for i, c in enumerate(cats):
        d = {"i": i, "y": y, "panel": None}
        y += HC + 10
        if i in PR["abiertas"] and c["senas"]:
            filas = -(-len(c["senas"]) // cols)
            alto = filas * (TH + GAP) + GAP
            d["panel"] = (y, alto)
            y += alto + 10
        pos.append(d)
    return wc, cols, pos, y


def _limite_scroll(total, H):
    return max(0.0, total + 14 - (H - ABAJO_TOPE - ARRIBA_TOPE))


def _alternar(i, vacia):
    if vacia:
        aviso_corto("Aún no hay señas de esta categoría en Firebase", 620)
        return
    if i in PR["abiertas"]:
        PR["abiertas"].discard(i)
    else:
        PR["abiertas"].add(i)
        PR["ir_a"] = i
    practica_diccionario(True)


def practica_diccionario(conservar=False):
    """Diccionario de señas por categorías (desplegables) para elegir cuál practicar."""
    E["actual"] = lambda: practica_diccionario(True)
    lim()
    PR["tok_dic"] = E["tok"]                                                # (la rueda solo actúa en esta pantalla)
    M["nivel_sel"] = "practica"
    M.pop("construir", None)
    if not conservar:
        PR["scroll"] = 0.0
    W, H = dim()
    cx = W / 2
    cats = categorias()
    wc, cols, pos, total = _distribucion(cats, W)
    x0 = cx - wc / 2
    if "ir_a" in PR:                                                        # al abrir una categoría, se sube hasta ella
        PR["scroll"] = pos[PR.pop("ir_a")]["y"]
    PR["scroll"] = max(0.0, min(PR["scroll"], _limite_scroll(total, H)))
    base = ARRIBA_TOPE + 12 - PR["scroll"]

    # ---- contenido que se desliza ----
    for d in pos:
        c = cats[d["i"]]
        y, n = base + d["y"], len(c["senas"])
        abierta = d["panel"] is not None
        tg_c = f"pcat_{d['i']}"
        tg = ("pantalla", "scroll", tg_c)
        rr(x0, y, x0 + wc, y + HC, 22, fill=COLOR_TARJETA_SOLIDA if n else GRIS,
           outline=P_CELESTE_CLARO if abierta else P_CELESTE, width=3 if abierta else 2, tags=tg)
        lienzo.create_text(x0 + 38, y + HC / 2, text=c["icono"], font=("Segoe UI Emoji", 17), tags=tg)
        lienzo.create_text(x0 + 70, y + HC / 2, text=c["nombre"], anchor="w", fill=COLOR_TEXTO_TITULO,
                           font=(FUENTE_FAMILIA, 14, "bold"), tags=tg)
        lienzo.create_text(x0 + wc - 64, y + HC / 2, text=("1 seña" if n == 1 else f"{n} señas") if n else "Sin señas aún",
                           anchor="e", fill=COLOR_CREMA, font=(FUENTE_FAMILIA, 11, "bold"), tags=tg)
        lienzo.create_text(x0 + wc - 34, y + HC / 2, text="▼" if abierta else "▶", fill=COLOR_TEXTO_TITULO,
                           font=(FUENTE_FAMILIA, 12, "bold"), tags=tg)
        clic(tg_c, lambda i=d["i"], v=not n: _alternar(i, v))
        if abierta:
            py, ph = d["panel"]
            rr(x0, base + py, x0 + wc, base + py + ph, 22, fill=P_PETROLEO, outline=P_CELESTE, width=2,
               tags=("pantalla", "scroll"))
            ancho_fila = cols * TW + (cols - 1) * GAP
            for k, s in enumerate(c["senas"]):
                fx = cx - ancho_fila / 2 + (k % cols) * (TW + GAP)
                fy = base + py + GAP + (k // cols) * (TH + GAP)
                tg_t = f"psena_{d['i']}_{k}"
                tt = ("pantalla", "scroll", tg_t)
                rr(fx, fy, fx + TW, fy + TH, 14, fill=P_BLANCO, outline=P_CELESTE, width=2, tags=tt)
                ph_img = _miniatura(s["clave"], 78)
                if ph_img is not None:
                    lienzo.create_image(fx + TW / 2, fy + 46, image=ph_img, tags=tt)
                if s["sub"]:
                    lienzo.create_text(fx + TW / 2, fy + TH - 36, text=s["nombre"], fill=COLOR_TEXTO_OSCURO,
                                       font=(FUENTE_FAMILIA, 13, "bold"), tags=tt)
                    lienzo.create_text(fx + TW / 2, fy + TH - 15, text=s["sub"], fill=P_BARRA, width=TW - 8,
                                       justify="center", font=(FUENTE_FAMILIA, 8, "bold"), tags=tt)
                else:
                    lienzo.create_text(fx + TW / 2, fy + TH - 25, text=s["nombre"], fill=COLOR_TEXTO_OSCURO, width=TW - 8,
                                       justify="center", font=(FUENTE_FAMILIA, 10, "bold"), tags=tt)
                clic(tg_t, lambda s=s, c=c: transicion(lambda: practica_sena(s["clave"], s["nombre"], c["nombre"])))

    # ---- bandas fijas (tapan lo que se desliza por arriba y por abajo, con el mismo degradado del fondo) ----
    fondo = FONDO.get("img")
    for caja in ((0, 0, W, ARRIBA_TOPE), (0, H - ABAJO_TOPE, W, H)):
        if fondo is not None and fondo.size == (W, H):
            ph_b = ImageTk.PhotoImage(fondo.crop(caja))
            E["refs"].append(ph_b)
            lienzo.create_image(caja[0], caja[1], anchor="nw", image=ph_b, tags=("pantalla", "banda"))
        else:                                                               # sin degradado a mano: color liso del fondo
            lienzo.create_rectangle(*caja, fill=COLOR_FONDO, outline="", tags=("pantalla", "banda"))

    # ---- encabezado y botones (siempre visibles) ----
    txt(cx, 62, "¡Vamos a Practicar!", 34, sombra=True)
    txt(cx, 104, "Elige la seña que quieras practicar", 14, COLOR_CREMA)
    pildora(55, 34, USUARIO, 190)
    from .avatares import AV_IMGS, avatar_seleccion, foto_avatar
    if D["avatar"] in AV_IMGS:
        lienzo.create_image(52, 34, image=foto_avatar(D["avatar"], 56), tags=("pantalla", "miav"))
        lienzo.create_oval(24, 6, 80, 62, outline="white", width=3, tags=("pantalla", "miav"))
        clic("miav", lambda: transicion(lambda: avatar_seleccion(practica_diccionario)))
    btn("Volver", lambda: transicion(seleccion_nivel), 95, H - 42, ancho=130, alto=36, secundario=True, pulso=False)
    fin()


def _rueda(e):
    """Rueda del ratón en el diccionario: desliza el contenido."""
    if PR.get("tok_dic") != E["tok"]:
        return
    W, H = dim()
    cats = categorias()
    _, _, _, total = _distribucion(cats, W)
    nuevo = max(0.0, min(PR["scroll"] - e.delta * 0.5, _limite_scroll(total, H)))
    if nuevo != PR["scroll"]:
        lienzo.move("scroll", 0, PR["scroll"] - nuevo)
        PR["scroll"] = nuevo


lienzo.bind("<MouseWheel>", _rueda, add="+")


# ---------------- Proceso de la cámara ----------------
def ruta_python_camara():
    """Python que tiene MediaPipe: LSM_CAMARA_PYTHON, camara_python.txt o venv_camara de esta carpeta."""
    cand = [os.environ.get("LSM_CAMARA_PYTHON")]
    try:
        with open(os.path.join(AQUI, "camara_python.txt"), encoding="utf-8") as f:
            cand.append(f.readline().strip().strip('"'))
    except OSError:
        pass
    cand += [os.path.join(AQUI, "venv_camara", "Scripts", "python.exe"), os.path.join(AQUI, "venv_camara", "bin", "python")]
    return next((c for c in cand if c and os.path.isfile(c)), None)


def _guardar_referencia(clave):
    """Escribe la seña (cuadros PNG + meta.json) en una carpeta temporal para que el proceso de la cámara la analice."""
    carpeta = tempfile.mkdtemp(prefix="lsm_ref_")
    cuadros = cuadros_pil(IMGS[clave])
    n = len(cuadros)
    if n > MAX_CUADROS_REF:                                            # se queda con MAX_CUADROS_REF repartidos
        grupos = [range(g * n // MAX_CUADROS_REF, (g + 1) * n // MAX_CUADROS_REF) for g in range(MAX_CUADROS_REF)]
        cuadros = [(cuadros[r[0]][0], sum(cuadros[i][1] for i in r)) for r in grupos if len(r)]
    dur = []
    for i, (im, d) in enumerate(cuadros):
        if max(im.size) > 640:
            im.thumbnail((640, 640))
        im.save(os.path.join(carpeta, f"{i:04d}.png"))
        dur.append(float(d) or 0.1)
    with open(os.path.join(carpeta, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({"dur": dur}, f)
    return carpeta


def _exacto(f, n):
    datos = b""
    while len(datos) < n:
        t = f.read(n - len(datos))
        if not t:
            return None
        datos += t
    return datos


def _leer_paquetes(proc):
    """Hilo que lee lo que manda la cámara: guarda el último cuadro y los avisos."""
    try:
        while True:
            cab = _exacto(proc.stdout, 8)
            if cab is None:
                break
            lj, lg = struct.unpack(">II", cab)
            if lj > 1_000_000 or lg > 20_000_000:
                break
            meta = json.loads(_exacto(proc.stdout, lj).decode("utf-8"))
            jpg = _exacto(proc.stdout, lg) if lg else b""
            with PR["lock"]:
                if PR["proc"] is not proc:
                    return
                t = meta.get("t")
                if t == "frame":
                    PR["nuevo"] = (meta, jpg)
                elif t == "estado":
                    PR["estado"] = meta.get("msg", "")
                elif t == "ref":
                    PR["ref"] = meta
                elif t == "error":
                    PR["error"] = meta.get("msg", "Error en la cámara")
    except Exception as e:
        print(f"Se cortó la comunicación con la cámara: {e}")
    with PR["lock"]:
        if PR["proc"] is proc and not PR["error"]:
            PR["error"] = "La cámara se cerró. Revisa el archivo practica_camara.log"


def lanzar_camara(clave):
    """Arranca el proceso de la cámara para practicar la seña 'clave' (si ya hay uno de esta seña, lo deja)."""
    if PR["proc"] is not None and PR.get("clave") == clave and PR["proc"].poll() is None and not PR["error"]:
        return
    detener_camara()
    PR.update(nuevo=None, estado="Preparando la cámara…", ref=None, error=None, clave=clave, vivo=time.monotonic())
    py = ruta_python_camara()
    script = os.path.join(AQUI, "practica_camara.py")
    if py is None or not os.path.isfile(script):
        PR["error"] = ("Falta instalar la cámara.\nEjecuta instalar_camara.bat (está en la carpeta de la app) "
                       "y vuelve a entrar.") if py is None else "No encuentro practica_camara.py en la carpeta de la app."
        return
    try:
        carpeta = _guardar_referencia(clave)
        log = open(os.path.join(AQUI, "practica_camara.log"), "ab")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        orden = [py, script, "--camara", str(CAMARA_INDICE), "--ref", carpeta,
                 "--refs", os.path.join(AQUI, "refs_practica"), "--clave", clave]
        if isinstance(IMGS.get(clave), Animada):
            orden.append("--dinamica")
        proc = subprocess.Popen(orden, cwd=AQUI,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, creationflags=flags)
    except Exception as e:
        PR["error"] = f"No se pudo iniciar la cámara: {e}"
        return
    PR["proc"], PR["dir"] = proc, carpeta
    threading.Thread(target=_leer_paquetes, args=(proc,), daemon=True).start()
    if not PR["vigilando"]:
        PR["vigilando"] = True
        ventana.after(700, _vigilar)


def enviar_orden(cmd):
    p = PR["proc"]
    if p is not None and p.poll() is None:
        try:
            p.stdin.write((json.dumps({"cmd": cmd}) + "\n").encode("utf-8"))
            p.stdin.flush()
        except Exception:
            pass


def detener_camara():
    p, carpeta = PR["proc"], PR["dir"]
    PR["proc"], PR["dir"], PR["nuevo"] = None, None, None
    if p is None:
        return

    def cerrar():
        try:
            p.stdin.write(b'{"cmd": "salir"}\n')
            p.stdin.flush()
        except Exception:
            pass
        try:
            p.wait(timeout=2)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
        if carpeta:
            shutil.rmtree(carpeta, ignore_errors=True)
    threading.Thread(target=cerrar, daemon=True).start()


def _vigilar():
    """Apaga la cámara cuando ya no se está en la pantalla de práctica (la pantalla marca PR['vivo'] en cada cuadro)."""
    if PR["proc"] is not None and time.monotonic() - PR["vivo"] > 1.5:
        detener_camara()
    if PR["proc"] is not None:
        ventana.after(700, _vigilar)
    else:
        PR["vigilando"] = False


atexit.register(detener_camara)


# ---------------- Pantalla 2: practicar una seña ----------------
def _mensaje(pct, manos, logro):
    if not manos:
        return "No veo tus manos. Ponte de frente, con buena luz y con los hombros dentro del cuadro."
    if logro:
        return "¡Muy bien! Así se hace esta seña."
    if pct >= UMBRAL_LOGRO:
        return "¡Casi lo tienes! Mantén la seña un momento."
    if pct >= 45:
        return "Vas bien. Fíjate en la forma de la mano y en el movimiento."
    if pct >= 15:
        return "Sigue intentando: observa la seña y compárala con tu mano."
    return "Haz la seña frente a la cámara, igual que en la imagen."


def practica_sena(clave, nombre, categoria):
    """Pantalla dividida: la seña y el porcentaje (izquierda) · la cámara con MediaPipe (derecha)."""
    E["actual"] = lambda: practica_sena(clave, nombre, categoria)
    lim()
    M["nivel_sel"] = "practica"
    W, H = dim()
    cx = W / 2
    txt(cx, 52, nombre, 30, sombra=True)
    txt(cx, 90, f"{categoria} · compara tu seña con la de la app", 12, COLOR_CREMA)
    btn("Diccionario", lambda: transicion(lambda: practica_diccionario(True)), W - 105, 38, ancho=170, alto=38,
        secundario=True, pulso=False)

    pw = int(min(620, (W - 100) / 2))
    ph = int(max(400, H - 150))
    py = 120 + ph / 2
    xl, xr = cx - 15 - pw / 2, cx + 15 + pw / 2
    tarjeta(xl, py, pw, ph, opaca=True)
    top = py - ph / 2

    # ---- izquierda: la seña y el porcentaje ----
    txt(xl, top + 28, "Así se hace", 12, COLOR_CREMA)
    lado = int(max(120, min(pw - 110, ph - 300, 340)))
    ys = top + 50 + lado / 2 + 12
    if clave in IMGS:
        sena(clave, xl, ys, lado)
    yi = ys + lado / 2 + 12                                                 # parte de abajo del marco de la seña
    txt(xl, yi + 24, "Precisión", 11, COLOR_TEXTO_SECUNDARIO)
    t_pct = txt(xl, yi + 64, "—", 36, COLOR_TEXTO_TITULO)
    bx1, bx2, yb = xl - pw / 2 + 44, xl + pw / 2 - 44, yi + 108
    lienzo.create_line(bx1, yb, bx2, yb, width=16, capstyle="round", fill=COLOR_BARRA_FONDO, tags="pantalla")
    barra = lienzo.create_line(bx1, yb, bx1 + 1, yb, width=16, capstyle="round", fill=COLOR_BARRA, tags="pantalla",
                               state="hidden")
    xm = bx1 + (bx2 - bx1) * UMBRAL_LOGRO / 100
    lienzo.create_line(xm, yb - 13, xm, yb + 13, width=2, fill=P_BLANCO, tags="pantalla")
    txt(xm, yb + 22, f"meta {UMBRAL_LOGRO}%", 8, COLOR_TEXTO_SECUNDARIO)
    t_msg = txt(xl, yb + 54, "", 10, COLOR_TEXTO_TITULO, width=pw - 70, justify="center")
    t_mej = txt(xl, top + ph - 24, "Mejor: 0%", 10, COLOR_CREMA)

    # ---- derecha: la cámara ----
    txt(xr, top + 28, "Tu cámara", 12, COLOR_CREMA)
    cw = int(min(pw - 60, (ph - 190) * 4 / 3))
    ch = int(cw * 3 / 4)
    yc = top + 52 + ch / 2 + 8
    rr(xr - cw / 2 - 4, yc - ch / 2 - 4, xr + cw / 2 + 4, yc + ch / 2 + 4, 16, fill="", outline=P_CELESTE_CLARO, width=3,
       tags="pantalla")                                                  # solo un borde fino: sin tarjeta detrás
    cam = lienzo.create_image(xr, yc, tags="pantalla")
    t_cam = txt(xr, yc, "Preparando la cámara…", 12, COLOR_TEXTO_OSCURO, width=cw - 40, justify="center")
    t_est = txt(xr, yc + ch / 2 + 36, "Colócate de frente: que se vean tus manos y tus hombros.", 10, COLOR_TEXTO_SECUNDARIO,
                width=pw - 60, justify="center")
    ui = {"pct": t_pct, "barra": barra, "bx1": bx1, "bx2": bx2, "yb": yb, "msg": t_msg, "mej": t_mej, "cam": cam,
          "t_cam": t_cam, "t_est": t_est, "cw": cw, "ch": ch, "ph": None, "disp": 0.0, "obj": None, "manos": False, "mejor": 0.0,
          "logro": False, "t_logro": 0.0, "xl": xl, "ys": ys, "hay_frame": False}
    btn("Reiniciar", lambda: _reiniciar(ui), xr - 95, top + ph - 30, ancho=170, alto=36, secundario=True, pulso=False)
    btn("Grabar mi seña", lambda: enviar_orden("grabar"), xr + 95, top + ph - 30, ancho=170, alto=36, secundario=True,
        pulso=False)
    lanzar_camara(clave)
    fin()
    _bucle(E["tok"], ui)


def _reiniciar(ui):
    enviar_orden("reiniciar")
    ui.update(disp=0.0, obj=0.0, mejor=0.0, logro=False, t_logro=0.0)


def _bucle(tok, ui):
    """Cada ~33 ms: pone el último cuadro de la cámara, suaviza el porcentaje y actualiza textos y barra."""
    if tok != E["tok"]:
        return
    ahora = time.monotonic()
    PR["vivo"] = ahora
    with PR["lock"]:
        paquete, PR["nuevo"] = PR["nuevo"], None
        error, estado, ref = PR["error"], PR["estado"], PR["ref"]
    if paquete is not None:
        meta, jpg = paquete
        try:
            im = Image.open(io.BytesIO(jpg)).convert("RGB").resize((ui["cw"], ui["ch"]), Image.BILINEAR)
            ui["ph"] = ImageTk.PhotoImage(im)
            lienzo.itemconfig(ui["cam"], image=ui["ph"])
            if not ui["hay_frame"]:
                ui["hay_frame"] = True
                lienzo.itemconfig(ui["t_cam"], text="")
        except Exception as e:
            print(f"Cuadro de cámara inválido: {e}")
        ui["manos"] = bool(meta.get("manos"))
        aviso = meta.get("aviso") or "Colócate de frente: que se vean tus manos y tus hombros."
        if aviso != ui.get("aviso"):
            ui["aviso"] = aviso
            lienzo.itemconfig(ui["t_est"], text=aviso)
        ui["obj"] = meta.get("pct")
    if error:
        lienzo.itemconfig(ui["t_cam"], text=error, fill=ROJO)
    elif not ui["hay_frame"]:
        lienzo.itemconfig(ui["t_cam"], text=estado or "Preparando la cámara…")
    sin_ref = ref is not None and not ref.get("ok")
    if sin_ref:
        lienzo.itemconfig(ui["pct"], text="—")
        lienzo.itemconfig(ui["msg"], text="No pude detectar las manos en el dibujo de esta seña. Pulsa «Grabar mi seña»: "
                                           "hazla bien una vez y quedará guardada como modelo.")
    elif ui["obj"] is None:
        lienzo.itemconfig(ui["pct"], text="—")
        lienzo.itemconfig(ui["msg"], text="Analizando la seña…" if ui["hay_frame"] or not error else "")
    else:
        ui["disp"] += (ui["obj"] - ui["disp"]) * 0.18                         # sube y baja con suavidad
        d = ui["disp"]
        ui["mejor"] = max(ui["mejor"], d)
        if d >= UMBRAL_LOGRO and ui["manos"]:
            if not ui["t_logro"]:
                ui["t_logro"] = ahora
            elif ahora - ui["t_logro"] > 0.8 and not ui["logro"]:
                ui["logro"] = True
                rafaga(ui["xl"], ui["ys"], 36)
        else:
            ui["t_logro"] = 0.0
            if d < 40:
                ui["logro"] = False
        buen = d >= UMBRAL_LOGRO
        lienzo.itemconfig(ui["pct"], text=f"{int(round(d))}%", fill=VERDE if buen else COLOR_TEXTO_TITULO)
        lienzo.itemconfig(ui["msg"], text=_mensaje(d, ui["manos"], ui["logro"]))
        lienzo.itemconfig(ui["mej"], text=f"Mejor: {int(round(ui['mejor']))}%")
        largo = (ui["bx2"] - ui["bx1"]) * max(0.0, min(100.0, d)) / 100
        lienzo.coords(ui["barra"], ui["bx1"], ui["yb"], ui["bx1"] + max(largo, 1), ui["yb"])
        lienzo.itemconfig(ui["barra"], fill=VERDE if buen else COLOR_BARRA, state="normal" if d >= 1 else "hidden")
    ventana.after(33, lambda: _bucle(tok, ui))


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .animaciones import rafaga, transicion
from .pantallas_inicio import seleccion_nivel

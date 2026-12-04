# -*- coding: utf-8 -*-
"""Proceso de la cámara para «¡Vamos a Practicar!»: abre la webcam, detecta manos y cuerpo con MediaPipe, calcula el
porcentaje de precisión contra la seña de referencia y se lo manda a la app (imagen + porcentaje).

NO se ejecuta a mano: la app lo lanza sola (senas_app/practica.py). Corre en un Python aparte (venv_camara) porque
MediaPipe y Firebase necesitan versiones distintas de protobuf y no pueden vivir en el mismo Python.

Prueba suelta (abre una ventana con la cámara y el porcentaje contra una carpeta de referencia):
    venv_camara\\Scripts\\python practica_camara.py --probar CARPETA_REF
Para ver los números reales y ajustar la exigencia:  set LSM_DEBUG=1   (se escriben en practica_camara.log)

Protocolo (binario, por stdout):  [4 bytes largo del JSON][4 bytes largo del JPEG][JSON][JPEG]
  {"t": "estado", "msg": ...}                         avisos (iniciando, analizando…)
  {"t": "ref", "ok": bool, "cuadros": n, "con_manos": k, "estatica": bool, "dos_manos": bool}
  {"t": "frame", "pct": float|None, "manos": bool}    un cuadro de la cámara (JPEG) y el porcentaje actual
  {"t": "error", "msg": ...}
Órdenes (stdin, una por línea, JSON):  {"cmd": "reiniciar"}  ·  {"cmd": "salir"}  (si se cierra stdin, también sale)
"""
import argparse
import json
import os
import queue
import struct
import sys
import threading
import time

# --- stdout es SOLO para el protocolo: cualquier print perdido (de una librería) se manda a stderr ---
_SALIDA = os.fdopen(os.dup(1), "wb", buffering=0)
os.dup2(2, 1)
try:
    import msvcrt
    msvcrt.setmode(_SALIDA.fileno(), os.O_BINARY)
except Exception:
    pass

import numpy as np  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import practica_puntaje as pp  # noqa: E402

DEPURAR = bool(os.environ.get("LSM_DEBUG"))
CONEXIONES_MANO = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12),
                   (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]
CUERPO = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
COLOR_MANO = {"R": (26, 130, 232), "L": (216, 195, 96)}        # naranja y celeste de la paleta de la app (BGR)


SILENCIO = False                                                 # True en --probar: no se escribe el protocolo


def enviar(meta, jpeg=b""):
    if SILENCIO:
        return
    cab = json.dumps(meta).encode("utf-8")
    try:
        _SALIDA.write(struct.pack(">II", len(cab), len(jpeg)) + cab + jpeg)
        _SALIDA.flush()
    except (BrokenPipeError, OSError):
        os._exit(0)                                              # la app se cerró


def log(*a):
    if DEPURAR:
        print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- órdenes desde la app
ORDENES = queue.Queue()


def _leer_ordenes():
    try:
        for linea in sys.stdin.buffer:
            try:
                ORDENES.put(json.loads(linea.decode("utf-8")))
            except Exception:
                pass
    except Exception:
        pass
    ORDENES.put({"cmd": "salir"})                               # stdin cerrado = la app ya no está


# ---------------------------------------------------------------- MediaPipe
class Extractor:
    """Manos (con etiqueta derecha / izquierda) y hombros de una imagen BGR."""

    def __init__(self, mp, estatico=False, complejidad=1, conf_manos=0.5):
        self.mp = mp
        self.holistic = mp.solutions.holistic.Holistic(
            static_image_mode=estatico, model_complexity=complejidad,
            min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.manos = mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=2, min_detection_confidence=conf_manos)

    @staticmethod
    def _px(lm, w, h):
        return np.array([[p.x * w, p.y * h, p.z * w] for p in lm.landmark], dtype=np.float64)

    def procesar(self, bgr, respaldo=True):
        import cv2
        h, w = bgr.shape[:2]
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        res = self.holistic.process(rgb)
        manos, hombros, cuerpo = [], None, None
        for et, lm in (("R", res.right_hand_landmarks), ("L", res.left_hand_landmarks)):
            if lm is not None:
                manos.append((et, self._px(lm, w, h)))
        if res.pose_landmarks:
            pose = self._px(res.pose_landmarks, w, h)
            vis = [p.visibility for p in res.pose_landmarks.landmark]
            cuerpo = (pose, vis)
            if vis[11] > 0.5 and vis[12] > 0.5:
                hombros = (pose[11, :2], pose[12, :2])
        if len(manos) < 2 and respaldo:                          # Holistic a veces pierde una mano: se completa con 'Hands'
            espejo = np.ascontiguousarray(rgb[:, ::-1])          # (con la imagen en espejo la etiqueta es la real)
            r = self.manos.process(espejo)
            if r.multi_hand_landmarks:
                margen = 0.12 * max(w, h)
                for lm, hd in zip(r.multi_hand_landmarks, r.multi_handedness):
                    pts = self._px(lm, w, h)
                    pts[:, 0] = w - pts[:, 0]                    # se deshace el espejo
                    if any(np.linalg.norm(pts[0, :2] - q[0, :2]) < margen for _, q in manos):
                        continue                                 # es la misma mano que Holistic ya encontró
                    if len(manos) < 2:
                        manos.append(("R" if hd.classification[0].label == "Right" else "L", pts))
        return manos, hombros, cuerpo

    def cerrar(self):
        for m in (self.holistic, self.manos):
            try:
                m.close()
            except Exception:
                pass


def dibujar(frame, manos, cuerpo):
    import cv2
    if cuerpo is not None:
        pose, vis = cuerpo
        for a, b in CUERPO:
            if vis[a] > 0.5 and vis[b] > 0.5:
                cv2.line(frame, tuple(pose[a, :2].astype(int)), tuple(pose[b, :2].astype(int)), (255, 255, 255), 2)
    for et, pts in manos:
        col = COLOR_MANO[et]
        xy = pts[:, :2].astype(int)
        for a, b in CONEXIONES_MANO:
            cv2.line(frame, tuple(xy[a]), tuple(xy[b]), col, 2)
        for x, y in xy:
            cv2.circle(frame, (int(x), int(y)), 3, (255, 255, 255), -1)


# ---------------------------------------------------------------- referencia
def leer_imagen(ruta):
    import cv2
    datos = np.fromfile(ruta, dtype=np.uint8)                    # (cv2.imread falla con rutas con acentos en Windows)
    return cv2.imdecode(datos, cv2.IMREAD_COLOR)


def variantes(img):
    """La imagen de la seña con distintos tratamientos (MediaPipe está hecho para fotos; los dibujos le cuestan)."""
    import cv2
    h, w = img.shape[:2]
    k = 640 / max(h, w)
    grande = cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_CUBIC)
    m = int(max(grande.shape[:2]) * 0.18)
    margen = cv2.copyMakeBorder(grande, m, m, m, m, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    yield grande
    yield margen
    gris = cv2.cvtColor(margen, cv2.COLOR_BGR2GRAY)
    suave = cv2.GaussianBlur(gris, (0, 0), 3)                       # los trazos finos se vuelven manchas, como una piel
    yield cv2.cvtColor(suave, cv2.COLOR_GRAY2BGR)
    relleno = cv2.erode(gris, np.ones((5, 5), np.uint8))            # trazos más gruesos
    yield cv2.cvtColor(cv2.GaussianBlur(relleno, (0, 0), 2), cv2.COLOR_GRAY2BGR)
    piel = np.full_like(margen, (150, 180, 225))                    # fondo color piel claro (BGR) con el dibujo encima
    yield np.where(gris[:, :, None] > 200, piel, margen).astype(np.uint8)


# ---------------------------------------------------------------- modelo propio (grabado por el usuario)
def ruta_propia(carpeta, clave):
    seguro = "".join(c if c.isalnum() else "_" for c in clave)
    return os.path.join(carpeta, seguro + ".npz")


def guardar_propia(ruta, cuadros, dur):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    np.savez(ruta, f=np.stack([c[0] for c in cuadros]), v=np.stack([c[1] for c in cuadros]),
             p=np.stack([c[2] for c in cuadros]), t=np.stack([c[3] for c in cuadros]), d=np.array(dur, dtype=np.float64))


def cargar_propia(ruta):
    z = np.load(ruta)
    cuadros = [(z["f"][i], z["v"][i], z["p"][i], z["t"][i]) for i in range(len(z["d"]))]
    return pp.Referencia(cuadros, [float(x) for x in z["d"]])


def armar_grabacion(muestras, dinamica):
    """muestras: [(tiempo, cuadro)] -> (cuadros, duraciones) del modelo, o None si casi no se vieron las manos."""
    buenas = [i for i, (_, c) in enumerate(muestras) if c[1].any()]
    if len(buenas) < 5:
        return None
    if dinamica:
        seg = muestras[buenas[0]:buenas[-1] + 1]
        dur = [max(0.02, seg[i + 1][0] - seg[i][0]) for i in range(len(seg) - 1)] + [0.05]
        return [c for _, c in seg], dur
    cuad = [muestras[i][1] for i in buenas]
    n = max(int(c[1].sum()) for c in cuad)
    cand = [c for c in cuad if int(c[1].sum()) == n]                # los cuadros con más manos visibles
    media = np.mean([c[0] * c[1][:, None, None] for c in cand], axis=0)
    mejor = min(cand, key=lambda c: float(np.abs(c[0] * c[1][:, None, None] - media).sum()))
    return [mejor], [0.1]


def cargar_referencia(carpeta, mp, complejidad):
    import cv2
    with open(os.path.join(carpeta, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    archivos = sorted(a for a in os.listdir(carpeta) if a.lower().endswith(".png"))
    estatica = len(archivos) == 1
    ext = Extractor(mp, estatico=estatica, complejidad=complejidad, conf_manos=0.25)
    cuadros = []
    try:
        for a in archivos:
            img = leer_imagen(os.path.join(carpeta, a))
            if img is None:
                continue
            manos, hombros = [], None
            for v in variantes(img):                              # dibujos a línea: se prueban varios tratamientos
                manos, hombros, _ = ext.procesar(v, respaldo=True)
                if manos:
                    break
            cuadros.append(pp.rasgos_cuadro(manos, hombros))
    finally:
        ext.cerrar()
    dur = list(meta.get("dur") or [0.1] * len(cuadros))[:len(cuadros)]
    return pp.Referencia(cuadros, dur) if cuadros else None


# ---------------------------------------------------------------- bucle principal
def abrir_camara(indice):
    import cv2
    cap = None
    if sys.platform.startswith("win"):
        cap = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
    if cap is None or not cap.isOpened():
        cap = cv2.VideoCapture(indice)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def principal():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camara", type=int, default=0)
    ap.add_argument("--ref", help="carpeta con la seña de referencia (meta.json + cuadros .png)")
    ap.add_argument("--probar", help="lo mismo que --ref pero muestra una ventana (para probar suelto)")
    ap.add_argument("--refs", help="carpeta donde se guardan las señas grabadas por el usuario")
    ap.add_argument("--clave", help="identificador de la seña (para su modelo grabado)")
    ap.add_argument("--dinamica", action="store_true", help="la seña tiene movimiento (GIF)")
    args = ap.parse_args()
    carpeta = args.ref or args.probar
    global SILENCIO
    SILENCIO = bool(args.probar)
    complejidad = int(os.environ.get("LSM_COMPLEJIDAD", "1"))

    try:
        import cv2
        import mediapipe as mp
        mp.solutions.holistic  # noqa: B018  (falla si es una versión sin 'solutions')
    except Exception as e:
        enviar({"t": "error", "msg": f"Falta instalar la cámara (cv2 / mediapipe 0.10.14): {e}"})
        return

    threading.Thread(target=_leer_ordenes, daemon=True).start()
    enviar({"t": "estado", "msg": "Abriendo la cámara…"})
    cap = abrir_camara(args.camara)
    if not cap.isOpened():
        enviar({"t": "error", "msg": "No se pudo abrir la cámara. ¿La está usando otra aplicación?"})
        return

    ev = None
    propia = ruta_propia(args.refs, args.clave) if args.refs and args.clave else None
    if propia and os.path.isfile(propia):
        try:
            r = cargar_propia(propia)
            if r.ok:
                ev = pp.Evaluador(r)
                enviar({"t": "ref", "ok": True, "propia": True})
                carpeta = None
        except Exception as e:
            log("no se pudo leer la seña grabada:", repr(e))
    if carpeta:
        enviar({"t": "estado", "msg": "Analizando la seña…"})
        try:
            ref = cargar_referencia(carpeta, mp, complejidad)
        except Exception as e:
            ref = None
            log("error en la referencia:", repr(e))
        if ref is not None and ref.ok:
            ev = pp.Evaluador(ref)
            enviar({"t": "ref", "ok": True, "cuadros": ref.total_cuadros, "con_manos": ref.cuadros_con_manos,
                    "estatica": ref.estatica, "dos_manos": ref.dos_manos})
        else:
            enviar({"t": "ref", "ok": False, "cuadros": getattr(ref, "total_cuadros", 0),
                    "con_manos": getattr(ref, "cuadros_con_manos", 0), "estatica": False, "dos_manos": False})
    enviar({"t": "estado", "msg": "Iniciando el detector de manos…"})

    ext = Extractor(mp, estatico=False, complejidad=complejidad)
    pct, ultimo_eval, ultimo_envio, ultimo_log = None, 0.0, 0.0, 0.0
    visibles = False
    fallos = 0
    grab, aviso, aviso_hasta = None, "", 0.0
    try:
        while True:
            while True:
                try:
                    o = ORDENES.get_nowait()
                except queue.Empty:
                    break
                if o.get("cmd") == "salir":
                    return
                if o.get("cmd") == "grabar":
                    t0 = time.monotonic() + 3.0
                    grab = {"ini": t0, "fin": t0 + (3.5 if args.dinamica else 2.0), "m": []}
                if o.get("cmd") == "reiniciar" and ev is not None:
                    ev.reiniciar()
                    pct = 0.0

            ok, frame = cap.read()
            if not ok or frame is None:
                fallos += 1
                if fallos > 60:
                    enviar({"t": "error", "msg": "Se perdió la señal de la cámara."})
                    return
                time.sleep(0.02)
                continue
            fallos = 0
            ahora = time.monotonic()
            manos, hombros, cuerpo = ext.procesar(frame, respaldo=True)
            cuadro = pp.rasgos_cuadro(manos, hombros)
            if grab is not None:
                if ahora < grab["ini"]:
                    aviso, aviso_hasta = f"Prepárate para hacer la seña… {int(grab['ini'] - ahora) + 1}", ahora + 0.5
                elif ahora < grab["fin"]:
                    grab["m"].append((ahora, cuadro))
                    aviso, aviso_hasta = "Grabando… mantén la seña", ahora + 0.5
                else:
                    res = armar_grabacion(grab["m"], args.dinamica)
                    grab = None
                    nueva = None
                    if res is not None and propia:
                        try:
                            guardar_propia(propia, *res)
                            nueva = pp.Referencia(*res)
                        except Exception as e:
                            log("no se pudo guardar la seña:", repr(e))
                    if nueva is not None and nueva.ok:
                        ev, pct = pp.Evaluador(nueva), 0.0
                        enviar({"t": "ref", "ok": True, "propia": True})
                        aviso, aviso_hasta = "¡Guardada! Ya puedes practicar con tu seña.", ahora + 3.5
                    else:
                        aviso, aviso_hasta = "No vi bien tus manos. Intenta de nuevo con más luz.", ahora + 3.5
            if ev is not None:
                ev.agregar(ahora, *cuadro)
                if ahora - ultimo_eval >= 0.2:                    # el cálculo se repite 5 veces por segundo
                    pct, visibles = ev.evaluar(ahora)
                    ultimo_eval = ahora
                    if DEPURAR and ahora - ultimo_log > 0.5:
                        ultimo_log = ahora
                        log(f"costo={ev.ultimo_costo} pct={pct:.1f} manos={len(manos)}")
            else:
                visibles = bool(manos)
            if ahora - ultimo_envio < 1 / 25:                    # máximo ~25 cuadros por segundo
                continue
            ultimo_envio = ahora
            dibujar(frame, manos, cuerpo)
            frame = cv2.flip(frame, 1)                            # espejo: como mirarse en un espejo
            ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 72])
            if ok:
                enviar({"t": "frame", "pct": pct if ev is not None else None, "manos": bool(visibles),
                        "aviso": aviso if ahora < aviso_hasta else ""}, jpg.tobytes())
                if args.probar:
                    cv2.putText(frame, "—" if pct is None else f"{pct:.0f}%", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.4,
                                (0, 255, 0), 3)
                    cv2.imshow("probar", frame)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        return
    finally:
        try:
            ext.cerrar()
            cap.release()
        except Exception:
            pass


if __name__ == "__main__":
    codigo = 0
    try:
        principal()
    except Exception as e:                                       # cualquier fallo se le avisa a la app
        enviar({"t": "error", "msg": f"Error en la cámara: {e}"})
        import traceback
        traceback.print_exc()
        codigo = 1
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(codigo)                                             # sale ya (el hilo que lee stdin no deja cerrar bien)

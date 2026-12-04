# -*- coding: utf-8 -*-
"""Porcentaje de precisión al practicar una seña (solo usa numpy: no depende de MediaPipe ni de Tkinter).

Idea: de la seña de referencia (el GIF o la imagen de la app) se sacan los puntos de la mano; en vivo se hace lo mismo
con la cámara y se comparan:
  - FORMA de la mano: los 21 puntos, relativos a la muñeca y a su tamaño (no importa qué tan lejos o grande se vea).
  - POSICIÓN de la mano respecto a los hombros (solo en señas con movimiento).
  - Señas con movimiento: se alinean en el tiempo con DTW (da igual si las haces un poco más rápido o más lento).
  - Señas fijas (una imagen, como las letras): se compara la forma de la mano en los últimos instantes.
Es tolerante a personas zurdas: también se prueba la seña "en espejo" y se queda con la mejor.

Los números de abajo se pueden ajustar: C_BUENO y C_MALO deciden qué tan exigente es el porcentaje.
"""
from collections import deque

import numpy as np

FPS = 15.0            # velocidad a la que se comparan los movimientos (cuadros por segundo)
C_BUENO = 0.14        # costo (distancia media entre las manos) a partir del cual se da 100 %   <- más bajo = más exigente
C_MALO = 0.36         # costo a partir del cual se da 0 %
CURVA = 1.5           # >1 castiga más los errores medianos (con 1.0 el porcentaje es una recta)
MISS = 0.62           # costo cuando falta una mano que la seña necesita
EXTRA = 0.15          # costo por una mano de más
PESO_POS = 0.15       # cuánto pesa DÓNDE está la mano (solo en señas con movimiento)
PASO = 0.03           # castigo por «estirar» el tiempo (evita que movimientos distintos se alineen a la fuerza)
PESO_Z = 0.5          # la profundidad (z) de MediaPipe es menos fiable: pesa la mitad
VENTANA_MIN, VENTANA_MAX = 1.5, 5.0     # segundos de cámara que se comparan con la seña


# ---------------------------------------------------------------- rasgos de un cuadro
def forma_mano(pts):
    """pts: 21 puntos (x, y, z) en píxeles -> forma normalizada: relativa a la muñeca y al tamaño de la mano."""
    p = np.asarray(pts, dtype=np.float64).reshape(21, 3)
    rel = p - p[0]
    escala = np.linalg.norm(rel[9])                       # muñeca -> base del dedo medio
    if escala < 1e-6:
        escala = max(float(np.linalg.norm(rel, axis=1).max()), 1e-6)
    rel = rel / escala
    rel[:, 2] *= PESO_Z
    return rel.astype(np.float32)


def rasgos_cuadro(manos, hombros=None):
    """Convierte lo detectado en un cuadro en arreglos listos para comparar.

    manos:   lista de hasta 2 tuplas ("R" | "L", puntos 21x3 en píxeles).
    hombros: ((x, y), (x, y)) de los dos hombros en píxeles, o None si no se ven.
    Devuelve (forma (2,21,3), válida (2,), posición (2,2), tiene_posición (2,)).  Ranura 0 = derecha, 1 = izquierda."""
    forma = np.zeros((2, 21, 3), np.float32)
    valida = np.zeros(2, bool)
    pos = np.zeros((2, 2), np.float32)
    tiene = np.zeros(2, bool)
    centro = ancho = None
    if hombros is not None:
        a, b = np.asarray(hombros[0], float)[:2], np.asarray(hombros[1], float)[:2]
        ancho = float(np.linalg.norm(a - b))
        centro = (a + b) / 2
        if ancho < 1e-6:
            centro = None
    for etiqueta, pts in manos[:2]:
        s = 0 if etiqueta == "R" else 1
        if valida[s]:
            s = 1 - s                                      # dos manos con la misma etiqueta: la otra ranura
        if valida[s]:
            continue
        p = np.asarray(pts, dtype=np.float64).reshape(21, 3)
        forma[s] = forma_mano(p)
        valida[s] = True
        if centro is not None:
            pos[s] = (p[0, :2] - centro) / ancho
            tiene[s] = True
    return forma, valida, pos, tiene


# ---------------------------------------------------------------- costos entre cuadros
def _dist(a, b):
    return np.linalg.norm(a - b, axis=-1).mean(axis=-1)


def _espejo(x):
    """Voltea en horizontal (x -> -x) formas (…,21,3) o posiciones (…,2)."""
    y = np.array(x, copy=True)
    y[..., 0] *= -1
    return y


def _costos_una(ref_f, ref_p, ref_tp, f, v, p, tp):
    """Seña de UNA mano. ref_*: (n,…) de la mano principal. f,v,p,tp: cuadros en vivo con 2 ranuras (m,2,…).
    Se prueba cada mano que se vea, tal cual y en espejo (zurdos), y se queda con la mejor. -> (n, m)"""
    f4 = np.concatenate([f, _espejo(f)], axis=1)                 # (m,4,21,3)
    v4 = np.concatenate([v, v], axis=1)
    p4 = np.concatenate([p, _espejo(p)], axis=1)
    tp4 = np.concatenate([tp, tp], axis=1)
    d = _dist(ref_f[:, None, None], f4[None])                    # (n,m,4)
    if PESO_POS and ref_tp.any():
        dp = np.minimum(np.linalg.norm(ref_p[:, None, None] - p4[None], axis=-1), 1.0)
        ok = ref_tp[:, None, None] & tp4[None]
        d = d + PESO_POS * np.where(ok, dp, 0.0)
    d = np.where(v4[None], d, MISS)
    return d.min(axis=2)


def _costos_dos(ref_f, ref_v, ref_p, ref_tp, f, v, p, tp):
    """Seña de DOS manos. ref_*: (n,2,…). Se compara ranura por ranura (derecha con derecha). -> (n, m)"""
    d = _dist(ref_f[:, None], f[None])                           # (n,m,2)
    if PESO_POS and ref_tp.any():
        dp = np.minimum(np.linalg.norm(ref_p[:, None] - p[None], axis=-1), 1.0)
        ok = ref_tp[:, None] & tp[None]
        d = d + PESO_POS * np.where(ok, dp, 0.0)
    rv, lv = ref_v[:, None, :], v[None, :, :]
    c = np.where(rv & lv, d, np.where(rv & ~lv, MISS, np.where(~rv & lv, EXTRA, 0.0)))
    return c.sum(axis=-1) / np.maximum(1, ref_v.sum(axis=-1))[:, None]


def _dtw_final(C):
    """DTW con inicio libre: la seña (n cuadros) se alinea con un tramo de la cámara (m cuadros) que puede empezar en
    cualquier parte pero termina al final (lo que acabas de hacer). Devuelve el costo medio por paso del camino."""
    n, m = C.shape
    if n == 1:
        return float(np.sort(C[0, -8:])[:3].mean())
    INF = 1e18
    D = [[INF] * m for _ in range(n)]
    Lg = [[1] * m for _ in range(n)]
    for j in range(m):
        D[0][j] = float(C[0, j])
    for i in range(1, n):
        Di, Dp, Li, Lp = D[i], D[i - 1], Lg[i], Lg[i - 1]
        Ci = C[i]
        for j in range(m):
            mejor, largo = Dp[j] + PASO, Lp[j]                                 # vertical
            if j > 0:
                if Dp[j - 1] < mejor:
                    mejor, largo = Dp[j - 1], Lp[j - 1]                       # diagonal
                if Di[j - 1] + PASO < mejor:
                    mejor, largo = Di[j - 1] + PASO, Li[j - 1]                # horizontal
            if mejor < INF:
                Di[j] = mejor + float(Ci[j])
                Li[j] = largo + 1
    cola = max(2, m // 4)
    return min(D[n - 1][j] / Lg[n - 1][j] for j in range(m - cola, m))


def a_porcentaje(costo):
    t = (C_MALO - costo) / (C_MALO - C_BUENO)
    return float(100.0 * min(1.0, max(0.0, t)) ** CURVA)


# ---------------------------------------------------------------- referencia (la seña de la app)
class Referencia:
    """La seña de la app ya convertida en rasgos. Se construye con los cuadros del GIF / imagen."""

    def __init__(self, cuadros, duraciones):
        """cuadros: lista de tuplas (forma, válida, pos, tiene_pos) de rasgos_cuadro; duraciones: segundos de cada una."""
        self.ok = False
        self.estatica = len(cuadros) == 1
        con_manos = [i for i, c in enumerate(cuadros) if c[1].any()]
        self.cuadros_con_manos = len(con_manos)
        self.total_cuadros = len(cuadros)
        if not con_manos:
            return
        a, b = con_manos[0], con_manos[-1] + 1                  # se recorta el inicio y el final sin manos
        cuadros, dur = cuadros[a:b], list(duraciones[a:b])
        forma = np.stack([c[0] for c in cuadros])
        valida = np.stack([c[1] for c in cuadros])
        pos = np.stack([c[2] for c in cuadros])
        tiene = np.stack([c[3] for c in cuadros])
        if self.estatica:                                       # una imagen fija (letras): la posición no cuenta
            tiene = np.zeros_like(tiene)
        if not self.estatica and len(cuadros) > 1:             # se lleva a FPS fijos (según lo que dura cada cuadro)
            fin = np.cumsum(dur)
            t = np.arange(max(2, int(round(fin[-1] * FPS)))) / FPS
            idx = np.minimum(np.searchsorted(fin, t, side="right"), len(cuadros) - 1)
            forma, valida, pos, tiene = forma[idx], valida[idx], pos[idx], tiene[idx]
            self.duracion = float(fin[-1])
        else:
            self.duracion = 0.0
        # ¿una mano o dos?
        dos = valida.all(axis=1).mean() >= 0.35
        self.dos_manos = bool(dos)
        if dos:
            for s in range(2):                                   # se rellenan los huecos de detección con el vecino
                forma[:, s], valida[:, s], pos[:, s], tiene[:, s] = _rellenar(forma[:, s], valida[:, s], pos[:, s],
                                                                               tiene[:, s])
            self.f, self.v, self.p, self.tp = forma, valida, pos, tiene
        else:
            s = int(valida.sum(axis=0).argmax())
            f, v, p, tp = _rellenar(forma[:, s], valida[:, s], pos[:, s], tiene[:, s])
            self.f, self.v, self.p, self.tp = f, v, p, tp
        self.ok = True

    def costos(self, f, v, p, tp):
        if self.dos_manos:
            return _costos_dos(self.f, self.v, self.p, self.tp, f, v, p, tp)
        return _costos_una(self.f, self.p, self.tp, f, v, p, tp)

    def costos_espejo(self, f, v, p, tp):
        """Lo mismo con la cámara en espejo: ranuras intercambiadas y volteadas (solo cuenta en señas de dos manos)."""
        return _costos_dos(self.f, self.v, self.p, self.tp, _espejo(f[:, ::-1]), v[:, ::-1], _espejo(p[:, ::-1]),
                           tp[:, ::-1])


def _rellenar(f, v, p, tp):
    """Rellena los cuadros donde no se detectó la mano con el cuadro válido más cercano."""
    f, v, p, tp = f.copy(), v.copy(), p.copy(), tp.copy()
    idx = np.where(v)[0]
    if len(idx) == 0:
        return f, v, p, tp
    for i in range(len(v)):
        if not v[i]:
            j = idx[np.abs(idx - i).argmin()]
            f[i], p[i], tp[i] = f[j], p[j], tp[j]
            v[i] = True
    return f, v, p, tp


# ---------------------------------------------------------------- evaluador en vivo
class Evaluador:
    """Va recibiendo los cuadros de la cámara y calcula el porcentaje con respecto a la seña de referencia."""

    def __init__(self, ref):
        self.ref = ref
        self.vent = max(VENTANA_MIN, min(VENTANA_MAX, 1.5 * ref.duracion + 0.5)) if not ref.estatica else 1.2
        self.cuadros = deque()                                   # (t, forma, válida, pos, tiene_pos)
        self.ultimo_costo = None                                 # (solo para depurar)

    def reiniciar(self):
        self.cuadros.clear()

    def agregar(self, t, forma, valida, pos, tiene):
        self.cuadros.append((float(t), forma, valida, pos, tiene))
        while self.cuadros and t - self.cuadros[0][0] > self.vent + 0.5:
            self.cuadros.popleft()

    def manos_visibles(self, ahora, seg=0.5):
        return any(c[2].any() for c in self.cuadros if ahora - c[0] <= seg)

    def evaluar(self, ahora):
        """-> (porcentaje 0..100, ¿se ven manos?)."""
        if not self.ref.ok or len(self.cuadros) < 3 or not self.manos_visibles(ahora):
            return 0.0, False
        ts = np.array([c[0] for c in self.cuadros])
        if self.ref.estatica:                                    # señas fijas: lo más reciente
            sel = [c for c in self.cuadros if ahora - c[0] <= self.vent]
        else:                                                    # señas con movimiento: se lleva a FPS fijos
            grilla = ahora - self.vent + np.arange(int(self.vent * FPS) + 1) / FPS
            idx = np.clip(np.searchsorted(ts, grilla), 0, len(ts) - 1)
            sel = [self.cuadros[i] for i in idx]
        if len(sel) < 2 and not self.ref.estatica:
            return 0.0, True
        f = np.stack([c[1] for c in sel])
        v = np.stack([c[2] for c in sel])
        p = np.stack([c[3] for c in sel])
        tp = np.stack([c[4] for c in sel])
        costo = _dtw_final(self.ref.costos(f, v, p, tp))
        if self.ref.dos_manos:
            costo = min(costo, _dtw_final(self.ref.costos_espejo(f, v, p, tp)))
        self.ultimo_costo = costo
        return a_porcentaje(costo), True

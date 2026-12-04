# -*- coding: utf-8 -*-
"""Firebase: conexión, carga de todo el progreso y guardado."""
import os
import re
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
import firebase_admin
from PIL import Image, ImageDraw
from firebase_admin import credentials, firestore
from .config import P_HIELO, P_PETROLEO, AQUI, CACHE, CFG, D, IMGS, LETRAS_POR_NIVEL, ORDEN, PREGUNTAS_BASE, UID


try:
    firebase_admin.initialize_app(credentials.Certificate(os.path.join(AQUI, "serviceAccountKey.json")))
    db = firestore.client()
except Exception as e:
    print(f"Error al conectar con Firebase: {e}")
    db = None

def bajar_imagen(letra, url):
    try:                                                       # primero el GIF de la letra (senas_app/gifs_abecedario.py)
        from .gifs_abecedario import cargar_gif
        gif = cargar_gif(letra)
        if gif is not None:
            IMGS[letra] = gif
            return
    except Exception as e:
        print(f"No se pudo usar el GIF de {letra}: {e}")
    try:
        ruta = os.path.join(CACHE, f"{ord(letra)}_s.img")      # "_s": solo la seña, sin la letra impresa
        if not os.path.exists(ruta):
            os.makedirs(CACHE, exist_ok=True)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                datos = r.read()
            with open(ruta, "wb") as f:
                f.write(datos)
        img = Image.open(ruta).convert("RGB")
    except Exception as e:
        print(f"No se pudo cargar la imagen de {letra}: {e}")
        img = Image.new("RGB", (300, 300), P_HIELO)
        ImageDraw.Draw(img).text((140, 140), letra, fill=P_PETROLEO)
    IMGS[letra] = img


def seguro(fn):
    """Ejecuta fn y, si falla, solo avisa en consola (para no tumbar toda la carga)."""
    try:
        return fn()
    except Exception as e:
        print(f"Aviso durante la carga: {e}")


def leer_num():
    """Documentos de números: primero 'videos' (animadas, prioridad) y luego 'juego_img' (categoria == 'num')."""
    docs = []
    for col, filtro in (("videos", None), ("juego_img", ("categoria", "==", "num"))):
        try:
            q = db.collection(col) if filtro is None else db.collection(col).where(*filtro)
            docs += [x.to_dict() for x in q.get()]
        except Exception as e:
            print(f"No se pudo leer la colección {col}: {e}")
    return docs


def _letra_de(nombre):
    """'Letra L ' -> 'L'; 'L' -> 'L'; cualquier otro nombre (palabras, números) -> None."""
    t = str(nombre or "").strip()
    m = re.fullmatch(r"(?:letra\s+)?([A-Za-zÑñ])", t, re.I)
    return m.group(1).upper() if m else None


def leer_letras_limpias():
    """Letras desde 'juego_img': son las imágenes SIN la letra impresa (igual que en la app móvil)."""
    res = {}
    try:
        for x in db.collection("juego_img").get():
            d = x.to_dict() or {}
            if d.get("categoria") == "num":
                continue
            letra, url = _letra_de(d.get("nombre")), d.get("imagenUrl", "")
            if letra and url and letra not in res:
                res[letra] = url
    except Exception as e:
        print(f"No se pudo leer juego_img para las letras: {e}")
    return res


def cargar_datos():
    """Todas las consultas a Firebase y las descargas de avatares corren EN PARALELO (antes eran una tras otra)."""
    try:
        with ThreadPoolExecutor(max_workers=8) as ex:
            f_senas = ex.submit(lambda: [d.to_dict() for d in
                                         db.collection("senas").where("categoriaId", "==", "abecedario").get()])
            f_prog = ex.submit(lambda: db.collection("progreso_usuarios").document(UID).get() if UID else None)
            f_diag = ex.submit(lambda: [d.to_dict() for d in db.collection("diagnostico").get()])
            f_user = ex.submit(lambda: (db.collection("usuarios").document(UID).get().to_dict() or {}).get("avatar")
                               if UID else None)
            f_av = ex.submit(seguro, avatares_en_linea)
            f_avc = ex.submit(seguro, avatares_completos_en_linea)
            f_jl = ex.submit(leer_letras_limpias)                       # letras sin la letra impresa (juego_img)
            f_num = ex.submit(leer_num)                                 # señas de números (videos + juego_img)
            f_con = ex.submit(seguro, leer_vocab_con)                 # imágenes del nivel Conocedor
            docs, snap, diag, avatar = f_senas.result(), f_prog.result(), f_diag.result(), f_user.result()
            f_av.result()
            f_avc.result()
            limpias = f_jl.result() or {}
            docs_num = f_num.result() or []
            docs_con = f_con.result() or []
        res = {}
        for x in docs:
            m = re.search(r"letra\s+(\S+)", x.get("nombre", ""), re.I)   # "Letra L " -> "L"
            if m:
                res[m.group(1).upper()] = x.get("imagenUrl", "")
        res.update(limpias)                                   # juego_img manda; 'senas' solo rellena las letras que falten
        senas = [(l, res[l]) for l in ORDEN if l in res]
        niveles = [senas[i:i + LETRAS_POR_NIVEL] for i in range(0, len(senas), LETRAS_POR_NIVEL)]
        prog = [0] * len(niveles)
        datos = {}
        if UID:
            datos = snap.to_dict() if snap.exists else {}
            for i, n in enumerate(niveles):
                prog[i] = max(0, min(len(n), int(datos.get(f"abecedario_nivel_{i + 1}", 0))))
            if not snap.exists:
                db.collection("progreso_usuarios").document(UID).set({f"abecedario_nivel_{i + 1}": 0 for i in range(len(niveles))})
        pregs = [x for x in diag if x.get("pregunta") and len(x.get("opciones", [])) >= 2]   # opcional: si no hay, se usan las de respaldo
        pregs.sort(key=lambda q: int(q.get("dificultad", 1)))
        D["perfil"] = {"hecho": bool(datos.get("diagnostico_hecho")), "nivel": datos.get("nivel_usuario")}
        D["preguntas"] = pregs or PREGUNTAS_BASE
        D["examen"] = {"mejor": max(0, int(datos.get("examen_final_mejor", 0) or 0)),
                       "hecho": bool(datos.get("examen_final_hecho"))}
        D["general"] = {"mejor": max(0, int(datos.get("general_mejor", 0) or 0)),
                        "hecho": bool(datos.get("general_hecho"))}      # examen general de Principiante
        D["avatar"] = avatar                                  # avatar guardado en usuarios/{UID}.avatar
        seguro(lambda: armar_numeros(docs_num, datos))        # números (si falla, el resto de la app sigue igual)
        seguro(lambda: armar_conocedor(docs_con, datos))      # nivel Conocedor (igual: si falla, no tumba la carga)
        seguro(lambda: armar_avanzado(datos))                 # Avanzado 2 (progreso de las frases)
        seguro(lambda: armar_avanzado1(datos))                # Avanzado 1 (letras y números en frases)
        seguro(lambda: armar_avanzado3(datos))                # Avanzado 3 (conversaciones)
        for modo, c in CFG.items():                           # series de palabras (solo palabras cuyas letras existan)
            lista = [w for w in c["base"] if all(ch in res for ch in w)]
            D[modo] = {"lista": lista,
                       "prog": [1 if int(datos.get(f"{c['campo']}{i + 1}", 0) or 0) else 0 for i in range(len(lista))]}
        D.update(senas=senas, niveles=niveles, prog=prog, listo=True)
        for l, u in senas:
            threading.Thread(target=bajar_imagen, args=(l, u), daemon=True).start()
    except Exception as e:
        print(e)
        D["error"] = str(e)


def guardar(nivel):
    if not (UID and db):
        return
    campo, val = f"abecedario_nivel_{nivel + 1}", D["prog"][nivel]
    def tarea():
        try:
            db.collection("progreso_usuarios").document(UID).set({campo: val}, merge=True)
        except Exception as e:
            print(f"No se pudo guardar el progreso: {e}")
    threading.Thread(target=tarea, daemon=True).start()


# ---------------- Prueba de nivel (diagnóstico) ----------------
def guardar_perfil(**campos):
    if not (UID and db):
        return
    def tarea():
        try:
            db.collection("progreso_usuarios").document(UID).set(campos, merge=True)
        except Exception as e:
            print(f"No se pudo guardar el perfil: {e}")
    threading.Thread(target=tarea, daemon=True).start()


# --- Imports de otros módulos al final: así las pantallas pueden llamarse entre sí sin ciclos ---
from .numeros import armar_numeros
from .conocedor import armar_conocedor, leer_vocab_con
from .avanzado import armar_avanzado
from .avanzado1 import armar_avanzado1
from .avanzado3 import armar_avanzado3
from .avatares import avatares_completos_en_linea, avatares_en_linea

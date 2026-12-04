# -*- coding: utf-8 -*-
"""Configuración: datos del usuario, ajustes, paleta de colores y estado compartido de la app."""
import math
import os
import re
import sys
import unicodedata


USUARIO = sys.argv[1] if len(sys.argv) > 1 else "Invitado"
UID = sys.argv[2] if len(sys.argv) > 2 else None
ES_NUEVO = len(sys.argv) > 3 and sys.argv[3] == "nuevo"

LETRAS_POR_NIVEL = 5                      # <- cambia aquí el tamaño de cada nivel
ORDEN = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
# Nombre de cada letra (se muestra en la lección, como "Dieciséis" junto a la cifra en Números)
NOMBRE_LETRA = {"A": "a", "B": "be", "C": "ce", "D": "de", "E": "e", "F": "efe", "G": "ge", "H": "hache", "I": "i",
                "J": "jota", "K": "ka", "L": "ele", "M": "eme", "N": "ene", "Ñ": "eñe", "O": "o", "P": "pe",
                "Q": "cu", "R": "erre", "S": "ese", "T": "te", "U": "u", "V": "uve", "W": "uve doble",
                "X": "equis", "Y": "ye", "Z": "zeta"}
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # carpeta del proyecto
CACHE = os.path.join(AQUI, "cache_senas")

# Series extra del mapa (independientes del abecedario). Cada palabra es un nivel.
# Se guardan en Firebase en progreso_usuarios/{uid}: palabras_nivel_N e identifica_nivel_N (0 o 1).
CFG = {
    "pal": {"campo": "palabras_nivel_",  "base": ["HOLA", "SOL", "MAMA", "CASA", "GATO", "AMIGO"]},   # <- cambia las palabras aquí
    "ide": {"campo": "identifica_nivel_", "base": ["HOLA", "PAZ", "LUZ", "AMOR", "VIDA", "MUNDO"]},   # <- y aquí
}
SUBTITULO_ABC = "Aprende palabras"        # subtítulo de la 1.ª sección (las otras reciben el suyo desde mapa())
SEC = {"pal": 1, "ide": 2}               # posición de cada serie en el mapa (0 = abecedario)

# ---- Examen final (4.ª sección del mapa) ----
NSEC = 4                                  # secciones: abecedario, palabras, identificar y examen final
PREGUNTAS_EXAMEN = 20
PUNTAJE_MINIMO = 15                       # <- aciertos (de 20) para APROBAR un examen y abrir lo siguiente (antes era 20/20)
UMBRAL_MEDIO = 12                         # aciertos mínimos para "puntuación media" (menos = mala; todos = perfecta)
# Palabras NUEVAS para el examen (no son las de los niveles). Solo se usan las que se puedan formar con las letras cargadas.
EXAMEN_PALABRAS = ["MAR", "PAN", "SAL", "OSO", "LUNA", "MESA", "PATO", "FLOR", "AGUA", "MANO", "COCO", "TREN",
                   "LIBRO", "PERRO", "PLAYA", "NUBE", "DADO", "ROSA", "VELA", "PIE"]
MSG_EXAMEN = {
    "perfecto": "¡Felicidades! Ya puedes avanzar a la siguiente fase",
    "medio": "Vas bien, pero puedes mejorar. Puedes volver a repasar cuando quieras para reforzar tus conocimientos",
    "malo": "¡Ups! Deberías volver a repasar las lecciones para tener un mejor conocimiento",
}
TEMA_EXAMEN = {"letra": "Abecedario", "sena": "Abecedario", "palabra": "Palabras", "deletreo": "Identificar"}
X = {}

# ---------------- Paleta de colores (la misma en el login) ----------------
# Toda la app usa SOLO estos colores. Si quieres cambiar uno, cámbialo aquí.
P_TURQUESA = "#0A848F"        # colorPrimaryCustom: parte clara del fondo
P_PETROLEO = "#0A5F73"        # texto sobre blanco (campos de texto), parte oscura del fondo, sombras
P_AZUL = "#286071"            # botón secundario (Borrar / Volver), contorno de las casillas y señas
P_AZUL_2 = "#246277"          # borde de tarjeta, sombra de los botones
P_BARRA = "#3F6E76"           # barra superior (píldoras de usuario y contador), niveles bloqueados
P_TARJETA = "#3C828C"         # fondo de tarjeta de niveles y preguntas
P_CELESTE = "#60C3D8"         # tarjeta translúcida, niveles terminados, hover de los botones
P_CELESTE_CLARO = "#B2EBF2"   # fondo de la barra de progreso, subtítulos y textos de acento
P_HIELO = "#E4F6FA"           # casillas vacías, textos secundarios sobre la tarjeta
P_BLANCO = "#FFFFFF"          # textos sobre la tarjeta, fondo de las señas y del campo de texto
P_NARANJA = "#E8821A"         # avance de la barra de progreso, borde de los botones
P_BOTON = "#DA8737"           # botones principales (Comprobar, Continuar...), casillas elegidas
# Verde y rojo solo para "correcto / incorrecto" (la paleta no trae otros)
VERDE, ROJO = "#2E9E5B", "#D64545"


def minimo(n):
    """Aciertos mínimos para aprobar un examen de n preguntas: 15 de 20 (si el examen tiene otro tamaño, el mismo 75 %)."""
    return math.ceil(PUNTAJE_MINIMO * n / 20)


def rgb(h, a=None):
    """'#3C828C' -> (60, 130, 140)  (con a: (60, 130, 140, a)) para dibujar con PIL."""
    t = tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    return t if a is None else t + (a,)


# Nombres que usa el resto del código
TEAL_CLARO, TEAL_MEDIO, TEAL_PROFUNDO = rgb(P_TURQUESA), rgb(P_AZUL_2), rgb(P_PETROLEO)   # degradado del fondo
COLOR_FONDO = P_TURQUESA
COLOR_TARJETA, COLOR_BORDE_TARJETA = P_CELESTE, P_AZUL
COLOR_TARJETA_SOLIDA = P_TARJETA
COLOR_TEXTO_TITULO = P_BLANCO                         # sobre la tarjeta: texto blanco
COLOR_TEXTO_SECUNDARIO = P_HIELO
COLOR_TEXTO_OSCURO = P_PETROLEO                       # sobre fondos blancos (campos de texto)
COLOR_TEXTO_CLARO, COLOR_CREMA = P_BLANCO, P_CELESTE_CLARO     # COLOR_CREMA = color de acento (antes crema)
COLOR_BOTON, COLOR_BOTON_HOVER = P_BOTON, P_CELESTE
COLOR_BOTON_2, COLOR_BOTON_2_HOVER = P_AZUL, P_TARJETA          # botón secundario
COLOR_BARRA_FONDO, COLOR_BARRA = P_CELESTE_CLARO, P_NARANJA
COLOR_PILDORA = P_BARRA
COLOR_SOMBRA = P_PETROLEO
COLOR_CASILLA = P_HIELO
GRIS = P_BARRA                                        # niveles bloqueados
COLORES_CONFETI = [P_BOTON, P_NARANJA, P_BLANCO, P_CELESTE, P_CELESTE_CLARO, P_HIELO]
FUENTE_FAMILIA = "Century Gothic"

# ---------------- Datos ----------------
D = {"senas": [], "niveles": [], "prog": [], "listo": False,
     "perfil": {"hecho": False, "nivel": None}, "preguntas": [], "avatar": None,
     "pal": {"lista": [], "prog": []}, "ide": {"lista": [], "prog": []}, "examen": {"mejor": 0, "hecho": False}}
NIVELES_USUARIO = {"principiante": ("🌱", "Principiante"), "conocedor": ("📘", "Conocedor"), "experto": ("🏆", "Avanzado"), "practica": ("🎮", "¡Vamos a Practicar!")}      # (la clave interna sigue siendo "experto": así no se rompe el progreso ya guardado)
# Preguntas de respaldo: la maestra puede cambiarlas creando la colección 'diagnostico' en Firebase
PREGUNTAS_BASE = [
    {"pregunta": '¿Qué significa LSM?', "opciones": ['Lengua de Señas Mexicana', 'Libro de Señas Modernas', 'Lenguaje Sordo Mundial'], "correcta": 0, "dificultad": 1},
    {"pregunta": '¿La lengua de señas es igual en todos los países?', "opciones": ['Sí, es universal', 'No, cada país tiene la suya', 'Solo cambia en Europa'], "correcta": 1, "dificultad": 1},
    {"pregunta": '¿Cómo se comunica principalmente una persona usuaria de la LSM?', "opciones": ['Con las manos, el rostro y el cuerpo', 'Solo con la voz', 'Solo escribiendo'], "correcta": 0, "dificultad": 1},
    {"pregunta": '¿Cómo se debe llamar a una persona sorda de forma respetuosa?', "opciones": ['Sordomudo', 'Persona sorda', 'Mudito'], "correcta": 1, "dificultad": 1},
    {"pregunta": '¿Para qué sirve el alfabeto manual?', "opciones": ['Para deletrear nombres y palabras sin seña', 'Solo para contar números', 'Para sustituir toda la lengua'], "correcta": 0, "dificultad": 2},
    {"pregunta": 'Además de las manos, ¿qué es clave al señar?', "opciones": ['La expresión facial y corporal', 'Solo la velocidad', 'La voz'], "correcta": 0, "dificultad": 2},
    {"pregunta": '¿Qué profesional facilita la comunicación entre personas sordas y oyentes?', "opciones": ['Intérprete de LSM', 'Locutor', 'Mimo'], "correcta": 0, "dificultad": 2},
    {"pregunta": '¿Cómo se llama el deletreo de palabras con el alfabeto manual?', "opciones": ['Dactilología', 'Caligrafía', 'Mímica'], "correcta": 0, "dificultad": 3},
    {"pregunta": '¿Qué es la LSM?', "opciones": ['Una lengua con gramática propia, distinta del español', 'El español escrito con las manos', 'Un código de mímica'], "correcta": 0, "dificultad": 3},
    {"pregunta": '¿Qué día se celebra internacionalmente a las lenguas de señas?', "opciones": ['23 de septiembre', '14 de febrero', '1 de enero'], "correcta": 0, "dificultad": 3},
]
# ---- Números (sección aparte; imágenes en Firebase: juego_img, categoria == "num") ----
# Números tiene su propio mapa con 4 secciones (igual que el abecedario):
#   1) Aprende números (5 subniveles)  2) Escribe la cifra (7)  3) Arma el número (7)  4) Examen final
# En Firebase, cada imagen se reconoce por su "nombre": "Cero", "Uno"... "Dieciséis"... "Trescientos" (o la cifra: "300").
NUM_PALABRA = {0: "Cero", 1: "Uno", 2: "Dos", 3: "Tres", 4: "Cuatro", 5: "Cinco", 6: "Seis", 7: "Siete", 8: "Ocho",
               9: "Nueve", 10: "Diez", 11: "Once", 12: "Doce", 13: "Trece", 14: "Catorce", 15: "Quince",
               16: "Dieciséis", 17: "Diecisiete", 18: "Dieciocho", 19: "Diecinueve", 20: "Veinte", 30: "Treinta",
               40: "Cuarenta", 50: "Cincuenta", 60: "Sesenta", 70: "Setenta", 80: "Ochenta", 90: "Noventa",
               100: "Cien", 200: "Doscientos", 300: "Trescientos", 400: "Cuatrocientos", 500: "Quinientos",
               600: "Seiscientos", 700: "Setecientos", 800: "Ochocientos", 900: "Novecientos"}
UNIDADES, DECENAS = list(range(0, 10)), list(range(10, 100, 10))
ONCE_19, CENTENAS = list(range(11, 20)), list(range(100, 1000, 100))
VOCAB = UNIDADES + DECENAS + ONCE_19 + CENTENAS          # las 37 señas de números
GRUPOS_NUM = [("Unidades", UNIDADES), ("Decenas", DECENAS), ("11 – 19", ONCE_19), ("Centenas", CENTENAS)]
# Sección 1 · Aprende números: (etiqueta del nodo, descripción, números que se aprenden)
SUB_APRENDE = [("0 – 4", "Números del 0 al 4", [0, 1, 2, 3, 4]),
               ("5 – 9", "Números del 5 al 9", [5, 6, 7, 8, 9]),
               ("10 – 90", "Decenas", DECENAS),
               ("11 – 19", "Del 11 al 19", ONCE_19),
               ("100 – 900", "Centenas", CENTENAS)]
# Secciones 2 y 3 · Escribe la cifra / Arma el número: 7 subniveles de dificultad creciente
# (etiqueta del nodo, descripción, números de donde salen los ejercicios)
DIFICULTAD = [
    ("0 – 9", "Una seña: unidades", UNIDADES),
    ("10 – 90", "Una seña: del 11 al 19 y decenas", DECENAS + ONCE_19),
    ("21 – 99", "Dos señas: decena + unidad", [n for n in range(21, 100) if n % 10]),
    ("0 – 99", "Repaso: todos hasta el 99", list(range(0, 100))),
    ("100 – 909", "Centena sola o con unidad", [n for n in range(100, 1000) if n % 100 < 10]),
    ("110 – 990", "Centena + decena o del 11 al 19", [n for n in range(100, 1000) if 10 <= n % 100 and (n % 100 < 20 or n % 10 == 0)]),
    ("100 – 999", "Tres señas: centena + decena + unidad", [n for n in range(100, 1000) if n % 100 > 20 and n % 10]),
]
EJ_POR_SUBNIVEL = 5                       # <- cambia aquí cuántos ejercicios trae cada subnivel de Escribe / Arma
EXAMEN_NUM_APRENDE = 6                    # preguntas de "Aprende" en el examen (+ 7 de Escribe + 7 de Arma = 20)
PREGUNTAS_EXAMEN_NUM = EXAMEN_NUM_APRENDE + 2 * len(DIFICULTAD)
MODOS_NUM = ["apr", "esc", "arm"]
NOMBRES_NUM = ["Aprende", "Escribe la cifra", "Arma el número", "Examen final"]
CAMPO_NUM = {"apr": "num_aprende_", "esc": "num_escribe_", "arm": "num_arma_"}   # campos en progreso_usuarios
TEMA_EXAMEN_NUM = {"ver": "Aprende", "elegir": "Aprende", "escribe": "Escribe la cifra", "arma": "Arma el número"}
TIPOS_NUM = ["sena_num", "sena_pal", "num_sena"]   # tipos de ejercicio: seña->cifra, seña->palabra, cifra->seña
D["num"] = {"urls": {}, "apr": [0] * len(SUB_APRENDE), "esc": [0] * len(DIFICULTAD), "arm": [0] * len(DIFICULTAD),
            "examen": {"mejor": 0, "hecho": False}}
MUNDO = {"k": "abc"}                      # mapa que se está viendo: "abc" (abecedario) o "num" (números)
NM, NE, XN = {}, {}, {}                   # lección de Aprende / ejercicio de Escribe-Arma / examen de números
IMGS = {}
E = {"tok": 0, "w": [], "refs": [], "actual": None, "job": None}
L = {}
Q = {}
P = {}
M = {"sec": 0, "anim": False, "t": 0.0, "cons": None, "avpos": {}, "barra": {}}
BARRAS, AVT, RETRO = [], [], []                      # avatar de la barra de progreso / avatar de cuerpo completo del camino
NODOS = []                                # nodos del mapa con animación (hover / construcción)
MUNDOS, ESTRELLAS = [], []                 # mundos que giran y estrellas que titilan (selector de nivel)
ANIMS = []                                 # señas animadas (video en bucle) visibles en pantalla
BTNS, PART = [], []                       # botones animados / partículas de confeti
NAVI = {"d": [], "fl": [], "x": 0.0, "seg": [], "meta": None, "ys": [], "tf": 0.0,
        "ent": False, "tent": 0.0, "flv": True}      # menú lateral (Abecedario / Palabras / Identificar)
TR = {"activa": False}                    # ¿hay una transición de pantalla en curso?
ANIM_ENTRADA_BOTONES = True               # <- ponlo en False si no quieres que los botones "brinquen" al aparecer
BOTONES_PULSO = True                      # <- todos los botones "respiran" con un halo (como el de la bienvenida)
# Aviso "¡Felicidades! Has desbloqueado una nueva sección." al terminar un examen final:
#   True  = solo si se aprueba (todas correctas, como el campo examen_final_aprobado de Firebase)
#   False = cada vez que se termina el examen
AVISO_EXAMEN_SOLO_SI_APRUEBA = True

# =====================================================================
#   NIVELES: Principiante (Abecedario + Números) -> Conocedor -> Avanzado (antes «Experto»)
# =====================================================================
# Candados: Conocedor se abre con 15/20 o más en el EXAMEN GENERAL de Principiante;
#           Avanzado se abre con 15/20 o más en el EXAMEN FINAL de Conocedor.
NIVELES_ABIERTOS = False                  # <- ponlo en True para probar sin candados de nivel
PREGUNTAS_GENERAL = 20                    # examen general de Principiante (mitad Abecedario, mitad Números)
GENERAL_ABC, GENERAL_NUM = 10, 10         # cuántas preguntas salen de cada sección (deben sumar PREGUNTAS_GENERAL)
G = {}                                    # estado del examen general
D["general"] = {"mejor": 0, "hecho": False}


def norm(t):
    """'Buenos días' -> 'buenosdias' (sin acentos, mayúsculas, espacios ni signos): sirve para comparar palabras."""
    t = unicodedata.normalize("NFD", str(t))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if unicodedata.category(c) != "Mn").lower())


# =====================================================================
#   NIVEL CONOCEDOR: 9 categorías de señas
# =====================================================================
# Cada categoría es un nivel del mapa con 5 etapas:
#   1) Aprende las señas + opción múltiple   2) Elige la seña correcta   3) Escribe la palabra
#   4) Empareja (4 señas con 4 palabras)     5) Arma la frase
# Las imágenes se buscan en Firebase (colecciones 'senas' y 'juego_img') por el campo "nombre": debe coincidir con
# la palabra de esta lista (sin importar mayúsculas ni acentos: "Buenos días" = "BUENOS DÍAS"). Si una palabra aún
# no tiene imagen se muestra una provisional con el texto. <- cambia aquí las palabras y las frases.
# Cada frase = (texto que se ve, [palabras en el orden de las señas]); pueden usar palabras de categorías anteriores.
CON_CATS = [
    {"nombre": "Saludos", "palabras": ["HOLA", "BUENOS DÍAS", "BUENAS TARDES", "BUENAS NOCHES", "BIENVENIDO", "CÓMO ESTÁS"],
     "frases": [("Hola, buenos días", ["HOLA", "BUENOS DÍAS"]), ("Hola, ¿cómo estás?", ["HOLA", "CÓMO ESTÁS"]),
                ("Bienvenido, buenas tardes", ["BIENVENIDO", "BUENAS TARDES"]),
                ("Buenas noches, ¿cómo estás?", ["BUENAS NOCHES", "CÓMO ESTÁS"])]},
    {"nombre": "Despedidas", "palabras": ["ADIÓS", "HASTA LUEGO", "HASTA MAÑANA", "NOS VEMOS", "CUÍDATE", "BUEN VIAJE"],
     "frases": [("Adiós, cuídate", ["ADIÓS", "CUÍDATE"]), ("Hasta luego, nos vemos", ["HASTA LUEGO", "NOS VEMOS"]),
                ("Buenas noches, hasta mañana", ["BUENAS NOCHES", "HASTA MAÑANA"]),
                ("Adiós, buen viaje", ["ADIÓS", "BUEN VIAJE"])]},
    {"nombre": "Cortesía", "palabras": ["GRACIAS", "POR FAVOR", "DE NADA", "PERDÓN", "CON PERMISO", "DISCULPA"],
     "frases": [("Gracias, de nada", ["GRACIAS", "DE NADA"]), ("Perdón, con permiso", ["PERDÓN", "CON PERMISO"]),
                ("Buenos días, gracias", ["BUENOS DÍAS", "GRACIAS"]), ("Disculpa, por favor", ["DISCULPA", "POR FAVOR"])]},
    {"nombre": "Familia", "palabras": ["MAMÁ", "PAPÁ", "HERMANO", "HERMANA", "ABUELO", "ABUELA"],
     "frases": [("Hola, mamá", ["HOLA", "MAMÁ"]), ("Gracias, papá", ["GRACIAS", "PAPÁ"]),
                ("Adiós, abuela", ["ADIÓS", "ABUELA"]), ("Buenos días, hermano", ["BUENOS DÍAS", "HERMANO"])]},
    {"nombre": "Cosas del hogar", "palabras": ["CASA", "MESA", "SILLA", "CAMA", "PUERTA", "VENTANA"],
     "frases": [("Bienvenido a casa", ["BIENVENIDO", "CASA"]), ("Con permiso, la puerta", ["CON PERMISO", "PUERTA"]),
                ("Buenas noches, la cama", ["BUENAS NOCHES", "CAMA"]), ("Papá, la silla", ["PAPÁ", "SILLA"])]},
    {"nombre": "Colores", "palabras": ["ROJO", "AZUL", "VERDE", "AMARILLO", "BLANCO", "NEGRO"],
     "frases": [("La casa roja", ["CASA", "ROJO"]), ("La mesa blanca", ["MESA", "BLANCO"]),
                ("La puerta verde", ["PUERTA", "VERDE"]), ("La silla negra", ["SILLA", "NEGRO"])]},
    {"nombre": "Comida", "palabras": ["AGUA", "PAN", "LECHE", "FRUTA", "TORTILLA", "HUEVO"],
     "frases": [("Agua, por favor", ["AGUA", "POR FAVOR"]), ("Leche, gracias", ["LECHE", "GRACIAS"]),
                ("Tortilla, por favor", ["TORTILLA", "POR FAVOR"]), ("Pan, mamá", ["PAN", "MAMÁ"])]},
    {"nombre": "Días", "palabras": ["LUNES", "MARTES", "MIÉRCOLES", "JUEVES", "VIERNES", "SÁBADO", "DOMINGO"],
     "frases": [("Nos vemos el lunes", ["NOS VEMOS", "LUNES"]), ("Buenos días, viernes", ["BUENOS DÍAS", "VIERNES"]),
                ("Nos vemos el sábado", ["NOS VEMOS", "SÁBADO"]), ("Buenos días, martes", ["BUENOS DÍAS", "MARTES"])]},
    {"nombre": "Tiempo", "palabras": ["HOY", "MAÑANA", "AYER", "AHORA", "DESPUÉS", "SEMANA"],
     "frases": [("Hoy es lunes", ["HOY", "LUNES"]), ("Mañana, nos vemos", ["MAÑANA", "NOS VEMOS"]),
                ("Ayer fue domingo", ["AYER", "DOMINGO"]), ("Ahora, por favor", ["AHORA", "POR FAVOR"])]},
]
NOMBRES_ETAPA_CON = ["Aprende las señas", "Elige la seña", "Escribe la palabra", "Empareja", "Arma la frase"]
ETAPAS_CON = len(NOMBRES_ETAPA_CON)
EJ_CON = 5                                # ejercicios en las etapas "Elige la seña" y "Escribe la palabra"
EMPAREJA_RONDAS = 2                       # rondas de 4 señas + 4 palabras en la etapa "Empareja"
FRASES_ETAPA = 3                          # frases en la etapa "Arma la frase"
PREGUNTAS_EXAMEN_CON = 20                 # examen final de Conocedor (7 opción múltiple, 5 elegir seña, 4 escribir, 4 frases)
TEMA_EXAMEN_CON = {"ver": "Opción múltiple", "elegir": "Elige la seña", "escribe": "Escribe la palabra",
                   "frase": "Arma la frase"}
NOMBRES_CON = [c["nombre"] for c in CON_CATS] + ["Examen final"]      # un punto del menú lateral por categoría
TODAS_PALABRAS = [p for c in CON_CATS for p in c["palabras"]]
CAT_DE = {p: i for i, c in enumerate(CON_CATS) for p in c["palabras"]}            # palabra -> número de categoría
TODAS_FRASES = [(t, ps, i) for i, c in enumerate(CON_CATS) for t, ps in c["frases"]]
C = {}                                    # estado de la categoría / examen de Conocedor que se está jugando
D["con"] = {"cat": [0] * len(CON_CATS), "examen": {"mejor": 0, "hecho": False}}   # cat[i] = etapas terminadas (0..5)

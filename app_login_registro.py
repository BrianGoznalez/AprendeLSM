import os
import math
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox
from tkinter import font as tkfont
from PIL import Image, ImageTk, ImageDraw, ImageFilter
import firebase_admin
from firebase_admin import credentials, firestore

# --- INICIALIZAR FIREBASE ---
try:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Conexión exitosa a Firebase Firestore")
except Exception as e:
    print(f"Error al conectar con Firebase: {e}")


# =====================================================================
#         PALETA (turquesa -> azul petróleo -> naranja)
# =====================================================================
# Paleta de la app (la misma de senas_app/config.py)
P_TURQUESA, P_PETROLEO, P_AZUL, P_AZUL_2 = "#0A848F", "#0A5F73", "#286071", "#246277"
P_BARRA, P_TARJETA, P_CELESTE, P_CELESTE_CLARO = "#3F6E76", "#3C828C", "#60C3D8", "#B2EBF2"
P_HIELO, P_BLANCO, P_NARANJA, P_BOTON = "#E4F6FA", "#FFFFFF", "#E8821A", "#DA8737"


def rgb(h, a=None):
    t = tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    return t if a is None else t + (a,)


TEAL_CLARO, TEAL_MEDIO, TEAL_PROFUNDO = rgb(P_TURQUESA), rgb(P_AZUL_2), rgb(P_PETROLEO)   # degradado del fondo

COLOR_TARJETA = P_CELESTE
COLOR_BORDE_TARJETA = P_AZUL
COLOR_TEXTO_TITULO = P_BLANCO          # textos sobre la tarjeta
COLOR_TEXTO_SECUNDARIO = P_HIELO
COLOR_TEXTO_CLARO = P_BLANCO
COLOR_CREMA = P_CELESTE_CLARO          # color de acento (subtítulo, avisos, halo de los botones)

COLOR_BOTON = P_BOTON
COLOR_BOTON_HOVER = P_CELESTE
COLOR_BOTON_PRESS = P_CELESTE

FUENTE_FAMILIA = "Century Gothic"

# Opacidad de las tarjetas (0 = invisible, 255 = sólido). Ajusta a tu gusto.
ALPHA_TARJETA = 110


def set_status(texto, color=COLOR_TEXTO_CLARO):
    try:
        lienzo.itemconfig(item_status, text=texto, fill=color)
    except:
        pass


def abrir_app_principal(usuario, uid, nuevo=False):
    """Cierra el login y lanza la app de aprendizaje (le pasa usuario, id y si es cuenta nueva)"""
    ventana.destroy()
    try:
        carpeta = os.path.dirname(os.path.abspath(__file__))
        args = [sys.executable, os.path.join(carpeta, "app_senas_flotantes.py"), usuario, uid]
        if nuevo:
            args.append("nuevo")
        subprocess.Popen(args)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo abrir la aplicación principal:\n{e}")


def procesar_login():
    usuario = entry_usuario.get().strip()
    password = entry_password.get().strip()

    if not usuario or not password:
        set_status("⚠️ Por favor completa todos los campos de acceso", COLOR_CREMA)
        return

    set_status(f"Verificando credenciales para {usuario}...", COLOR_CREMA)

    def tarea_firebase():
        try:
            # Consultamos en la colección 'usuarios' donde el campo 'nombre' sea igual al ingresado
            query = db.collection("usuarios").where("nombre", "==", usuario).limit(1).get()

            documentos = list(query)
            if len(documentos) > 0:
                datos_usuario = documentos[0].to_dict()
                # Validamos con el campo 'contraseña' de tu estructura de Firebase
                if datos_usuario.get("contraseña") == password:
                    set_status(f"¡Bienvenido, {usuario}!", COLOR_CREMA)
                    ventana.after(500, lambda: abrir_app_principal(usuario, documentos[0].id))
                else:
                    ventana.after(0, lambda: set_status("⚠️ Contraseña incorrecta", COLOR_CREMA))
            else:
                ventana.after(0, lambda: set_status("⚠️ El usuario no existe en la base de datos", COLOR_CREMA))
        except Exception as e:
            ventana.after(0, lambda: set_status("⚠️ Error de conexión con Firebase", COLOR_CREMA))
            print(e)

    threading.Thread(target=tarea_firebase, daemon=True).start()


def procesar_registro():
    usuario = entry_reg_usuario.get().strip()
    password = entry_reg_password.get().strip()
    confirmar = entry_reg_confirmar.get().strip()
    correo = entry_reg_correo.get().strip()

    if not usuario or not password or not confirmar:
        set_status("⚠️ Por favor completa todos los campos de registro", COLOR_CREMA)
        return

    if password != confirmar:
        set_status("⚠️ Las contraseñas no coinciden", COLOR_CREMA)
        return

    set_status(f"Registrando a {usuario}...", COLOR_CREMA)

    def tarea_registro():
        try:
            # Verificar si el nombre de usuario ya existe
            query = db.collection("usuarios").where("nombre", "==", usuario).limit(1).get()
            if len(list(query)) > 0:
                ventana.after(0, lambda: set_status("⚠️ Este nombre de usuario ya está ocupado", COLOR_CREMA))
                return

            # Guardar con los campos exactos de tu Firebase
            _, ref_nuevo = db.collection("usuarios").add({
                "nombre": usuario,
                "contraseña": password,
                "correo": correo if correo else f"{usuario}@gmail.com",
                "fechaRegistro": firestore.SERVER_TIMESTAMP
            })

            # Crear su registro de progreso (mismo id que el usuario)
            db.collection("progreso_usuarios").document(ref_nuevo.id).set({"abecedario_nivel_1": 0})

            # Registro completado -> directo al menú de bienvenida
            ventana.after(0, lambda: abrir_app_principal(usuario, ref_nuevo.id, True))
        except Exception as e:
            ventana.after(0, lambda: set_status("⚠️ Error al registrar en Firebase", COLOR_CREMA))
            print(e)

    threading.Thread(target=tarea_registro, daemon=True).start()


def cambiar_vista(vista):
    if vista == "registro":
        lienzo.itemconfig("vista_login", state="hidden")
        lienzo.itemconfig("vista_registro", state="normal")
        set_status("Estado: Completa tus datos para registrarte", COLOR_TEXTO_CLARO)
    else:
        lienzo.itemconfig("vista_registro", state="hidden")
        lienzo.itemconfig("vista_login", state="normal")
        set_status("Estado: Introduce tus credenciales", COLOR_TEXTO_CLARO)
    for b in BOTONES:                                  # los botones de la vista nueva brotan con rebote
        b.mostrar(b.vista == f"vista_{vista}")


# --- Configuración principal de la ventana ---
ventana = tk.Tk()
ventana.title("Lenguaje de Señas - Acceso y Registro")

try:
    ventana.state('zoomed')
except Exception:
    ventana.attributes('-fullscreen', True)

ventana.bind("<Escape>", lambda event: ventana.attributes('-fullscreen', False))
ventana.configure(bg=P_TURQUESA)

lienzo = tk.Canvas(ventana, bg=P_TURQUESA, highlightthickness=0, bd=0)
lienzo.pack(fill="both", expand=True)


# --- Fondo degradado ---
def mezcla(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def generar_degradado(ancho, alto):
    gw, gh = 96, 60
    pequena = Image.new("RGB", (gw, gh))
    px = pequena.load()
    for j in range(gh):
        v = j / (gh - 1)
        for i in range(gw):
            u = i / (gw - 1)
            t = u * 0.35 + v * 0.65
            if t < 0.5:
                base = mezcla(TEAL_CLARO, TEAL_MEDIO, t / 0.5)
            else:
                base = mezcla(TEAL_MEDIO, TEAL_PROFUNDO, (t - 0.5) / 0.5)
            px[i, j] = base                  # solo tonos azul/teal (sin el degradado naranja de la esquina)
    return pequena.resize((max(1, ancho), max(1, alto)), Image.Resampling.BICUBIC)


fondo_tk = None
item_fondo = lienzo.create_image(0, 0, anchor="nw", tags="bg")

item_titulo = lienzo.create_text(
    0, 0, text="Lenguaje de Señas - App", fill=COLOR_TEXTO_CLARO,
    font=(FUENTE_FAMILIA, 28, "bold"), tags="texto"
)
item_subtitulo = lienzo.create_text(
    0, 0, text="Aprende, practica y conéctate con la seña", fill=COLOR_CREMA,
    font=(FUENTE_FAMILIA, 12, "bold"), tags="texto"
)
item_status = lienzo.create_text(
    0, 0, text="Estado: Conectado a Firebase Firestore",
    fill=COLOR_TEXTO_CLARO, font=(FUENTE_FAMILIA, 10, "bold"), tags="texto"
)


def crear_icono(tipo, tam=22, color=(255, 255, 255, 255)):
    s = tam * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if tipo == "user":
        cx, cy = s * 0.5, s * 0.38
        r = s * 0.22
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
        d.rounded_rectangle((s * 0.2, s * 0.68, s * 0.8, s * 0.95), radius=s * 0.15, fill=color)
    elif tipo == "add":
        d.rounded_rectangle((s * 0.25, s * 0.25, s * 0.75, s * 0.85), radius=s * 0.1, fill=color)
        d.rectangle((s * 0.45, s * 0.4, s * 0.55, s * 0.7), fill=rgb(P_BOTON, 255))
        d.rectangle((s * 0.35, s * 0.5, s * 0.65, s * 0.6), fill=rgb(P_BOTON, 255))
    return img.resize((tam, tam), Image.Resampling.LANCZOS)


# =====================================================================
#   BOTÓN REDONDEADO ANIMADO (igual que los de la app de aprendizaje):
#   - brota con rebote al aparecer (y cada vez que cambias entre login y registro)
#   - al pasar el cursor se eleva, crece un poco y le cruza un destello
#   - al presionarlo se hunde
#   - "respira" con un halo color crema
# =====================================================================
def ease_back(t):
    c = 1.7
    t -= 1
    return 1 + (c + 1) * t ** 3 + c * t ** 2


def pts_rr(x1, y1, x2, y2, r):
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


BOTONES = []


class BotonRedondeado:
    def __init__(self, canvas, texto, comando, icono=None, ancho=220, alto=44,
                 color=COLOR_BOTON, color_hover=COLOR_BOTON_HOVER, color_press=COLOR_BOTON_PRESS,
                 color_borde=P_NARANJA, color_sombra=P_AZUL_2, color_brillo=P_HIELO,
                 tag_vista=None, pulso=True):
        self.canvas = canvas
        self.ancho, self.alto = ancho, alto
        self.comando = comando
        self.color, self.color_hover, self.color_press = color, color_hover, color_press
        self.icono_tk = ImageTk.PhotoImage(icono) if icono is not None else None
        self.vista = tag_vista
        self.visible = True
        self.dentro = False
        self.cx, self.cy = 0, 0
        self.s, self.v, self.vo, self.p, self.po = 0.0, 0.0, 0.0, 0.0, 0.0
        self.ds, self.sal, self.t0, self.ent = None, -1.0, time.monotonic() + 0.3, False
        self.hv, self.txt_vis = False, None
        self.tag_id = f"btn_{id(self)}"
        tags = (self.tag_id, tag_vista) if tag_vista else (self.tag_id,)

        self.fuente_tam = 10
        fuente = tkfont.Font(family=FUENTE_FAMILIA, size=10, weight="bold")
        ancho_texto = fuente.measure(texto)
        self.ancho_icono = (self.icono_tk.width() + 10) if self.icono_tk else 0
        self.x_ini = -(self.ancho_icono + ancho_texto) / 2          # inicio del icono + texto (relativo al centro)

        self.halo = canvas.create_polygon(0, 0, 0, 0, 0, 0, smooth=True, fill="", outline=COLOR_CREMA, width=3,
                                          tags=tags, state="hidden") if pulso else None
        self.sombra = canvas.create_polygon(0, 0, 0, 0, 0, 0, smooth=True, fill=color_sombra, outline="", tags=tags)
        self.cuerpo = canvas.create_polygon(0, 0, 0, 0, 0, 0, smooth=True, fill=color, outline=color_borde,
                                           width=1, tags=tags)
        self.brillo = canvas.create_line(0, 0, 0, 0, fill=color_brillo, width=1, tags=tags, state="disabled")
        self.destello = canvas.create_line(0, 0, 0, 0, fill="white", width=3, capstyle="round", tags=tags,
                                           state="hidden")
        self.item_icono = None
        if self.icono_tk:
            self.item_icono = canvas.create_image(0, 0, image=self.icono_tk, anchor="w", tags=tags, state="hidden")
        self.texto = canvas.create_text(0, 0, text=texto, anchor="w", fill="white", font=fuente, tags=tags,
                                        state="hidden")

        canvas.tag_bind(self.tag_id, "<Enter>", self._entrar)
        canvas.tag_bind(self.tag_id, "<Leave>", self._salir)
        canvas.tag_bind(self.tag_id, "<ButtonPress-1>", self._presionar)
        canvas.tag_bind(self.tag_id, "<ButtonRelease-1>", self._soltar)
        BOTONES.append(self)
        self.aplicar()

    def _entrar(self, e):
        self.dentro = True
        self.canvas.itemconfig(self.cuerpo, fill=self.color_hover)
        self.canvas.config(cursor="hand2")
        ahora = time.monotonic()
        self.vo = 1.0
        if ahora - self.sal > 0.08:
            self.ds = ahora

    def _salir(self, e):
        self.dentro = False
        self.canvas.itemconfig(self.cuerpo, fill=self.color)
        self.canvas.config(cursor="")
        self.vo, self.po, self.sal = 0.0, 0.0, time.monotonic()

    def _presionar(self, e):
        self.canvas.itemconfig(self.cuerpo, fill=self.color_press)
        self.po = 1.0

    def _soltar(self, e):
        self.canvas.itemconfig(self.cuerpo, fill=self.color_hover if self.dentro else self.color)
        self.po = 0.0
        if self.dentro and self.comando:
            self.comando()

    def colocar(self, x, y):
        self.cx, self.cy = x, y
        self.aplicar()

    def mostrar(self, visible):
        """Al cambiar de vista: se oculta, o vuelve a brotar con rebote."""
        self.visible = visible
        self.txt_vis, self.hv = None, False
        for it in (self.halo, self.destello):
            if it:
                self.canvas.itemconfig(it, state="hidden")
        if visible:
            self.s, self.ent, self.t0 = 0.0, False, time.monotonic() + 0.05
            self.v = self.vo = self.p = self.po = 0.0
            self.aplicar()

    def aplicar(self):
        c, ahora = self.canvas, time.monotonic()
        s, v, p = self.s, self.v, self.p
        k = max(s, 0.0) * (1 + 0.05 * v - 0.04 * p)
        lift = -3 * v + 2 * p
        hw, hh = (self.ancho / 2 - 2) * k, (self.alto - 6) / 2 * k
        by, r = self.cy - 1 + lift, 18 * k
        x1, x2 = self.cx - hw, self.cx + hw
        c.coords(self.cuerpo, *pts_rr(x1, by - hh, x2, by + hh, r))
        sh = (self.alto - 5) / 2 * k
        c.coords(self.sombra, *pts_rr(x1, self.cy + 1.5 + v - sh, x2, self.cy + 1.5 + v + sh, r))
        yb = by - hh + 3 * k
        c.coords(self.brillo, x1 + 20 * k, yb, x2 - 20 * k, yb)
        tx = self.cx + self.x_ini
        if self.item_icono:
            c.coords(self.item_icono, tx, by)
        c.coords(self.texto, tx + self.ancho_icono, by)
        if not self.visible:
            return
        tv = s > 0.6                                       # el texto y el icono aparecen cuando el botón ya creció
        if tv != self.txt_vis:
            self.txt_vis = tv
            for it in (self.texto, self.item_icono, self.brillo):
                if it:
                    c.itemconfig(it, state="disabled" if tv else "hidden")
        if self.ds is not None:                            # destello que cruza el botón
            u = (ahora - self.ds) / 0.5
            if u >= 1:
                self.ds = None
                c.itemconfig(self.destello, state="hidden")
            else:
                xs = x1 + 14 + max(1.0, 2 * hw - 56) * u
                c.coords(self.destello, xs, yb, xs + 26, yb)
                c.itemconfig(self.destello, state="disabled")
        if self.halo:                                      # halo que respira (cuando no hay hover)
            mostrar = self.ent and v < 0.05
            if mostrar:
                e = 3 + 3 * abs(math.sin(cuadro[0] * 0.08))
                c.coords(self.halo, *pts_rr(x1 - e, by - hh - e, x2 + e, by + hh + e, 18 + e))
                c.itemconfig(self.halo, width=e)
            if mostrar != self.hv:
                self.hv = mostrar
                c.itemconfig(self.halo, state="disabled" if mostrar else "hidden")

    def tick(self):
        if not self.visible:
            return
        ahora = time.monotonic()
        if not self.ent:                                   # aparición con rebote
            u = (ahora - self.t0) / 0.38
            if u >= 0:
                if u >= 1:
                    self.ent = True
                self.s = ease_back(min(1.0, u))
        for a, b, vel in (("v", "vo", 0.3), ("p", "po", 0.5)):
            d = getattr(self, b) - getattr(self, a)
            setattr(self, a, getattr(self, a) + d * vel if abs(d) > 0.004 else getattr(self, b))
        self.aplicar()


cuadro = [0]                                               # contador de cuadros (para el halo que respira)


# =====================================================================
#   TARJETAS TRANSLÚCIDAS (LOGIN Y REGISTRO)
# =====================================================================
ANCHO_TARJETA = 360
ALTO_TARJETA = 440
BORDE_TARJETA = rgb(P_CELESTE_CLARO, 110)    # celeste claro semitransparente (igual que senas_app)


def crear_imagen_tarjeta(ancho, alto, radio=30, alpha=ALPHA_TARJETA):
    """Rectángulo redondeado RGBA: relleno translúcido y borde casi opaco."""
    k = 4  # supermuestreo para bordes suaves
    img = Image.new("RGBA", (ancho * k, alto * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        (2 * k, 2 * k, (ancho - 2) * k, (alto - 2) * k), radius=radio * k,
        fill=rgb(P_CELESTE, alpha),          # COLOR_TARJETA con transparencia
        outline=BORDE_TARJETA, width=int(1.5 * k)  # borde tenue y fino
    )
    img = img.filter(ImageFilter.GaussianBlur(0.6 * k))   # difumina ligeramente el contorno
    return img.resize((ancho, alto), Image.Resampling.LANCZOS)


class TarjetaBaseCanvas:
    def __init__(self, canvas, titulo, tag_vista, ancho=ANCHO_TARJETA, alto=ALTO_TARJETA):
        self.canvas = canvas
        self.ancho = ancho
        self.alto = alto
        self.imagen_tk = ImageTk.PhotoImage(crear_imagen_tarjeta(ancho, alto))
        self.item_imagen = canvas.create_image(0, 0, image=self.imagen_tk, anchor="center", tags=tag_vista)
        self.item_titulo = canvas.create_text(
            0, 0, text=titulo, font=(FUENTE_FAMILIA, 16, "bold"),
            fill=COLOR_TEXTO_TITULO, anchor="n", tags=tag_vista
        )

    def colocar(self, cx, cy):
        self.canvas.coords(self.item_imagen, cx, cy)
        self.canvas.coords(self.item_titulo, cx, cy - self.alto / 2 + 25)


estilo_entry = {"font": (FUENTE_FAMILIA, 10), "bg": P_BLANCO, "fg": P_PETROLEO, "bd": 2, "relief": "flat"}
ANCHO_CAMPO = 270

# Elementos posicionables de cada vista: (item, dx, dy) respecto al centro de la tarjeta
elementos_login = []
elementos_registro = []


def agregar_campo(lista, tag_vista, etiqueta, dy, show=None, alto_entry=30):
    """Etiqueta (texto del canvas, sin fondo) + Entry, ambos sobre el lienzo."""
    texto = lienzo.create_text(
        0, 0, text=etiqueta, font=(FUENTE_FAMILIA, 9, "bold"),
        fill=COLOR_TEXTO_SECUNDARIO, anchor="w", tags=tag_vista
    )
    lista.append((texto, -ANCHO_CAMPO / 2, dy))
    kw = dict(estilo_entry)
    if show:
        kw["show"] = show
    entry = tk.Entry(lienzo, **kw)
    ventana_entry = lienzo.create_window(0, 0, window=entry, anchor="center",
                                         width=ANCHO_CAMPO, height=alto_entry, tags=tag_vista)
    lista.append((ventana_entry, 0, dy + 26))
    return entry


def agregar_link(lista, tag_vista, texto, dy, comando):
    item = lienzo.create_text(
        0, 0, text=texto, font=(FUENTE_FAMILIA, 9, "underline"),
        fill=P_BLANCO, anchor="center", tags=(tag_vista, f"link_{tag_vista}")
    )
    lienzo.tag_bind(f"link_{tag_vista}", "<Button-1>", lambda e: comando())
    lienzo.tag_bind(f"link_{tag_vista}", "<Enter>", lambda e: lienzo.config(cursor="hand2"))
    lienzo.tag_bind(f"link_{tag_vista}", "<Leave>", lambda e: lienzo.config(cursor=""))
    lista.append((item, 0, dy))


# --- Tarjeta de Login ---
tarjeta_login = TarjetaBaseCanvas(lienzo, "Iniciar Sesión", "vista_login")

entry_usuario = agregar_campo(elementos_login, "vista_login", "Usuario", -75)
entry_password = agregar_campo(elementos_login, "vista_login", "Contraseña", -10, show="*")

btn_ingresar = BotonRedondeado(lienzo, "Acceder", procesar_login, icono=crear_icono("user", 18),
                               ancho=270, alto=40, tag_vista="vista_login")

agregar_link(elementos_login, "vista_login", "¿No te has registrado? Regístrate aquí", 155,
             lambda: cambiar_vista("registro"))


# --- Tarjeta de Registro ---
tarjeta_registro = TarjetaBaseCanvas(lienzo, "Crear Cuenta", "vista_registro")

entry_reg_usuario = agregar_campo(elementos_registro, "vista_registro", "Nombre de Usuario", -130, alto_entry=28)
entry_reg_correo = agregar_campo(elementos_registro, "vista_registro", "Correo Electrónico", -68, alto_entry=28)
entry_reg_password = agregar_campo(elementos_registro, "vista_registro", "Contraseña", -6, show="*", alto_entry=28)
entry_reg_confirmar = agregar_campo(elementos_registro, "vista_registro", "Confirmar Contraseña", 56,
                                    show="*", alto_entry=28)

btn_registrar = BotonRedondeado(lienzo, "Registrarse", procesar_registro, icono=crear_icono("add", 18),
                                ancho=270, alto=38, tag_vista="vista_registro")

agregar_link(elementos_registro, "vista_registro", "¿Ya tienes cuenta? Inicia sesión", 175,
             lambda: cambiar_vista("login"))

cambiar_vista("login")


# =====================================================================
#   ELEMENTOS FLOTANTES CON EMOJIS
# =====================================================================
EMOJIS_SENAS = ["🤟", "✌️", "☝️", "🖐️", "👌", "👏", "👍", "👋"]
CANTIDAD_FLOTANTES = 45
FPS_MS = 33

class SenaFlotante:
    def __init__(self, canvas, ancho, alto):
        self.canvas = canvas
        self.reiniciar(ancho, alto, inicial=True)
        self.emoji = random.choice(EMOJIS_SENAS)
        self.tam = random.choice([26, 32, 40, 48])
        self.item = canvas.create_text(
            self.x, self.y, text=self.emoji, fill="white",
            font=("Segoe UI Emoji", self.tam), tags="sena"
        )

    def reiniciar(self, ancho, alto, inicial=False):
        self.x0 = random.uniform(0, ancho)
        self.y = random.uniform(0, alto) if inicial else alto + random.uniform(20, 120)
        self.vel = random.uniform(0.4, 1.3)
        self.amp = random.uniform(15, 45)
        self.freq = random.uniform(0.015, 0.04)
        self.fase = random.uniform(0, math.tau)
        self.t = random.uniform(0, 1000)
        self.x = self.x0
        self.emoji = random.choice(EMOJIS_SENAS)

    def actualizar(self, ancho, alto):
        self.t += 1
        self.y -= self.vel
        self.x = self.x0 + self.amp * math.sin(self.t * self.freq + self.fase)

        if self.y < -80:
            self.reiniciar(ancho, alto)
            self.canvas.itemconfig(self.item, text=self.emoji)

        self.canvas.coords(self.item, self.x, self.y)


senas = []
ultimo_tamano = (0, 0)


def distribuir(ancho, alto):
    cx = ancho / 2
    cy = alto / 2 + 15

    # Tarjetas (imagen translúcida + título)
    tarjeta_login.colocar(cx, cy)
    tarjeta_registro.colocar(cx, cy)

    # Campos y links
    for item, dx, dy in elementos_login:
        lienzo.coords(item, cx + dx, cy + dy)
    for item, dx, dy in elementos_registro:
        lienzo.coords(item, cx + dx, cy + dy)

    # Botones
    btn_ingresar.colocar(cx, cy + 95)
    btn_registrar.colocar(cx, cy + 125)

    y_titulo = max(50, cy - ALTO_TARJETA / 2 - 85)
    lienzo.coords(item_titulo, cx, y_titulo)
    lienzo.coords(item_subtitulo, cx, y_titulo + 40)
    lienzo.coords(item_status, cx, alto - 35)


def al_redimensionar(event):
    global fondo_tk, ultimo_tamano
    if (event.width, event.height) == ultimo_tamano:
        return
    ultimo_tamano = (event.width, event.height)
    fondo_tk = ImageTk.PhotoImage(generar_degradado(event.width, event.height))
    lienzo.itemconfig(item_fondo, image=fondo_tk)
    distribuir(event.width, event.height)


def animar():
    ancho = lienzo.winfo_width()
    alto = lienzo.winfo_height()
    if ancho > 50 and alto > 50:
        if not senas:
            for _ in range(CANTIDAD_FLOTANTES):
                senas.append(SenaFlotante(lienzo, ancho, alto))
            lienzo.tag_lower("bg")
            # Las tarjetas quedan POR ENCIMA de los emojis (así se ven a través de ellas)
            lienzo.tag_raise("vista_login")
            lienzo.tag_raise("vista_registro")
            lienzo.tag_raise("texto")
        for s in senas:
            s.actualizar(ancho, alto)
        cuadro[0] += 1
        for b in BOTONES:
            b.tick()
    ventana.after(FPS_MS, animar)


lienzo.bind("<Configure>", al_redimensionar)
ventana.after(200, animar)

ventana.mainloop()
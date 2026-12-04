# AprendeLSM

App de escritorio para aprender **Lengua de Señas Mexicana (LSM)**, con formato tipo Duolingo: niveles (Principiante,
Conocedor, Avanzado), lecciones, ejercicios, exámenes y **«¡Vamos a Practicar!»**, donde la cámara (MediaPipe) compara
tu seña con la de la app y te da un porcentaje de precisión.

Hecha con Python, Tkinter, Pillow y Firebase (Firestore).

## Requisitos
- Windows, **Python 3.10, 3.11 o 3.12**
- Cuenta de Firebase con el proyecto de la app y su llave de servicio

## Instalación
1. Instala las dependencias de la app (con tu Python normal):
   ```
   pip install -r requirements.txt
   ```
2. Pon tu llave de Firebase en la carpeta de la app con el nombre **`serviceAccountKey.json`**
   (Firebase → Configuración del proyecto → Cuentas de servicio → Generar nueva clave privada).
   **Ese archivo es privado y no se sube a GitHub.**
3. Para la práctica con cámara, ejecuta una vez **`instalar_camara.bat`**. Crea la carpeta `venv_camara` con MediaPipe,
   aparte de tu Python (MediaPipe y Firebase necesitan versiones distintas de `protobuf`, por eso no se mezclan).
4. Abre la app:
   ```
   python app_login_registro.py
   ```

## Carpetas
```
app_login_registro.py      inicio de sesión y registro
app_senas_flotantes.py     arranca la app
senas_app/                 pantallas y lógica (abecedario, números, conocedor, avanzado, práctica...)
practica_camara.py         proceso de la cámara con MediaPipe (corre en venv_camara)
practica_puntaje.py        cálculo del porcentaje de precisión
refs_practica/             señas grabadas con «Grabar mi seña» (modelos para la práctica)
instalar_camara.bat        crea venv_camara e instala MediaPipe
```

## Notas
- Los GIF de letras y números se bajan de GitHub (`senas_app/gifs_abecedario.py` y `gifs_numeros.py`) y se guardan en
  `cache_senas/`.
- No copies `venv_camara` a otra computadora: no funciona fuera de la PC donde se creó. Ejecuta `instalar_camara.bat`.

@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ============================================================
echo  Instalando la camara de "Vamos a Practicar" (MediaPipe)
echo  Se crea la carpeta venv_camara: NO toca el Python de tu app
echo ============================================================
echo.

rem --- Buscar un Python 3.10, 3.11 o 3.12 (MediaPipe 0.10.14 no funciona con 3.13+) ---
set PYX=
for %%V in (3.10 3.11 3.12) do (
    if not defined PYX (
        py -%%V -c "import sys" >nul 2>&1 && set PYX=py -%%V
    )
)
if not defined PYX (
    python -c "import sys; raise SystemExit(0 if (3,10)<=sys.version_info[:2]<=(3,12) else 1)" >nul 2>&1 && set PYX=python
)
if not defined PYX (
    echo No encontre Python 3.10, 3.11 ni 3.12.
    echo Instala Python 3.10 desde python.org y vuelve a ejecutar este archivo.
    pause
    exit /b 1
)
echo Usando: %PYX%

rem --- Si venv_camara viene de otra computadora (o esta danado), no sirve: se borra y se vuelve a crear ---
if exist venv_camara\Scripts\python.exe (
    venv_camara\Scripts\python.exe -c "import sys" >nul 2>&1
    if errorlevel 1 (
        echo El entorno venv_camara no funciona en esta computadora. Se vuelve a crear...
        rmdir /s /q venv_camara
    )
)

if not exist venv_camara\Scripts\python.exe (
    %PYX% -m venv venv_camara
    if errorlevel 1 (
        echo No se pudo crear venv_camara.
        pause
        exit /b 1
    )
)

venv_camara\Scripts\python.exe -m pip install --upgrade pip --default-timeout=1000 --retries 10
venv_camara\Scripts\python.exe -m pip install --default-timeout=1000 --retries 10 "numpy<2" opencv-contrib-python==4.10.0.84 mediapipe==0.10.14
if errorlevel 1 (
    echo.
    echo Fallo la instalacion. Revisa tu internet y ejecuta este archivo de nuevo.
    pause
    exit /b 1
)

echo.
echo Comprobando...
venv_camara\Scripts\python.exe -c "import cv2, mediapipe as mp; mp.solutions.holistic; print('MediaPipe', mp.__version__, 'y OpenCV', cv2.__version__, 'listos')"
if errorlevel 1 (
    echo La comprobacion fallo.
    pause
    exit /b 1
)
echo.
echo Listo. Abre la app y entra a "Vamos a Practicar".
pause

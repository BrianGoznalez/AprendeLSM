# -*- coding: utf-8 -*-
"""Voz (texto a voz) para reproducir el audio de las conversaciones de Avanzado 3.

No necesita instalar nada en Windows: usa el sintetizador que ya trae el sistema (System.Speech) a través de PowerShell
y elige una voz en español (es-MX primero; primero las voces modernas OneCore como Sabina o Raúl, luego las clásicas). En otros sistemas intenta `say` (macOS) o `espeak-ng` (Linux); si existe
`pyttsx3` lo usa como último recurso. Todo corre en segundo plano, sin congelar la ventana.
"""
import os
import shutil
import subprocess
import sys
import hashlib
import tempfile
import threading
import urllib.parse
import urllib.request

_proc = None

_PS = r"""
$ErrorActionPreference = 'Stop'
$motor = ''
try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime
  [void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]
  $voz = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices |
    Where-Object { $_.Language -like 'es*' } |
    Sort-Object { if ($_.Language -eq 'es-MX') { 0 } elseif ($_.Language -eq 'es-US') { 1 } else { 2 } } |
    Select-Object -First 1
  if ($voz) { $motor = 'onecore' }
} catch { }
if (-not $motor) {
  try {
    Add-Type -AssemblyName System.Speech
    $sap = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $vs = $sap.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo } | Where-Object { $_.Culture.Name -like 'es*' } |
      Sort-Object { if ($_.Culture.Name -eq 'es-MX') { 0 } else { 1 } } | Select-Object -First 1
    if ($vs) { $motor = 'sapi' }
  } catch { }
}
if ($env:VOZ_PROBAR -eq '1') { Write-Output $motor; exit 0 }
if (-not $motor) { exit 3 }
if ($motor -eq 'onecore') {
  $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
  $s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
  $s.Voice = $voz
  $s.Options.SpeakingRate = [double]::Parse($env:VOZ_RITMO, [Globalization.CultureInfo]::InvariantCulture)
  $op = $s.SynthesizeTextToStreamAsync($env:VOZ_TEXTO)
  $t = $asTask.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($op))
  $t.Wait(-1) | Out-Null
  $flujo = $t.Result
  $ms = New-Object System.IO.MemoryStream
  [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($flujo).CopyTo($ms)
  $ms.Position = 0
  (New-Object System.Media.SoundPlayer $ms).PlaySync()
} else {
  $sap.SelectVoice($vs.Name)
  $sap.Rate = [int]$env:VOZ_VELOCIDAD
  $sap.Speak($env:VOZ_TEXTO)
}
"""

_motor = None            # None = sin comprobar; "" = no hay voz en español; "onecore"/"sapi" = motor de Windows disponible


def _comando_ps():
    return ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _PS]


def _hay_voz_windows():
    """Comprueba (una sola vez) si Windows tiene una voz en español instalada."""
    global _motor
    if _motor is None:
        try:
            r = subprocess.run(_comando_ps(), env=dict(os.environ, VOZ_PROBAR="1"), capture_output=True, text=True,
                               timeout=15, creationflags=0x08000000)
            _motor = (r.stdout or "").strip()
        except Exception:
            _motor = ""
    return bool(_motor)


_PS_MP3 = (
    "Add-Type -AssemblyName presentationCore;"
    "$m = New-Object System.Windows.Media.MediaPlayer;"
    "$m.Open([Uri]$env:VOZ_ARCHIVO); $m.Play();"
    "$t = 0; while (-not $m.NaturalDuration.HasTimeSpan -and $t -lt 50) { Start-Sleep -Milliseconds 100; $t++ };"
    "if ($m.NaturalDuration.HasTimeSpan) { Start-Sleep -Milliseconds ([int]$m.NaturalDuration.TimeSpan.TotalMilliseconds + 400) }"
)
_web_fallo = False       # si la descarga falló (sin internet), se avisa en vez de quedarse mudo
_web_n = 0


def _hablar_web(texto, lento):
    """Alternativa cuando Windows no tiene voz en español: baja el audio de una voz en español y lo reproduce.
    Se usa el servicio de voz de Google Translate (sin instalar nada); los audios se guardan en caché."""
    global _web_fallo, _web_n
    if _web_fallo:
        return False
    carpeta = os.path.join(tempfile.gettempdir(), "senas_app_voz")
    os.makedirs(carpeta, exist_ok=True)
    archivo = os.path.join(carpeta, hashlib.md5((texto + str(lento)).encode("utf-8")).hexdigest() + ".mp3")
    _web_n += 1
    mi = _web_n

    def _trabajo():
        global _web_fallo
        try:
            if not os.path.exists(archivo):
                url = ("https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=es-MX&ttsspeed=%s&q=%s"
                       % ("0.3" if lento else "1", urllib.parse.quote(texto)))
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                datos = urllib.request.urlopen(req, timeout=8).read()
                if len(datos) < 500:
                    raise OSError("audio vacío")
                with open(archivo, "wb") as f:
                    f.write(datos)
            if mi == _web_n:                                  # si ya pidió otro audio, no reproducir este
                _lanzar(["powershell", "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass", "-Command",
                         _PS_MP3], dict(os.environ, VOZ_ARCHIVO=archivo))
        except Exception:
            _web_fallo = True

    threading.Thread(target=_trabajo, daemon=True).start()
    return True


def detener():
    """Corta el audio que esté sonando."""
    global _proc, _web_n
    _web_n += 1
    if _proc is not None and _proc.poll() is None:
        try:
            _proc.terminate()
        except OSError:
            pass
    _proc = None


def _lanzar(cmd, env=None):
    global _proc
    kw = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL, "env": env}
    if os.name == "nt":
        kw["creationflags"] = 0x08000000                      # CREATE_NO_WINDOW: sin ventana negra de consola
    _proc = subprocess.Popen(cmd, **kw)


def hablar(texto, lento=False):
    """Dice 'texto' en voz alta. Devuelve True si se pudo iniciar el audio y False si este equipo no tiene voz."""
    detener()
    try:
        if os.name == "nt":
            if not _hay_voz_windows():                            # sin voz en español: usa la voz por internet (nunca inglés)
                return _hablar_web(texto, lento)
            env = dict(os.environ, VOZ_TEXTO=texto, VOZ_VELOCIDAD="-4" if lento else "-1",
                       VOZ_RITMO="0.7" if lento else "0.92")
            _lanzar(_comando_ps(), env)
            return True
        if sys.platform == "darwin" and shutil.which("say"):
            _lanzar(["say", "-v", "Paulina", "-r", "120" if lento else "175", texto])
            return True
        for exe in ("espeak-ng", "espeak"):
            if shutil.which(exe):
                _lanzar([exe, "-v", "es", "-s", "110" if lento else "150", texto])
                return True
    except OSError:
        pass
    try:                                                      # último recurso: pyttsx3, si está instalado
        import threading
        import pyttsx3

        def _decir():
            motor = pyttsx3.init()
            motor.setProperty("rate", 120 if lento else 170)
            motor.say(texto)
            motor.runAndWait()

        threading.Thread(target=_decir, daemon=True).start()
        return True
    except Exception:
        return False

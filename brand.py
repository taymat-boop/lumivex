"""Identidad del programa: nombre, version y rutas de recursos. Un solo sitio para cambiar el nombre."""
import os, sys

APP_NAME = "Lumivex"
APP_VERSION = "4.0"
APP_ID = "lumivex"
RUN_VALUE = APP_NAME                      # nombre de la entrada de inicio con Windows (registro)
MUTEX = "Local\\LumivexEngine"            # evita dos motores a la vez
LEGACY_RUN_VALUES = ("AlienKeys",)        # nombres antiguos que se limpian al activar/desactivar el inicio automatico

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = bool(getattr(sys, "frozen", False))                      # True en el programa instalado (Lumivex.exe)
# APP_DIR: recursos de solo lectura (assets, perfiles incluidos, scripts). DATA_DIR: lo que se escribe (config, log, perfiles propios).
APP_DIR = HERE
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Lumivex") if FROZEN else HERE
if FROZEN:
    try: os.makedirs(DATA_DIR, exist_ok=True)
    except OSError: pass
ASSETS = os.path.join(HERE, "assets")
ICO = os.path.join(ASSETS, "lumivex.ico")


def logo_path(px=64):
    p = os.path.join(ASSETS, "logo_%d.png" % px)
    return p if os.path.exists(p) else None

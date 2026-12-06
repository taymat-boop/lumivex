"""Lumivex core: geometria del teclado, efectos, capa reactiva, perfiles y configuracion.
Compartido por el motor (engine.py) y la interfaz (gui.py)."""
import os, sys, json, math, time, random, colorsys, ctypes, copy

import brand
HERE = brand.DATA_DIR                                  # carpeta de datos del usuario (en desarrollo, la del programa)
CONFIG_PATH = os.path.join(HERE, "config.json")

# ----------------------------------------------------------------------------- geometria (viene del perfil del dispositivo)
import devices
PROFILE = devices.active()
_lay = PROFILE["keyboard"]["layout"]
# (led, etiqueta, x_centro, y, ancho) en unidades de tecla. y=0 fila de funciones ... y=5 fila inferior.
# opcional 6.o valor = alto de la tecla en filas (los teclados de zonas usan bloques altos)
KEYS = [tuple(k[:5]) for k in _lay["keys"]]
KEYH = {k[0]: (float(k[5]) if len(k) > 5 else 1.0) for k in _lay["keys"]}
GEO = {k[0]: (k[2], k[3] + (KEYH[k[0]] - 1.0) / 2) for k in _lay["keys"]}      # el efecto ve el centro de la tecla
# LEDs que existen en el firmware pero no tienen tecla fisica en este teclado
HIDDEN = [h[0] for h in _lay.get("hidden", [])]
for _led, _x, _y in _lay.get("hidden", []): GEO[_led] = (_x, _y)
ALL_LEDS = sorted(GEO)
XMAX = max(x for x, _ in GEO.values()); XMIN = min(x for x, _ in GEO.values())
XSPAN = max(XMAX + 1.2, max(k[2] + k[4] / 2 for k in _lay["keys"]) + 0.7)      # ancho total en unidades de tecla (incluye bloques anchos)
def nx(led): return (GEO[led][0] - XMIN) / (XMAX - XMIN)
def ny(led): return GEO[led][1] / 5.0

# LED -> codigos de tecla virtual de Windows (solo se consulta si esta pulsada; no se guarda nada)
VK = {int(k): v for k, v in _lay.get("vk", {}).items()}

try:
    _gks = ctypes.windll.user32.GetAsyncKeyState
    _gks.argtypes = [ctypes.c_int]
except Exception:
    _gks = None

# ----------------------------------------------------------------------------- utilidades de color
def hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0, min(1, s)), max(0, min(1, v)))
    return (r * 255, g * 255, b * 255)

def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

def scale(c, k): return (c[0] * k, c[1] * k, c[2] * k)
def clamp8(c): return (max(0, min(255, int(c[0]))), max(0, min(255, int(c[1]))), max(0, min(255, int(c[2]))))
def hexcol(c): return "#%02x%02x%02x" % clamp8(c)
def parse_hex(s): return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))

def _noise(a, b, c):
    return (math.sin(a) + math.sin(b * 1.7 + a * 0.5) + math.sin(c * 2.3 - b) + 3) / 6.0


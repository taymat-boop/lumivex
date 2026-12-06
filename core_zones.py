"""Zonas extra (touchpad, logo de la tapa y logo sobre el teclado): modos de color, calculados por el motor y por la vista previa."""
import math
from core_geo import hsv, mix, scale, GEO, HIDDEN, PROFILE

ZONES = {"touchpad": "Touchpad", "alienhead": "Logo de la tapa", "powerlogo": "Logo sobre el teclado (encendido)"}
# numeros de LED de cada zona segun el perfil del equipo; powerlogo va por animaciones de energia (ver engine.py)
ZONE_LEDS = (PROFILE.get("zones") or {}).get("leds", {})
LED_OF = {n: i for n, i in ZONE_LEDS.items() if n != "powerlogo"}

MODES = {
    "keep":       "No tocar (lo que tenga)",
    "off":        "Apagado",
    "static":     "Color fijo",
    "breathing":  "Respiración",
    "pulse":      "Latido",
    "spectrum":   "Arcoíris",
    "fade2":      "Degradado entre 2 colores",
    "sync":       "Teclado: media de su zona",
    "sync_all":   "Teclado: media de todas las teclas",
    "sync_peak":  "Teclado: color más intenso",
    "a_level":    "Audio: brillo con el volumen",
    "a_bass":     "Audio: brillo con los graves",
    "a_treble":   "Audio: brillo con los agudos",
    "a_beat":     "Audio: destello al ritmo",
    "a_strobe":   "Audio: estrobo alterno al ritmo",
    "a_hue":      "Audio: cambia de color en cada golpe",
    "a_dominant": "Audio: color según la nota dominante",
    "a_color":    "Audio: mezcla graves/medios/agudos (RGB)",
}

# El logo sobre el teclado solo admite animaciones del firmware (no se puede transmitir cuadro a cuadro)
POWER_MODES = {
    "keep":    "No tocar (lo que tenga)",
    "static":  "Color fijo",
    "hwpulse": "Pulso (color ↔ apagado)",
    "hwmorph": "Degradado entre 2 colores",
}

AUDIO_MODES = {m for m in MODES if m.startswith("a_")}
USES_COLOR = {"static", "breathing", "pulse", "fade2", "a_level", "a_bass", "a_treble", "a_beat", "a_strobe", "hwpulse", "hwmorph"}
USES_COLOR2 = {"fade2", "a_beat", "a_strobe", "hwmorph"}
USES_SPEED = {"breathing", "pulse", "spectrum", "fade2"}


def default_zone(color=(0, 150, 255)):
    return {"mode": "keep", "color": list(color), "color2": [255, 0, 120], "speed": 0.5, "brightness": 100,
            "gain": 1.0, "smooth": 0.35, "floor": 0.06}


def default_zones():
    return {"touchpad": default_zone((0, 150, 255)), "alienhead": default_zone((255, 0, 60)), "powerlogo": default_zone((0, 150, 255))}


def zones_need_audio(zones):
    return any(str(z.get("mode", "")).startswith("a_") for z in (zones or {}).values())


# ----------------------------------------------------------------------------- escenas de musica (teclado + zonas a la vez)
# kb: efecto del teclado; cada zona: (modo, color, color2)
SCENES = {
    "sync":    ("Todo sincronizado", "El teclado manda: el touchpad y el logo copian sus colores",
                {"kb": "a_spectrum", "touchpad": ("sync", (0, 200, 255), (255, 0, 120)), "alienhead": ("sync_all", (255, 0, 60), (0, 0, 0)), "powerlogo": ("static", (0, 160, 255), (0, 0, 0))}),
    "beat":    ("Ritmo total", "Todo destella con cada golpe",
                {"kb": "a_beat", "touchpad": ("a_beat", (0, 200, 255), (255, 255, 255)), "alienhead": ("a_beat", (255, 0, 80), (255, 255, 255)), "powerlogo": ("static", (255, 0, 80), (0, 0, 0))}),
    "bassx":   ("Graves y agudos", "Touchpad con los graves, logo de la tapa con los agudos",
                {"kb": "a_spectrum", "touchpad": ("a_bass", (255, 0, 70), (0, 0, 0)), "alienhead": ("a_treble", (0, 220, 255), (0, 0, 0)), "powerlogo": ("static", (170, 0, 255), (0, 0, 0))}),
    "rainbow": ("Arcoíris musical", "Cada golpe cambia el color; la nota dominante tiñe el logo",
                {"kb": "a_colors", "touchpad": ("a_hue", (255, 0, 0), (0, 0, 0)), "alienhead": ("a_dominant", (255, 0, 0), (0, 0, 0)), "powerlogo": ("static", (255, 0, 200), (0, 0, 0))}),
    "strobe":  ("Estrobo", "Destellos duros alternando dos colores",
                {"kb": "a_strobe", "touchpad": ("a_strobe", (255, 255, 255), (0, 90, 255)), "alienhead": ("a_strobe", (255, 0, 60), (255, 255, 255)), "powerlogo": ("static", (255, 255, 255), (0, 0, 0))}),
    "chill":   ("Suave", "El brillo sube y baja con el volumen",
                {"kb": "a_pulse", "touchpad": ("a_level", (80, 120, 255), (0, 0, 0)), "alienhead": ("a_level", (190, 60, 255), (0, 0, 0)), "powerlogo": ("static", (110, 90, 255), (0, 0, 0))}),
}


def apply_scene(prof, key, include_power=False):
    """Aplica una escena al perfil: efecto del teclado + modo/colores de cada zona."""
    name, desc, d = SCENES[key]
    prof["base"]["type"] = d["kb"]
    for zn in ("touchpad", "alienhead"):
        mode, c1, c2 = d[zn]
        prof["zones"][zn].update(mode=mode, color=list(c1), color2=list(c2))
    if include_power:
        mode, c1, c2 = d["powerlogo"]
        prof["zones"]["powerlogo"].update(mode=mode, color=list(c1), color2=list(c2))


# ----------------------------------------------------------------------------- color por zona
def _kb_avg(cols, region):
    """Color medio del teclado: 'bottom' (fila inferior), 'top' (fila superior) o 'all'."""
    r = g = b = n = 0
    for led, (x, y) in GEO.items():
        if led in HIDDEN: continue
        if region == "all" or (region == "bottom" and y >= 4.3) or (region == "top" and y < 1.2):
            c = cols.get(led)
            if c: r += c[0]; g += c[1]; b += c[2]; n += 1
    if not n and region != "all": return _kb_avg(cols, "all")          # teclados de zonas: no hay filas
    return (r / n, g / n, b / n) if n else (0, 0, 0)


def _kb_peak(cols):
    """Color de la tecla mas intensa (brillo x saturacion)."""
    best = None; bs = -1
    for led, c in cols.items():
        if led in HIDDEN: continue
        mx = max(c); mn = min(c)
        s = mx * (0.35 + 0.65 * ((mx - mn) / mx if mx else 0))
        if s > bs: bs = s; best = c
    return best or (0, 0, 0)


def _env(st, key, v, smooth, dt):
    """Envolvente: sube al instante, baja con una constante de tiempo (suavizado)."""
    prev = st.get(key, 0.0)
    tau = 0.03 + smooth * 0.7
    out = v if v >= prev else prev + (v - prev) * (1 - math.exp(-dt / tau))
    st[key] = out
    return out


def zone_color(name, z, t, au=None, cols=None, st=None):
    """Color (r,g,b) de una zona en el instante t, o None si no hay que tocarla. `st` = estado persistente por zona."""
    mode = z.get("mode", "keep")
    if mode == "keep": return None
    if st is None: st = {}
    dt = max(0.001, min(0.2, t - st.get("t", t - 0.04))); st["t"] = t
    col = tuple(z.get("color", (255, 255, 255))); col2 = tuple(z.get("color2", (0, 0, 0)))
    sp = max(0.05, float(z.get("speed", 0.5)))
    gain = float(z.get("gain", 1.0)); smooth = float(z.get("smooth", 0.35)); floor = float(z.get("floor", 0.06))

    def lvl(v):                                          # brillo con suelo y suavizado
        return floor + (1 - floor) * min(1.0, _env(st, "e", max(0.0, v) * gain, smooth, dt))

    if mode == "off": c = (0, 0, 0)
    elif mode == "static": c = col
    elif mode == "hwpulse": c = scale(col, 0.08 + 0.92 * (math.sin(t * 3.1) + 1) / 2)
    elif mode == "hwmorph": c = mix(col, col2, (math.sin(t * 3.1) + 1) / 2)
    elif mode == "breathing":
        k = (math.sin(t * sp * 2.2 - math.pi / 2) + 1) / 2; c = scale(col, 0.04 + 0.96 * k * k)
    elif mode == "pulse":
        ph = (t * sp * 0.9) % 1.0
        k = max(math.exp(-ph * 9), 0.75 * math.exp(-max(0, ph - 0.28) * 9) if ph > 0.28 else 0)
        c = scale(col, 0.05 + 0.95 * k)
    elif mode == "spectrum": c = hsv((t * sp * 0.15 + (0.0 if name == "touchpad" else 0.35)) % 1.0, 1, 1)
    elif mode == "fade2":
        k = (math.sin(t * sp * 1.6) + 1) / 2; c = mix(col, col2, k)
    elif mode == "sync": c = _kb_avg(cols or {}, "bottom" if name == "touchpad" else "top")
    elif mode == "sync_all": c = _kb_avg(cols or {}, "all")
    elif mode == "sync_peak": c = _kb_peak(cols or {})
    elif mode == "a_level": c = scale(col, lvl(au.level if au else 0.0))
    elif mode == "a_bass": c = scale(col, lvl(au.bass if au else 0.0))
    elif mode == "a_treble": c = scale(col, lvl(au.treble if au else 0.0))
    elif mode == "a_beat":
        b = _env(st, "e", (au.beat if au else 0.0) * gain, smooth * 0.5, dt)
        c = mix(scale(col, floor), col2 if sum(col2) > 0 else (255, 255, 255), min(1.0, b))
    elif mode == "a_strobe":
        if au and au.beats != st.get("lb", au.beats): st["fl"] = 1.0; st["alt"] = 1 - st.get("alt", 0)
        st["lb"] = au.beats if au else 0
        st["fl"] = max(0.0, st.get("fl", 0.0) - dt * (14.0 - 10.0 * smooth))
        c = scale(col2 if st.get("alt", 0) else col, min(1.0, st["fl"] * gain))
        c = tuple(max(a, b * floor * 0.5) for a, b in zip(c, col))
    elif mode == "a_hue":
        if au and au.beats != st.get("lb", au.beats): st["h"] = (st.get("h", 0.0) + 0.12) % 1.0
        st["lb"] = au.beats if au else 0
        c = scale(hsv(st.get("h", 0.0), 1, 1), lvl(au.level if au else 0.0))
    elif mode == "a_dominant":
        if au:
            bands = au.bands; i = max(range(len(bands)), key=lambda k: bands[k])
            tgt = i / len(bands) * 0.85
            h = st.get("h", tgt); d = ((tgt - h + 0.5) % 1.0) - 0.5; h = (h + d * min(1.0, dt * (3 + 12 * (1 - smooth)))) % 1.0; st["h"] = h
        else: h = st.get("h", 0.0)
        c = scale(hsv(h, 1, 1), lvl(au.level if au else 0.0))
    elif mode == "a_color":
        if au:
            tot = au.bass + au.mid + au.treble + 1e-3; lv = _env(st, "e", au.level * gain, smooth, dt)
            c = tuple(min(255, int(255 * v / tot * 1.6 * (floor + (1 - floor) * lv))) for v in (au.bass, au.mid, au.treble))
        else: c = (0, 0, 0)
    else: return None
    k = max(0.0, min(1.0, float(z.get("brightness", 100)) / 100.0))
    return (int(c[0] * k), int(c[1] * k), int(c[2] * k))

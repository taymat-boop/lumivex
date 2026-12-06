"""Lumivex core: paletas, efectos (movimiento y audio), capa reactiva, perfiles y configuracion.
Compartido por el motor (engine.py) y la interfaz (gui.py)."""
import os, sys, json, math, time, random, copy
from core_geo import *
from core_geo import _noise, _gks, HERE, CONFIG_PATH
from core_zones import default_zones, zones_need_audio

# ----------------------------------------------------------------------------- paletas
PALETTES = {
    "rainbow": ("Arcoíris", None),
    "ocean":   ("Océano", [(0, 40, 140), (0, 150, 255), (0, 255, 200), (0, 90, 200)]),
    "sunset":  ("Atardecer", [(255, 70, 0), (255, 0, 110), (130, 0, 210), (255, 0, 110)]),
    "neon":    ("Neón", [(255, 0, 200), (0, 255, 255), (130, 0, 255), (0, 255, 120)]),
    "forest":  ("Bosque", [(0, 90, 20), (60, 230, 60), (200, 255, 100), (20, 150, 40)]),
    "ice":     ("Hielo", [(210, 245, 255), (70, 150, 255), (255, 255, 255), (120, 200, 255)]),
    "lava":    ("Lava", [(60, 0, 0), (255, 30, 0), (255, 210, 0), (255, 60, 0)]),
    "sakura":  ("Sakura", [(255, 130, 190), (255, 235, 245), (225, 80, 165), (255, 170, 210)]),
    "galaxy":  ("Galaxia", [(8, 0, 40), (100, 0, 210), (255, 60, 200), (30, 20, 140)]),
    "toxic":   ("Tóxico", [(0, 255, 60), (210, 255, 0), (0, 110, 45), (120, 255, 0)]),
    "matrix":  ("Matrix", [(0, 30, 0), (0, 255, 70), (190, 255, 205), (0, 120, 30)]),
    "gold":    ("Dorado", [(120, 60, 0), (255, 190, 0), (255, 240, 150), (200, 120, 0)]),
    "custom":  ("Personalizada (3 colores)", None),
}

def pal(name, x, p=None):
    """Color de la paleta en la posicion x (ciclica 0..1)."""
    x = x % 1.0
    if name == "rainbow": return hsv(x, 1, 1)
    if name == "custom":
        stops = [tuple(p["color1"]), tuple(p["color2"]), tuple(p["color3"])] if p else [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
    else:
        stops = PALETTES.get(name, PALETTES["ocean"])[1]
    n = len(stops); f = x * n; i = int(f) % n
    k = f - int(f); k = k * k * (3 - 2 * k)
    return mix(stops[i], stops[(i + 1) % n], k)

def pcol(p, x): return pal(p["palette"], x, p)

# ----------------------------------------------------------------------------- utilidades de forma
CX, CY = 9.5, 2.5
def dist_c(l):
    x, y = GEO[l]; return math.hypot(x - CX, (y - CY) * 1.6)

def proj(l, angle):
    a = math.radians(angle)
    return nx(l) * math.cos(a) + ny(l) * math.sin(a) * 0.35

def tri(x): x = x % 2.0; return x if x <= 1 else 2 - x

# ----------------------------------------------------------------------------- efectos de movimiento
# f(ph, p, st, au) -> {led: (r,g,b)}.  ph = fase acumulada (ciclos); st["dt"] = dt efectivo (ya escalado por velocidad)
def fx_wave(ph, p, st, au):
    return {l: pcol(p, proj(l, p["angle"]) * p["scale"] - ph) for l in ALL_LEDS}

def fx_cycle(ph, p, st, au):
    c = pcol(p, ph); return {l: c for l in ALL_LEDS}

def fx_static(ph, p, st, au):
    c = tuple(p["color1"]); return {l: c for l in ALL_LEDS}

def fx_breathing(ph, p, st, au):
    k = 0.5 - 0.5 * math.cos(2 * math.pi * ph)
    c = scale(pcol(p, ph * 0.25), 0.04 + 0.96 * k)
    return {l: c for l in ALL_LEDS}

def fx_scanner(ph, p, st, au):
    w = 0.08 + 0.12 * p["scale"]; pos = tri(ph) * 1.0
    c = pcol(p, ph * 0.3)
    return {l: scale(c, max(0.0, 1 - abs(nx(l) - pos) / w) ** 1.3) for l in ALL_LEDS}

def fx_comet(ph, p, st, au):
    out = {l: (0, 0, 0) for l in ALL_LEDS}
    for l in ALL_LEDS:
        x, y = GEO[l]; best = 0.0; row = int(round(y))
        pos = ((ph * 1.6 + row * 0.37) % 1.35) * (XMAX - XMIN) + XMIN
        d = pos - x
        if 0 <= d < 7 * p["scale"] + 1: best = (1 - d / (7 * p["scale"] + 1)) ** 2
        out[l] = scale(pcol(p, nx(l) * 0.5 + row * 0.15 + ph * 0.1), best)
    return out

def fx_plasma(ph, p, st, au):
    out = {}
    a = ph * 2 * math.pi
    for l in ALL_LEDS:
        x, y = nx(l) * p["scale"], ny(l) * p["scale"]
        v = (math.sin(x * 6 + a) + math.sin(y * 9 - a * 0.8) + math.sin((x + y) * 5 + a * 0.6) + math.sin(math.hypot(x - 0.5, y - 0.5) * 10 - a)) / 4
        out[l] = pcol(p, v * 0.5 + 0.5 + ph * 0.05)
    return out

def fx_radial(ph, p, st, au):
    return {l: pcol(p, dist_c(l) / 12.0 * p["scale"] * 2 - ph) for l in ALL_LEDS}

def fx_spiral(ph, p, st, au):
    out = {}
    for l in ALL_LEDS:
        x, y = GEO[l]; a = math.atan2((y - CY) * 1.6, x - CX) / (2 * math.pi)
        out[l] = pcol(p, a * 2 + dist_c(l) / 12.0 * p["scale"] - ph)
    return out

def _drops(st, key, dt, ncols, density, speed_mul, rows=6.0):
    cols = st.setdefault(key, {})
    for c in range(ncols):
        d = cols.get(c)
        if d is None:
            if random.random() < 0.02 * density: cols[c] = [random.uniform(-1.5, 0), random.uniform(0.7, 1.5), random.random()]
        else:
            d[0] += dt * 5.5 * speed_mul * d[1]
            if d[0] > rows + 4: cols.pop(c)
    return cols

def fx_rain(ph, p, st, au):
    cols = _drops(st, "rain", st.get("dt", 0.02), 23, p["density"], 1.0)
    out = {}
    for l in ALL_LEDS:
        x, y = GEO[l]; d = cols.get(int(round(x))); k = 0.0; hue = 0.0
        if d:
            dist = d[0] - y
            if 0 <= dist < 4: k = (1 - dist / 4) ** 1.4; hue = d[2]
        out[l] = scale(pcol(p, hue), k)
    return out

def fx_matrix(ph, p, st, au):
    cols = _drops(st, "mx", st.get("dt", 0.02), 23, p["density"], 1.0)
    out = {}
    for l in ALL_LEDS:
        x, y = GEO[l]; d = cols.get(int(round(x))); k = 0.0
        if d:
            dist = d[0] - y
            if 0 <= dist < 4: k = 1.0 if dist < 0.5 else (1 - dist / 4) ** 1.6
        out[l] = mix(pcol(p, 0.02), pcol(p, 0.4 + 0.2 * k), k) if k > 0 else scale(pcol(p, 0.02), 0.25)
    return out

def fx_fire(ph, p, st, au):
    t = ph * 3; out = {}
    for l in ALL_LEDS:
        n = _noise(nx(l) * 13 + t, ny(l) * 5 - t * 1.6, nx(l) * 7 + t * 0.7)
        heat = max(0.0, min(1.0, ny(l) * 1.25 + n * 0.9 - 0.65))
        out[l] = pal("lava", heat * 0.5 + 0.02) if heat > 0 else (0, 0, 0)
        out[l] = scale(out[l], min(1.0, heat * 2.2))
    return out

def fx_aurora(ph, p, st, au):
    out = {}; a2 = ph * 2 * math.pi
    for l in ALL_LEDS:
        a = 0.5 + 0.5 * math.sin(nx(l) * 3 * p["scale"] + a2)
        b = 0.5 + 0.5 * math.sin(nx(l) * 5 - a2 * 1.3 + ny(l) * 2.5)
        out[l] = scale(pcol(p, 0.1 + 0.35 * a + ph * 0.02), 0.2 + 0.8 * b)
    return out

def fx_stars(ph, p, st, au):
    tw = st.setdefault("tw", {l: (random.uniform(0, 6.28), random.uniform(0.6, 1.6), random.random()) for l in ALL_LEDS})
    out = {}
    for l in ALL_LEDS:
        a, f, h = tw[l]
        k = max(0.0, math.sin(a + ph * 6.28 * f)) ** (8 / max(0.3, p["scale"]))
        out[l] = scale(pcol(p, h), k)
    return out

def fx_sparkle(ph, p, st, au):
    sp = st.setdefault("sp", {})
    dt = st.get("dt", 0.02)
    for l in list(sp):
        sp[l] -= dt * 2.5
        if sp[l] <= 0: del sp[l]
    if random.random() < min(1.0, 0.5 * p["density"] * 0.3 + 0.15) and len(sp) < 30: sp[random.choice(ALL_LEDS)] = 1.0
    out = {}
    for l in ALL_LEDS:
        bg = scale(pcol(p, proj(l, p["angle"]) * p["scale"] - ph), 0.35)
        out[l] = mix(bg, (255, 255, 255), sp.get(l, 0.0))
    return out

def fx_lightning(ph, p, st, au):
    dt = st.get("dt", 0.02)
    f = st.setdefault("fl", [0.0, 0.0, 3.0])        # intensidad, retardo, siguiente
    f[2] -= dt
    if f[2] <= 0: f[0] = 1.0; f[2] = random.uniform(1.5, 5.0) / max(0.3, p["density"]); f[1] = random.randint(1, 3)
    f[0] = max(0.0, f[0] - dt * 5)
    fl = f[0] * (0.6 + 0.4 * random.random())
    out = {}
    for l in ALL_LEDS:
        base = scale(pcol(p, 0.6 + nx(l) * 0.1), 0.12)
        out[l] = mix(base, (230, 235, 255), fl * (0.5 + 0.5 * (1 - abs(nx(l) - 0.5))))
    return out

def fx_heartbeat(ph, p, st, au):
    x = ph % 1.0
    k = max(0.0, 1 - abs(x - 0.1) / 0.09) + 0.7 * max(0.0, 1 - abs(x - 0.30) / 0.1)
    c = scale(pcol(p, 0.0), 0.05 + 0.95 * min(1, k))
    return {l: scale(c, 1 - 0.35 * dist_c(l) / 12.0) for l in ALL_LEDS}

def fx_fireworks(ph, p, st, au):
    bursts = st.setdefault("fw", [])
    dt = st.get("dt", 0.02)
    if random.random() < 0.025 * p["density"]:
        bursts.append([random.uniform(2, 17), random.uniform(0.5, 4.5), 0.0, random.random()])
    for b in bursts: b[2] += dt
    bursts[:] = [b for b in bursts if b[2] < 1.2]
    out = {l: (0, 0, 0) for l in ALL_LEDS}
    for l in ALL_LEDS:
        x, y = GEO[l]; best = (0, 0.0)
        for bx, by, age, h in bursts:
            ring = max(0.0, 1 - abs(math.hypot(x - bx, (y - by) * 1.3) - age * 8 * p["scale"]) / 1.4) * (1 - age / 1.2)
            if ring > best[1]: best = (h, ring)
        if best[1] > 0: out[l] = scale(pcol(p, best[0]), best[1])
    return out

def fx_stripes(ph, p, st, au):
    out = {}
    for l in ALL_LEDS:
        v = proj(l, p["angle"]) * 8 * p["scale"] - ph * 8
        k = 1.0 if (v % 2.0) < 1.0 else 0.0
        out[l] = scale(pcol(p, int(v // 2) * 0.17 + ph * 0.3), 0.15 + 0.85 * k)
    return out

def fx_checker(ph, p, st, au):
    out = {}
    for l in ALL_LEDS:
        x, y = GEO[l]; k = (int(x / 2 + ph * 4) + int(y)) % 2
        out[l] = scale(pcol(p, nx(l) + ph * 0.3), 0.1 + 0.9 * k)
    return out

def fx_custom(ph, p, st, au):
    paint = p.get("paint", {}); bg = tuple(p["color2"])
    return {l: tuple(paint[str(l)]) if str(l) in paint else bg for l in ALL_LEDS}

# ----------------------------------------------------------------------------- efectos de audio
def _col_band(l):
    x = GEO[l][0]; return max(0, min(23, int(round((x - XMIN) / (XMAX - XMIN) * 23))))

def fx_a_spectrum(ph, p, st, au):
    out = {}
    for l in ALL_LEDS:
        v = au.bands[_col_band(l)] if au else 0.0
        h = (5.0 - GEO[l][1]) / 5.0                       # 0 abajo .. 1 arriba
        k = max(0.0, min(1.0, (v - h) * 5 + 0.5)) if v > 0.02 else 0.0
        out[l] = scale(pcol(p, nx(l) * p["scale"] + h * 0.3 + ph * 0.1), k)
    return out

def fx_a_vu(ph, p, st, au):
    v = au.level if au else 0.0
    pk = st.get("pk", 0.0); pk = max(v, pk - st.get("dt", 0.02) * 0.6); st["pk"] = pk
    out = {}
    for l in ALL_LEDS:
        h = (5.0 - GEO[l][1]) / 5.0
        k = max(0.0, min(1.0, (v - h) * 5 + 0.5)) if v > 0.02 else 0.0
        if abs(h - pk) < 0.11: k = max(k, 1.0)
        out[l] = scale(pcol(p, h * 0.5 + ph * 0.1), k)
    return out

def fx_a_beat(ph, p, st, au):
    b = au.beat if au else 0.0
    return {l: mix(scale(pcol(p, proj(l, p["angle"]) * p["scale"] - ph), 0.12), pcol(p, nx(l) + ph * 0.5), min(1.0, b * 1.2)) for l in ALL_LEDS}

def fx_a_rings(ph, p, st, au):
    rings = st.setdefault("rg", [])
    dt = st.get("dt", 0.02)
    if au and au.beats != st.get("lb", 0): st["lb"] = au.beats; rings.append([0.0, random.random()])
    for r in rings: r[0] += dt * 0.9
    rings[:] = [r for r in rings if r[0] < 1.1]
    out = {}
    for l in ALL_LEDS:
        d = dist_c(l) / 12.0; best = (0, 0.0)
        for age, h in rings:
            k = max(0.0, 1 - abs(d - age) / (0.12 * p["scale"] + 0.05)) * (1 - age / 1.1)
            if k > best[1]: best = (h, k)
        base = scale(pcol(p, d - ph), 0.08)
        out[l] = mix(base, pcol(p, best[0] + ph), best[1]) if best[1] else base
    return out

def fx_a_colors(ph, p, st, au):
    out = {}
    for l in ALL_LEDS:
        v = au.bands[_col_band(l)] if au else 0.0
        out[l] = scale(pcol(p, nx(l) * p["scale"] + ph * 0.3 + v * 0.25), 0.08 + 0.92 * min(1.0, v * 1.1))
    return out

def fx_a_pulse(ph, p, st, au):
    k = (au.bass * 0.7 + au.beat * 0.5) if au else 0.0
    return {l: scale(pcol(p, dist_c(l) / 14.0 - ph), 0.05 + 0.95 * min(1.0, k * (1 - 0.3 * dist_c(l) / 12.0))) for l in ALL_LEDS}

def fx_a_strobe(ph, p, st, au):
    dt = st.get("dt", 0.02)
    if au and au.beats != st.get("lb", au.beats): st["fl"] = 1.0; st["h"] = (st.get("h", 0.0) + 0.13) % 1.0
    st["lb"] = au.beats if au else 0
    st["fl"] = max(0.0, st.get("fl", 0.0) - dt * 5.5)
    fl = st["fl"]
    return {l: scale(pcol(p, st.get("h", 0.0) + nx(l) * 0.25 * p["scale"] + ph * 0.05), 0.03 + 0.97 * fl) for l in ALL_LEDS}

def fx_a_waterfall(ph, p, st, au):
    hist = st.setdefault("hist", [[0.0] * 24 for _ in range(6)])
    st["acc"] = st.get("acc", 0.0) + st.get("dt", 0.02)
    if st["acc"] > 0.07:
        st["acc"] = 0.0; hist.insert(0, list(au.bands) if au else [0.0] * 24); del hist[6:]
    out = {}
    for l in ALL_LEDS:
        row = max(0, min(5, int(GEO[l][1]))); v = hist[row][_col_band(l)]
        out[l] = scale(pcol(p, nx(l) * p["scale"] + row * 0.07 + ph * 0.1), min(1.0, v * 1.15) ** 1.4)
    return out

def fx_a_fire(ph, p, st, au):
    out = {}
    for l in ALL_LEDS:
        v = (au.bands[_col_band(l)] * 0.6 + au.bass * 0.5) if au else 0.0
        hy = (5.0 - GEO[l][1]) / 5.0                         # 0 abajo .. 1 arriba
        heat = v * 1.25 - hy * 0.85 + 0.12 * math.sin(ph * 9 + GEO[l][0] * 1.7 + hy * 3)
        heat = max(0.0, min(1.0, heat + 0.12))
        out[l] = (255 * min(1.0, heat * 1.7), 255 * max(0.0, heat - 0.35) * 1.5, 255 * max(0.0, heat - 0.88) * 4) if heat > 0.05 else (0, 0, 0)
    return out

# id: (nombre, funcion, parametros, categoria)
EFFECTS = {
    "wave":      ("Onda de color", fx_wave, ["speed", "scale", "angle", "palette"], "Movimiento"),
    "radial":    ("Pulso desde el centro", fx_radial, ["speed", "scale", "palette"], "Movimiento"),
    "spiral":    ("Espiral", fx_spiral, ["speed", "scale", "palette"], "Movimiento"),
    "plasma":    ("Plasma", fx_plasma, ["speed", "scale", "palette"], "Movimiento"),
    "stripes":   ("Franjas", fx_stripes, ["speed", "scale", "angle", "palette"], "Movimiento"),
    "checker":   ("Tablero", fx_checker, ["speed", "palette"], "Movimiento"),
    "scanner":   ("Escáner", fx_scanner, ["speed", "scale", "palette"], "Movimiento"),
    "comet":     ("Cometas", fx_comet, ["speed", "scale", "palette"], "Movimiento"),
    "cycle":     ("Ciclo de color", fx_cycle, ["speed", "palette"], "Calmados"),
    "breathing": ("Respiración", fx_breathing, ["speed", "palette"], "Calmados"),
    "heartbeat": ("Latido", fx_heartbeat, ["speed", "palette"], "Calmados"),
    "aurora":    ("Aurora", fx_aurora, ["speed", "scale", "palette"], "Calmados"),
    "static":    ("Color fijo", fx_static, ["color1"], "Calmados"),
    "fire":      ("Fuego", fx_fire, ["speed"], "Naturaleza"),
    "rain":      ("Lluvia de colores", fx_rain, ["speed", "density", "palette"], "Naturaleza"),
    "matrix":    ("Lluvia Matrix", fx_matrix, ["speed", "density", "palette"], "Naturaleza"),
    "lightning": ("Tormenta", fx_lightning, ["speed", "density", "palette"], "Naturaleza"),
    "stars":     ("Estrellas", fx_stars, ["speed", "scale", "palette"], "Naturaleza"),
    "sparkle":   ("Destellos", fx_sparkle, ["speed", "scale", "angle", "density", "palette"], "Naturaleza"),
    "fireworks": ("Fuegos artificiales", fx_fireworks, ["speed", "scale", "density", "palette"], "Naturaleza"),
    "a_spectrum": ("Ecualizador (espectro)", fx_a_spectrum, ["scale", "speed", "palette"], "Audio"),
    "a_vu":      ("Medidor de volumen", fx_a_vu, ["speed", "palette"], "Audio"),
    "a_beat":    ("Flash al ritmo", fx_a_beat, ["speed", "scale", "angle", "palette"], "Audio"),
    "a_rings":   ("Ondas al ritmo", fx_a_rings, ["speed", "scale", "palette"], "Audio"),
    "a_colors":  ("Color por frecuencia", fx_a_colors, ["speed", "scale", "palette"], "Audio"),
    "a_pulse":   ("Pulso con los graves", fx_a_pulse, ["speed", "palette"], "Audio"),
    "a_strobe":  ("Estrobo al ritmo", fx_a_strobe, ["scale", "speed", "palette"], "Audio"),
    "a_waterfall": ("Cascada de frecuencias", fx_a_waterfall, ["scale", "speed", "palette"], "Audio"),
    "a_fire":    ("Fuego musical", fx_a_fire, ["speed"], "Audio"),
    "custom":    ("Personalizado (pintar teclas)", fx_custom, ["color2"], "Personalizado"),
}
CATEGORIES = ["Movimiento", "Calmados", "Naturaleza", "Audio", "Personalizado"]
REACTIVES = {"none": "Ninguna", "ripples": "Ondas al pulsar", "glow": "La tecla pulsada se ilumina", "both": "Ondas + brillo de tecla"}

def needs_audio(prof):
    a = prof.get("audio", {})
    return (prof["base"]["type"].startswith("a_") or a.get("bright_pulse", 0) > 0 or a.get("speed_boost", 0) > 0
            or a.get("beat_flash", 0) > 0 or zones_need_audio(prof.get("zones")))

# ----------------------------------------------------------------------------- perfiles
def default_profile():
    return {
        "base": {"type": "wave", "speed": 0.25, "scale": 1.0, "angle": 0, "palette": "rainbow",
                 "color1": [255, 0, 80], "color2": [0, 0, 0], "color3": [0, 120, 255],
                 "density": 1.0, "reverse": False, "level": 0.55, "paint": {}},
        "reactive": {"type": "ripples", "color_mode": "white", "color": [255, 255, 255], "speed": 9.0, "width": 1.7, "life": 1.1},
        "audio": {"sensitivity": 1.0, "bright_pulse": 0.0, "speed_boost": 0.0, "beat_flash": 0.0},
        "fixed": {str(l): [255, 0, 0] for l in (43, 62, 63, 64, 74, 105, 107, 110)},
        "brightness": 100,
        "zones": default_zones(),
    }

def default_settings():
    return {"fps": 45, "idle_minutes": 0, "idle_mode": "off", "hotkeys": True, "tray": True, "app_rules": {}}

def default_config():
    return {"active": "Mi perfil", "profiles": {"Mi perfil": default_profile()}, "settings": default_settings()}

def _merge(dst, src):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict) and k not in ("fixed", "paint"): _merge(dst[k], v)
        else: dst[k] = v
    return dst

_LEGACY = {"rainbow": "wave", "gradient": "wave"}
def normalize_profile(p):
    p = copy.deepcopy(p or {})
    b = p.get("base", {})
    if b.get("type") in _LEGACY: b["type"] = _LEGACY[b["type"]]
    if b.get("type") not in EFFECTS: b["type"] = "wave"
    r = p.get("reactive", {})
    if r.get("color_mode") == "rainbow": r["color_mode"] = "palette"
    return _merge(default_profile(), p)

def load_config():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f: c = json.load(f)
    except Exception:
        c = default_config()
    c["settings"] = _merge(default_settings(), c.get("settings", {}))
    if not c.get("profiles"): c["profiles"] = {"Mi perfil": default_profile()}
    c["profiles"] = {n: normalize_profile(p) for n, p in c["profiles"].items()}
    if c.get("active") not in c["profiles"]: c["active"] = next(iter(c["profiles"]))
    return c

def save_config(c):
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(c, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CONFIG_PATH)

# ----------------------------------------------------------------------------- renderizador
class _NoAudio:
    level = bass = mid = treble = beat = 0.0; beats = 0; bands = [0.0] * 24
NOAUDIO = _NoAudio()

class Renderer:
    """Calcula el color de cada LED. Mantiene fase de animacion, ondas de pulsacion y estado de efectos."""
    def __init__(self, poll=True):
        self.st = {}; self.ripples = []; self.glows = {}; self.prev = {}; self.poll = poll
        self.ph = 0.0; self.last_t = None; self.last_type = None

    def _poll_keys(self, t):
        if not (self.poll and _gks): return
        for led, vks in VK.items():
            down = any(_gks(v) & 0x8000 for v in vks)
            if down and not self.prev.get(led, False): self.press(led, t)
            self.prev[led] = down
            if down: self.glows[led] = t

    def press(self, led, t):
        if led in GEO:
            self.ripples.append((GEO[led][0], GEO[led][1], t)); del self.ripples[:-24]; self.glows[led] = t

    def frame(self, t, prof, au=None):
        au = au or NOAUDIO
        b = prof["base"]; a = prof.get("audio", {})
        dt = 0.0 if self.last_t is None else max(0.0, min(0.2, t - self.last_t)); self.last_t = t
        if b["type"] != self.last_type: self.st = {}; self.last_type = b["type"]
        sp = b["speed"] * (1.0 + a.get("speed_boost", 0.0) * au.level * 3.0)
        d_eff = dt * sp * (-1 if b.get("reverse") else 1)
        self.ph += d_eff; self.st["dt"] = abs(d_eff)
        eff = EFFECTS[b["type"]][1]
        cols = eff(self.ph, b, self.st, au)
        lvl = b.get("level", 1.0)
        bp = a.get("bright_pulse", 0.0)
        k = lvl * ((1 - bp) + bp * (0.15 + 0.85 * min(1.0, au.bass * 1.2 + au.beat * 0.4)))
        cols = {l: scale(c, k) for l, c in cols.items()}
        bf = a.get("beat_flash", 0.0)
        if bf > 0 and au.beat > 0:
            cols = {l: mix(c, (255, 255, 255), bf * au.beat * 0.8) for l, c in cols.items()}
        r = prof["reactive"]; rt = r["type"]
        self._poll_keys(t)
        if rt != "none":
            def ccol(led, age):
                m = r["color_mode"]
                if m == "palette": return pcol(b, age * 0.6 + nx(led))
                if m == "custom": return tuple(r["color"])
                return (255, 255, 255)
            if rt in ("ripples", "both"):
                self.ripples = [x for x in self.ripples if t - x[2] < r["life"]]
                for led in ALL_LEDS:
                    lx, ly = GEO[led]; amp = 0.0; ag = 0
                    for (x, y, t0) in self.ripples:
                        age = t - t0
                        ring = max(0.0, 1.0 - abs(math.hypot(lx - x, ly - y) - age * r["speed"]) / r["width"]) * (1.0 - age / r["life"])
                        if ring > amp: amp, ag = ring, age
                    if amp > 0: cols[led] = mix(cols[led], ccol(led, ag), amp)
            if rt in ("glow", "both"):
                for led, t0 in list(self.glows.items()):
                    age = t - t0
                    if age > r["life"]: del self.glows[led]; continue
                    if led in cols: cols[led] = mix(cols[led], ccol(led, age), 1.0 - age / r["life"])
        for kk, c in prof.get("fixed", {}).items():
            if int(kk) in cols: cols[int(kk)] = tuple(c)
        g = prof.get("brightness", 100) / 100.0
        return {l: clamp8(scale(c, g)) for l, c in cols.items()}

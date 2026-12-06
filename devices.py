"""Perfiles de dispositivo y deteccion automatica.
Cada modelo soportado es un archivo devices/*.json con sus IDs USB, protocolo, mapa de teclas y numeros de LED.
Para soportar un equipo nuevo basta anadir su archivo; no hay que tocar el codigo.

Uso:  python devices.py          -> muestra que equipo se detecta y los dispositivos HID presentes
Variable LUMIVEX_DEVICE=<id>   -> fuerza un perfil (pruebas sin el hardware)."""
import os, json, glob
import brand

HERE = brand.APP_DIR
DEV_DIR = os.environ.get("LUMIVEX_DEVICES_DIR") or os.path.join(HERE, "devices")          # perfiles incluidos con el programa
USER_DEV_DIR = os.environ.get("LUMIVEX_DEVICES_DIR") or os.path.join(brand.DATA_DIR, "devices")   # perfiles que crea o importa el usuario


def profile_path(pid):
    """Ruta del archivo de un perfil de equipo (el del usuario tiene prioridad)."""
    for d in (USER_DEV_DIR, DEV_DIR):
        p = os.path.join(d, pid + ".json")
        if os.path.exists(p): return p
    return None
DEFAULT_ID = "alienware_m16_r2"
KB_PROTOCOLS = {"darfon_cc8c", "alienfx_v4"}          # protocolos de teclado que el motor sabe hablar
ZONE_PROTOCOLS = {"alienfx_v4"}         # protocolos de zonas extra (touchpad / logos)

AWV = {0x187C}                           # fabricante de los controladores AlienFX de Alienware
VENDOR_NAMES = {0x187C: "AlienFX (Alienware)", 0x0D62: "Darfon (teclados)"}
_cache = {}


def _hex(v): return int(str(v), 16)


def load_profiles():
    """{id: perfil}. Los archivos con errores se ignoran (y se anotan en _errors)."""
    if "profiles" in _cache: return _cache["profiles"]
    out = {}; errs = []
    files = sorted(glob.glob(os.path.join(DEV_DIR, "*.json")))
    if USER_DEV_DIR != DEV_DIR: files += sorted(glob.glob(os.path.join(USER_DEV_DIR, "*.json")))   # los del usuario van despues y pisan a los incluidos
    for p in files:
        try:
            d = json.load(open(p, encoding="utf-8"))
            if "id" not in d or "keyboard" not in d: raise ValueError("falta 'id' o 'keyboard'")
            out[d["id"]] = d
        except Exception as e:
            errs.append("%s: %s" % (os.path.basename(p), e))
    _cache["profiles"] = out; _cache["errors"] = errs
    return out


def _present(block, ids):
    return bool(block) and (_hex(block["vid"]), _hex(block["pid"])) in ids


def detect(force=False):
    """Devuelve {profile, keyboard, zones, supported, ids, forced}.
    keyboard/zones = True si ese controlador esta conectado y su protocolo es soportado.
    profile = None si no se reconoce ningun equipo."""
    if "detect" in _cache and not force: return _cache["detect"]
    profiles = load_profiles()
    forced = os.environ.get("LUMIVEX_DEVICE") or os.environ.get("ALIENKEYS_DEVICE")
    try:
        from kbhid import list_hid_ids
        ids = list_hid_ids()
    except Exception:
        ids = set()
    best = None; best_score = 0
    for p in profiles.values():
        kb = p["keyboard"]; zn = p.get("zones")
        k_ok = _present(kb, ids) and kb.get("protocol") in KB_PROTOCOLS
        z_ok = _present(zn, ids) and zn.get("protocol") in ZONE_PROTOCOLS
        score = (2 if k_ok else 0) + (1 if z_ok else 0)
        if score > best_score: best, best_score, best_flags = p, score, (k_ok, z_ok)
    if forced and forced in profiles:
        res = {"profile": profiles[forced], "keyboard": True, "zones": True, "forced": True}
    elif best is not None and best_flags[0]:
        res = {"profile": best, "keyboard": True, "zones": best_flags[1], "forced": False}
    else:
        res = {"profile": None, "keyboard": False, "zones": False, "forced": False}
    res["supported"] = res["profile"] is not None
    res["ids"] = sorted(ids)
    known = {(_hex(b["vid"]), _hex(b["pid"])) for p in profiles.values() for b in (p.get("keyboard"), p.get("zones")) if b}
    res["candidates"] = sorted(i for i in ids if i[0] in AWV and i not in known)       # controladores AlienFX sin perfil
    _cache["detect"] = res
    return res


def active(force=False):
    """Perfil usado para la geometria y la interfaz: el detectado, o el predeterminado (vista previa) si no se reconoce el equipo."""
    d = detect(force)
    if d["profile"] is not None: return d["profile"]
    profiles = load_profiles()
    return profiles.get(DEFAULT_ID) or next(iter(profiles.values()))


def describe():
    d = detect()
    if d["supported"]:
        extra = "con touchpad/logos" if d["zones"] else "solo teclado (sin controlador de zonas)"
        return "%s · %s" % (d["profile"]["name"], extra)
    return "Equipo no reconocido (se muestra la vista previa del %s)" % active()["name"]


if __name__ == "__main__":
    d = detect()
    print("Perfiles disponibles:", ", ".join(load_profiles()) or "(ninguno)")
    for e in _cache.get("errors", []): print("  ERROR perfil:", e)
    print("Detectado:", describe())
    print("Teclado:", d["keyboard"], "| Zonas:", d["zones"])
    print("\nDispositivos HID presentes (VID:PID) — si tu equipo no se reconoce, envia esta lista:")
    for v, p in d["ids"]: print("  %04X:%04X" % (v, p))

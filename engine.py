"""Lumivex engine: aplica el perfil activo al teclado en vivo. Sin ventana (pythonw).
Incluye: audio reactivo, atajos globales (Ctrl+Alt+flechas), perfil automatico por programa y apagado por inactividad."""
import sys, os, json, time, ctypes, threading, traceback, subprocess
from ctypes import wintypes as wt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core, core_zones, devices
from kbhid import open_ctl, set_feature
import fxhid, brand

HERE = core.HERE
PID_FILE = os.path.join(HERE, "engine.pid")
LOG_FILE = os.path.join(HERE, "engine.log")
STOP_FILE = os.path.join(HERE, "engine.stop")        # peticion de parada limpia (evita cortar una secuencia a medias en el controlador)
u32 = ctypes.windll.user32; k32 = ctypes.windll.kernel32


def log(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + msg + "\n")
        if os.path.getsize(LOG_FILE) > 200_000: os.replace(LOG_FILE, LOG_FILE + ".old")
    except Exception: pass


REPAIR_TASK = "Lumivex Reparar controlador"          # tarea programada (la crea reparar_controlador.ps1 con permiso de administrador, una sola vez)
REPAIR_STATE = os.path.join(HERE, "repair.json")


def _repair_result():
    """Lee repair_last.txt (lo escribe la tarea) y deja en el log si Windows pudo reiniciar el controlador."""
    path = os.path.join(HERE, "repair_last.txt")
    for _ in range(40):
        time.sleep(0.5)
        try:
            txt = open(path, encoding="utf-8", errors="ignore").read()
            if "END" in txt:
                if "EXIT=0" in txt and not any(l.startswith("EXIT=") and l != "EXIT=0" for l in txt.split()):
                    log("reparacion automatica: controlador reiniciado")
                else:
                    log("reparacion automatica: Windows no pudo reiniciar el controlador, reinicia el equipo")
                return
        except Exception: pass


def auto_repair():
    """Si el controlador AlienFX se bloquea, lanza la tarea que reinicia el dispositivo USB (sin pedir permiso otra vez).
    Maximo 2 intentos cada 6 horas. Devuelve True si la lanzo."""
    try:
        now = time.time()
        try:
            with open(REPAIR_STATE, "r", encoding="utf-8") as f: times = [t for t in json.load(f).get("times", []) if now - t < 6 * 3600]
        except Exception: times = []
        if len(times) >= 2: log("reparacion automatica: limite de intentos alcanzado"); return False
        flags = 0x08000000
        if subprocess.run(["schtasks", "/query", "/tn", REPAIR_TASK], capture_output=True, creationflags=flags).returncode != 0:
            log("reparacion automatica no instalada (EQUIPO → REINICIAR CONTROLADOR la activa)"); return False
        times.append(now)
        with open(REPAIR_STATE, "w", encoding="utf-8") as f: json.dump({"times": times}, f)
        r = subprocess.run(["schtasks", "/run", "/tn", REPAIR_TASK], capture_output=True, creationflags=flags)
        log("reparacion automatica del controlador lanzada" if r.returncode == 0 else "reparacion automatica fallo (codigo %d)" % r.returncode)
        if r.returncode == 0: threading.Thread(target=_repair_result, daemon=True).start()
        return r.returncode == 0
    except Exception as e:
        log("reparacion automatica error: %s" % e); return False


class Kb:
    """Teclado con protocolo 'darfon_cc8c' (paginas CC 8C 02 + confirmacion CC 8C 13)."""
    def __init__(self, cfg):
        self.h, _ = open_ctl(int(cfg["vid"], 16), int(cfg["pid"], 16), int(cfg["usage_page"], 16), int(cfg["usage"], 16), int(cfg["feature_len"]))
        seq = [bytes.fromhex(x) for x in cfg["apply_seq"]]
        self.table_ids = [d[i] for pg in seq[4:11] for d in [pg[4:]] for i in range(0, 60, 4) if d[i] != 0]
        self.last = None; self.last_send = 0
        arr = [0] * 140
        for l in cfg["leds"]: arr[l] = 1
        for c, o, n in ((5, 0, 60), (6, 60, 60), (7, 120, 20)):
            self.send(bytes([0xCC, 0x8C, c, 0]) + bytes(arr[o:o + n]))
        self.send(bytes([0xCC, 0x8C, 1, 1, 1, 0, 0, 1, 1, 1, 0, 255, 0, 0, 255, 0, 0, 1]))
        self.send(bytes([0xCC, 0x8B, 1, 255]))

    def send(self, b):
        set_feature(self.h, list(b) + [0] * (64 - len(b)))

    def show(self, cols):
        buf = bytearray()
        for tid in self.table_ids: buf += bytes([tid, *cols.get(tid - 1, (0, 0, 0))])
        now = time.time()
        if bytes(buf) == self.last and now - self.last_send < 3.0: return False
        self.last = bytes(buf); self.last_send = now
        for k in range(0, len(buf), 60):
            self.send(bytes([0xCC, 0x8C, 2, 0]) + bytes(buf[k:k + 60]).ljust(60, b"\0"))
        self.send(bytes([0xCC, 0x8C, 0x13]))
        return True


# --------------------------------------------------------------------------- sistema
class LASTINPUT(ctypes.Structure): _fields_ = [("cb", ctypes.c_uint), ("t", ctypes.c_uint)]

def idle_seconds():
    li = LASTINPUT(); li.cb = ctypes.sizeof(li)
    if not u32.GetLastInputInfo(ctypes.byref(li)): return 0.0
    return ((k32.GetTickCount() - li.t) & 0xFFFFFFFF) / 1000.0

def foreground_exe():
    try:
        hwnd = u32.GetForegroundWindow(); pid = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        h = k32.OpenProcess(0x1000, False, pid.value)
        if not h: return ""
        buf = ctypes.create_unicode_buffer(520); n = wt.DWORD(520)
        ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)); k32.CloseHandle(h)
        return os.path.basename(buf.value).lower() if ok else ""
    except Exception: return ""


class Hotkeys(threading.Thread):
    """Atajos globales: Ctrl+Alt+Derecha/Izquierda = perfil siguiente/anterior, Ctrl+Alt+Arriba/Abajo = brillo, Ctrl+Alt+0 = apagar/encender."""
    def __init__(self, on_key):
        super().__init__(daemon=True); self.on_key = on_key
    def run(self):
        keys = {1: 0x27, 2: 0x25, 3: 0x26, 4: 0x28, 5: 0x30}
        for i, vk in keys.items(): u32.RegisterHotKey(None, i, 0x0001 | 0x0002 | 0x4000, vk)
        msg = wt.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312: self.on_key(msg.wParam)


# --------------------------------------------------------------------------- principal
def main():
    k32.CreateMutexW(None, False, brand.MUTEX)
    if k32.GetLastError() == 183: return           # ya hay un motor corriendo
    open(PID_FILE, "w").write(str(os.getpid()))
    try: os.remove(STOP_FILE)
    except OSError: pass
    log("motor %s iniciado" % brand.APP_VERSION)
    det = devices.detect()
    if not det["supported"]:
        log("equipo no compatible: ningun perfil de devices/ coincide. Dispositivos HID: " + " ".join("%04X:%04X" % x for x in det["ids"]))
        return
    prof_dev = det["profile"]
    v4kb = prof_dev["keyboard"].get("protocol") == "alienfx_v4"       # teclado de zonas por AlienFX (sin tabla por tecla)
    log("equipo: %s (%s)" % (prof_dev["name"], "teclado de zonas AlienFX" if v4kb else ("teclado + zonas" if det["zones"] else "solo teclado")))
    cfg = core.load_config(); cfg_mtime = 0; cfg_check = 0
    rnd = core.Renderer(poll=True)
    audio = None
    try:
        import audio as audio_mod
        audio = audio_mod.Audio()
    except Exception as e:
        log("audio no disponible: %s" % e)
    state = {"off": False, "hk": False}
    import i18n
    i18n.set_lang(cfg["settings"].get("language", "auto"))
    tray = None; tray_key = [None]
    try:
        import atexit, tray as tray_mod
        def tray_state():
            return {"profiles": list(cfg["profiles"]), "active": cfg["active"], "paused": state["off"]}
        def tray_action(kind, arg):
            try:
                if kind == "toggle": state["off"] = not state["off"]
                elif kind == "profile" and arg in cfg["profiles"]:
                    cfg["active"] = arg; core.save_config(cfg); log("perfil -> " + arg + " (bandeja)")
                elif kind == "quit": open(STOP_FILE, "w").write("1")
            except Exception as e: log("bandeja: %s" % e)
        tray = tray_mod.Tray(tray_state, tray_action)
        if cfg["settings"].get("tray", True): tray.start()
        atexit.register(tray.stop)
    except Exception as e:
        log("icono de bandeja no disponible: %s" % e); tray = None
    tray_on = [bool(tray and tray.hwnd)]

    def hotkey(i):
        try:
            names = list(cfg["profiles"])
            if i in (1, 2):
                j = (names.index(cfg["active"]) + (1 if i == 1 else -1)) % len(names)
                cfg["active"] = names[j]; core.save_config(cfg); log("perfil -> " + names[j])
            elif i in (3, 4):
                p = cfg["profiles"][cfg["active"]]; p["brightness"] = max(5, min(100, p["brightness"] + (10 if i == 3 else -10)))
                core.save_config(cfg)
            elif i == 5: state["off"] = not state["off"]
        except Exception as e: log("hotkey: %s" % e)

    fx = None; fx_retry = 0; fx_last = 0; pwa = [None]; pw_busy = [False]; zst = {}
    kb = None; start = time.time(); fg_check = 0; fg_exe = ""; fade = 1.0; last_t = start
    while True:
        t0 = time.time()
        if os.path.exists(STOP_FILE):
            try: os.remove(STOP_FILE)
            except OSError: pass
            log("motor detenido a peticion del usuario")
            if tray is not None: tray.stop()
            return
        try:
            if t0 - cfg_check > 0.4:
                cfg_check = t0
                m = os.path.getmtime(core.CONFIG_PATH) if os.path.exists(core.CONFIG_PATH) else 0
                if m != cfg_mtime:
                    cfg_mtime = m; cfg = core.load_config(); log("configuracion recargada: " + cfg["active"])
                if cfg["settings"].get("hotkeys", True) and not state["hk"]:
                    Hotkeys(hotkey).start(); state["hk"] = True
                if tray is not None:
                    want = bool(cfg["settings"].get("tray", True))
                    if want and not tray_on[0]:
                        if tray.hwnd is None: tray.start()
                        else: tray.show()
                        tray_on[0] = bool(tray.hwnd)
                    elif not want and tray_on[0]: tray.hide(); tray_on[0] = False
                    key = (cfg["active"], state["off"], i18n.lang())
                    if key != tray_key[0]: tray_key[0] = key; tray.refresh()
            if t0 - fg_check > 1.0:
                fg_check = t0; fg_exe = foreground_exe()
            if kb is None and not v4kb:
                kb = Kb(prof_dev["keyboard"]); log("teclado conectado")
            st = cfg["settings"]
            name = st.get("app_rules", {}).get(fg_exe, cfg["active"])
            if name not in cfg["profiles"]: name = cfg["active"]
            prof = cfg["profiles"][name]
            au = None
            if audio and core.needs_audio(prof):
                audio.sens = prof["audio"].get("sensitivity", 1.0); audio.touch()
                if audio.ok: au = audio
            cols = rnd.frame(t0 - start, prof, au)
            # apagado por inactividad / atajo
            target = 1.0
            if state["off"]: target = 0.0
            im = st.get("idle_minutes", 0)
            if im and idle_seconds() > im * 60: target = 0.0 if st.get("idle_mode") == "off" else 0.12
            dt = t0 - last_t; last_t = t0
            fade += max(-1, min(1, target - fade)) * min(1.0, dt * 1.6) if target != fade else 0
            if abs(fade - target) < 0.01: fade = target
            if fade < 0.999:
                cols = {l: (int(c[0] * fade), int(c[1] * fade), int(c[2] * fade)) for l, c in cols.items()}
            if kb is not None: kb.show(cols)
            # zonas extra (touchpad, logos) y, en teclados de zonas, tambien el teclado
            if fx is None and (det["zones"] or v4kb) and t0 > fx_retry:
                try: fx = fxhid.Fx(prof_dev["keyboard"] if v4kb else prof_dev.get("zones")); log("controlador AlienFX conectado")
                except Exception as e: fx_retry = t0 + 60; log("zonas extra no disponibles: %s" % e)
            if fx is not None and t0 - fx_last > (0.07 if v4kb else 0.045):
                fx_last = t0
                try:
                    zc = {}
                    if v4kb:
                        for led in prof_dev["keyboard"]["layout"]["keys"]: zc[led[0]] = cols.get(led[0], (0, 0, 0))
                    for zn, z in prof.get("zones", {}).items():
                        c = core_zones.zone_color(zn, z, t0 - start, au, cols, zst.setdefault(zn, {}))
                        if c is not None and zn in core_zones.LED_OF:
                            zc[core_zones.LED_OF[zn]] = (c[0] * fade, c[1] * fade, c[2] * fade)
                    if zc: fx.set_leds(zc)
                    # logo sobre el teclado (LED de energia): animaciones del firmware, se redefinen solo si cambia la configuracion
                    pw = prof.get("zones", {}).get("powerlogo") or {}
                    want = None
                    if pw.get("mode", "keep") != "keep":
                        k = max(0.0, min(1.0, float(pw.get("brightness", 100)) / 100.0))
                        want = (pw["mode"], tuple(int(v * k) for v in pw["color"]), tuple(int(v * k) for v in pw["color2"]))
                    if want and want != pwa[0] and not pw_busy[0]:
                        pwa[0] = want; pw_busy[0] = True
                        def _apply(w=want, f=fx):
                            try:
                                m = {"static": "static", "hwpulse": "pulse", "hwmorph": "morph"}[w[0]]
                                f.set_power_led(m, w[1], w[2] if m == "morph" else (0, 0, 0)); log("logo del teclado: %s %s" % (w[0], w[1]))
                            except Exception as e:
                                log("logo del teclado error: %s" % e); pwa[0] = None
                            finally: pw_busy[0] = False
                        threading.Thread(target=_apply, daemon=True).start()
                except Exception as e:
                    log("zonas extra error: %s" % e); pwa[0] = None
                    try: fx.close()
                    except Exception: pass
                    fx = None; fx_retry = t0 + 60   # si el controlador falla, esperar 1 min (no insistir)
                    if "SetOutputReport" in str(e) and auto_repair(): fx_retry = t0 + 15   # controlador bloqueado: se reinicia solo y se reconecta
        except Exception:
            log("error: " + traceback.format_exc().splitlines()[-1])
            kb = None
            time.sleep(2.0)
            continue
        fps = max(10, min(90, int(cfg["settings"].get("fps", 45))))
        time.sleep(max(0.0, 1.0 / fps - (time.time() - t0)))


if __name__ == "__main__":
    if "--delay" in sys.argv:                          # arranque con Windows: esperar a que el escritorio y los dispositivos esten listos
        try: time.sleep(max(0, int(sys.argv[sys.argv.index("--delay") + 1])))
        except (ValueError, IndexError): pass
    try:
        main()
    finally:
        try: os.remove(PID_FILE)
        except Exception: pass

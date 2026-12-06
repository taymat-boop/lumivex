"""Asistente de mapa de teclas para un teclado nuevo (protocolo darfon_cc8c).

Enciende cada LED del teclado, de uno en uno, y tu pulsas la tecla que se ilumino. Con eso se genera el mapa
(LED -> tecla -> posicion) que necesita el perfil del dispositivo.

  python keymap.py [perfil.json] [--out salida.json] [--fresh]

perfil.json: por defecto capture/perfil.draft.json (el borrador de capture.py). Solo hace falta que tenga 'keyboard' con
'leds' y 'apply_seq'. Escribe el resultado en capture/perfil.draft.json (o --out).

Mientras corre, el programa BLOQUEA las teclas para que no actuen en Windows (Win, volumen, etc.). Controles con el RATON:
  clic izquierdo = la tecla no se puede pulsar o no hay tecla    clic derecho = volver al LED anterior    clic central = salir
Seguridad: si pasan 90 s sin ninguna accion el asistente termina y devuelve el teclado a la normalidad.
El progreso se guarda; si lo interrumpes, vuelve a lanzarlo y continua donde lo dejaste."""
import os, sys, json, time, ctypes, ctypes.wintypes as w, threading, queue, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brand
OUT = os.path.join(brand.DATA_DIR, "capture")
PROGRESS = os.path.join(OUT, "mapeo_progreso.json")
TIMEOUT = 90.0

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, w.WPARAM, w.LPARAM)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, ctypes.c_void_p, w.DWORD]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, w.WPARAM, w.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
user32.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), ctypes.c_void_p, w.UINT, w.UINT]
user32.PostThreadMessageW.argtypes = [w.DWORD, w.UINT, w.WPARAM, w.LPARAM]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
kernel32.GetStdHandle.restype = ctypes.c_void_p
kernel32.GetStdHandle.argtypes = [w.DWORD]
kernel32.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.DWORD)]
kernel32.SetConsoleMode.argtypes = [ctypes.c_void_p, w.DWORD]
kernel32.OpenProcess.restype = ctypes.c_void_p
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
kernel32.GetModuleHandleW.restype = ctypes.c_void_p
kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]


class KBDLL(ctypes.Structure):
    _fields_ = [("vk", w.DWORD), ("scan", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


class KeyGrabber(threading.Thread):
    """Gancho de teclado global: mientras esta 'armed' captura cada pulsacion y NO la deja pasar a Windows."""
    def __init__(self):
        super().__init__(daemon=True)
        self.q = queue.Queue(); self.armed = False; self.ready = threading.Event(); self.tid = 0; self.hook = None

    def run(self):
        self.tid = kernel32.GetCurrentThreadId()

        def cb(n, wp, lp):
            if n >= 0 and self.armed:
                k = KBDLL.from_address(lp)
                if wp in (0x100, 0x104): self.q.put(("key", int(k.vk)))
                return 1                                         # se traga tanto la pulsacion como la liberacion
            return user32.CallNextHookEx(None, n, wp, lp)
        self.cb = HOOKPROC(cb)
        self.hook = user32.SetWindowsHookExW(13, self.cb, kernel32.GetModuleHandleW(None), 0)
        self.ready.set()
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0: pass
        if self.hook: user32.UnhookWindowsHookEx(self.hook)

    def stop(self):
        self.armed = False
        if self.tid: user32.PostThreadMessageW(self.tid, 0x0012, 0, 0)       # WM_QUIT


def mouse_event():
    """'skip' / 'back' / 'quit' si hay un clic izquierdo / derecho / central (espera a que se suelte)."""
    for vk, ev in ((1, "skip"), (2, "back"), (4, "quit")):
        if user32.GetAsyncKeyState(vk) & 0x8000:
            while user32.GetAsyncKeyState(vk) & 0x8000: time.sleep(0.02)
            return ev
    return None


# ----------------------------------------------------------------------------- referencia de geometria
def reference():
    """VK -> (etiqueta, x, y, ancho) y etiqueta -> (x, y, ancho), tomados del perfil del m16 R2 (teclado ISO de portatil)."""
    import devices
    prof = devices.load_profiles().get("alienware_m16_r2")
    if not prof: return {}, {}
    lay = prof["keyboard"]["layout"]
    keys = {k[0]: k for k in lay["keys"]}
    by_vk = {}; by_label = {}
    for led, vks in lay["vk"].items():
        k = keys.get(int(led))
        if not k: continue
        for vk in vks: by_vk.setdefault(vk, []).append(k)
    ref = {}
    for vk, ks in by_vk.items():
        lo = min(k[2] - k[4] / 2 for k in ks); hi = max(k[2] + k[4] / 2 for k in ks)
        ref[vk] = (ks[0][1], (lo + hi) / 2, ks[0][3], hi - lo)
    for k in lay["keys"]: by_label.setdefault(k[1].lower(), (k[2], k[3], k[4]))
    # teclas multimedia que en el m16 no tienen VK registrado
    for vk, lb in ((0xAD, "Mute"), (0xAE, "Vol-"), (0xAF, "Vol+")):
        if lb.lower() in by_label: x, y, ww = by_label[lb.lower()]; ref.setdefault(vk, (lb, x, y, ww))
    return ref, by_label


def vk_label(vk):
    if 0x60 <= vk <= 0x69: return "N%d" % (vk - 0x60)
    return {0x6A: "N*", 0x6B: "N+", 0x6D: "N-", 0x6E: "N.", 0x6F: "N/", 0x90: "BloqNum", 0x91: "BloqDesp", 0x13: "Pausa", 0x2C: "ImpPant",
            0x2D: "Ins", 0x2E: "Supr", 0x21: "RePag", 0x22: "AvPag", 0xA3: "Ctrl", 0xA5: "Alt Gr", 0x5D: "Menu"}.get(vk, "VK%02X" % vk)


def build_layout(answers):
    """answers: {led: {"vks": [vk,...], "name": str, "none": bool}} -> dict layout {keys, hidden, vk}."""
    ref, by_label = reference()
    groups = {}; named = []; hidden_leds = []
    for led, a in sorted(answers.items()):
        if a.get("vks"):
            vk = a["vks"][0]; groups.setdefault(vk, []).append(led)
        elif a.get("name"): named.append((led, a["name"]))
        else: hidden_leds.append(led)
    placed = {}                                              # led -> (label, x, y, w)
    extras = []
    for vk, leds in groups.items():
        if vk in ref:
            lb, x, y, ww = ref[vk]; n = len(leds); x0 = x - ww / 2
            for i, led in enumerate(sorted(leds)):
                placed[led] = (lb, round(x0 + ww / n * (i + 0.5), 3), y, round(ww / n, 3))
        else: extras += [(led, vk_label(vk)) for led in sorted(leds)]
    for led, nm in named:
        pos = by_label.get(nm.lower())
        if pos: placed[led] = (nm, pos[0], pos[1], pos[2])
        else: extras.append((led, nm))
    xmax = max([p[1] + p[3] / 2 for p in placed.values()] or [0]) + 1.5
    for i, (led, lb) in enumerate(extras): placed[led] = (lb, round(xmax + (i // 6), 3), float(i % 6), 1.0)
    keys = [[led, lb, x, y, ww] for led, (lb, x, y, ww) in sorted(placed.items())]
    hidden = []
    for led in hidden_leds:                                  # LEDs sin tecla: se colocan junto al LED anterior (solo afecta a los efectos)
        prev = max([l for l in placed if l < led] or [None], key=lambda l: l if l is not None else -1)
        px, py = (placed[prev][1] + 0.5, placed[prev][2]) if prev is not None else (0.0, 0.0)
        hidden.append([led, round(px, 3), py])
    vkmap = {}
    for vk, leds in groups.items():
        for led in leds: vkmap.setdefault(str(led), []).append(vk)
    return {"keys": keys, "hidden": hidden, "vk": vkmap}


# ----------------------------------------------------------------------------- asistente
def _engine_running():
    pidf = os.path.join(brand.DATA_DIR, "engine.pid")
    if not os.path.exists(pidf): return False
    try:
        pid = int(open(pidf).read().strip()); h = kernel32.OpenProcess(0x1000, False, pid)
        if h: kernel32.CloseHandle(h); return True
    except Exception: pass
    return False


def _ps(script):
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, script)], capture_output=True)


def run(profile_path=None, out_path=None, fresh=False, simulate=None):
    """simulate: perfil de referencia {led: [vk]} para pruebas automaticas (no usa teclado ni raton reales)."""
    from engine import Kb
    profile_path = profile_path or os.path.join(OUT, "perfil.draft.json")
    prof = json.load(open(profile_path, encoding="utf-8"))
    kbc = prof["keyboard"]; leds = sorted(kbc["leds"]); N = len(leds)
    out_path = out_path or os.path.join(OUT, "perfil.draft.json")
    os.makedirs(OUT, exist_ok=True)
    answers = {}
    if not fresh and os.path.exists(PROGRESS):
        try: answers = {int(k): v for k, v in json.load(open(PROGRESS)).items() if int(k) in leds}
        except Exception: answers = {}
        if answers: print("Continuando: ya hay %d LEDs mapeados (usa --fresh para empezar de cero)." % len(answers))
    was_running = _engine_running()
    if was_running: print("Pausando el motor de Lumivex..."); _ps("stop.ps1"); time.sleep(1.5)
    grab = None; old_mode = None
    try:
        kb = Kb(kbc)
        if not simulate:
            grab = KeyGrabber(); grab.start(); grab.ready.wait(3)
            h = kernel32.GetStdHandle(-10); m = w.DWORD()      # sin seleccion con raton en la consola: un clic la congelaria con el teclado bloqueado
            if kernel32.GetConsoleMode(h, ctypes.byref(m)): old_mode = m.value; kernel32.SetConsoleMode(h, (old_mode | 0x80) & ~0x40)
            print("\nSe encendera cada LED en blanco. Pulsa la tecla que se ilumino.\n"
                  "  clic IZQUIERDO = no se puede pulsar / no hay tecla     clic DERECHO = volver     clic CENTRAL = salir\n"
                  "(las teclas quedan bloqueadas para Windows mientras dure; no se lanzara nada)\n")
            input("ENTER para empezar... ")
            while mouse_event(): pass
        i = 0
        while i < N:
            led = leds[i]
            if led in answers: i += 1; continue
            kb.show({led: (255, 255, 255)})
            kb.last_send = 0
            if simulate is not None:
                time.sleep(0.05)
                vks = simulate.get(led)
                answers[led] = {"name": vks} if isinstance(vks, str) else ({"vks": [vks[0]]} if vks else {"none": True})
                i += 1; continue
            print("LED %3d/%d (id %d)  -> pulsa la tecla encendida..." % (i + 1, N, led), end="", flush=True)
            while grab.q.qsize(): grab.q.get()
            grab.armed = True; t0 = time.time(); ev = None
            while time.time() - t0 < TIMEOUT:
                try: ev = grab.q.get(timeout=0.03)
                except queue.Empty:
                    m = mouse_event()
                    if m: ev = (m,); break
                    continue
                break
            grab.armed = False
            if ev is None: print("\nSin actividad durante %d s: se termina para devolver el teclado." % TIMEOUT); break
            if ev[0] == "key":
                answers[led] = {"vks": [ev[1]]}; print("  tecla VK 0x%02X" % ev[1]); i += 1
            elif ev[0] == "skip":
                try: nm = input("\n  No se puede pulsar. Escribe su nombre (p. ej. Fn) o ENTER si no hay tecla: ").strip()
                except EOFError: nm = ""
                answers[led] = {"name": nm} if nm else {"none": True}; i += 1
            elif ev[0] == "back":
                i = max(0, i - 1); answers.pop(leds[i], None); print("  (volver)")
            elif ev[0] == "quit": print("\nSaliendo (el progreso queda guardado)."); break
            json.dump({str(k): v for k, v in answers.items()}, open(PROGRESS, "w"))
    finally:
        if grab: grab.stop()
        if old_mode is not None:
            try: kernel32.SetConsoleMode(kernel32.GetStdHandle(-10), old_mode)
            except Exception: pass
        if was_running: _ps("start.ps1")
    done = all(l in answers for l in leds)
    if not done:
        print("Faltan %d LEDs por mapear; no se genera el perfil." % sum(1 for l in leds if l not in answers)); return None
    prof["keyboard"]["layout"] = build_layout(answers)
    prof["keyboard"]["layout_verificado"] = True
    json.dump(prof, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try: os.remove(PROGRESS)
    except OSError: pass
    k = prof["keyboard"]["layout"]
    print("\nMapa generado: %d teclas, %d LEDs sin tecla. Guardado en %s" % (len(k["keys"]), len(k["hidden"]), out_path))
    return prof


if __name__ == "__main__":
    a = sys.argv[1:]
    out = a[a.index("--out") + 1] if "--out" in a else None
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    run(pos[0] if pos else None, out, "--fresh" in a)

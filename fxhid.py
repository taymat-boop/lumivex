"""Controlador AlienFX API v4 (VID 187C). En el m16 R2 (PID 0551): touchpad (LED 0), logo de la tapa (LED 2), logo de encendido (LED 4).
Tambien sirve de teclado de zonas en equipos cuyo teclado cuelga de este mismo controlador.
Protocolo (capturado de AWCC): informes de salida de 33 bytes (+ID 0) por SET_REPORT.
  03 21 00 01 ff ff                      inicio
  03 23 01 00 01 <led>                   selecciona el LED
  03 24 <efecto> <dur_h> <dur_l> <tempo_h> <tempo_l> R G B [mas acciones de 8 bytes]
  03 21 00 03 00 ff                      aplicar
efecto 0 = color fijo, 2 = pulso."""
import ctypes, ctypes.wintypes as w, threading
from kbhid import hid, k32, find_paths, GENERIC_RW, SHARE_RW, OPEN_EXISTING, INVALID

hid.HidD_SetOutputReport.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.ULONG]
hid.HidD_GetInputReport.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.ULONG]

TOUCHPAD, ALIENHEAD, POWER = 0, 2, 4
ZONES = {"touchpad": TOUCHPAD, "alienhead": ALIENHEAD}


class Fx:
    def __init__(self, cfg=None):
        """cfg: bloque 'zones' del perfil del dispositivo (vid, pid, usage_page, power_led, power_anims)."""
        if cfg is None:
            import devices; cfg = devices.active().get("zones") or {}
        self.power_led = int(cfg.get("power_led", POWER))
        self.POWER_ANIMS = tuple(cfg.get("power_anims", (0x5b, 0x5c, 0x5d, 0x5e, 0x5f, 0x60)))
        self.h = None
        for path, up, us, fl in find_paths(int(cfg.get("vid", "187C"), 16), int(cfg.get("pid", "0551"), 16)):
            if up == int(cfg.get("usage_page", "FF00"), 16):
                h = k32.CreateFileW(path, GENERIC_RW, SHARE_RW, None, OPEN_EXISTING, 0, None)
                if h not in (None, INVALID):
                    self.h = h; break
        if self.h is None:
            raise OSError("no se encontro el controlador AlienFX (%s:%s)" % (cfg.get("vid", "187C"), cfg.get("pid", "0551")))
        self.last = {}; self.lock = threading.RLock()

    def send(self, data):
        import time
        buf = (ctypes.c_ubyte * 34)(0, *(list(data) + [0] * 33)[:33])
        for i in range(25):                      # el dispositivo rechaza paquetes si aun esta ocupado: reintentar
            if hid.HidD_SetOutputReport(self.h, buf, 34): return
            time.sleep(0.01)
        raise OSError("SetOutputReport fallo: %d" % ctypes.get_last_error())

    def read(self):
        buf = (ctypes.c_ubyte * 34)(); buf[0] = 0
        hid.HidD_GetInputReport(self.h, buf, 34)
        return bytes(buf)

    def set_leds(self, colors, ack=True):
        """colors: {led_id: (r,g,b)} color fijo. Solo manda lo que cambio."""
        todo = {l: tuple(int(max(0, min(255, v))) for v in c) for l, c in colors.items() if self.last.get(l) != tuple(int(v) for v in c)}
        if not todo: return False
        with self.lock:
            self.send([3, 0x21, 0, 1, 0xFF, 0xFF])
            try:
                for l, (r, g, b) in todo.items():
                    self.send([3, 0x23, 1, 0, 1, l])
                    self.send([3, 0x24, 0, 0x07, 0xD0, 0, 0xFA, r, g, b])
            finally:                                   # siempre cerrar la secuencia: un paquete a medias deja bloqueado al controlador
                try: self.send([3, 0x21, 0, 3, 0, 0xFF])
                except OSError: pass
            self.last.update(todo)
        return True

    # --- LED de energia (logo sobre el teclado): el firmware reproduce segun el estado una de 6 animaciones (ids 91..96)
    # POWER_ANIMS (por instancia): AC dormido, AC carga completa, AC cargando, bateria dormido, bateria, bateria baja

    def define_power_anim(self, anim, actions, wait=0.3):
        """actions: lista de (efecto, duracion_ms, tempo, (r,g,b)); efecto 0 = fijo, 1 = morph, 2 = pulso."""
        import time
        self.send([3, 0x22, 0, 4, 0, anim]); time.sleep(wait)
        try:
            self.send([3, 0x22, 0, 1, 0, anim])
            self.send([3, 0x23, 1, 0, 1, self.power_led])
            data = [3, 0x24]
            for eff, dur, tempo, (r, g, b) in actions:
                data += [eff, dur >> 8, dur & 255, tempo >> 8, tempo & 255, int(r), int(g), int(b)]
            self.send(data)
        finally:
            try: self.send([3, 0x22, 0, 2, 0, anim])
            except OSError: pass

    def set_power_led(self, mode, c1, c2=(0, 0, 0)):
        """mode: static | pulse | morph. Se aplica a todos los estados de energia, para que el color sea el elegido siempre."""
        eff = {"static": 0, "pulse": 2, "morph": 1}[mode]
        if mode == "static": acts = [(0, 2000, 100, c1)]
        else: acts = [(eff, 1000, 100, c1), (eff, 1000, 100, c2)]
        with self.lock:
            for a in self.POWER_ANIMS: self.define_power_anim(a, acts)

    def close(self):
        if self.h: k32.CloseHandle(self.h); self.h = None


if __name__ == "__main__":
    import sys, time
    fx = Fx()
    cols = {"r": (255, 0, 0), "g": (0, 255, 0), "b": (0, 0, 255), "w": (255, 255, 255), "off": (0, 0, 0)}
    for arg in sys.argv[1:]:
        z, c = arg.split("=")
        fx.set_leds({ZONES[z]: cols[c] if c in cols else tuple(int(x) for x in c.split(","))})
        print("ok", arg)

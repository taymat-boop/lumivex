"""Lumivex audio: captura el audio que suena en el equipo (WASAPI loopback, solo lectura de la mezcla de salida)
y lo analiza: volumen, graves/medios/agudos, 24 bandas y deteccion de ritmo. Solo ctypes + numpy; no guarda audio."""
import ctypes, threading, time, math
from ctypes import POINTER, c_void_p, c_uint32, c_int32, c_uint16, c_uint8, c_int64, c_uint64, byref, HRESULT, WINFUNCTYPE
import numpy as np

NB = 24                      # numero de bandas
FS_AN = 48000


class GUID(ctypes.Structure):
    _fields_ = [("d1", ctypes.c_uint32), ("d2", ctypes.c_uint16), ("d3", ctypes.c_uint16), ("d4", ctypes.c_uint8 * 8)]


def _guid(s):
    import uuid
    u = uuid.UUID(s); g = GUID()
    g.d1, g.d2, g.d3 = u.time_low, u.time_mid, u.time_hi_version
    for i, b in enumerate(u.bytes[8:]): g.d4[i] = b
    return g

CLSID_Enum = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_Enum = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
IID_AudioClient = _guid("1CB9AD4C-DBFA-4c32-B178-C2F568A703B2")
IID_CaptureClient = _guid("C8ADBD64-E71E-48a0-A4DE-185C395CD317")


class WAVEFORMATEX(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", c_uint16), ("ch", c_uint16), ("rate", c_uint32), ("avg", c_uint32),
                ("align", c_uint16), ("bits", c_uint16), ("cb", c_uint16)]


def _vt(p, idx, proto):
    vt = ctypes.cast(ctypes.cast(p, POINTER(c_void_p))[0], POINTER(c_void_p))
    return proto(vt[idx])


class Loopback:
    """Abre la salida por defecto en modo loopback. read() devuelve las muestras mono nuevas (float32)."""
    def __init__(self):
        ole = ctypes.windll.ole32
        ole.CoInitializeEx(None, 0)
        self.enum = c_void_p()
        hr = ole.CoCreateInstance(byref(CLSID_Enum), None, 23, byref(IID_Enum), byref(self.enum))
        if hr: raise OSError("CoCreateInstance 0x%08x" % (hr & 0xFFFFFFFF))
        dev = c_void_p()
        hr = _vt(self.enum, 4, WINFUNCTYPE(HRESULT, c_void_p, c_int32, c_int32, POINTER(c_void_p)))(self.enum, 0, 0, byref(dev))
        self.client = c_void_p()
        _vt(dev, 3, WINFUNCTYPE(HRESULT, c_void_p, POINTER(GUID), c_uint32, c_void_p, POINTER(c_void_p)))(dev, byref(IID_AudioClient), 23, None, byref(self.client))
        pfmt = c_void_p()
        _vt(self.client, 8, WINFUNCTYPE(HRESULT, c_void_p, POINTER(c_void_p)))(self.client, byref(pfmt))
        fmt = ctypes.cast(pfmt, POINTER(WAVEFORMATEX))[0]
        self.rate, self.ch, self.bits, self.tag = fmt.rate, fmt.ch, fmt.bits, fmt.tag
        self.is_float = (fmt.tag == 3)
        if fmt.tag == 0xFFFE:   # EXTENSIBLE: el SubFormat esta a 24 bytes del inicio; su primer dword es 3 (float) o 1 (PCM)
            self.is_float = ctypes.cast(pfmt.value + 24, POINTER(c_uint32))[0] == 3
        hr = _vt(self.client, 3, WINFUNCTYPE(HRESULT, c_void_p, c_int32, c_uint32, c_int64, c_int64, c_void_p, c_void_p))(
            self.client, 0, 0x00020000, 10_000_000, 0, pfmt, None)     # SHARED + LOOPBACK, buffer de 1 s
        if hr: raise OSError("IAudioClient.Initialize 0x%08x" % (hr & 0xFFFFFFFF))
        cap = c_void_p()
        _vt(self.client, 14, WINFUNCTYPE(HRESULT, c_void_p, POINTER(GUID), POINTER(c_void_p)))(self.client, byref(IID_CaptureClient), byref(cap))
        self.cap = cap
        self._next = _vt(cap, 5, WINFUNCTYPE(HRESULT, c_void_p, POINTER(c_uint32)))
        self._get = _vt(cap, 3, WINFUNCTYPE(HRESULT, c_void_p, POINTER(c_void_p), POINTER(c_uint32), POINTER(c_uint32), POINTER(c_uint64), POINTER(c_uint64)))
        self._rel = _vt(cap, 4, WINFUNCTYPE(HRESULT, c_void_p, c_uint32))
        _vt(self.client, 10, WINFUNCTYPE(HRESULT, c_void_p))(self.client)       # Start

    def read(self):
        out = []
        n = c_uint32()
        while True:
            self._next(self.cap, byref(n))
            if n.value == 0: break
            data, frames, flags, p1, p2 = c_void_p(), c_uint32(), c_uint32(), c_uint64(), c_uint64()
            self._get(self.cap, byref(data), byref(frames), byref(flags), byref(p1), byref(p2))
            cnt = frames.value * self.ch
            if flags.value & 2 or not data.value:     # AUDCLNT_BUFFERFLAGS_SILENT
                out.append(np.zeros(frames.value, np.float32))
            else:
                if self.is_float:
                    a = np.ctypeslib.as_array(ctypes.cast(data, POINTER(ctypes.c_float)), (cnt,)).astype(np.float32)
                elif self.bits == 16:
                    a = np.ctypeslib.as_array(ctypes.cast(data, POINTER(ctypes.c_int16)), (cnt,)).astype(np.float32) / 32768.0
                else:
                    a = np.ctypeslib.as_array(ctypes.cast(data, POINTER(ctypes.c_int32)), (cnt,)).astype(np.float32) / 2147483648.0
                out.append(a.reshape(-1, self.ch).mean(axis=1))
            self._rel(self.cap, frames.value)
        return np.concatenate(out) if out else np.zeros(0, np.float32)


class Audio:
    """Hilo de captura + analisis. get() devuelve el estado actual."""
    def __init__(self, sensitivity=1.0):
        self.sens = sensitivity
        self.level = 0.0; self.bass = 0.0; self.mid = 0.0; self.treble = 0.0
        self.bands = [0.0] * NB
        self.beat = 0.0; self.beats = 0
        self.ok = False; self.error = ""
        self.active = False
        self._stop = False
        self._thr = None
        self.last_used = time.time()

    def start(self):
        if self._thr and self._thr.is_alive(): return
        self._stop = False
        self._thr = threading.Thread(target=self._run, daemon=True); self._thr.start()

    def stop(self):
        self._stop = True

    def touch(self):
        self.last_used = time.time()
        if not (self._thr and self._thr.is_alive()): self.start()

    def _run(self):
        try:
            lb = Loopback()
        except Exception as e:
            self.ok = False; self.error = str(e); return
        self.ok = True; self.error = ""
        N = 2048
        buf = np.zeros(N, np.float32)
        win = np.hanning(N).astype(np.float32)
        freqs = np.fft.rfftfreq(N, 1.0 / lb.rate)
        edges = np.geomspace(40, 14000, NB + 1)
        idx = [np.where((freqs >= edges[i]) & (freqs < edges[i + 1]))[0] for i in range(NB)]
        peak = [1e-3] * NB; vpeak = 1e-3
        smooth = np.zeros(NB); bass_avg = 0.0; last_beat = 0.0
        t_prev = time.time()
        while not self._stop:
            time.sleep(0.012)
            if time.time() - self.last_used > 15: break          # nadie lo usa: parar para no gastar CPU
            try: s = lb.read()
            except Exception as e:
                self.ok = False; self.error = str(e); break
            now = time.time(); dt = now - t_prev; t_prev = now
            if len(s):
                s = s[-N:]
                buf = np.concatenate([buf[len(s):], s]) if len(s) < N else s[-N:]
            else:
                buf = buf * 0.9                                  # silencio: se apaga suave
            spec = np.abs(np.fft.rfft(buf * win)) / N
            raw = np.array([spec[i].mean() * math.sqrt(len(i)) if len(i) else 0.0 for i in idx])
            raw = np.log10(1 + raw * 400) / 2.0                  # compresion logaritmica
            for i in range(NB):
                peak[i] = max(raw[i], peak[i] * 0.9985)
            norm = np.array([min(1.0, raw[i] / max(peak[i], 0.05) * self.sens) for i in range(NB)])
            # subida rapida, bajada suave
            smooth = np.where(norm > smooth, norm, smooth * 0.82 + norm * 0.18)
            rms = float(np.sqrt(np.mean(buf[-1024:] ** 2)))
            vpeak = max(rms, vpeak * 0.999)
            self.level = min(1.0, rms / max(vpeak, 0.02) * self.sens) if rms > 0.002 else 0.0
            b = float(smooth[:6].mean()); m = float(smooth[6:15].mean()); tr = float(smooth[15:].mean())
            self.bass, self.mid, self.treble = b, m, tr
            self.bands = [float(x) for x in smooth]
            bass_avg = bass_avg * 0.96 + b * 0.04
            if b > bass_avg * 1.35 + 0.08 and now - last_beat > 0.14 and self.level > 0.1:
                self.beat = 1.0; self.beats += 1; last_beat = now
            self.beat = max(0.0, self.beat - dt * 4.0)
            self.active = rms > 0.002
        self._stop = True
        try: _vt(lb.client, 11, WINFUNCTYPE(HRESULT, c_void_p))(lb.client)
        except Exception: pass

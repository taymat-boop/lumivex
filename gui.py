"""Lumivex: ventana de configuracion (estilo futurista, español/ingles). Los cambios se guardan al instante en config.json y el motor
(engine.py) los aplica en vivo al teclado, al touchpad y a los logos."""
import sys, os, time, math, subprocess, copy, ctypes, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tkinter as tk
from tkinter import ttk, colorchooser, simpledialog, messagebox
import core, core_zones, devices, brand, i18n, explorer
from i18n import tr
from ui_kit import *
from ui_tabs import TabsMixin, PRESETS, TIPS, BRUSHES, CATCOL

PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW): PYW = sys.executable
ENGINE = os.path.join(brand.APP_DIR, "engine.py")
PID_FILE = os.path.join(core.HERE, "engine.pid")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
ZUSE_COLOR, ZUSE_COLOR2, ZUSE_SPEED = core_zones.USES_COLOR, core_zones.USES_COLOR2, core_zones.USES_SPEED


def engine_pid():
    try:
        pid = int(open(PID_FILE).read().strip())
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if h: ctypes.windll.kernel32.CloseHandle(h); return pid
    except Exception: pass
    return None

def start_engine():
    if engine_pid(): return
    cmd = [sys.executable, "--engine"] if brand.FROZEN else [PYW, ENGINE]          # instalado: el mismo Lumivex.exe en modo motor
    subprocess.Popen(cmd, cwd=core.HERE, creationflags=0x08000000 | 0x00000008, close_fds=True)

def stop_engine():
    """Parada limpia: el motor termina solo (cierra la secuencia con el controlador). Si no responde en 3 s, se fuerza."""
    pid = engine_pid()
    if not pid: return
    stop_file = os.path.join(core.HERE, "engine.stop")
    try: open(stop_file, "w").close()
    except Exception: pass
    for _ in range(30):
        time.sleep(0.1)
        if not engine_pid(): return
    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=0x08000000)
    try: os.remove(stop_file)
    except OSError: pass

STARTUP_DIR = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
STARTUP_LNK = os.path.join(STARTUP_DIR, brand.APP_NAME + " Motor.lnk")
OLD_LNKS = [os.path.join(STARTUP_DIR, n + " Motor.lnk") for n in ("AlienKeys",)]
AUTOSTART_PS1 = os.path.join(core.HERE, "autostart.ps1")


def _reg_values():
    import winreg
    out = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            for n in (brand.RUN_VALUE,) + tuple(brand.LEGACY_RUN_VALUES):
                try: winreg.QueryValueEx(k, n); out.append(n)
                except FileNotFoundError: pass
    except Exception: pass
    return out


def autostart_get():
    return os.path.exists(STARTUP_LNK) or any(os.path.exists(p) for p in OLD_LNKS) or bool(_reg_values())


def autostart_set(on):
    import winreg
    for n in _reg_values():                                   # limpia entradas antiguas del registro
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k: winreg.DeleteValue(k, n)
    for p in OLD_LNKS + [STARTUP_LNK]:
        if os.path.exists(p): os.remove(p)
    if not on: return
    if brand.FROZEN:                                           # instalado: el propio Lumivex.exe espera 20 s y arranca el motor
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.Arguments='--engine --delay 20';"
              "$s.WorkingDirectory='%s';$s.IconLocation='%s';$s.Save()") % (STARTUP_LNK, sys.executable, os.path.dirname(sys.executable), brand.ICO)
    else:
        with open(AUTOSTART_PS1, "w", encoding="utf-8") as f:
            f.write("Start-Sleep -Seconds 20\n& \"$PSScriptRoot\\start.ps1\"\n")
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='powershell.exe';"
              "$s.Arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File \"%s\"';$s.IconLocation='%s';$s.Save()") % (STARTUP_LNK, AUTOSTART_PS1, brand.ICO)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, creationflags=0x08000000)
    if r.returncode != 0 or not os.path.exists(STARTUP_LNK): raise OSError(r.stderr.strip() or "no se pudo crear el acceso de inicio")


def engine_warning():
    """Texto de aviso si el motor registro hace poco que el controlador de touchpad/logos no responde."""
    try:
        with open(os.path.join(core.HERE, "engine.log"), "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - 3000)); lines = f.read().decode("utf-8", "ignore").splitlines()[-6:]
        for ln in reversed(lines):
            if "Windows no pudo reiniciar" in ln:
                return tr("Windows no pudo reiniciar el controlador de luces. Reinicia el equipo (Reiniciar, no Apagar) para recuperar el touchpad y los logos.")
            if "zonas extra error" in ln or "no disponibles" in ln:
                h, m, sec = [int(x) for x in ln[:8].split(":")]
                now = time.localtime(); d = (now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec) - (h * 3600 + m * 60 + sec)
                if 0 <= d % 86400 < 100: return tr("El touchpad y los logos no responden. Ve a EQUIPO → REINICIAR CONTROLADOR.")
            elif "conectado" in ln or "iniciado" in ln: break
    except Exception: pass
    return ""


def running_exes():
    try:
        out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=0x08000000).stdout
        names = {l.split('","')[0].strip('"').lower() for l in out.splitlines() if l}
        skip = {"svchost.exe", "system", "registry", "conhost.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe", "smss.exe",
                "dwm.exe", "fontdrvhost.exe", "winlogon.exe", "[system process]", "memory compression", "runtimebroker.exe", "taskhostw.exe",
                "sihost.exe", "ctfmon.exe", "searchhost.exe", "pythonw.exe", "python.exe", "tasklist.exe"}
        return sorted(n for n in names if n.endswith(".exe") and n not in skip)
    except Exception: return []


class SynthAudio:
    """Audio simulado para las vistas previas cuando no hay sonido real."""
    def __init__(self): self.t0 = time.time(); self.beats = 0; self.ok = True
    def _upd(self):
        t = time.time() - self.t0
        d = object.__setattr__
        d(self, "beats", int(t / 0.55))
        ph = (t % 0.55) / 0.55
        b = max(0.0, 1 - ph * 3)
        d(self, "beat", b); d(self, "bass", 0.35 + 0.55 * b)
        d(self, "mid", 0.4 + 0.3 * math.sin(t * 2.1)); d(self, "treble", 0.35 + 0.3 * math.sin(t * 3.3 + 1))
        d(self, "level", 0.45 + 0.4 * b)
        d(self, "bands", [max(0.0, min(1.0, 0.5 + 0.45 * math.sin(t * (1.3 + i * 0.11) + i) * (1 - i / 40) + 0.3 * b * (1 - i / 24))) for i in range(24)])
    def __getattribute__(self, n):
        if n in ("level", "bass", "mid", "treble", "bands", "beat", "beats"): object.__getattribute__(self, "_upd")()
        return object.__getattribute__(self, n)


class App(TabsMixin, tk.Tk):
    def __init__(self):
        super().__init__()
        init_scale(self); self.tz = self.pz = self.gz = max(4, sc(5))               # factor de pantalla y zoom de las miniaturas
        self.cfg = core.load_config(); i18n.set_lang(self.cfg["settings"].get("language", "auto"))
        self.title(brand.APP_NAME + " — " + core.PROFILE["name"])
        try: self.iconbitmap(brand.ICO)
        except Exception: pass
        self.configure(bg=BG)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        W = min(sc(1500), sw - sc(60)); H = min(sc(960), sh - sc(110))
        self.geometry("%dx%d+%d+%d" % (W, H, max(0, (sw - W) // 2), max(0, (sh - H) // 2 - sc(20))))
        self.minsize(min(sc(1180), sw - 40), min(sc(760), sh - 80))
        self.bind("<Configure>", self._on_root_cfg)
        self.cfg = core.load_config()
        self.cfg_mtime = os.path.getmtime(core.CONFIG_PATH) if os.path.exists(core.CONFIG_PATH) else 0
        self.rnd = core.Renderer(poll=True)
        self.synth = SynthAudio()
        self.audio = None; self.audio_missing = False
        try:
            import audio as _a; self.audio = _a.Audio()
        except ImportError: self.audio_missing = True        # falta numpy: el resto del programa funciona igual
        except Exception: pass
        self.sel = set(); self.brush = [255, 0, 0]; self.zav = [n for n in ("touchpad", "powerlogo", "alienhead") if n in core_zones.ZONE_LEDS]; self.zone_sel = self.zav[0] if self.zav else "touchpad"; self.eng_on = False; self.ph = 0; self.zst = {}
        self._save_job = None; self._loading = False; self._drag_mode = None
        self.t0 = time.time(); self.card_rend = {}; self.card_imgs = {}; self.card_ids = {}; self._thumbs = {}
        self._style(); self._build(); self.load_profile_to_ui()
        self.after(50, self.tick); self.after(120, self.tick_cards); self.after(500, self.update_status); self.after(800, self.watch_config)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.after(700, self.maybe_welcome)

    def _on_root_cfg(self, e):
        if e.widget is self and hasattr(self, "cv"): self.after_idle(self.layout_keyboard)

    # envoltorios para el modulo de interfaz (ui_tabs)
    def autostart_get(self): return autostart_get()
    def engine_warning(self): return engine_warning()
    def running_exes(self): return running_exes()

    # ---- ambientes rapidos
    def apply_preset(self, pid):
        pr = next((p for p in PRESETS if p[0] == pid), None)
        if not pr: return
        _, name, desc, base, zs = pr; p = self.prof
        if isinstance(zs, tuple): core_zones.apply_scene(p, zs[1], False)
        p["base"].update(copy.deepcopy(base)); p["base"]["reverse"] = False
        zz = p.get("zones", {})
        if zs == "sync":
            for zn, md in (("touchpad", "sync"), ("alienhead", "sync_all")):
                if zn in zz: zz[zn]["mode"] = md
        elif zs == "static":
            for zn in ("touchpad", "alienhead"):
                if zn in zz: zz[zn].update(mode="static", color=list(base.get("color1", [255, 255, 255])))
        self.pre_sel = pid; self.zst = {}
        self.load_profile_to_ui(); self.save_soon()
        self.lbl_toast.configure(text=tr("✔ Ambiente «%s» aplicado. Ajusta los detalles en EFECTOS, REACCIÓN o ZONAS.") % tr(name), fg=GREEN)

    # ---- pestaña equipo (compatibilidad y herramientas)
    def refresh_devices(self):
        d = devices.detect(True); self.dev_state = d
        self.lbl_eq_model.configure(text=(d["profile"]["name"] if d["supported"] else tr("Equipo no reconocido")))
        if d["supported"]:
            note = tr("Perfil activo: %s. ") % d["profile"].get("id", "") + (tr("Hecho con el Explorador de luces.") if d["profile"].get("user_made") else tr("Perfil incluido en Lumivex."))
            self.lbl_eq_note.configure(text=note, fg=MUTED)
        elif d.get("candidates"):
            self.lbl_eq_note.configure(text=tr("Hay un controlador AlienFX sin perfil. Pulsa EXPLORAR LUCES para crearlo."), fg=AMBER)
        else:
            self.lbl_eq_note.configure(text=tr("No veo ningún controlador Alienware. Pulsa COPIAR INFORME y compártelo para que se pueda añadir tu modelo."), fg=AMBER)
        for i in self.tv_dev.get_children(): self.tv_dev.delete(i)
        used = set()
        for p in devices.load_profiles().values():
            for blk in (p.get("keyboard"), p.get("zones")):
                if blk: used.add((int(blk["vid"], 16), int(blk["pid"], 16), p["name"]))
        for v, p_ in d["ids"]:
            if v not in devices.VENDOR_NAMES and not any(u[0] == v and u[1] == p_ for u in used): continue
            owner = next((u[2] for u in used if u[0] == v and u[1] == p_), None)
            state = tr("Reconocido · %s") % owner if owner else (tr("Sin perfil · usa EXPLORAR LUCES") if v in devices.AWV else tr("Reconocido en otros equipos"))
            self.tv_dev.insert("", "end", values=("%04X:%04X" % (v, p_), tr(devices.VENDOR_NAMES.get(v, "—")), state))

    def open_explorer(self):
        explorer.ExplorerWindow(self)

    def _tools_exe(self):
        return os.path.join(os.path.dirname(sys.executable), "LumivexTools.exe")

    def _py_console(self):
        py = os.path.join(os.path.dirname(sys.executable), "python.exe")
        return py if os.path.exists(py) else sys.executable

    def run_keymap(self):
        if not messagebox.askyesno(brand.APP_NAME, tr("Se abrirá una ventana de consola. Pausa Lumivex unos minutos y te pedirá pulsar cada tecla de tu teclado. ¿Continuar?")): return
        cmd = [self._tools_exe(), "keymap"] if brand.FROZEN else [self._py_console(), os.path.join(brand.APP_DIR, "keymap.py")]
        subprocess.Popen(cmd, cwd=core.HERE, creationflags=0x10)

    def run_diag(self):
        if not messagebox.askyesno(brand.APP_NAME, tr("Se pedirán permisos de administrador y se abrirá una consola con el asistente de diagnóstico. ¿Continuar?")): return
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(brand.APP_DIR, "diagnostico.ps1")], cwd=core.HERE)

    def run_repair(self):
        if not messagebox.askyesno(brand.APP_NAME, tr("Se pausará Lumivex, se reiniciará el controlador de luces USB y se volverá a iniciar. La primera vez Windows pedirá permiso de administrador; después, si el controlador se bloquea, Lumivex lo reparará solo. ¿Continuar?")): return
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(brand.APP_DIR, "reparar_controlador.ps1")], cwd=core.HERE)

    def import_profile(self):
        from tkinter import filedialog
        import io, contextlib
        path = filedialog.askopenfilename(parent=self, title=tr("Elegir perfil de equipo"), filetypes=[("JSON", "*.json")])
        if not path: return
        buf = io.StringIO()
        try:
            import capture
            with contextlib.redirect_stdout(buf): ok = capture.install_profile(path)
        except Exception as e: ok = False; buf.write(str(e))
        if ok: messagebox.showinfo(brand.APP_NAME, tr("Perfil instalado. Cierra y vuelve a abrir Lumivex para que lo detecte."))
        else: messagebox.showerror(brand.APP_NAME, tr("El perfil no es válido:") + "\n" + buf.getvalue())

    def export_profile(self):
        from tkinter import filedialog
        import shutil
        prof = devices.active(); src = devices.profile_path(prof["id"]) or ""
        dst = filedialog.asksaveasfilename(parent=self, title=tr("Guardar perfil de equipo"), defaultextension=".json", initialfile=prof["id"] + ".json", filetypes=[("JSON", "*.json")])
        if dst and os.path.exists(src):
            shutil.copy(src, dst); messagebox.showinfo(brand.APP_NAME, tr("Perfil guardado. Ya puedes compartir ese archivo."))

    def copy_report(self):
        import platform
        d = devices.detect(True)
        lines = ["%s %s" % (brand.APP_NAME, brand.APP_VERSION), platform.platform(), "Model: " + explorer.system_model(),
                 "Profile: %s" % (d["profile"]["id"] if d["supported"] else "(none)"), "Keyboard: %s | Zones: %s" % (d["keyboard"], d["zones"]),
                 "HID: " + " ".join("%04X:%04X" % x for x in d["ids"]), "Candidates (no profile): " + (" ".join("%04X:%04X" % x for x in d.get("candidates", [])) or "-")]
        try:
            with open(os.path.join(core.HERE, "engine.log"), encoding="utf-8") as f: lines += ["--- engine.log ---"] + f.read().splitlines()[-12:]
        except Exception: pass
        self.clipboard_clear(); self.clipboard_append("\n".join(lines)); self.update()
        messagebox.showinfo(brand.APP_NAME, tr("Informe copiado al portapapeles. Pégalo donde quieras compartirlo."))

    # ---- idioma, bienvenida y motor
    def set_language(self, code):
        self.cfg["settings"]["language"] = code; self._save(); i18n.set_lang(code); self.rebuild()

    def rebuild(self):
        idx = self.nb.index(self.nb.select()) if hasattr(self, "nb") else 0
        for w in list(self.winfo_children()):
            if not isinstance(w, tk.Toplevel): w.destroy()
        self.items = {}; self.rect2led = {}; self.sl = {}; self._thumbs = {}; self.card_ids = {}; self.pre_ids = {}
        self.title(brand.APP_NAME + " — " + core.PROFILE["name"])
        self._build(); self.load_profile_to_ui(); self.update_sel_label()
        self.nb.select(idx); self.update_status_now()

    def update_status_now(self):
        on = engine_pid() is not None; self.eng_on = on
        self.lbl_eng.configure(text=tr("● ACTIVO") if on else tr("● DETENIDO"), fg=GREEN if on else RED)
        self.btn_eng.configure(text="DETENER" if on else "INICIAR", kind="danger" if on else "accent")

    def maybe_welcome(self):
        if not self.cfg["settings"].get("welcome_done"): self.show_welcome()

    def show_welcome(self):
        w = tk.Toplevel(self); w.configure(bg=BG); w.title(brand.APP_NAME); w.transient(self)
        try: w.iconbitmap(brand.ICO)
        except Exception: pass
        W, H = sc(680), sc(760)
        w.geometry("%dx%d+%d+%d" % (W, H, max(0, self.winfo_rootx() + (self.winfo_width() - W) // 2), max(0, self.winfo_rooty() + sc(40))))
        w.minsize(W, H)
        c = Card(w, "", CARD, 24); c.pack(fill="both", expand=True, padx=sc(16), pady=sc(16))
        b = c.body; b.columnconfigure(0, weight=1)
        try:
            w.img = tk.PhotoImage(file=brand.logo_path(128)); tk.Label(b, image=w.img, bg=CARD).grid(row=0, column=0, pady=(0, sc(6)))
        except Exception: pass
        tk.Label(b, text=tr("Bienvenido a %s") % brand.APP_NAME, fg=FG, bg=CARD, font=font(22, True)).grid(row=1, column=0)
        sub = T(b, "Controla las luces de tu teclado, touchpad y logos sin programas pesados.", MUTED, 11, False, CARD, justify="center"); sub.grid(row=2, column=0, pady=(sc(4), sc(18)), sticky="ew")
        autowrap(sub)
        steps = ["Elige un ambiente en INICIO: se aplica al instante.", "Ajusta efectos, reacción al pulsar y música en las otras pestañas.",
                 "Si tu equipo no se reconoce, ve a EQUIPO: lo configuras en 2 minutos.", "Activa «Iniciar con Windows» y olvídate."]
        for i, st in enumerate(steps):
            row = tk.Frame(b, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1); row.grid(row=3 + i, column=0, sticky="ew", pady=sc(4)); row.columnconfigure(1, weight=1)
            nc = tk.Canvas(row, width=sc(36), height=sc(36), bg=PANEL2, highlightthickness=0); nc.grid(row=0, column=0, padx=sc(12), pady=sc(10))
            nc.create_oval(sc(3), sc(3), sc(33), sc(33), fill=mixc(PANEL2, CYAN, 0.22), outline=CYAN, width=sc(2)); nc.create_text(sc(18), sc(18), text=str(i + 1), fill="#eaffff", font=font(12, True))
            tl = T(row, st, FG, 11, False, PANEL2, justify="left", anchor="w"); tl.grid(row=0, column=1, sticky="ew", padx=(0, sc(12))); autowrap(tl, 70)
        lf = tk.Frame(b, bg=CARD); lf.grid(row=8, column=0, pady=(sc(20), sc(4)))
        T(lf, "Idioma / Language", MUTED, 10, False, CARD).pack(side="left", padx=(0, sc(12)))
        Segmented(lf, [("es", "ES"), ("en", "EN")], i18n.lang(), lambda code: (w.destroy(), self.set_language(code), self.show_welcome()), size=10, height=34, pad=14, bg=CARD).pack(side="left")
        def done():
            self.cfg["settings"]["welcome_done"] = True; self._save(); w.destroy()
        NButton(b, "EMPEZAR", done, "accent", size=12, padx=36, height=44, bg=CARD).grid(row=9, column=0, pady=(sc(18), 0))
        w.protocol("WM_DELETE_WINDOW", done)

    def engine_running(self): return engine_pid() is not None
    def stop_engine_now(self): stop_engine()
    def start_engine_now(self): start_engine()

    # ---- pestaña efectos
    def pick_effect(self, eid):
        if self._loading or eid not in core.EFFECTS: return
        self.prof["base"]["type"] = eid; self.refresh_enable(); self.mark_gallery(); self.save_soon()

    # ---- pestaña reacción
    # ---- pestaña audio
    # ---- pestaña zonas
    def apply_scene(self, key):
        core_zones.apply_scene(self.prof, key, self.v_scene_pw.get())
        self.zst = {}
        nm, desc, d = core_zones.SCENES[key]
        self.lbl_scene.configure(text=tr("Escena «%s» aplicada. Ajusta cada zona en la pestaña ZONAS.") % tr(nm))
        self.refresh_enable(); self.mark_gallery(); self.load_zone_ui(); self.refresh_zone_ui(); self.save_soon()

    @property
    def zone(self): return self.prof["zones"][self.zone_sel]
    def setz(self, key, val): self.zone[key] = val; self.save_soon()

    def pick_zone(self, name):
        self.zone_sel = name; self.load_zone_ui(); self.refresh_zone_ui()

    def zone_copy(self):
        if self.zone_sel == "powerlogo": return
        other = "alienhead" if self.zone_sel == "touchpad" else "touchpad"
        if other not in self.zav: return
        self.prof["zones"][other] = copy.deepcopy(self.zone); self.save_soon()

    def load_zone_ui(self):
        if not self.zav: return
        was = self._loading; self._loading = True
        z = self.zone
        self.zmodes = core_zones.POWER_MODES if self.zone_sel == "powerlogo" else core_zones.MODES
        self.cb_zmode.configure(values=[tr(v) for v in self.zmodes.values()])
        self.cb_zmode.current(list(self.zmodes).index(z.get("mode", "keep")) if z.get("mode", "keep") in self.zmodes else 0)
        for n in ("z_speed", "z_bri", "z_gain", "z_smooth", "z_floor"):
            d = self.sl[n]; d["v"].set(z.get(d["key"], 0)); d["lab"].configure(text=self.fmt(d["v"].get()))
        self.zsw1.refresh(); self.zsw2.refresh()
        self.lbl_zname.configure(text=tr(core_zones.ZONES[self.zone_sel]).upper())
        self._loading = was

    def refresh_zone_ui(self):
        if not self.zav: return
        m = self.zone.get("mode", "keep")
        for n in self.zb_btns:
            self.zb_btns[n].configure(kind="accent" if n == self.zone_sel else "normal")
        self.zsw1.frame.grid() if m in ZUSE_COLOR else self.zsw1.frame.grid_remove()
        self.zsw2.frame.grid() if m in ZUSE_COLOR2 else self.zsw2.frame.grid_remove()
        d = self.sl["z_speed"]
        d["row"].grid() if m in ZUSE_SPEED else d["row"].grid_remove()
        for n in ("z_gain", "z_smooth", "z_floor"):
            d = self.sl[n]
            d["row"].grid() if m in core_zones.AUDIO_MODES else d["row"].grid_remove()
        on = m not in ("keep", "off")
        self.sl["z_bri"]["s"].configure(state="normal" if on else "disabled")

    # ---- pestaña teclas
    # ---- pestaña ajustes
    # ------------------------------------------------------------------ datos
    @property
    def prof(self): return self.cfg["profiles"][self.cfg["active"]]

    def setp(self, sect, key, val): self.prof[sect][key] = val; self.save_soon()

    def fmt(self, v): return "%.2f" % v if abs(v) < 10 else "%d" % v

    def load_profile_to_ui(self):
        self._loading = True
        p = self.prof; st = self.cfg["settings"]
        self.cb_prof["values"] = list(self.cfg["profiles"]); self.cb_prof.set(self.cfg["active"])
        self.v_bri.set(p["brightness"]); self.lbl_bri.configure(text="%d%%" % p["brightness"])
        pal_ids = list(core.PALETTES); self.cb_pal.current(pal_ids.index(p["base"]["palette"]) if p["base"]["palette"] in pal_ids else 0)
        for n, d in self.sl.items():
            src = st if d["sect"] == "settings" else (self.zone if d["sect"] == "zone" else p[d["sect"]])
            d["v"].set(src[d["key"]]); d["lab"].configure(text=self.fmt(d["v"].get()))
        self.v_rev.set(bool(p["base"].get("reverse")))
        self.cb_re.current(list(core.REACTIVES).index(p["reactive"]["type"]))
        self.cb_cm.current(["white", "palette", "custom"].index(p["reactive"]["color_mode"]))
        for b in (self.sw1, self.sw2, self.sw3, self.swr, self.swb): b.refresh()
        self.v_hk.set(bool(st.get("hotkeys", True))); self.v_tray.set(bool(st.get("tray", True)))
        self.cb_lang.current(["auto", "es", "en"].index(st.get("language", "auto")) if st.get("language", "auto") in ("auto", "es", "en") else 0)
        self.sp_idle.delete(0, "end"); self.sp_idle.insert(0, str(st.get("idle_minutes", 0)))
        self.cb_idle.current(0 if st.get("idle_mode", "off") == "off" else 1)
        self.cb_rule_prof["values"] = list(self.cfg["profiles"]); self.cb_rule_prof.set(self.cfg["active"])
        self.reload_rules()
        self._loading = False
        self.load_zone_ui(); self.refresh_zone_ui()
        self.refresh_enable(); self.mark_gallery(); self.update_sel_label()

    def reload_rules(self):
        for i in self.tv.get_children(): self.tv.delete(i)
        for exe, pr in self.cfg["settings"].get("app_rules", {}).items(): self.tv.insert("", "end", values=(exe, pr))
        if self.tv.get_children(): self.tv_empty.place_forget()
        else: self.tv_empty.place(in_=self.tv, relx=0.5, rely=0.55, anchor="center"); self.tv_empty.lift()

    def refresh_enable(self):
        b = self.prof["base"]; name, f, used, cat = core.EFFECTS[b["type"]]
        self.lbl_fxname.configure(text=tr(name).upper()); self.lbl_fxcat.configure(text=tr(cat).upper(), fg=CATCOL.get(cat, CYAN))
        def show(w, on):
            if on: w.grid()
            else: w.grid_remove()
        for n in ("speed", "scale", "angle", "density"):
            d = self.sl[n]
            show(d["row"], n in used)
        pal_on = "palette" in used
        show(self.pal_box, pal_on)
        custom = pal_on and b["palette"] == "custom"
        self.sw1.frame.grid() if ("color1" in used or custom) else self.sw1.frame.grid_remove()
        self.sw2.frame.grid() if ("color2" in used or custom) else self.sw2.frame.grid_remove()
        self.sw3.frame.grid() if custom else self.sw3.frame.grid_remove()
        self.draw_palette()
        on = self.prof["reactive"]["type"] != "none"
        for n in ("r_speed", "r_width", "r_life"): self.sl[n]["s"].configure(state="normal" if on else "disabled")
        self.cb_cm.configure(state="readonly" if on else "disabled")
        self.swr.configure(state="normal" if on and self.prof["reactive"]["color_mode"] == "custom" else "disabled")

    def on_change(self, what, name=None):
        if self._loading: return
        p = self.prof; st = self.cfg["settings"]
        if what == "brightness": p["brightness"] = int(self.v_bri.get()); self.lbl_bri.configure(text="%d%%" % p["brightness"])
        elif what == "pal": p["base"]["palette"] = list(core.PALETTES)[self.cb_pal.current()]; self.refresh_enable()
        elif what == "rev": p["base"]["reverse"] = self.v_rev.get()
        elif what == "re": p["reactive"]["type"] = list(core.REACTIVES)[self.cb_re.current()]; self.refresh_enable()
        elif what == "cm": p["reactive"]["color_mode"] = ["white", "palette", "custom"][self.cb_cm.current()]; self.refresh_enable()
        elif what == "zmode": self.zone["mode"] = list(self.zmodes)[self.cb_zmode.current()]; self.refresh_zone_ui()
        elif what == "hk": st["hotkeys"] = self.v_hk.get()
        elif what == "tray": st["tray"] = self.v_tray.get()
        elif what == "lang":
            code = ["auto", "es", "en"][self.cb_lang.current()]; self.after(60, lambda: self.set_language(code)); return
        elif what == "idle":
            try: st["idle_minutes"] = max(0, int(self.sp_idle.get() or 0))
            except ValueError: return
            st["idle_mode"] = "off" if self.cb_idle.current() == 0 else "dim"
        elif what == "slider":
            d = self.sl[name]; val = d["v"].get()
            tgt = st if d["sect"] == "settings" else (self.zone if d["sect"] == "zone" else p[d["sect"]])
            tgt[d["key"]] = int(val) if d["key"] in ("angle", "fps", "brightness") else round(val, 3)
            d["lab"].configure(text=self.fmt(val))
        self.save_soon()

    def save_soon(self):
        if self._save_job: self.after_cancel(self._save_job)
        self._save_job = self.after(150, self._save)

    def _save(self):
        self._save_job = None
        try:
            core.save_config(self.cfg); self.cfg_mtime = os.path.getmtime(core.CONFIG_PATH)
        except Exception as e: messagebox.showerror(brand.APP_NAME, tr("No se pudo guardar la configuración:") + "\n%s" % e)

    def watch_config(self):
        """Si el motor cambia el perfil (atajos) o se edita el archivo, la ventana se actualiza."""
        try:
            m = os.path.getmtime(core.CONFIG_PATH) if os.path.exists(core.CONFIG_PATH) else 0
            if m != self.cfg_mtime and not self._save_job:
                self.cfg_mtime = m; self.cfg = core.load_config(); self.load_profile_to_ui()
        except Exception: pass
        self.after(800, self.watch_config)

    # ------------------------------------------------------------------ perfiles
    def change_profile(self, name):
        self.cfg["active"] = name; self.rnd = core.Renderer(poll=True); self.load_profile_to_ui(); self._save()

    def _ask_name(self, title, initial=""):
        n = simpledialog.askstring(brand.APP_NAME, tr(title), initialvalue=initial, parent=self)
        if not n: return None
        n = n.strip()
        if n in self.cfg["profiles"] and n != initial: messagebox.showinfo(brand.APP_NAME, tr("Ya existe un perfil con ese nombre.")); return None
        return n

    def p_new(self):
        n = self._ask_name("Nombre del perfil nuevo:")
        if n: self.cfg["profiles"][n] = core.default_profile(); self.change_profile(n)

    def p_dup(self):
        n = self._ask_name("Nombre de la copia:", self.cfg["active"] + tr(" (copia)"))
        if n: self.cfg["profiles"][n] = copy.deepcopy(self.prof); self.change_profile(n)

    def p_ren(self):
        old = self.cfg["active"]; n = self._ask_name("Nuevo nombre:", old)
        if n and n != old:
            self.cfg["profiles"] = {(n if k == old else k): v for k, v in self.cfg["profiles"].items()}
            rules = self.cfg["settings"].get("app_rules", {})
            for k, v in list(rules.items()):
                if v == old: rules[k] = n
            self.cfg["active"] = n; self.load_profile_to_ui(); self._save()

    def p_del(self):
        if len(self.cfg["profiles"]) < 2: messagebox.showinfo(brand.APP_NAME, tr("Tiene que quedar al menos un perfil.")); return
        if messagebox.askyesno(brand.APP_NAME, tr("¿Eliminar el perfil «%s»?") % self.cfg["active"]):
            old = self.cfg["active"]; del self.cfg["profiles"][old]
            self.cfg["settings"]["app_rules"] = {k: v for k, v in self.cfg["settings"].get("app_rules", {}).items() if v != old}
            self.change_profile(next(iter(self.cfg["profiles"])))

    def p_reset(self):
        if messagebox.askyesno(brand.APP_NAME, tr("¿Restablecer el perfil «%s» a los valores iniciales?") % self.cfg["active"]):
            self.cfg["profiles"][self.cfg["active"]] = core.default_profile(); self.load_profile_to_ui(); self._save()

    def rule_add(self):
        exe = self.cb_exe.get().strip().lower(); pr = self.cb_rule_prof.get()
        if not exe or pr not in self.cfg["profiles"]: return
        if not exe.endswith(".exe"): exe += ".exe"
        self.cfg["settings"].setdefault("app_rules", {})[exe] = pr; self.reload_rules(); self._save()

    def rule_del(self):
        for i in self.tv.selection():
            self.cfg["settings"].get("app_rules", {}).pop(self.tv.item(i, "values")[0], None)
        self.reload_rules(); self._save()

    # ------------------------------------------------------------------ teclado / seleccion
    def led_at(self, e):
        for it in self.cv.find_overlapping(e.x, e.y, e.x, e.y):
            if it in self.rect2led: return self.rect2led[it]

    def cv_press(self, e):
        led = self.led_at(e)
        if led is None: return
        self._drag_mode = "remove" if led in self.sel else "add"
        (self.sel.discard if self._drag_mode == "remove" else self.sel.add)(led); self.update_sel_label()

    def cv_drag(self, e):
        led = self.led_at(e)
        if led is None or not self._drag_mode: return
        (self.sel.discard if self._drag_mode == "remove" else self.sel.add)(led); self.update_sel_label()

    def set_sel(self, s): self.sel = set(s); self.update_sel_label()

    def update_sel_label(self):
        if not hasattr(self, "ke_btns") or not self.ke_btns: return
        n = len(self.sel); nf = len(self.prof["fixed"]); npnt = len(self.prof["base"].get("paint", {}))
        self.lbl_selnum.configure(text=str(n), fg=CYAN if n else DIM)
        self.lbl_sel.configure(text=tr("tecla seleccionada") if n == 1 else tr("teclas seleccionadas"))
        self.lbl_nfixed.configure(text=str(nf)); self.lbl_npaint.configure(text=str(npnt))
        for k in ("fix", "unfix", "paint", "unpaint"): self.ke_btns[k].configure(state="normal" if n else "disabled")
        self.ke_btns["clrfix"].configure(state="normal" if nf else "disabled"); self.ke_btns["clrpaint"].configure(state="normal" if npnt else "disabled")
        self.btn_selclear.configure(state="normal" if n else "disabled")

    def ke_msg(self, many, one, n):
        """Confirmacion visible tras una accion de la pestaña TECLAS (se borra sola a los 5 s)."""
        self.lbl_kemsg.configure(text=tr(one) if n == 1 else tr(many) % n)
        if self._ke_job: self.after_cancel(self._ke_job)
        self._ke_job = self.after(5000, lambda: self.lbl_kemsg.configure(text=""))
        self.update_sel_label()

    def set_brush(self, c, refresh=False):
        self.brush = c
        if refresh and hasattr(self, "swb"): self.swb.refresh()
        if hasattr(self, "lbl_brush"): self.lbl_brush.configure(text=core.hexcol(c).upper())

    def k_fix(self):
        for l in self.sel: self.prof["fixed"][str(l)] = list(self.brush)
        self.save_soon(); self.ke_msg("✔ Color fijado en %d teclas.", "✔ Color fijado en 1 tecla.", len(self.sel))
    def k_unfix(self):
        n = sum(1 for l in self.sel if self.prof["fixed"].pop(str(l), None) is not None)
        self.save_soon(); self.ke_msg("✔ Se quitó el fijado de %d teclas.", "✔ Se quitó el fijado de 1 tecla.", n)
    def k_clear_fixed(self):
        if messagebox.askyesno(brand.APP_NAME, tr("¿Quitar TODAS las teclas fijas de este perfil?")):
            n = len(self.prof["fixed"]); self.prof["fixed"] = {}; self.save_soon(); self.ke_msg("✔ Se quitaron %d teclas fijas.", "✔ Se quitó 1 tecla fija.", n)
    def k_paint(self):
        if self.prof["base"]["type"] != "custom":
            if messagebox.askyesno(brand.APP_NAME, tr("Pintar teclas usa el efecto «Personalizado». ¿Cambiar el efecto a Personalizado?")):
                self.prof["base"]["type"] = "custom"; self.refresh_enable(); self.mark_gallery()
            else: return
        for l in self.sel: self.prof["base"]["paint"][str(l)] = list(self.brush)
        self.save_soon(); self.ke_msg("✔ %d teclas pintadas.", "✔ 1 tecla pintada.", len(self.sel))
    def k_unpaint(self):
        n = sum(1 for l in self.sel if self.prof["base"]["paint"].pop(str(l), None) is not None)
        self.save_soon(); self.ke_msg("✔ Se quitó la pintura de %d teclas.", "✔ Se quitó la pintura de 1 tecla.", n)
    def k_clear_paint(self):
        if messagebox.askyesno(brand.APP_NAME, tr("¿Borrar toda la pintura de este perfil?")):
            n = len(self.prof["base"]["paint"]); self.prof["base"]["paint"] = {}; self.save_soon(); self.ke_msg("✔ Se borró la pintura de %d teclas.", "✔ Se borró la pintura de 1 tecla.", n)

    # ------------------------------------------------------------------ motor
    def toggle_engine(self):
        if engine_pid(): stop_engine()
        else: start_engine()
        self.after(700, self.update_status)

    def update_status(self):
        on = engine_pid() is not None
        self.eng_on = on
        self.lbl_eng.configure(text=tr("● ACTIVO") if on else tr("● DETENIDO"), fg=GREEN if on else RED)
        self.btn_eng.configure(text="DETENER" if on else "INICIAR", kind="danger" if on else "accent")
        try: self.update_home()
        except Exception:
            if os.environ.get("LUMIVEX_DEBUG"): raise
        self.after(1000, self.update_status)

    def on_autostart(self):
        try: autostart_set(self.v_auto.get())
        except Exception as e: messagebox.showerror(brand.APP_NAME, str(e)); self.v_auto.set(autostart_get())

    # ------------------------------------------------------------------ vista previa
    def cur_audio(self):
        """Audio real si esta capturando, simulado si no."""
        if self.audio:
            self.audio.sens = self.prof["audio"].get("sensitivity", 1.0); self.audio.touch()
            if self.audio.ok and self.audio.active: return self.audio
        return self.synth

    def tick(self):
        try:
            self.ph += 1
            prof = self.prof
            au = None
            tab = self.nb.select()
            if core.needs_audio(prof) or tab in (self.tab_au, self.tab_zo): au = self.cur_audio()
            cols = self.rnd.frame(time.time() - self.t0, prof, au)
            fixed = prof["fixed"]
            for led, (r, tx, g) in self.items.items():
                c = cols.get(led, (0, 0, 0)); lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
                sel = led in self.sel; fx = str(led) in fixed
                hx = core.hexcol(c)
                self.cv.itemconfig(r, fill=hx, outline="#ffffff" if sel else ("#d4a017" if fx else mixc(hx, BG, 0.55)), width=sc(3) if (sel or fx) else sc(2))
                self.cv.itemconfig(g, fill=mixc(BG2, hx, 0.22 if lum > 20 else 0.0))
                self.cv.itemconfig(tx, fill="black" if lum > 140 else "white")
            if tab is self.tab_au: self.draw_meter(au)
            if tab is self.tab_zo: self.draw_zones(au, cols)
            if tab is self.tab_re: self.draw_react_demo()
            if self.ph % 2 == 0: self.anim_header()
            self.nb.anim()
        except Exception:
            if os.environ.get("LUMIVEX_DEBUG"): raise
        self.after(40, self.tick)

def single_instance():
    """Una sola ventana: si ya hay otra, se trae al frente y esta se cierra."""
    k = ctypes.windll.kernel32; k.CreateMutexW(None, False, "Local\\LumivexGui")
    if k.GetLastError() != 183: return True
    u = ctypes.windll.user32; found = []; prefix = brand.APP_NAME + " — "
    def each(h, _):
        buf = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, buf, 200)
        if buf.value.startswith(prefix) and u.IsWindowVisible(h): found.append(h)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(each), 0)
    if found: u.ShowWindow(found[0], 9); u.SetForegroundWindow(found[0])
    return False


def run():
    """Abre la ventana (una sola instancia)."""
    try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception: pass
    try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Lumivex.App")
    except Exception: pass
    if single_instance(): App().mainloop()


if __name__ == "__main__":
    run()

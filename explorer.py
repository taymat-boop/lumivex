"""Explorador de luces: crea el perfil de un equipo Alienware nuevo sin necesidad de capturas.
Enciende cada LED del controlador AlienFX (VID 187C) de uno en uno; el usuario dice que parte del equipo se ilumina
(zona del teclado, touchpad, logos...) y al final se guarda devices/usuario_<modelo>.json, que Lumivex detecta solo."""
import os, re, json, time
import tkinter as tk
from tkinter import ttk, messagebox
from ui_kit import *
from i18n import tr
import brand, devices

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = [("none", "No veo nada"), ("kz", "Zona del teclado"), ("touchpad", "Touchpad"), ("alienhead", "Logo de la tapa"),
         ("powerlogo", "Logo sobre el teclado"), ("other", "Otra cosa")]
ROLE_NAME = dict(ROLES)
MAX_LED = 63


def system_model():
    """Nombre del modelo segun la BIOS (p. ej. «Alienware m16 R2»)."""
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS")
        return str(winreg.QueryValueEx(k, "SystemProductName")[0]).strip() or "Alienware"
    except Exception:
        return "Alienware"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_") or "equipo"


def build_profile(name, vid, pid, assign):
    """assign: {led: (rol, numero_de_zona)}. Devuelve el perfil (dict) o lanza ValueError si no hay zonas de teclado."""
    kz = sorted([l for l, (r, n) in assign.items() if r == "kz"], key=lambda l: assign[l][1])
    if not kz: raise ValueError("no hay ninguna zona de teclado marcada")
    n = len(kz); span = 22.0; w = span / n - 0.5
    keys = [[led, "Z%d" % (i + 1), round((i + 0.5) * span / n, 2), 1, round(w, 2), 4.0] for i, led in enumerate(kz)]
    zones = {r: l for l, (r, _) in assign.items() if r in ("touchpad", "alienhead", "powerlogo")}
    p = {"id": "usuario_" + slug(name), "name": name, "short": name.replace("Alienware ", "").strip() or name,
         "user_made": True, "match": {"keyboard": {"vid": "%04X" % vid, "pid": "%04X" % pid}},
         "keyboard": {"protocol": "alienfx_v4", "vid": "%04X" % vid, "pid": "%04X" % pid, "usage_page": "FF00", "usage": "0", "feature_len": 0,
                      "leds": kz, "layout": {"keys": keys, "hidden": [], "vk": {}}}}
    if zones:
        z = {"protocol": "alienfx_v4", "vid": "%04X" % vid, "pid": "%04X" % pid, "usage_page": "FF00", "leds": zones}
        if "powerlogo" in zones: z["power_led"] = zones["powerlogo"]; z["power_anims"] = [91, 92, 93, 94, 95, 96]
        p["zones"] = z
    return p


class ExplorerWindow(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app; self.fx = None; self.led = 0; self.assign = {}; self.was_running = False; self.lit = set()
        self.title(tr("Explorador de luces") + " — " + brand.APP_NAME)
        self.configure(bg=BG); W, H = sc(820), sc(800); self.geometry("%dx%d+%d+%d" % (W, H, max(0, app.winfo_rootx() + (app.winfo_width() - W) // 2), max(0, app.winfo_rooty() + sc(30)))); self.minsize(sc(760), sc(740)); self.transient(app)
        try: self.iconbitmap(brand.ICO)
        except Exception: pass
        c = Card(self, "Explorador de luces · crea el perfil de tu equipo", CARD, 14); c.pack(fill="both", expand=True, padx=sc(14), pady=sc(14))
        b = c.body; b.columnconfigure(0, weight=1)
        autowrap(T(b, "Este asistente enciende las luces del controlador una por una. Tú dices qué parte del equipo se ilumina y se crea un perfil propio, "
             "sin capturas ni conocimientos técnicos. Dura unos 2 minutos.", MUTED, 10, justify="left", anchor="w", bg=CARD)).grid(row=0, column=0, columnspan=3, sticky="ew")
        autowrap(T(b, "Seguridad: solo se envían órdenes de color estándar. Si algo no responde, basta con reiniciar el equipo.", AMBER, 9, justify="left", anchor="w", bg=CARD)).grid(row=1, column=0, columnspan=3, sticky="ew", pady=(sc(4), sc(10)))
        row = tk.Frame(b, bg=CARD); row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=sc(4))
        T(row, "Controlador:", FG, 10, bg=CARD).pack(side="left")
        self.cb_dev = ttk.Combobox(row, state="readonly", width=34, font=font(10)); self.cb_dev.pack(side="left", padx=sc(10))
        self.devs = self._controllers(); self.cb_dev["values"] = [d[1] for d in self.devs]
        if self.devs: self.cb_dev.current(0)
        self.btn_start = NButton(row, "COMENZAR", self.start, "accent", size=9, bg=CARD); self.btn_start.pack(side="left", padx=sc(6))
        self.lbl_state = autowrap(T(b, "", MUTED, 10, justify="left", anchor="w", bg=CARD)); self.lbl_state.grid(row=3, column=0, columnspan=3, sticky="ew")
        # --- zona de prueba
        self.big = T(b, "LED —", CYAN, 30, True, bg=CARD); self.big.grid(row=4, column=0, columnspan=3, pady=(sc(8), 0))
        T(b, "¿Qué se ilumina ahora mismo en tu equipo?", FG, 11, True, bg=CARD).grid(row=5, column=0, columnspan=3, pady=(0, sc(6)))
        rf = tk.Frame(b, bg=CARD); rf.grid(row=6, column=0, columnspan=3)
        self.role_btns = []
        for i, (code, text) in enumerate(ROLES):
            nb = NButton(rf, text, lambda c=code: self.pick(c), "normal", size=9, padx=10, height=38, bg=CARD, minw=170)
            nb.grid(row=i // 3, column=i % 3, padx=sc(4), pady=sc(4)); self.role_btns.append(nb)
        nav = tk.Frame(b, bg=CARD); nav.grid(row=7, column=0, columnspan=3, pady=sc(8))
        NButton(nav, "◀ ANTERIOR", lambda: self.goto(self.led - 1), "normal", size=9, bg=CARD).pack(side="left", padx=sc(4))
        NButton(nav, "REPETIR", lambda: self.goto(self.led), "normal", size=9, bg=CARD).pack(side="left", padx=sc(4))
        NButton(nav, "SIGUIENTE ▶", lambda: self.goto(self.led + 1), "normal", size=9, bg=CARD).pack(side="left", padx=sc(4))
        # --- resultados
        self.tv = ttk.Treeview(b, columns=("led", "rol"), show="headings", height=4)
        self.tv.heading("led", text=tr("LED"), anchor="w"); self.tv.heading("rol", text=tr("PARTE DEL EQUIPO"), anchor="w")
        self.tv.column("led", width=sc(90), anchor="w"); self.tv.column("rol", width=sc(380), anchor="w")
        self.tv.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(sc(8), sc(4)))
        sv = tk.Frame(b, bg=CARD); sv.grid(row=9, column=0, columnspan=3, sticky="ew", pady=sc(8))
        T(sv, "Nombre del perfil:", FG, 10, bg=CARD).pack(side="left")
        self.ent = tk.Entry(sv, width=24, bg=PANEL2, fg=FG, insertbackground=CYAN, relief="flat", font=font(11), highlightthickness=1, highlightbackground=EDGE2, highlightcolor=CYAN)
        self.ent.pack(side="left", padx=sc(10), ipady=sc(4)); self.ent.insert(0, system_model())
        self.btn_save = NButton(sv, "GUARDAR PERFIL", self.save, "accent", size=9, bg=CARD); self.btn_save.pack(side="left", padx=sc(4))
        NButton(sv, "CERRAR", self.close, "normal", size=9, bg=CARD).pack(side="left", padx=sc(4))
        self.set_enabled(False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        if not self.devs: self.lbl_state.configure(text=tr("No se encontró ningún controlador AlienFX (VID 187C) en este equipo."), fg=RED)

    # ---- helpers
    def _controllers(self):
        out = []
        d = devices.detect()
        prof_ids = {(int(b["vid"], 16), int(b["pid"], 16)) for p in devices.load_profiles().values() for b in (p.get("keyboard"), p.get("zones")) if b}
        for v, p in d["ids"]:
            if v in devices.AWV:
                lab = "%04X:%04X" % (v, p) + ("  (" + tr("ya tiene perfil") + ")" if (v, p) in prof_ids else "  (" + tr("sin perfil") + ")")
                out.append(((v, p), lab))
        return out

    def set_enabled(self, on):
        for b in self.role_btns: b.configure(kind="normal")
        self._on = on
        self.big.configure(fg=CYAN if on else DIM)

    def start(self):
        if not self.devs: return
        (vid, pid), _ = self.devs[self.cb_dev.current()]
        try:
            import fxhid
            self.was_running = self.app.engine_running()
            if self.was_running: self.app.stop_engine_now(); time.sleep(0.6)
            self.fx = fxhid.Fx({"vid": "%04X" % vid, "pid": "%04X" % pid, "usage_page": "FF00"})
        except Exception as e:
            self.lbl_state.configure(text=tr("No se pudo abrir el controlador: ") + str(e), fg=RED)
            if self.was_running: self.app.start_engine_now()
            return
        self.vid, self.pid = vid, pid
        self.lbl_state.configure(text=tr("Controlador abierto. Mira tu equipo: cada luz se enciende en blanco. Si es el teclado, marca sus zonas de izquierda a derecha."), fg=GREEN)
        self.btn_start.configure(text="REINICIAR")
        self.assign = {}; self.refresh_list(); self.set_enabled(True); self.goto(0)

    def goto(self, led):
        if self.fx is None: return
        led = max(0, min(MAX_LED, led)); self.led = led
        try:
            colors = {l: (0, 0, 0) for l in self.lit}; colors[led] = (255, 255, 255)
            self.fx.last.clear()
            self.fx.set_leds(colors); self.lit.add(led)
            self.big.configure(text="LED %d" % led)
        except Exception as e:
            self.lbl_state.configure(text=tr("Error al hablar con el controlador: ") + str(e) + "\n" + tr("Prueba «REINICIAR CONTROLADOR» en la pestaña EQUIPO."), fg=RED)

    def pick(self, role):
        if self.fx is None: return
        if role == "kz":
            n = 1 + sum(1 for r, _ in self.assign.values() if r == "kz")
            self.assign[self.led] = ("kz", n)
        elif role == "none": self.assign.pop(self.led, None)
        else: self.assign[self.led] = (role, 0)
        self.refresh_list(); self.goto(self.led + 1)

    def refresh_list(self):
        for i in self.tv.get_children(): self.tv.delete(i)
        for led in sorted(self.assign):
            r, n = self.assign[led]
            self.tv.insert("", "end", values=(led, tr(ROLE_NAME[r]) + (" %d" % n if r == "kz" else "")))

    def save(self):
        if not self.assign: messagebox.showinfo(brand.APP_NAME, tr("Aún no has marcado ninguna luz."), parent=self); return
        try: prof = build_profile(self.ent.get().strip() or system_model(), self.vid, self.pid, self.assign)
        except ValueError:
            messagebox.showinfo(brand.APP_NAME, tr("Marca al menos una luz como «Zona del teclado» (la que ilumina el teclado)."), parent=self); return
        path = os.path.join(devices.USER_DEV_DIR, prof["id"] + ".json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f: json.dump(prof, f, ensure_ascii=False, indent=1)
        messagebox.showinfo(brand.APP_NAME, tr("Perfil guardado. Cierra y vuelve a abrir Lumivex para que lo use.") + "\n\n" + path, parent=self)
        self.close()

    def close(self):
        try:
            if self.fx is not None:
                self.fx.last.clear(); self.fx.set_leds({l: (0, 0, 0) for l in self.lit}); self.fx.close()
        except Exception: pass
        self.fx = None
        if self.was_running: self.app.start_engine_now()
        self.destroy()


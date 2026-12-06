"""Construccion de la ventana de Lumivex (cabecera, vista previa y pestañas). Todo con el sistema de diseño de ui_kit:
medidas en pixeles logicos (sc), textos en puntos, y contenido que se adapta al tamaño de la ventana."""
import time, math, copy, tkinter as tk
from tkinter import ttk, colorchooser
import core, core_zones, devices, brand, i18n, explorer
from i18n import tr
from ui_kit import *

BRUSHES = ["#ff0000", "#ff7a00", "#ffd000", "#38ff3c", "#00ffd5", "#0090ff", "#6a2cff", "#ff00d0", "#ffffff", "#7a7a7a", "#ff6b81", "#000000"]

TIPS = {
    "speed": "Qué tan rápido se mueve el efecto.", "scale": "Tamaño de las formas del efecto: más grande = más suave.",
    "angle": "Hacia dónde se mueve el efecto, en grados.", "density": "Cuántos elementos aparecen a la vez (gotas, estrellas…).",
    "level": "Brillo solo de este efecto. El brillo general está arriba a la derecha.",
    "r_speed": "Velocidad con la que crece la onda al pulsar una tecla.", "r_width": "Grosor del anillo de luz de cada onda.",
    "r_life": "Cuánto tarda en desaparecer la onda.",
    "a_sens": "Súbela si las luces casi no se mueven con la música; bájala si siempre están al máximo.",
    "a_pulse": "El brillo de todo el teclado late con los graves.", "a_speed": "El efecto va más rápido cuanto más fuerte suena.",
    "a_flash": "Un destello blanco con cada golpe de ritmo.",
    "z_speed": "Velocidad de la animación de esta zona.", "z_bri": "Brillo solo de esta zona.",
    "z_gain": "Cuánto reacciona esta zona a la música.", "z_smooth": "Rápido = sigue cada golpe; lento = cambios más suaves.",
    "z_floor": "Brillo con el que se queda cuando no hay sonido.", "fps": "Más fluidez gasta un poco más de procesador.",
}

# id, nombre, descripcion, ajustes del efecto, zonas (sync | static | ('scene', clave))
PRESETS = [
    ("gamer", "Gamer", "Ondas de color vivo", dict(type="wave", palette="rainbow", speed=0.3, level=0.75), "sync"),
    ("relax", "Relax", "Aurora suave y tranquila", dict(type="aurora", palette="ocean", speed=0.15, level=0.6), "sync"),
    ("fire", "Fuego", "Llamas que suben sin parar", dict(type="fire", speed=0.5, level=0.75), "sync"),
    ("ice", "Hielo", "Respiración fría y limpia", dict(type="breathing", palette="ice", speed=0.25, level=0.65), "sync"),
    ("matrix", "Matrix", "Lluvia verde digital", dict(type="matrix", palette="matrix", speed=0.5, level=0.75), "sync"),
    ("night", "Noche estrellada", "Estrellas que titilan", dict(type="stars", palette="galaxy", speed=0.3, level=0.65), "sync"),
    ("party", "Fiesta", "Todo se mueve con tu música", dict(type="a_spectrum", palette="neon", speed=0.5, level=0.85), ("scene", "sync")),
    ("soft", "Luz cálida", "Un solo color fijo y discreto", dict(type="static", color1=[255, 160, 70], level=0.55), "static"),
]
CATCOL = {"Movimiento": CYAN, "Calmados": VIOL, "Naturaleza": GREEN, "Audio": MAG, "Personalizado": AMBER}


class Swatch:
    """Muestra de color clicable (abre el selector de color)."""
    def __init__(self, app, parent, label, getter, setter):
        bg = parent.cget("bg"); self.app = app; self.getter = getter; self.setter = setter; self.state = "normal"
        self.frame = tk.Frame(parent, bg=bg)
        if label: T(self.frame, label, MUTED, 9, True, bg).pack(side="left", padx=(0, sc(8)))
        self.cv = tk.Canvas(self.frame, width=sc(58), height=sc(30), bg=bg, highlightthickness=0, cursor="hand2"); self.cv.pack(side="left")
        self.cv.bind("<Button-1>", lambda e: self.pick()); self.cv.bind("<Enter>", lambda e: self._h(True)); self.cv.bind("<Leave>", lambda e: self._h(False))
        self.hov = False; self.bgc = bg; self.refresh()

    def _h(self, v): self.hov = v; self.refresh()

    def refresh(self):
        c = self.cv; c.delete("all"); w, h = int(c["width"]), int(c["height"])
        col = core.hexcol(self.getter()); dis = self.state == "disabled"
        rrect(c, sc(2), sc(2), w - sc(2), h - sc(2), sc(7), fill=mixc(self.bgc, col, 0.35) if dis else col, outline=CYAN if (self.hov and not dis) else EDGE2, width=sc(2) if self.hov else 1)

    def configure(self, **kw):
        if "state" in kw: self.state = kw["state"]; self.cv.configure(cursor="arrow" if self.state == "disabled" else "hand2"); self.refresh()
    config = configure

    def pick(self):
        if self.state == "disabled": return
        c = colorchooser.askcolor(color=core.hexcol(self.getter()), parent=self.app, title=tr("Elegir color"))
        if c and c[0]: self.setter([int(x) for x in c[0]]); self.refresh()


class TabsMixin:
    # ------------------------------------------------------------------ estilo ttk
    def _style(self):
        st = ttk.Style(self); st.theme_use("clam")
        st.configure(".", background=CARD, foreground=FG, fieldbackground=PANEL2, bordercolor=EDGE2, lightcolor=PANEL2, darkcolor=PANEL2, font=font(10))
        st.configure("TCombobox", arrowcolor=CYAN, background=PANEL2, foreground=FG, padding=(sc(8), sc(5)), bordercolor=EDGE2, arrowsize=sc(16), relief="flat")
        st.map("TCombobox", fieldbackground=[("readonly", PANEL2), ("disabled", BG2)], foreground=[("readonly", FG), ("disabled", DIM)],
               bordercolor=[("focus", CYAN), ("hover", CYAN)], background=[("active", EDGE)], arrowcolor=[("disabled", DIM)])
        st.configure("TSpinbox", arrowcolor=CYAN, background=PANEL2, foreground=FG, fieldbackground=PANEL2, padding=(sc(6), sc(4)), bordercolor=EDGE2, arrowsize=sc(14))
        st.configure("TEntry", fieldbackground=PANEL2, foreground=FG, padding=(sc(6), sc(4)), bordercolor=EDGE2)
        st.configure("Treeview", background=PANEL2, fieldbackground=PANEL2, foreground=FG, borderwidth=0, rowheight=sc(32), font=font(10))
        st.map("Treeview", background=[("selected", mixc(PANEL2, CYAN, 0.35))], foreground=[("selected", "#ffffff")])
        st.configure("Treeview.Heading", background=BG2, foreground=CYAN, font=font(9, True), borderwidth=0, relief="flat", padding=(sc(8), sc(6)))
        st.map("Treeview.Heading", background=[("active", BG2)])
        st.configure("Vertical.TScrollbar", background=EDGE, troughcolor=BG2, arrowcolor=CYAN, bordercolor=BG2, lightcolor=EDGE, darkcolor=EDGE, gripcount=0)
        st.map("Vertical.TScrollbar", background=[("active", EDGE2)])
        self.option_add("*TCombobox*Listbox.background", PANEL2); self.option_add("*TCombobox*Listbox.foreground", FG)
        self.option_add("*TCombobox*Listbox.selectBackground", mixc(PANEL2, CYAN, 0.45)); self.option_add("*TCombobox*Listbox.font", font(10))

    # ------------------------------------------------------------------ pieza comun: filas de formulario
    def slider(self, parent, row, name, label, lo, hi, sect, key, col=0):
        bg = parent.cget("bg")
        fr = tk.Frame(parent, bg=bg); fr.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(sc(7), 0))
        top = tk.Frame(fr, bg=bg); top.pack(fill="x")
        l = T(top, label, FG, 10, False, bg); l.pack(side="left")
        lab = T(top, "", CYAN, 10, True, bg); lab.pack(side="right")
        v = tk.DoubleVar()
        s = NSlider(fr, v, lo, hi, lambda x, n=name: self.on_change("slider", n), bg=bg, width=100); s.pack(fill="x", pady=(sc(2), 0))
        if name in TIPS: tip(l, TIPS[name]); tip(s, TIPS[name])
        self.sl[name] = dict(v=v, lab=lab, s=s, l=l, row=fr, sect=sect, key=key, lo=lo, hi=hi)

    def swatch(self, parent, label, getter, setter): return Swatch(self, parent, label, getter, setter)

    def toggle_row(self, parent, row, text, var, cmd, sub=None):
        bg = parent.cget("bg")
        fr = tk.Frame(parent, bg=bg); fr.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(sc(10), 0)); fr.columnconfigure(1, weight=1)
        NToggle(fr, var, cmd, bg=bg).grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, sc(12)))
        T(fr, text, FG, 10, False, bg).grid(row=0, column=1, sticky="w")
        if sub: autowrap(T(fr, sub, MUTED, 9, False, bg, justify="left", anchor="w"), 70).grid(row=1, column=1, sticky="w")
        return fr

    def field(self, parent, row, label, widget_fn, sub=None):
        """Etiqueta arriba y control debajo. widget_fn(parent) devuelve el control ya creado (se coloca con grid)."""
        bg = parent.cget("bg")
        fr = tk.Frame(parent, bg=bg); fr.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(sc(9), 0))
        T(fr, label, FG, 10, False, bg).pack(anchor="w")
        w = widget_fn(fr); w.pack(anchor="w", fill="x", pady=(sc(3), 0))
        if sub: autowrap(T(fr, sub, MUTED, 9, False, bg, justify="left", anchor="w")).pack(anchor="w")
        return fr

    def combo(self, parent, values, width=24, cb=None):
        c = ttk.Combobox(parent, state="readonly", values=values, width=width, font=font(10))
        if cb: c.bind("<<ComboboxSelected>>", lambda e: cb())
        return c

    def scroll_card(self, parent, title, accent=CYAN):
        """Tarjeta cuyo contenido se desplaza si la ventana es baja. Devuelve (tarjeta, cuerpo)."""
        c = Card(parent, title, CARD, 14, accent)
        sf = ScrollFrame(c.body, CARD); sf.pack(fill="both", expand=True); sf.body.columnconfigure(0, weight=1)
        return c, sf.body

    # ------------------------------------------------------------------ cabecera
    def _build_header(self):
        self.sl = {}
        hdr = tk.Frame(self, bg=BG); hdr.pack(fill="x", padx=sc(22), pady=(sc(14), 0))
        # derecha: motor
        er = tk.Frame(hdr, bg=BG); er.pack(side="right")
        self.btn_eng = NButton(er, "INICIAR", self.toggle_engine, "accent", size=10, padx=18, height=38, bg=BG, minw=112); self.btn_eng.pack(side="right")
        pill = tk.Frame(er, bg=PANEL2, highlightbackground=EDGE2, highlightthickness=1); pill.pack(side="right", padx=(0, sc(12)))
        self.lbl_eng = T(pill, "● MOTOR", MUTED, 10, True, PANEL2, padx=sc(12), pady=sc(6), width=11); self.lbl_eng.pack()
        divider(hdr, vertical=True).pack(side="right", fill="y", padx=sc(16), pady=sc(8))
        # idioma
        lg = tk.Frame(hdr, bg=BG); lg.pack(side="right")
        T(lg, "IDIOMA", MUTED, 8, True, BG).pack(anchor="w")
        seg = Segmented(lg, [("es", "ES"), ("en", "EN")], i18n.lang(), self.set_language, size=9, height=32, pad=11, bg=BG); seg.pack(pady=(sc(3), 0))
        tip(seg, "Cambiar el idioma · Change language")
        divider(hdr, vertical=True).pack(side="right", fill="y", padx=sc(16), pady=sc(8))
        # marca
        brand_f = tk.Frame(hdr, bg=BG); brand_f.pack(side="left")
        try:
            want = sc(46); px = min((44, 64, 128), key=lambda p: abs(p - want))
            self.logo_img = tk.PhotoImage(file=brand.logo_path(px)); tk.Label(brand_f, image=self.logo_img, bg=BG).pack(side="left", padx=(0, sc(12)))
        except Exception: pass
        tt = tk.Frame(brand_f, bg=BG); tt.pack(side="left")
        T(tt, brand.APP_NAME.upper(), FG, 22, True, BG).pack(anchor="w")
        T(tt, tr("CONTROL DE ILUMINACIÓN") + "  ·  " + core.PROFILE.get("short", core.PROFILE["name"]).upper(), CYAN, 9, True, BG).pack(anchor="w")
        self.dev_state = devices.detect()
        divider(hdr, vertical=True).pack(side="left", fill="y", padx=sc(18), pady=sc(8))
        # perfil
        pf = tk.Frame(hdr, bg=BG); pf.pack(side="left")
        T(pf, "PERFIL", MUTED, 8, True, BG).pack(anchor="w")
        row = tk.Frame(pf, bg=BG); row.pack(anchor="w", pady=(sc(3), 0))
        self.cb_prof = ttk.Combobox(row, state="readonly", width=15, font=font(11)); self.cb_prof.pack(side="left", padx=(0, sc(8)))
        self.cb_prof.bind("<<ComboboxSelected>>", lambda e: self.change_profile(self.cb_prof.get()))
        for icon, cmd, kind, hint in (("plus", self.p_new, "normal", "Crear un perfil nuevo"), ("copy", self.p_dup, "normal", "Copiar este perfil"),
                                      ("edit", self.p_ren, "normal", "Cambiar el nombre del perfil"), ("trash", self.p_del, "danger", "Borrar este perfil")):
            tip(IconButton(row, icon, cmd, kind, 34, BG), hint).pack(side="left", padx=sc(2))
        divider(hdr, vertical=True).pack(side="left", fill="y", padx=sc(18), pady=sc(8))
        # brillo
        bf = tk.Frame(hdr, bg=BG); bf.pack(side="left")
        bt = tk.Frame(bf, bg=BG); bt.pack(fill="x")
        T(bt, "BRILLO", MUTED, 8, True, BG).pack(side="left")
        self.lbl_bri = T(bt, "100%", CYAN, 10, True, BG); self.lbl_bri.pack(side="right")
        self.v_bri = tk.DoubleVar()
        NSlider(bf, self.v_bri, 5, 100, lambda v: self.on_change("brightness"), width=150, height=32, bg=BG).pack(pady=(sc(2), 0))
        # aviso de equipo
        if not self.dev_state["supported"]:
            T(self, "⚠  EQUIPO NO RECONOCIDO · ve a la pestaña EQUIPO", AMBER, 9, True, BG).pack(anchor="w", padx=sc(24), pady=(sc(4), 0))
        self.strip = tk.Canvas(self, height=sc(3), bg=BG, highlightthickness=0); self.strip.pack(fill="x", padx=sc(22), pady=(sc(12), 0))
        self.strip_ids = [self.strip.create_rectangle(0, 0, 0, sc(3), fill=BG, outline="") for _ in range(90)]
        self.strip.bind("<Configure>", self._strip_layout)

    # ------------------------------------------------------------------ vista previa del teclado (se adapta a la ventana)
    def _build_preview(self):
        panel = tk.Frame(self, bg=BG2, highlightbackground=EDGE, highlightthickness=1)
        panel.pack(fill="x", padx=sc(22), pady=(sc(12), 0))
        self.cv = tk.Canvas(panel, height=sc(260), bg=BG2, highlightthickness=0); self.cv.pack(fill="x")
        self.items = {}; self.rect2led = {}
        for led, label, x, y, w in core.KEYS:
            g = self.cv.create_polygon(0, 0, 0, 0, 0, 0, fill=BG2, outline="")
            r = self.cv.create_polygon(0, 0, 0, 0, 0, 0, fill="#222", outline=EDGE, width=2)
            tx = self.cv.create_text(0, 0, text=tr(label), fill="white", font=font(10, True))
            self.items[led] = (r, tx, g); self.rect2led[r] = led; self.rect2led[tx] = led; self.rect2led[g] = led
        self.cv.bind("<Button-1>", self.cv_press); self.cv.bind("<B1-Motion>", self.cv_drag); self.cv.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag_mode", None))
        self.thumb_cells = []                                    # celdas de la miniatura (22x6) que cubre cada tecla
        for led, label, x, y, w in core.KEYS:
            h = core.KEYH.get(led, 1.0)
            c0 = max(0, int(x - w / 2 + 0.5)); c1 = min(21, max(c0, int(x + w / 2 - 0.5)))
            r0 = max(0, min(5, int(y))); r1 = min(5, max(r0, int(y + h - 1 + 1e-6)))
            self.thumb_cells.append((led, [(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]))
        self.lbl_hint = T(panel, "Clic o arrastra sobre las teclas para seleccionarlas (borde blanco)  ·  borde dorado = tecla fija  ·  escribe para probar las reacciones", MUTED, 9, False, BG2)
        self.lbl_hint.pack(pady=(0, sc(9)))
        self._kb_size = (0, 0); self.cv.bind("<Configure>", lambda e: self.layout_keyboard())

    def layout_keyboard(self):
        c = self.cv; cw = max(c.winfo_width(), 300); wh = max(self.winfo_height(), 600)
        S = max(sc(20), min((cw - sc(40)) / core.XSPAN, wh * 0.23 / 6.6, sc(34)))
        if (round(cw), round(S)) == self._kb_size: return
        self._kb_size = (round(cw), round(S))
        if wh < sc(850): self.lbl_hint.pack_forget()
        elif not self.lbl_hint.winfo_ismapped(): self.lbl_hint.pack(pady=(0, sc(9)))
        top = sc(34); xo = (cw - core.XSPAN * S) / 2; gap = max(2, S * 0.055); ch = max(3, S * 0.16)
        c.delete("deco")
        step = sc(26)
        H = int(top + 5 * S * 1.06 + S * 0.3 + S + sc(14))
        for gx in range(0, cw, step): c.create_line(gx, 0, gx, H, fill="#0a0f1f", tags="deco")
        for gy in range(0, H, step): c.create_line(0, gy, cw, gy, fill="#0a0f1f", tags="deco")
        c.create_text(sc(16), sc(15), text=tr("VISTA EN VIVO · TECLADO"), anchor="w", fill=MUTED, font=font(9, True), tags="deco")
        c.tag_lower("deco")
        for led, label, x, y, w in core.KEYS:
            x0 = xo + (x - w / 2) * S + gap; x1 = xo + (x + w / 2) * S - gap
            y0 = top + y * S * 1.06 + (S * 0.3 if y else 0) + gap; y1 = y0 + S - 2 * gap + (core.KEYH.get(led, 1.0) - 1) * S * 1.06
            r, tx, g = self.items[led]
            c.coords(g, *chamfer(x0 - 3, y0 - 3, x1 + 3, y1 + 3, ch + 2, ch / 2)); c.coords(r, *chamfer(x0, y0, x1, y1, ch, ch / 2))
            lbl = c.itemcget(tx, "text"); wpx = x1 - x0
            px = int(min(S * 0.36, max(sc(9), (wpx - sc(8)) / max(1.0, len(lbl) * 0.58)))) if len(lbl) > 1 else int(S * 0.38)
            c.coords(tx, (x0 + x1) / 2, (y0 + y1) / 2 + 1); c.itemconfig(tx, font=font(max(sc(9), px), True, px=True))
        if int(c["height"]) != H: c.configure(height=H)

    def _strip_layout(self, e):
        n = len(self.strip_ids); w = max(e.width, 10)
        for i, it in enumerate(self.strip_ids): self.strip.coords(it, i * w / n, 0, (i + 1) * w / n + 1, sc(3))

    def anim_header(self):
        n = len(self.strip_ids); ph = (self.ph * 0.012) % 1.0
        for i, it in enumerate(self.strip_ids):
            f = i / n; d = min(abs(f - ph), 1 - abs(f - ph))
            k = 0.16 + 0.84 * math.exp(-(d * 9) ** 2)
            self.strip.itemconfig(it, fill=mixc(BG, mixc(CYAN, MAG, f), k))
        if self.eng_on:
            k = 0.55 + 0.45 * math.sin(self.ph * 0.18)
            self.lbl_eng.configure(fg=mixc(PANEL2, GREEN, 0.6 + 0.4 * k))

    # ------------------------------------------------------------------ ensamblado
    def _build(self):
        self.v_auto = tk.BooleanVar(value=self.autostart_get())
        self._build_header(); self._build_preview()
        self.nb = TabView(self); self.nb.pack(fill="both", expand=True, padx=sc(22), pady=(sc(12), sc(18)))
        self.tab_home = self.nb.page("INICIO"); self.tab_fx = self.nb.page("EFECTOS"); self.tab_re = self.nb.page("REACCIÓN"); self.tab_au = self.nb.page("AUDIO")
        self.tab_zo = self.nb.page("ZONAS"); self.tab_ke = self.nb.page("TECLAS"); self.tab_se = self.nb.page("AJUSTES"); self.tab_eq = self.nb.page("EQUIPO")
        self._build_home(); self._build_fx(); self._build_re(); self._build_au(); self._build_zo(); self._build_ke(); self._build_se(); self._build_eq()

    # ------------------------------------------------------------------ INICIO
    def _build_home(self):
        t = self.tab_home; t.columnconfigure(0, weight=3, uniform="h"); t.columnconfigure(1, weight=2, uniform="h"); t.rowconfigure(0, weight=1)
        left = Card(t, "Ambientes rápidos · un clic y listo", CARD, 14); left.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        self.lbl_toast = T(left.body, "Elige un ambiente: se aplica al instante en tu teclado. Luego puedes ajustarlo en las otras pestañas.", MUTED, 9, False, CARD, justify="left", anchor="w")
        self.lbl_toast.pack(side="bottom", fill="x", pady=(sc(8), 0)); autowrap(self.lbl_toast)
        self.pcv = tk.Canvas(left.body, bg=CARD, highlightthickness=0); self.pcv.pack(fill="both", expand=True)
        self.pcv.bind("<Configure>", lambda e: self.layout_presets())
        self.pre_ids = {}; self.pre_sel = None; self.pre_hover = None; self.pre_rend = {p[0]: core.Renderer(poll=False) for p in PRESETS}
        right, rb = self.scroll_card(t, "Tu equipo", MAG); right.grid(row=0, column=1, sticky="nsew")
        self.lbl_model = T(rb, "", FG, 17, True, CARD, justify="left", anchor="w"); self.lbl_model.grid(row=0, column=0, sticky="ew")
        self.lbl_devs = T(rb, "", MUTED, 10, False, CARD, justify="left", anchor="w"); self.lbl_devs.grid(row=1, column=0, sticky="ew", pady=(sc(3), sc(12)))
        autowrap(self.lbl_devs)
        box = tk.Frame(rb, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1); box.grid(row=2, column=0, sticky="ew"); box.columnconfigure(1, weight=1)
        self.chk = {}; self.chk_txt = {}
        rows = (("dev", "Equipo reconocido"), ("eng", "Motor en marcha: las luces responden"), ("auto", "Se inicia solo con Windows"))
        for i, (key, txt) in enumerate(rows):
            ic = tk.Label(box, text="○", fg=MUTED, bg=PANEL2, font=font(13, True), width=2); ic.grid(row=i, column=0, padx=(sc(10), 0), pady=sc(8))
            T(box, txt, FG, 10, False, PANEL2, anchor="w").grid(row=i, column=1, sticky="w", padx=(sc(4), 0))
            st = T(box, "", MUTED, 9, True, PANEL2); st.grid(row=i, column=2, padx=sc(12)); self.chk[key] = ic; self.chk_txt[key] = st
            if i < len(rows) - 1: tk.Frame(box, bg=EDGE, height=1).grid(row=i, column=0, columnspan=3, sticky="sew")
        bf = tk.Frame(rb, bg=CARD); bf.grid(row=3, column=0, sticky="ew", pady=(sc(14), 0)); bf.columnconfigure(1, weight=1)
        self.btn_home_eng = NButton(bf, "INICIAR MOTOR", self.toggle_engine, "accent", size=10, padx=18, height=38, bg=CARD, minw=170); self.btn_home_eng.grid(row=0, column=0, sticky="w")
        ar = tk.Frame(bf, bg=CARD); ar.grid(row=0, column=1, sticky="e")
        T(ar, "Iniciar con Windows", FG, 10, False, CARD).pack(side="left", padx=(0, sc(10)))
        NToggle(ar, self.v_auto, self.on_autostart_home, bg=CARD).pack(side="left")
        tk.Frame(rb, bg=EDGE, height=1).grid(row=4, column=0, sticky="ew", pady=(sc(16), sc(10)))
        T(rb, "ATAJOS DE TECLADO (CON EL PROGRAMA EN MARCHA)", MUTED, 8, True, CARD).grid(row=5, column=0, sticky="w")
        sh = tk.Frame(rb, bg=CARD); sh.grid(row=6, column=0, sticky="ew", pady=(sc(6), 0)); sh.columnconfigure(1, weight=1)
        for i, (keys, txt) in enumerate(((("Ctrl", "Alt", "←  →"), "Cambiar de perfil"), (("Ctrl", "Alt", "↑  ↓"), "Subir o bajar el brillo"), (("Ctrl", "Alt", "0"), "Apagar o encender las luces"))):
            kf = tk.Frame(sh, bg=CARD); kf.grid(row=i, column=0, sticky="w", pady=sc(4))
            for k in keys: Keycap(kf, k).pack(side="left", padx=(0, sc(4)))
            T(sh, txt, MUTED, 10, False, CARD).grid(row=i, column=1, sticky="w", padx=(sc(10), 0))

    def layout_presets(self):
        c = self.pcv; c.delete("all"); self.pre_ids = {}
        tz = self.tz; pad = sc(12); cw0 = 22 * tz + 2 * pad; gap = sc(12)
        width = max(c.winfo_width() - 3, cw0); cols = max(1, (width + gap) // (cw0 + gap))
        if cols >= 4: cols = 4
        elif cols == 3: cols = 2 if len(PRESETS) % 3 else 3
        cw = (width - (cols - 1) * gap) / cols; pz = max(tz, int((cw - 2 * pad) // 22)); self.pz = pz; tw = 22 * pz; ch = 6 * pz + sc(78)
        for i, (pid, name, desc, base, zs) in enumerate(PRESETS):
            cx = (i % cols) * (cw + gap); cy = (i // cols) * (ch + gap)
            bg = rrect(c, cx, cy, cx + cw, cy + ch, sc(10), fill=PANEL2, outline=EDGE, width=1, tags=("pcard", pid))
            im = c.create_image(cx + cw / 2, cy + pad, anchor="n", tags=("pcard", pid))
            tx = c.create_text(cx + pad, cy + pad + 6 * pz + sc(12), text=tr(name).upper(), anchor="nw", fill=FG, font=font(11, True), tags=("pcard", pid))
            ds = c.create_text(cx + pad, cy + pad + 6 * pz + sc(34), text=tr(desc), anchor="nw", fill=MUTED, font=font(9), width=cw - 2 * pad, tags=("pcard", pid))
            bd = c.create_text(cx + cw - pad, cy + pad + 6 * pz + sc(13), text="", anchor="ne", fill=CYAN, font=font(9, True), tags=("pcard", pid))
            self.pre_ids[pid] = (bg, im, tx, ds, bd)
        self.pre_ch = ch
        c.tag_bind("pcard", "<Button-1>", lambda e: self.apply_preset(c.gettags("current")[1]))
        c.tag_bind("pcard", "<Enter>", lambda e: (c.configure(cursor="hand2"), setattr(self, "pre_hover", c.gettags("current")[1])))
        c.tag_bind("pcard", "<Leave>", lambda e: (c.configure(cursor=""), setattr(self, "pre_hover", None)))

    # ------------------------------------------------------------------ EFECTOS
    def _build_fx(self):
        t = self.tab_fx; t.columnconfigure(0, weight=3, uniform="f"); t.columnconfigure(1, weight=2, uniform="f"); t.rowconfigure(0, weight=1)
        left = Card(t, "Biblioteca de efectos", CARD, 12); left.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        self.gal = tk.Canvas(left.body, bg=CARD, highlightthickness=0)
        sb = NScrollbar(left.body, self.gal.yview, CARD); self.gal.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y", padx=(sc(6), 0)); self.gal.pack(side="left", fill="both", expand=True)
        enable_wheel(self.gal, lambda e: self.gal.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.gal.bind("<Configure>", lambda e: self.layout_gallery())
        right, rb = self.scroll_card(t, "Ajustes del efecto", MAG); right.grid(row=0, column=1, sticky="nsew")
        self.lbl_fxname = T(rb, "", FG, 17, True, CARD, anchor="w"); self.lbl_fxname.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.lbl_fxcat = T(rb, "", MUTED, 9, True, CARD, anchor="w"); self.lbl_fxcat.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, sc(4)))
        self.slider(rb, 2, "speed", "Velocidad", 0.02, 2.0, "base", "speed")
        self.slider(rb, 3, "scale", "Tamaño / escala", 0.2, 3.0, "base", "scale")
        self.slider(rb, 4, "angle", "Dirección (°)", 0, 360, "base", "angle")
        self.slider(rb, 5, "density", "Cantidad", 0.2, 3.0, "base", "density")
        self.slider(rb, 6, "level", "Brillo del efecto", 0.05, 1.0, "base", "level")
        self.pal_box = tk.Frame(rb, bg=CARD); self.pal_box.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(sc(12), 0))
        self.lbl_pal = T(self.pal_box, "Paleta", FG, 10, False, CARD); self.lbl_pal.pack(anchor="w")
        self.cb_pal = self.combo(self.pal_box, [tr(v[0]) for v in core.PALETTES.values()], 20, lambda: self.on_change("pal")); self.cb_pal.pack(fill="x", pady=(sc(3), sc(6)))
        self.pal_cv = tk.Canvas(self.pal_box, height=sc(14), bg=CARD, highlightthickness=0); self.pal_cv.pack(fill="x")
        self.pal_cv.bind("<Configure>", lambda e: self.draw_palette())
        self.sw_row = tk.Frame(rb, bg=CARD); self.sw_row.grid(row=8, column=0, columnspan=3, sticky="w", pady=(sc(10), 0))
        self.sw1 = self.swatch(self.sw_row, "COLOR 1", lambda: self.prof["base"]["color1"], lambda c: self.setp("base", "color1", c))
        self.sw2 = self.swatch(self.sw_row, "COLOR 2", lambda: self.prof["base"]["color2"], lambda c: self.setp("base", "color2", c))
        self.sw3 = self.swatch(self.sw_row, "COLOR 3", lambda: self.prof["base"]["color3"], lambda c: self.setp("base", "color3", c))
        for i, b in enumerate((self.sw1, self.sw2, self.sw3)): b.frame.grid(row=0, column=i, padx=(0, sc(14)))
        self.v_rev = tk.BooleanVar()
        self.rev_row = self.toggle_row(rb, 9, "Invertir dirección", self.v_rev, lambda: self.on_change("rev"))
        self.build_gallery()

    def build_gallery(self):
        self.gal.delete("all"); self.card_ids = {}; self.card_imgs = {}; self.card_rend = {}
        for eid in core.EFFECTS:
            self.card_imgs[eid] = [tk.PhotoImage(width=22, height=6), None]
            self.card_rend[eid] = core.Renderer(poll=False)
        self.layout_gallery()

    def layout_gallery(self):
        g = self.gal; g.delete("all"); self.card_ids = {}
        tz = self.tz; pad = sc(10); cw0 = int(22 * tz * 1.25) + 2 * pad; gap = sc(10)
        width = max(g.winfo_width() - 3, cw0); cols = max(1, (width + gap) // (cw0 + gap)); cw = (width - (cols - 1) * gap) / cols
        gz = max(tz, int((cw - 2 * pad) // 22)); self.gz = gz; ch = 6 * gz + sc(50)
        y = sc(4)
        for cat in core.CATEGORIES:
            effs = [e for e, v in core.EFFECTS.items() if v[3] == cat]
            if not effs: continue
            cc = CATCOL.get(cat, CYAN)
            g.create_rectangle(0, y + sc(2), sc(4), y + sc(16), fill=cc, outline="")
            g.create_text(sc(12), y + sc(9), text=tr(cat).upper() + "   ·   %d" % len(effs), anchor="w", fill=cc, font=font(10, True)); y += sc(30)
            for i, eid in enumerate(effs):
                cx = (i % cols) * (cw + gap); cy = y + (i // cols) * (ch + gap)
                bg = rrect(g, cx, cy, cx + cw, cy + ch, sc(9), fill=PANEL2, outline=EDGE, width=1, tags=("card", eid))
                im = g.create_image(cx + cw / 2, cy + pad, anchor="n", tags=("card", eid))
                tx = g.create_text(cx + pad, cy + pad + 6 * gz + sc(9), text=tr(core.EFFECTS[eid][0]).upper(), anchor="nw", fill=FG, font=font(9, True), width=cw - 2 * pad, tags=("card", eid))
                self.card_ids[eid] = (bg, im, tx)
            y += ((len(effs) + cols - 1) // cols) * (ch + gap) + sc(8)
        self.gal_ch = ch
        g.configure(scrollregion=(0, 0, width, y))
        g.tag_bind("card", "<Button-1>", lambda e: self.pick_effect(g.gettags("current")[1]))
        g.tag_bind("card", "<Enter>", lambda e: (g.configure(cursor="hand2"), setattr(self, "gal_hover", g.gettags("current")[1])))
        g.tag_bind("card", "<Leave>", lambda e: (g.configure(cursor=""), setattr(self, "gal_hover", None)))
        self.mark_gallery()

    def mark_gallery(self):
        cur = self.prof["base"]["type"] if hasattr(self, "cfg") else None
        for eid, (bg, im, tx) in self.card_ids.items():
            on = eid == cur
            self.gal.itemconfig(bg, fill=mixc(PANEL2, CYAN, 0.18) if on else PANEL2, outline=CYAN if on else EDGE, width=sc(2) if on else 1)
            self.gal.itemconfig(tx, fill="#ffffff" if on else "#b9c7e8")

    # ------------------------------------------------------------------ REACCIÓN
    def _build_re(self):
        t = self.tab_re; t.columnconfigure(0, weight=1, uniform="r"); t.columnconfigure(1, weight=1, uniform="r"); t.rowconfigure(0, weight=1)
        a = Card(t, "Reacción al pulsar una tecla", CARD, 14); a.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        ab = a.body; ab.columnconfigure(0, weight=1)
        self.field(ab, 0, "Efecto", lambda p: self._mk(p, "cb_re", self.combo(p, [tr(v) for v in core.REACTIVES.values()], 34, lambda: self.on_change("re"))))
        def colw(p):
            f = tk.Frame(p, bg=CARD)
            self.cb_cm = self.combo(f, [tr("Blanco"), tr("Colores de la paleta"), tr("Color personalizado")], 26, lambda: self.on_change("cm")); self.cb_cm.pack(side="left")
            self.swr = self.swatch(f, "", lambda: self.prof["reactive"]["color"], lambda c: self.setp("reactive", "color", c)); self.swr.frame.pack(side="left", padx=sc(12))
            return f
        self.field(ab, 1, "Color de la onda", colw)
        tk.Frame(ab, bg=EDGE, height=1).grid(row=2, column=0, sticky="ew", pady=(sc(18), sc(12)))
        T(ab, "QUÉ HACE", MUTED, 8, True, CARD).grid(row=3, column=0, sticky="w")
        self.lbl_re_desc = T(ab, "", FG, 11, False, CARD, justify="left", anchor="w"); self.lbl_re_desc.grid(row=4, column=0, sticky="ew", pady=(sc(6), sc(14))); autowrap(self.lbl_re_desc)
        callout = tk.Frame(ab, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1); callout.grid(row=5, column=0, sticky="ew")
        tk.Frame(callout, bg=CYAN, width=sc(4)).pack(side="left", fill="y")
        h = T(callout, "Prueba: escribe en tu teclado. La vista previa de arriba y el teclado real reaccionan igual.", MUTED, 10, False, PANEL2, justify="left", anchor="w")
        h.pack(side="left", fill="x", expand=True, padx=sc(14), pady=sc(12)); autowrap(h, 40)
        b = Card(t, "Forma de la onda", CARD, 14, MAG); b.grid(row=0, column=1, sticky="nsew")
        bb = b.body; bb.columnconfigure(0, weight=1)
        self.slider(bb, 0, "r_speed", "Velocidad de la onda", 2, 24, "reactive", "speed")
        self.slider(bb, 1, "r_width", "Grosor del anillo", 0.5, 4.5, "reactive", "width")
        self.slider(bb, 2, "r_life", "Duración (s)", 0.3, 3.5, "reactive", "life")
        T(bb, "VISTA PREVIA", MUTED, 8, True, CARD).grid(row=3, column=0, sticky="w", pady=(sc(16), sc(6)))
        self.rcv = tk.Canvas(bb, height=sc(170), bg=BG2, highlightthickness=1, highlightbackground=EDGE); self.rcv.grid(row=4, column=0, sticky="ew")
        self.rcv_key = rrect(self.rcv, 0, 0, 0, 0, sc(8), fill="#151b33", outline=EDGE2, width=2); self.rcv_rings = [self.rcv.create_oval(0, 0, 0, 0, fill="", outline=BG2) for _ in range(2)]
        self.rcv_txt = self.rcv.create_text(0, 0, text="", fill=MUTED, font=font(10), anchor="center")

    RE_DESC = {"none": "Las teclas no reaccionan al pulsarlas.", "ripples": "Un anillo de luz se expande desde la tecla pulsada hacia las vecinas.",
               "glow": "La tecla pulsada se enciende y se apaga poco a poco.", "both": "La tecla pulsada brilla y, a la vez, sale un anillo de luz hacia las vecinas."}

    def draw_react_demo(self):
        cv = self.rcv; W, H = cv.winfo_width(), cv.winfo_height()
        if W < 20: return
        r = self.prof["reactive"]; typ = r["type"]; cx, cy = W / 2, H / 2; kw = sc(34)
        self.lbl_re_desc.configure(text=tr(self.RE_DESC.get(typ, "")))
        cv.coords(self.rcv_txt, cx, H - sc(14)); cv.itemconfig(self.rcv_txt, text=tr("sin reacción") if typ == "none" else "")
        life = max(0.3, float(r.get("life", 1.0))); age = (time.time() % (life + 0.7))
        mode = r.get("color_mode", "white"); col = (255, 255, 255) if mode == "white" else (tuple(r["color"]) if mode == "custom" else (25, 227, 255))
        k = max(0.0, 1 - age / life) if age < life else 0.0
        glow = typ in ("glow", "both"); rip = typ in ("ripples", "both")
        cv.coords(self.rcv_key, *rrect_pts(cx - kw, cy - kw * 0.8, cx + kw, cy + kw * 0.8, sc(8)))
        cv.itemconfig(self.rcv_key, fill=mixc("#151b33", hexc(*col), 0.9 * k) if glow and k else "#151b33")
        maxr = min(W / 2, H) - sc(6)
        for i, rid in enumerate(self.rcv_rings):
            a = age - i * 0.28
            if not rip or a < 0 or a > life: cv.coords(rid, 0, 0, 0, 0); continue
            rad = min(maxr * 1.2, float(r.get("speed", 9)) * a * sc(8)) + kw * 0.5
            cv.coords(rid, cx - rad, cy - rad * 0.8, cx + rad, cy + rad * 0.8)
            cv.itemconfig(rid, outline=mixc(BG2, hexc(*col), max(0.0, 1 - a / life) * (0.9 if i == 0 else 0.45)), width=max(1, int(float(r.get("width", 1.5)) * sc(2))))

    def _mk(self, parent, attr, widget):
        setattr(self, attr, widget); return widget

    # ------------------------------------------------------------------ AUDIO
    def _build_au(self):
        t = self.tab_au; t.columnconfigure(0, weight=3, uniform="a"); t.columnconfigure(1, weight=2, uniform="a"); t.rowconfigure(0, weight=1)
        c, b = self.scroll_card(t, "Reacción a la música · lo que suena en tu equipo", MAG); c.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        self.lbl_audio = T(b, "", MUTED, 10, False, CARD, justify="left", anchor="w"); self.lbl_audio.grid(row=0, column=0, sticky="ew"); autowrap(self.lbl_audio, 20)
        self.mcv = tk.Canvas(b, height=sc(120), bg=BG2, highlightthickness=1, highlightbackground=EDGE); self.mcv.grid(row=1, column=0, sticky="ew", pady=(sc(8), sc(4)))
        self.slider(b, 2, "a_sens", "Sensibilidad", 0.3, 3.0, "audio", "sensitivity")
        self.slider(b, 3, "a_pulse", "Brillo late con los graves", 0.0, 1.0, "audio", "bright_pulse")
        self.slider(b, 4, "a_speed", "Más velocidad con el volumen", 0.0, 1.0, "audio", "speed_boost")
        self.slider(b, 5, "a_flash", "Destello blanco con el ritmo", 0.0, 1.0, "audio", "beat_flash")
        bf = tk.Frame(b, bg=CARD); bf.grid(row=6, column=0, sticky="w", pady=(sc(16), 0))
        NButton(bf, "USAR UN EFECTO DE AUDIO  →", self.goto_audio_fx, "accent", size=9, bg=CARD).pack(side="left")
        h = T(b, "Los controles de arriba se suman a cualquier efecto. Los efectos de la categoría «Audio» se mueven solo con la música.", MUTED, 9, False, CARD, justify="left", anchor="w")
        h.grid(row=7, column=0, sticky="ew", pady=(sc(10), 0)); autowrap(h, 20)
        sc_, sb = self.scroll_card(t, "Escenas · teclado + touchpad + logos", VIOL); sc_.grid(row=0, column=1, sticky="nsew")
        for i, (key, (nm, desc, d)) in enumerate(core_zones.SCENES.items()):
            row = tk.Frame(sb, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1); row.grid(row=i, column=0, sticky="ew", pady=(0, sc(8))); row.columnconfigure(1, weight=1)
            NButton(row, tr(nm).upper(), lambda k=key: self.apply_scene(k), "accent", size=9, padx=10, height=32, bg=PANEL2, minw=150).grid(row=0, column=0, padx=sc(10), pady=sc(10))
            dl = T(row, desc, MUTED, 9, False, PANEL2, justify="left", anchor="w"); dl.grid(row=0, column=1, sticky="ew", padx=(0, sc(10))); autowrap(dl, 190)
        self.lbl_scene = T(sb, "Una escena cambia el efecto del teclado a uno de audio y configura el touchpad y el logo de la tapa.", CYAN, 9, False, CARD, justify="left", anchor="w")
        self.lbl_scene.grid(row=8, column=0, sticky="ew", pady=(sc(6), sc(4))); autowrap(self.lbl_scene, 10)
        self.v_scene_pw = tk.BooleanVar(value=False)
        self.toggle_row(sb, 9, "Incluir logo sobre el teclado (solo color fijo)", self.v_scene_pw, None)

    def goto_audio_fx(self):
        self.nb.select(self.tab_fx)
        if not self.prof["base"]["type"].startswith("a_"): self.pick_effect("a_spectrum")

    # ------------------------------------------------------------------ ZONAS
    def _build_zo(self):
        t = self.tab_zo; t.columnconfigure(0, weight=3, uniform="z"); t.columnconfigure(1, weight=2, uniform="z"); t.rowconfigure(0, weight=1)
        left = Card(t, "Equipo · vista superior (clic en una zona)", CARD, 12); left.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        ZW, ZH = sc(600), sc(350); self.ZW, self.ZH = ZW, ZH
        self.zcv = tk.Canvas(left.body, width=ZW, height=ZH, bg=BG2, highlightthickness=1, highlightbackground=EDGE); self.zcv.pack(expand=True)
        left.body.pack_propagate(False); self.zf = 1.0; self._zfit_job = None
        left.body.bind("<Configure>", lambda e: self._zo_fit(e.width, e.height))
        z = self.zcv
        rrect(z, sc(16), sc(34), ZW - sc(16), ZH - sc(34), sc(26), fill="#0a0e1d", outline=EDGE2, width=2)
        z.create_line(sc(34), sc(66), ZW - sc(34), sc(66), fill=EDGE)
        zs = sc(18); xo = (ZW - core.XSPAN * zs) / 2 + sc(4); self.zs = zs
        self.zk = {}
        for led, label, x, y, w in core.KEYS:
            x0 = xo + (x - w / 2) * zs + 1; y0 = sc(82) + y * zs * 1.08 + (zs * 0.3 if y else 0)
            self.zk[led] = z.create_rectangle(x0, y0, xo + (x + w / 2) * zs - 1, y0 + zs - 3 + (core.KEYH.get(led, 1.0) - 1) * zs * 1.08, fill="#151b33", outline="")
        self.z_ring = {n: [z.create_oval(0, 0, 0, 0, fill="", outline=BG2, width=3) for _ in range(3)] for n in ("alienhead", "powerlogo")}
        self.z_pos = {"powerlogo": (ZW / 2 - sc(105), sc(50)), "alienhead": (ZW / 2 + sc(85), sc(50))}
        self.z_head = {}; self.z_head_lbl = {}; hr = sc(10)
        for n, lbl in (("powerlogo", "LOGO TECLADO"), ("alienhead", "LOGO TAPA")):
            cx, cy = self.z_pos[n]
            self.z_head[n] = z.create_oval(cx - hr, cy - hr, cx + hr, cy + hr, fill="#2a3050", outline=EDGE2, width=2, tags=("zone_" + n,))
            self.z_head_lbl[n] = z.create_text(cx + sc(18), cy, text=tr(lbl), anchor="w", fill=MUTED, font=font(9, True), tags=("zone_" + n,))
        tx0, tx1, ty0, ty1 = ZW / 2 - sc(100), ZW / 2 + sc(100), sc(226), sc(282)
        self.z_tp_glow = rrect(z, tx0 - sc(6), ty0 - sc(6), tx1 + sc(6), ty1 + sc(6), sc(16), fill="", outline=BG2, width=6)
        self.z_tp = rrect(z, tx0, ty0, tx1, ty1, sc(12), fill="#2a3050", outline=EDGE2, width=2, tags=("zone_touchpad",))
        self.z_tp_lbl = z.create_text(ZW / 2, (ty0 + ty1) / 2, text=tr("TOUCHPAD"), fill=MUTED, font=font(11, True), tags=("zone_touchpad",))
        self.z_sel = z.create_text(ZW / 2, ZH - sc(16), text="", fill=CYAN, font=font(9, True))
        for n in self.zav: z.tag_bind("zone_" + n, "<Button-1>", lambda e, n=n: self.pick_zone(n))
        for tg in ["zone_" + n for n in self.zav]: z.tag_bind(tg, "<Enter>", lambda e: z.configure(cursor="hand2")); z.tag_bind(tg, "<Leave>", lambda e: z.configure(cursor=""))
        for n in ("touchpad", "alienhead", "powerlogo"):          # ocultar lo que este equipo no tiene
            if n in self.zav: continue
            z.itemconfig("zone_" + n, state="hidden")
            for rid in self.z_ring.get(n, []): z.itemconfig(rid, state="hidden")
            if n == "touchpad": z.itemconfig(self.z_tp_glow, state="hidden")
        right, rb = self.scroll_card(t, "Control de la zona", MAG); right.grid(row=0, column=1, sticky="nsew")
        self.lbl_zname = T(rb, "TOUCHPAD", FG, 17, True, CARD, anchor="w"); self.lbl_zname.grid(row=0, column=0, columnspan=3, sticky="ew")
        zb = tk.Frame(rb, bg=CARD); zb.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(sc(8), sc(4)))
        self.zb_btns = {}
        for name, txt in (("touchpad", "TOUCHPAD"), ("powerlogo", "LOGO TECLADO"), ("alienhead", "LOGO TAPA")):
            if name not in self.zav: continue
            b = NButton(zb, txt, lambda n=name: self.pick_zone(n), "normal", size=9, padx=12, height=32, bg=CARD); b.pack(side="left", padx=(0, sc(6))); self.zb_btns[name] = b
        self.zmodes = core_zones.MODES
        self.field(rb, 2, "Modo", lambda p: self._mk(p, "cb_zmode", self.combo(p, [tr(v) for v in core_zones.MODES.values()], 30, lambda: self.on_change("zmode"))))
        self.zsw_row = tk.Frame(rb, bg=CARD); self.zsw_row.grid(row=3, column=0, columnspan=3, sticky="w", pady=(sc(12), 0))
        self.zsw1 = self.swatch(self.zsw_row, "COLOR", lambda: self.zone["color"], lambda c: self.setz("color", c))
        self.zsw2 = self.swatch(self.zsw_row, "COLOR 2", lambda: self.zone["color2"], lambda c: self.setz("color2", c))
        self.zsw1.frame.grid(row=0, column=0, padx=(0, sc(16))); self.zsw2.frame.grid(row=0, column=1)
        self.slider(rb, 4, "z_speed", "Velocidad", 0.1, 2.5, "zone", "speed")
        self.slider(rb, 5, "z_bri", "Brillo de la zona", 0, 100, "zone", "brightness")
        self.slider(rb, 6, "z_gain", "Sensibilidad a la música", 0.3, 3.0, "zone", "gain")
        self.slider(rb, 7, "z_smooth", "Suavizado (rápido ↔ lento)", 0.0, 1.0, "zone", "smooth")
        self.slider(rb, 8, "z_floor", "Brillo mínimo", 0.0, 0.5, "zone", "floor")
        bb = tk.Frame(rb, bg=CARD); bb.grid(row=9, column=0, columnspan=3, sticky="w", pady=(sc(14), sc(4)))
        NButton(bb, "COPIAR A LA OTRA ZONA", self.zone_copy, "normal", size=9, bg=CARD).pack(side="left")
        h = T(rb, "«No tocar» deja la luz como esté. El logo sobre el teclado solo admite animaciones del firmware.", MUTED, 9, False, CARD, justify="left", anchor="w")
        h.grid(row=10, column=0, columnspan=3, sticky="ew", pady=(sc(8), 0)); autowrap(h, 20)

    def _zo_fit(self, w, h):
        """El diagrama se adapta al tamaño de la tarjeta (se escala con la ventana)."""
        if self._zfit_job: self.after_cancel(self._zfit_job)
        def go():
            self._zfit_job = None
            f = max(0.55, min((w - sc(10)) / self.ZW, (h - sc(10)) / self.ZH, 1.6))
            if abs(f / self.zf - 1) < 0.015: return
            k = f / self.zf; z = self.zcv; self.zf = f
            z.configure(width=int(self.ZW * f), height=int(self.ZH * f)); z.scale("all", 0, 0, k, k)
            self.z_pos = {n: (x * k, y * k) for n, (x, y) in self.z_pos.items()}
            for item, size in ((self.z_tp_lbl, 11), *((i, 9) for i in self.z_head_lbl.values()), (self.z_sel, 9)):
                z.itemconfig(item, font=font(max(8, round(size * min(f, 1.25))), True))
        self._zfit_job = self.after(30, go)

    def draw_zones(self, au, cols):
        if not self.zav: return
        z = self.zcv; t = time.time() - self.t0
        for led, rid in self.zk.items():
            c = cols.get(led, (0, 0, 0))
            z.itemconfig(rid, fill=hexc(c[0] * 0.9 + 14, c[1] * 0.9 + 18, c[2] * 0.9 + 36))
        for name in self.zav:
            zz = self.prof["zones"][name]
            c = core_zones.zone_color(name, zz, t, au, cols, self.zst.setdefault(name, {}))
            col = hexc(*c) if c is not None else "#2a3050"
            if name == "touchpad":
                z.itemconfig(self.z_tp, fill=mixc(BG2, col, 0.85) if c is not None else "#1a2040", outline=CYAN if self.zone_sel == name else (col if c is not None else EDGE2), width=3 if self.zone_sel == name else 2)
                z.itemconfig(self.z_tp_glow, outline=mixc(BG2, col, 0.35) if c is not None else BG2)
                z.itemconfig(self.z_tp_lbl, fill="#06070c" if c is not None and sum(c) > 380 else (FG if c is not None else MUTED))
            else:
                cx, cy = self.z_pos[name]
                for i, rid in enumerate(self.z_ring[name]):
                    r = (sc(14) + i * sc(7)) * self.zf; z.coords(rid, cx - r, cy - r, cx + r, cy + r)
                    z.itemconfig(rid, outline=mixc(BG2, col, (0.45, 0.22, 0.1)[i]) if c is not None else BG2)
                z.itemconfig(self.z_head[name], fill=col if c is not None else "#1a2040", outline=CYAN if self.zone_sel == name else EDGE2)
                z.itemconfig(self.z_head_lbl[name], fill=CYAN if self.zone_sel == name else MUTED)
        m = self.zone.get("mode", "keep")
        z.itemconfig(self.z_sel, text=tr("▲ SELECCIONADA: ") + tr(core_zones.ZONES[self.zone_sel]).upper() + (tr("   ·   sin cambios (no tocar)") if m == "keep" else ""))

    # ------------------------------------------------------------------ TECLAS
    def _build_ke(self):
        t = self.tab_ke; t.columnconfigure(0, weight=1, uniform="k"); t.columnconfigure(1, weight=1, uniform="k"); t.rowconfigure(0, weight=1)
        self.ke_btns = {}
        # ---- 1 · selección
        a = Card(t, "1 · Selecciona teclas", CARD, 14); a.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        ab = a.body; ab.columnconfigure(0, weight=1)
        top = tk.Frame(ab, bg=CARD); top.grid(row=0, column=0, sticky="ew")
        self.lbl_selnum = T(top, "0", CYAN, 34, True, CARD); self.lbl_selnum.pack(side="left")
        self.lbl_sel = T(top, "teclas seleccionadas", MUTED, 11, False, CARD); self.lbl_sel.pack(side="left", padx=(sc(12), 0), pady=(sc(10), 0))
        self.btn_selclear = NButton(top, "LIMPIAR", lambda: self.set_sel(set()), "normal", size=9, padx=12, height=32, bg=CARD); self.btn_selclear.pack(side="right", pady=(sc(8), 0))
        h = T(ab, "Haz clic o arrastra sobre las teclas de la vista de arriba (se marcan con borde blanco), o usa un atajo:", MUTED, 10, False, CARD, justify="left", anchor="w")
        h.grid(row=1, column=0, sticky="ew", pady=(sc(4), sc(12))); autowrap(h)
        gf = tk.Frame(ab, bg=CARD); gf.grid(row=2, column=0, sticky="ew")
        groups = [("WASD + ESPACIO + ENTER", lambda: self.set_sel({43, 62, 63, 64, 74, 105, 107, 110})),
                  ("FLECHAS", lambda: self.set_sel({114, 133, 134, 135})), ("FILA DE F", lambda: self.set_sel(self.row(0))),
                  ("NÚMEROS", lambda: self.set_sel(set(range(21, 31)))), ("LETRAS", lambda: self.set_sel({l for l, lb, *_ in core.KEYS if len(lb) == 1 and lb.isalpha()})),
                  ("TODAS", lambda: self.set_sel({l for l, *_ in core.KEYS})), ("INVERTIR", lambda: self.set_sel({l for l, *_ in core.KEYS} - self.sel)),
                  ("FIJAS ACTUALES", lambda: self.set_sel({int(k) for k in self.prof["fixed"]})), ("PINTADAS ACTUALES", lambda: self.set_sel({int(k) for k in self.prof["base"].get("paint", {})}))]
        for i, (tx, c) in enumerate(groups):
            NButton(gf, tx, c, "normal", size=9, padx=8, height=38, bg=CARD).grid(row=i // 3, column=i % 3, sticky="ew", padx=sc(3), pady=sc(4))
        for c in range(3): gf.columnconfigure(c, weight=1, uniform="kb")
        tk.Frame(ab, bg=EDGE, height=1).grid(row=3, column=0, sticky="ew", pady=(sc(18), sc(12)))
        T(ab, "ESTE PERFIL TIENE", MUTED, 8, True, CARD).grid(row=4, column=0, sticky="w")
        st = tk.Frame(ab, bg=CARD); st.grid(row=5, column=0, sticky="ew", pady=(sc(8), 0)); st.columnconfigure(0, weight=1, uniform="st"); st.columnconfigure(1, weight=1, uniform="st")
        self.lbl_nfixed = self._stat(st, 0, "teclas fijas", AMBER); self.lbl_npaint = self._stat(st, 1, "teclas pintadas", MAG)
        self.lbl_kemsg = T(ab, "", GREEN, 11, True, CARD, justify="left", anchor="w"); self.lbl_kemsg.grid(row=6, column=0, sticky="ew", pady=(sc(16), 0)); autowrap(self.lbl_kemsg)
        # ---- 2 · color y acciones
        b, bb = self.scroll_card(t, "2 · Elige color y aplica", MAG); b.grid(row=0, column=1, sticky="nsew")
        T(bb, "COLOR DEL PINCEL", MUTED, 8, True, CARD).grid(row=0, column=0, sticky="w")
        bf = tk.Frame(bb, bg=CARD); bf.grid(row=1, column=0, sticky="ew", pady=(sc(8), sc(4)))
        self.swb = self.swatch(bf, "", lambda: self.brush, self.set_brush); self.swb.cv.configure(width=sc(76), height=sc(40)); self.swb.frame.pack(side="left")
        self.lbl_brush = T(bf, "", FG, 11, True, CARD); self.lbl_brush.pack(side="left", padx=(sc(12), 0))
        T(bf, "· clic en el cuadro para elegir otro color", MUTED, 9, False, CARD).pack(side="left", padx=(sc(8), 0))
        pf = tk.Frame(bb, bg=CARD); pf.grid(row=2, column=0, sticky="w", pady=(sc(6), 0))
        for i, hx in enumerate(BRUSHES):
            cv = tk.Canvas(pf, width=sc(32), height=sc(32), bg=CARD, highlightthickness=0, cursor="hand2"); cv.grid(row=0, column=i, padx=sc(2), pady=sc(2))
            rrect(cv, sc(2), sc(2), sc(30), sc(30), sc(7), fill=hx, outline=EDGE2)
            cv.bind("<Button-1>", lambda e, h=hx: self.set_brush(list(core.parse_hex(h)), True))
            cv.bind("<Enter>", lambda e, c=cv: c.configure(highlightthickness=sc(2), highlightbackground=CYAN)); cv.bind("<Leave>", lambda e, c=cv: c.configure(highlightthickness=0))
        def block(row, title, desc, btns):
            fr = tk.Frame(bb, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1); fr.grid(row=row, column=0, sticky="ew", pady=(sc(12), 0)); fr.columnconfigure(0, weight=1)
            tf = tk.Frame(fr, bg=PANEL2); tf.grid(row=0, column=0, sticky="ew", padx=(sc(14), sc(8)), pady=sc(12))
            T(tf, title, FG, 11, True, PANEL2, anchor="w").pack(fill="x")
            d = T(tf, desc, MUTED, 9, False, PANEL2, justify="left", anchor="w"); d.pack(fill="x", pady=(sc(2), 0)); autowrap(d, 0, 140)
            bf2 = tk.Frame(fr, bg=PANEL2); bf2.grid(row=0, column=1, sticky="e", padx=(0, sc(11)))
            for i, (key, tx, cmd, kind) in enumerate(btns):
                nb = NButton(bf2, tx, cmd, kind, size=9, padx=14, height=38, bg=PANEL2, minw=130); nb.pack(side="left", padx=sc(3)); self.ke_btns[key] = nb
        block(3, "Teclas fijas", "Mantienen su color pase lo que pase, por encima del efecto.", [("fix", "FIJAR COLOR", self.k_fix, "accent"), ("unfix", "QUITAR FIJADO", self.k_unfix, "normal")])
        block(4, "Pintura por tecla", "Da un color distinto a cada tecla con el efecto «Personalizado».", [("paint", "PINTAR", self.k_paint, "accent"), ("unpaint", "QUITAR PINTURA", self.k_unpaint, "normal")])
        block(5, "Borrar todo el perfil", "Quita de golpe todas las teclas fijas o toda la pintura de este perfil.", [("clrfix", "BORRAR FIJAS", self.k_clear_fixed, "danger"), ("clrpaint", "BORRAR PINTURA", self.k_clear_paint, "danger")])
        self._ke_job = None; self.set_brush(self.brush, True)

    def _stat(self, parent, col, text, color):
        fr = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1); fr.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else sc(8), 0))
        tk.Frame(fr, bg=color, width=sc(4)).pack(side="left", fill="y")
        num = T(fr, "0", color, 20, True, PANEL2); num.pack(side="left", padx=(sc(12), sc(8)), pady=sc(8))
        T(fr, text, MUTED, 10, False, PANEL2).pack(side="left")
        return num

    def row(self, y): return {l for l, _, _, yy, _ in core.KEYS if yy == y}

    # ------------------------------------------------------------------ AJUSTES
    def _build_se(self):
        t = self.tab_se; t.columnconfigure(0, weight=1, uniform="s"); t.columnconfigure(1, weight=1, uniform="s"); t.rowconfigure(0, weight=1)
        a, ab = self.scroll_card(t, "General"); a.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)))
        self.toggle_row(ab, 0, "Iniciar el motor con Windows", self.v_auto, self.on_autostart)
        self.v_hk = tk.BooleanVar()
        self.toggle_row(ab, 1, "Atajos globales (Ctrl + Alt + flechas / 0)", self.v_hk, lambda: self.on_change("hk"), "←/→ perfil · ↑/↓ brillo · 0 apaga/enciende")
        self.v_tray = tk.BooleanVar()
        self.toggle_row(ab, 2, "Icono en la bandeja de Windows", self.v_tray, lambda: self.on_change("tray"), "Junto al reloj, mientras el motor está activo")
        self.slider(ab, 3, "fps", "Fluidez (FPS)", 20, 90, "settings", "fps"); self.sl["fps"]["row"].grid_configure(pady=(sc(12), 0))
        def idle(p):
            fr = tk.Frame(p, bg=CARD)
            self.sp_idle = ttk.Spinbox(fr, from_=0, to=240, width=5, font=font(10), command=lambda: self.on_change("idle")); self.sp_idle.pack(side="left")
            self.sp_idle.bind("<KeyRelease>", lambda e: self.on_change("idle"))
            T(fr, "min (0 = nunca)", MUTED, 9, False, CARD).pack(side="left", padx=sc(10))
            self.cb_idle = self.combo(fr, [tr("Apagar"), tr("Atenuar")], 9, lambda: self.on_change("idle")); self.cb_idle.pack(side="left")
            return fr
        self.field(ab, 4, "Apagar por inactividad", idle)
        self.field(ab, 5, "Idioma", lambda p: self._mk(p, "cb_lang", self.combo(p, [tr("Automático (el de Windows)"), "Español", "English"], 28, lambda: self.on_change("lang"))))
        bb = tk.Frame(ab, bg=CARD); bb.grid(row=6, column=0, columnspan=3, sticky="w", pady=(sc(20), 0))
        NButton(bb, "ABRIR CARPETA DE DATOS", lambda: __import__("os").startfile(core.HERE), "normal", size=9, bg=CARD).pack(side="left", padx=(0, sc(8)))
        NButton(bb, "RESTABLECER PERFIL", self.p_reset, "danger", size=9, bg=CARD).pack(side="left", padx=(0, sc(8)))
        NButton(bb, "VER BIENVENIDA", self.show_welcome, "normal", size=9, bg=CARD).pack(side="left")
        b = Card(t, "Perfil automático por programa o juego", CARD, 14, MAG); b.grid(row=0, column=1, sticky="nsew")
        bb = b.body; bb.columnconfigure(0, weight=1); bb.rowconfigure(1, weight=1)
        h = T(bb, "Cuando ese programa esté en primer plano se usa el perfil elegido; al salir vuelve al perfil activo.", MUTED, 10, False, CARD, justify="left", anchor="w")
        h.grid(row=0, column=0, sticky="ew", pady=(0, sc(10))); autowrap(h)
        self.tv = ttk.Treeview(bb, columns=("exe", "perfil"), show="headings", height=5)
        self.tv.heading("exe", text=tr("PROGRAMA (.EXE)"), anchor="w"); self.tv.heading("perfil", text=tr("PERFIL"), anchor="w"); self.tv.column("exe", width=sc(190), anchor="w"); self.tv.column("perfil", width=sc(140), anchor="w")
        self.tv.grid(row=1, column=0, sticky="nsew")
        self.tv_empty = T(bb, "Aún no hay reglas.\nElige un programa abajo y pulsa AÑADIR.", MUTED, 10, False, PANEL2, justify="center")
        fr2 = tk.Frame(bb, bg=CARD); fr2.grid(row=2, column=0, sticky="ew", pady=sc(12))
        self.cb_exe = ttk.Combobox(fr2, width=20, font=font(10)); self.cb_exe.pack(side="left")
        self.cb_exe.bind("<Button-1>", lambda e: self.cb_exe.configure(values=self.running_exes()))
        self.cb_rule_prof = ttk.Combobox(fr2, state="readonly", width=14, font=font(10)); self.cb_rule_prof.pack(side="left", padx=sc(8))
        NButton(fr2, "AÑADIR", self.rule_add, "accent", size=9, padx=12, height=32, bg=CARD).pack(side="left"); NButton(fr2, "QUITAR", self.rule_del, "normal", size=9, padx=12, height=32, bg=CARD).pack(side="left", padx=sc(4))
        h2 = T(bb, "Tip: abre el juego, vuelve aquí y elige su .exe en la lista desplegable (muestra lo que está abierto).", MUTED, 9, False, CARD, justify="left", anchor="w")
        h2.grid(row=3, column=0, sticky="ew"); autowrap(h2)

    # ------------------------------------------------------------------ EQUIPO
    def _build_eq(self):
        sf = ScrollFrame(self.tab_eq, PANEL); sf.pack(fill="both", expand=True)
        t = sf.body; t.columnconfigure(0, weight=3, uniform="eq"); t.columnconfigure(1, weight=2, uniform="eq")
        a = Card(t, "Tu equipo y compatibilidad", CARD, 14); a.grid(row=0, column=0, sticky="nsew", padx=(0, sc(14)), pady=(0, sc(14)))
        ab = a.body; ab.columnconfigure(0, weight=1)
        self.lbl_eq_model = T(ab, "", FG, 15, True, CARD, anchor="w"); self.lbl_eq_model.grid(row=0, column=0, sticky="ew")
        self.lbl_eq_note = T(ab, "", MUTED, 10, False, CARD, justify="left", anchor="w"); self.lbl_eq_note.grid(row=1, column=0, sticky="ew", pady=(sc(3), sc(10))); autowrap(self.lbl_eq_note)
        self.tv_dev = ttk.Treeview(ab, columns=("id", "vendor", "state"), show="headings", height=5)
        for c, w_, h_ in (("id", 100, "ID USB"), ("vendor", 160, "FABRICANTE"), ("state", 260, "ESTADO")):
            self.tv_dev.heading(c, text=tr(h_), anchor="w"); self.tv_dev.column(c, width=sc(w_), anchor="w")
        self.tv_dev.grid(row=2, column=0, sticky="ew")
        bar = tk.Frame(ab, bg=CARD); bar.grid(row=3, column=0, sticky="w", pady=(sc(12), 0))
        tip(NButton(bar, "VOLVER A BUSCAR", self.refresh_devices, "normal", size=9, bg=CARD), "Vuelve a escanear los dispositivos conectados.").pack(side="left", padx=(0, sc(8)))
        tip(NButton(bar, "COPIAR INFORME", self.copy_report, "accent", size=9, bg=CARD), "Copia un resumen técnico (sin datos personales) para pegarlo y compartirlo si algo no funciona.").pack(side="left")
        b = Card(t, "Herramientas", CARD, 14, MAG); b.grid(row=0, column=1, sticky="nsew", pady=(0, sc(14)))
        bb = b.body; bb.columnconfigure(1, weight=1)
        tools = [("EXPLORAR LUCES", self.open_explorer, "accent", "Crea el perfil de un Alienware nuevo en 2 minutos."),
                 ("ASISTENTE DE TECLAS", self.run_keymap, "normal", "Enseña a Lumivex dónde está cada tecla de tu teclado."),
                 ("IMPORTAR PERFIL…", self.import_profile, "normal", "Añade un perfil de equipo hecho por otra persona."),
                 ("EXPORTAR PERFIL…", self.export_profile, "normal", "Guarda el perfil de tu equipo para compartirlo."),
                 ("DIAGNÓSTICO COMPLETO", self.run_diag, "normal", "Captura lo que envía la app del fabricante (pide permisos de administrador)."),
                 ("REINICIAR CONTROLADOR", self.run_repair, "normal", "Si el touchpad o los logos dejan de responder: reinicia el controlador USB sin reiniciar el PC. Pide permiso de administrador solo la primera vez; luego Lumivex lo repara solo.")]
        for i, (txt, cmd, kind, desc) in enumerate(tools):
            NButton(bb, txt, cmd, kind, size=9, padx=10, height=34, bg=CARD, minw=196).grid(row=i, column=0, sticky="nw", pady=sc(5))
            dl = T(bb, desc, MUTED, 9, False, CARD, justify="left", anchor="w"); dl.grid(row=i, column=1, sticky="ew", padx=(sc(14), 0)); autowrap(dl, 245)
        c = Card(t, "Ayuda rápida", CARD, 14, VIOL); c.grid(row=1, column=0, columnspan=2, sticky="nsew")
        cb = c.body; cb.columnconfigure(0, weight=1)
        faq = [("¿Mi equipo sale como «no reconocido»?", "Pulsa EXPLORAR LUCES. Si tu equipo usa un controlador AlienFX estándar tendrás perfil propio en 2 minutos. Si no funciona, pulsa COPIAR INFORME y compártelo para añadir soporte."),
               ("Las luces no cambian", "Comprueba que el motor esté en marcha (botón de arriba a la derecha) y cierra Alienware Command Center si lo tienes abierto: dos programas a la vez se pisan."),
               ("¿Cómo hago que arranque con Windows?", "En INICIO o en AJUSTES: «Iniciar el motor con Windows». Arranca en segundo plano unos 20 segundos después de iniciar sesión."),
               ("Quiero un perfil distinto para un juego", "AJUSTES → Perfil automático por programa o juego. Elige el .exe y el perfil que quieres."),
               ("Aviso legal", "Lumivex es un programa independiente. No está afiliado, patrocinado ni respaldado por Dell ni Alienware. «Alienware» es marca de sus propietarios y se menciona solo para indicar compatibilidad.")]
        self._faq = []
        for i, (q, ans) in enumerate(faq):
            hd = tk.Frame(cb, bg=CARD, cursor="hand2"); hd.grid(row=2 * i, column=0, sticky="ew", pady=(sc(6), 0))
            ch = T(hd, "▸", CYAN, 11, True, CARD, width=2); ch.pack(side="left")
            ql = T(hd, q, CYAN if i < 4 else MUTED, 10, True, CARD); ql.pack(side="left")
            al = T(cb, ans, MUTED, 10, False, CARD, justify="left", anchor="w"); autowrap(al, 40)
            self._faq.append((ch, al, 2 * i + 1))
            for w_ in (hd, ch, ql): w_.bind("<Button-1>", lambda e, k=i: self.faq_toggle(k))
        self.refresh_devices()

    def faq_toggle(self, k):
        ch, al, row = self._faq[k]
        if al.winfo_ismapped(): al.grid_remove(); ch.configure(text="▸")
        else: al.grid(row=row, column=0, sticky="ew", padx=(sc(24), 0), pady=(sc(2), sc(4))); ch.configure(text="▾")

    # ------------------------------------------------------------------ INICIO: estado
    def update_home(self):
        d = self.dev_state; ok = d["supported"]
        self.lbl_model.configure(text=core.PROFILE["name"] if ok else tr("Equipo no reconocido"))
        if ok:
            kb = d["profile"]["keyboard"].get("protocol") == "alienfx_v4"
            parts = [tr("Teclado por zonas: conectado") if kb else tr("Teclado: conectado")]
            parts.append(tr("Touchpad y logos: conectados") if d["zones"] else (tr("Touchpad y logos: no disponibles") if not kb else ""))
            warn = self.engine_warning() if self.eng_on else ""
            self.lbl_devs.configure(text="  ·  ".join(x for x in parts if x) + ("\n" + warn if warn else ""), fg=AMBER if warn else MUTED)
        else:
            self.lbl_devs.configure(text=tr("No encontré tu teclado en ningún perfil. Abre la pestaña EQUIPO y pulsa EXPLORAR LUCES: lo configuras en 2 minutos."), fg=AMBER)
        def mark(key, good, warn=False, on_txt="OK", off_txt="NO"):
            self.chk[key].configure(text="✔" if good else ("!" if warn else "○"), fg=GREEN if good else (AMBER if warn else MUTED))
            self.chk_txt[key].configure(text=tr(on_txt if good else off_txt), fg=GREEN if good else (AMBER if warn else MUTED))
        a = self.autostart_get()
        mark("dev", ok, not ok, "LISTO", "REVISAR"); mark("eng", self.eng_on, False, "ACTIVO", "DETENIDO"); mark("auto", a, False, "SÍ", "NO")
        self.btn_home_eng.configure(text="DETENER MOTOR" if self.eng_on else "INICIAR MOTOR", kind="danger" if self.eng_on else "accent")
        if self.v_auto.get() != a: self.v_auto.set(a)

    def on_autostart_home(self):
        self.on_autostart(); self.update_home()

    # ------------------------------------------------------------------ medidor de audio, paleta y miniaturas
    def draw_meter(self, au):
        c = self.mcv; c.delete("all"); w = max(c.winfo_width(), 300); h = max(c.winfo_height(), sc(120))
        real = au is self.audio
        n = 24; side = sc(150); bw = (w - side - sc(24)) / n; top0 = sc(14); base = h - sc(12); span = base - top0 - sc(6)
        for gy in range(base, 0, -sc(20)): c.create_line(0, gy, w, gy, fill="#0b1022")
        for i in range(n):
            v = au.bands[i]; x0 = sc(14) + i * bw
            top = base - v * span
            col = mixc(CYAN, MAG, i / n)
            c.create_rectangle(x0 + 1, top - 2, x0 + bw - 2, base, fill=mixc(BG2, col, 0.25), outline="")
            c.create_rectangle(x0 + 2, top, x0 + bw - 3, base, fill=col, outline="")
            c.create_rectangle(x0 + 2, top - sc(4), x0 + bw - 3, top - 2, fill="#ffffff", outline="")
        sx = w - side + sc(10); bwid = side - sc(34)
        c.create_text(sx, sc(18), text=tr("VOLUMEN"), fill=MUTED, anchor="w", font=font(9, True))
        c.create_rectangle(sx, sc(30), sx + bwid, sc(38), fill=EDGE, outline="")
        c.create_rectangle(sx, sc(30), sx + bwid * au.level, sc(38), fill=CYAN, outline="")
        c.create_text(sx, sc(62), text=tr("RITMO"), fill=MUTED, anchor="w", font=font(9, True))
        bt = au.beat; cx, cy, r = sx + sc(14), sc(88), sc(11)
        c.create_oval(cx - r - 4 * bt, cy - r - 4 * bt, cx + r + 4 * bt, cy + r + 4 * bt, fill="", outline=mixc(BG2, MAG, 0.4 * bt), width=3)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=mixc(BG2, MAG, 0.15 + 0.85 * bt), outline=MAG)
        if self.audio_missing: msg = tr("Falta el módulo numpy para el audio. Ejecuta: pip install numpy")
        elif self.audio and self.audio.error: msg = tr("No se pudo capturar el audio: ") + self.audio.error
        elif real: msg = tr("● Escuchando la salida de audio del equipo")
        else: msg = tr("Sin sonido ahora mismo: reproduce música y verás las barras moverse (vista simulada mientras tanto)")
        self.lbl_audio.configure(text=msg, fg=GREEN if real else (AMBER if self.audio_missing else MUTED))

    def draw_palette(self):
        c = self.pal_cv; c.delete("all"); w = max(c.winfo_width(), 200); h = max(c.winfo_height(), sc(14)); b = self.prof["base"]
        for i in range(60): c.create_rectangle(i * w / 60, 1, (i + 1) * w / 60 + 1, h - 1, fill=core.hexcol(core.pcol(b, i / 60.0)), outline="")
        c.create_rectangle(0, 0, w - 1, h - 1, outline=EDGE2)

    def thumb(self, key, rend, over, au, z=None):
        """Miniatura 22x6 (ampliada) de un efecto con los ajustes `over` aplicados al perfil actual."""
        base = copy.deepcopy(self.prof["base"]); base.update(copy.deepcopy(over)); base["level"] = 1.0
        pr = {"base": base, "reactive": {"type": "none", "color_mode": "white", "color": [255, 255, 255], "speed": 9, "width": 1.7, "life": 1},
              "audio": {}, "fixed": {}, "brightness": 100}
        out = rend.frame(time.time(), pr, au)
        grid = [["#000000"] * 22 for _ in range(6)]
        for led, cells in self.thumb_cells:
            c = core.hexcol(out.get(led, (0, 0, 0)))
            for r, cl in cells: grid[r][cl] = c
        small = self._thumbs.setdefault(key, tk.PhotoImage(width=22, height=6))
        small.put("{" + "} {".join(" ".join(r) for r in grid) + "}", to=(0, 0))
        z = z or self.tz; img = small.zoom(z, z); self._thumbs[key + "_z"] = img
        return img

    def tick_cards(self):
        import os
        try:
            cur = self.nb.select()
            if cur is self.tab_fx:
                top = self.gal.canvasy(0); bot = top + self.gal.winfo_height(); hv = getattr(self, "gal_hover", None); sel = self.prof["base"]["type"]
                for eid, (bg, im, tx) in self.card_ids.items():
                    cy = min(self.gal.coords(bg)[1::2])
                    if cy > bot or cy + self.gal_ch < top: continue
                    self.gal.itemconfig(im, image=self.thumb("g_" + eid, self.card_rend[eid], {"type": eid}, self.synth if eid.startswith("a_") else None, self.gz))
                    if eid != sel: self.gal.itemconfig(bg, outline=mixc(EDGE, CYAN, 0.55) if eid == hv else EDGE)
            elif cur is self.tab_home:
                for pid, (bg, im, tx, ds, bd) in self.pre_ids.items():
                    pr = next(p for p in PRESETS if p[0] == pid)
                    self.pcv.itemconfig(im, image=self.thumb("p_" + pid, self.pre_rend[pid], pr[3], self.synth if pr[3]["type"].startswith("a_") else None, self.pz))
                    on = pid == self.pre_sel
                    self.pcv.itemconfig(bg, outline=CYAN if on else (mixc(EDGE, CYAN, 0.55) if pid == self.pre_hover else EDGE), width=sc(2) if on else 1, fill=mixc(PANEL2, CYAN, 0.16) if on else PANEL2)
                    self.pcv.itemconfig(bd, text=tr("✔ ACTIVO") if on else "")
        except Exception:
            if os.environ.get("LUMIVEX_DEBUG"): raise
        self.after(120, self.tick_cards)

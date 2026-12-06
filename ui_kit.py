"""Sistema de diseño de Lumivex: escala por DPI, tipografía, colores y componentes a medida (botones, deslizadores,
interruptores, selector segmentado, tarjetas, pestañas, barras de desplazamiento, globos de ayuda). Solo tkinter.

Regla de oro: TODA medida en pixeles pasa por sc() (unidades «logicas» de 96 DPI). Los textos usan puntos, que Tk ya escala."""
import tkinter as tk
from tkinter import font as tkfont
from i18n import tr

BG, BG2, PANEL, PANEL2 = "#05060c", "#080b16", "#0b0f1e", "#141a33"
CARD = "#0e1429"
EDGE, EDGE2 = "#1b2748", "#2b3f78"
CYAN, MAG, VIOL, GREEN, RED, AMBER = "#19e3ff", "#ff2fb4", "#8a5cff", "#39ff88", "#ff4d6d", "#ffb700"
FG, MUTED, DIM = "#e6f0ff", "#8494bb", "#3f4b70"

U = 1.0          # factor de escala (1.0 = 96 DPI, 1.5 = 150 %...)
_fam = {}


def init_scale(root):
    """Calcula el factor de escala real de la pantalla. Llamar una vez tras crear la ventana raiz."""
    global U
    try: U = max(1.0, min(3.5, root.winfo_fpixels("1i") / 96.0))
    except Exception: U = 1.0
    return U


def sc(n):
    """Pixeles reales de n pixeles logicos."""
    return int(round(n * U))


def font(size=10, bold=False, kind="ui", px=False):
    """Fuente (Bahnschrift con respaldo a Segoe UI). size en puntos; con px=True, en pixeles reales (para texto dentro de dibujos)."""
    if not _fam:
        have = set(tkfont.families())
        _fam["ui"] = "Bahnschrift" if "Bahnschrift" in have else "Segoe UI"
        _fam["semi"] = "Bahnschrift SemiBold" if "Bahnschrift SemiBold" in have else _fam["ui"]
        _fam["mono"] = "Consolas" if "Consolas" in have else "Courier New"
    s = -abs(int(size)) if px else size
    if kind == "mono": return (_fam["mono"], s)
    if bold: return (_fam["semi"], s, "bold") if _fam["semi"] == _fam["ui"] else (_fam["semi"], s)
    return (_fam["ui"], s)


def _rgb(h): h = h.lstrip("#"); return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
def hexc(r, g, b): return "#%02x%02x%02x" % (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))
def mixc(a, b, t):
    a = _rgb(a) if isinstance(a, str) else a; b = _rgb(b) if isinstance(b, str) else b
    return hexc(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def chamfer(x0, y0, x1, y1, c=6, c2=None):
    c2 = c if c2 is None else c2
    return [x0 + c, y0, x1, y0, x1, y1 - c2, x1 - c2, y1, x0, y1, x0, y0 + c]


def rrect_pts(x0, y0, x1, y1, r):
    r = max(1, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    return [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]


def rrect(c, x0, y0, x1, y1, r, **kw):
    """Rectangulo redondeado en un Canvas."""
    return c.create_polygon(rrect_pts(x0, y0, x1, y1, r), smooth=True, **kw)


def autowrap(label, pad=0, minw=120):
    """El texto de la etiqueta se ajusta al ancho de su contenedor (responsive)."""
    def fit(e=None):
        try:
            w = label.master.winfo_width() - sc(pad)
            if w > minw and int(label.cget("wraplength")) != w: label.configure(wraplength=w)
        except Exception: pass
    label.master.bind("<Configure>", fit, add="+"); label.after(30, fit)
    return label


# ------------------------------------------------------------------ botones
class NButton(tk.Canvas):
    """Boton redondeado. kind: normal | accent | ghost | danger. height/padx/minw en pixeles logicos."""
    def __init__(self, parent, text, command=None, kind="normal", size=9, padx=16, height=34, bg=None, minw=0):
        self.cmd = command; self.kind = kind; self.text = tr(text); self.f = font(size, True); self.hover = False; self.down = False; self.dis = False
        self.padx = sc(padx); self.h = sc(height); self.minw = sc(minw)
        self.bgc = bg or PANEL
        w = max(self.minw, tkfont.Font(font=self.f).measure(self.text) + self.padx * 2)
        super().__init__(parent, width=w, height=self.h, bg=self.bgc, highlightthickness=0, cursor="hand2")
        self.w = w
        self.bind("<Enter>", lambda e: self._set(hover=True)); self.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self.bind("<ButtonPress-1>", lambda e: self._set(down=True)); self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Configure>", self._cfg); self.draw()

    def _cfg(self, e):
        if abs(e.width - self.w) > 1: self.w = e.width; self.draw()

    def _set(self, **k):
        for a, v in k.items(): setattr(self, a, v)
        self.draw()

    def _release(self, e):
        was = self.down; self._set(down=False)
        if was and not self.dis and 0 <= e.x <= self.w and 0 <= e.y <= self.h and self.cmd: self.cmd()

    def configure(self, cnf=None, **kw):
        if "text" in kw:
            self.text = tr(kw.pop("text"))
            w = max(self.minw, tkfont.Font(font=self.f).measure(self.text) + self.padx * 2)
            if w != self.w: self.w = w; tk.Canvas.configure(self, width=w)
        if "kind" in kw: self.kind = kw.pop("kind")
        if "state" in kw: self.dis = kw.pop("state") == "disabled"; tk.Canvas.configure(self, cursor="arrow" if self.dis else "hand2")
        if kw or cnf: tk.Canvas.configure(self, cnf, **kw)
        self.draw()
    config = configure

    def draw(self):
        self.delete("all"); w, h = self.w, self.h; r = sc(7)
        k = self.kind
        base = {"accent": CYAN, "danger": RED, "ghost": EDGE2, "normal": EDGE2}[k]
        if k == "accent": fill = mixc(PANEL2, CYAN, 0.30 if self.hover else 0.18); line = mixc(CYAN, "#ffffff", 0.25) if self.hover else CYAN
        elif k == "danger": fill = mixc(PANEL2, RED, 0.30 if self.hover else 0.12); line = "#ff8aa0" if self.hover else RED
        elif k == "ghost": fill = mixc(PANEL2, CYAN, 0.10) if self.hover else ""; line = EDGE2 if self.hover else ""
        else: fill = mixc(PANEL2, CYAN, 0.10) if self.hover else PANEL2; line = CYAN if self.hover else EDGE2
        if self.down and fill: fill = mixc(fill, base, 0.25)
        tc = {"accent": "#f2ffff", "danger": "#ffd5dc"}.get(k, FG if self.hover else "#c4d0ee")
        if k == "ghost" and not self.hover: tc = MUTED
        if self.dis: fill = mixc(self.bgc, PANEL2, 0.6) if fill else ""; line = EDGE if line else ""; tc = DIM
        if k == "accent" and self.hover and not self.dis:
            rrect(self, 1, 1, w - 1, h - 1, r + 2, fill="", outline=mixc(self.bgc, CYAN, 0.30), width=sc(2))
        rrect(self, sc(2), sc(2), w - sc(2), h - sc(2), r, fill=fill, outline=line, width=1)
        self.create_text(w / 2, h / 2, text=self.text, fill=tc, font=self.f)


class IconButton(tk.Canvas):
    """Boton cuadrado con un icono dibujado (plus, copy, edit, trash)."""
    def __init__(self, parent, icon, command=None, kind="normal", size=34, bg=None):
        self.icon = icon; self.cmd = command; self.kind = kind; self.hover = False; self.down = False; self.s = sc(size); self.bgc = bg or PANEL
        super().__init__(parent, width=self.s, height=self.s, bg=self.bgc, highlightthickness=0, cursor="hand2")
        self.bind("<Enter>", lambda e: self._set(hover=True)); self.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self.bind("<ButtonPress-1>", lambda e: self._set(down=True)); self.bind("<ButtonRelease-1>", self._release); self.draw()

    def _set(self, **k):
        for a, v in k.items(): setattr(self, a, v)
        self.draw()

    def _release(self, e):
        was = self.down; self._set(down=False)
        if was and 0 <= e.x <= self.s and 0 <= e.y <= self.s and self.cmd: self.cmd()

    def draw(self):
        self.delete("all"); s = self.s; col = RED if self.kind == "danger" else CYAN
        fill = mixc(PANEL2, col, 0.22 if self.hover else 0.0); line = col if self.hover else EDGE2
        if self.down: fill = mixc(fill, col, 0.25)
        rrect(self, sc(2), sc(2), s - sc(2), s - sc(2), sc(7), fill=fill, outline=line)
        ic = "#ffd5dc" if (self.kind == "danger" and self.hover) else (FG if self.hover else "#aebcdc"); c = s / 2; k = s * 0.19; w = max(2, sc(2))
        if self.icon == "plus":
            self.create_line(c - k, c, c + k, c, fill=ic, width=w, capstyle="round"); self.create_line(c, c - k, c, c + k, fill=ic, width=w, capstyle="round")
        elif self.icon == "copy":
            self.create_rectangle(c - k * 0.9, c - k * 0.4, c + k * 0.5, c + k * 1.1, outline=ic, width=w)
            self.create_line(c - k * 0.4, c - k * 0.4, c - k * 0.4, c - k * 1.1, c + k * 1.1, c - k * 1.1, c + k * 1.1, c + k * 0.4, c + k * 0.5, c + k * 0.4, fill=ic, width=w)
        elif self.icon == "edit":
            self.create_line(c - k, c + k, c + k * 0.9, c - k * 0.9, fill=ic, width=w + 1, capstyle="round")
            self.create_line(c - k * 1.1, c + k * 1.1, c - k * 0.55, c + k * 1.0, fill=ic, width=w)
        elif self.icon == "trash":
            self.create_line(c - k, c - k * 0.6, c + k, c - k * 0.6, fill=ic, width=w, capstyle="round")
            self.create_polygon(c - k * 0.8, c - k * 0.35, c + k * 0.8, c - k * 0.35, c + k * 0.6, c + k * 1.1, c - k * 0.6, c + k * 1.1, fill="", outline=ic, width=w)
            self.create_line(c - k * 0.35, c - k * 1.0, c + k * 0.35, c - k * 1.0, fill=ic, width=w)


class Segmented(tk.Canvas):
    """Selector segmentado (p. ej. ES | EN). options: [(valor, texto)]; command(valor)."""
    def __init__(self, parent, options, value, command=None, size=9, height=30, pad=14, bg=None):
        self.opts = options; self.val = value; self.cmd = command; self.f = font(size, True); self.h = sc(height); self.bgc = bg or PANEL; self.hov = -1
        m = tkfont.Font(font=self.f)
        self.ws = [m.measure(tr(t)) + sc(pad) * 2 for _, t in options]
        super().__init__(parent, width=sum(self.ws) + sc(4), height=self.h, bg=self.bgc, highlightthickness=0, cursor="hand2")
        self.bind("<Button-1>", self._click); self.bind("<Motion>", self._motion); self.bind("<Leave>", lambda e: self._hov(-1)); self.draw()

    def _at(self, x):
        a = sc(2)
        for i, w in enumerate(self.ws):
            if a <= x < a + w: return i
            a += w
        return -1

    def _hov(self, i):
        if i != self.hov: self.hov = i; self.draw()

    def _motion(self, e): self._hov(self._at(e.x))

    def _click(self, e):
        i = self._at(e.x)
        if i >= 0 and self.opts[i][0] != self.val:
            self.val = self.opts[i][0]; self.draw()
            if self.cmd: self.cmd(self.val)

    def draw(self):
        self.delete("all"); h = self.h
        rrect(self, 1, 1, sum(self.ws) + sc(3), h - 1, sc(8), fill=BG2, outline=EDGE2)
        a = sc(2)
        for i, ((v, t), w) in enumerate(zip(self.opts, self.ws)):
            on = v == self.val
            if on: rrect(self, a + 1, sc(3), a + w - 1, h - sc(3), sc(6), fill=mixc(PANEL2, CYAN, 0.28), outline=CYAN)
            elif i == self.hov: rrect(self, a + 1, sc(3), a + w - 1, h - sc(3), sc(6), fill=PANEL2, outline="")
            self.create_text(a + w / 2, h / 2, text=tr(t), fill="#f2ffff" if on else (FG if i == self.hov else MUTED), font=self.f)
            a += w


class NSlider(tk.Canvas):
    """Deslizador con relleno degradado y asa con brillo. Enlaza con una DoubleVar; command(valor) solo al mover con el raton."""
    def __init__(self, parent, variable, from_=0, to=1, command=None, height=28, bg=PANEL, **kw):
        super().__init__(parent, height=sc(height), width=sc(kw.pop("width", 180)), bg=bg, highlightthickness=0, cursor="hand2")
        self.var = variable; self.lo = from_; self.hi = to; self.cmd = command; self.dis = False; self.bgc = bg; self.drag = False; self.hov = False
        self.m = sc(10)
        variable.trace_add("write", lambda *a: self.draw())
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: self._h(True)); self.bind("<Leave>", lambda e: self._h(False))
        self.bind("<ButtonPress-1>", lambda e: (setattr(self, "drag", True), self._mv(e)))
        self.bind("<B1-Motion>", self._mv); self.bind("<ButtonRelease-1>", lambda e: (setattr(self, "drag", False), self.draw()))

    def _h(self, v): self.hov = v; self.draw()

    def configure(self, cnf=None, **kw):
        if "state" in kw: self.dis = kw.pop("state") == "disabled"; tk.Canvas.configure(self, cursor="arrow" if self.dis else "hand2"); self.draw()
        if kw or cnf: tk.Canvas.configure(self, cnf, **kw)
    config = configure

    def _mv(self, e):
        if self.dis: return
        w = max(self.winfo_width(), 40); m = self.m; x = min(max(e.x, m), w - m)
        v = self.lo + (x - m) / (w - 2 * m) * (self.hi - self.lo)
        self.var.set(v)
        if self.cmd: self.cmd(v)

    def draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 40); h = int(self["height"]); cy = h // 2; m = self.m; th = sc(4)
        try: v = float(self.var.get())
        except Exception: v = self.lo
        f = 0 if self.hi == self.lo else min(1, max(0, (v - self.lo) / (self.hi - self.lo)))
        x = m + f * (w - 2 * m)
        rrect(self, m - th, cy - th // 2 - 1, w - m + th, cy + th // 2 + 1, th, fill=EDGE, outline="")
        n = max(2, int((x - m) / sc(5)))
        for i in range(n):
            a = m + (x - m) * i / n; b = m + (x - m) * (i + 1) / n
            c = mixc(CYAN, MAG, (i / n) * f)
            if self.dis: c = mixc(c, self.bgc, 0.78)
            self.create_line(a, cy, b + 1, cy, fill=c, width=th)
        hc = DIM if self.dis else mixc(CYAN, MAG, f); r = sc(8)
        if not self.dis and (self.hov or self.drag):
            self.create_oval(x - r - sc(4), cy - r - sc(4), x + r + sc(4), cy + r + sc(4), fill="", outline=mixc(self.bgc, hc, 0.28), width=sc(3))
        self.create_oval(x - r, cy - r, x + r, cy + r, fill="#ffffff" if (self.drag and not self.dis) else mixc(hc, "#ffffff", 0.55 if not self.dis else 0.0), outline=hc, width=sc(2))


class NToggle(tk.Canvas):
    """Interruptor tipo pildora."""
    def __init__(self, parent, variable, command=None, bg=PANEL):
        self.W, self.H = sc(46), sc(26)
        super().__init__(parent, width=self.W, height=self.H, bg=bg, highlightthickness=0, cursor="hand2")
        self.var = variable; self.cmd = command; self.bgc = bg
        variable.trace_add("write", lambda *a: self.draw())
        self.bind("<Button-1>", self._click); self.draw()

    def _click(self, e):
        self.var.set(not self.var.get())
        if self.cmd: self.cmd()

    def draw(self):
        self.delete("all"); on = bool(self.var.get()); W, H = self.W, self.H; m = sc(2)
        rrect(self, m, m, W - m, H - m, (H - 2 * m) / 2, fill=mixc(PANEL2, CYAN, 0.35) if on else PANEL2, outline=CYAN if on else EDGE2)
        r = H / 2 - sc(5); cx = W - H / 2 if on else H / 2
        self.create_oval(cx - r, H / 2 - r, cx + r, H / 2 + r, fill="#eaffff" if on else MUTED, outline="")


# ------------------------------------------------------------------ contenedores
class Card(tk.Frame):
    """Panel con titulo. Los widgets hijos van en .body. pad en pixeles logicos (minimo 14)."""
    def __init__(self, parent, title="", bg=CARD, pad=14, accent=CYAN, sub=None):
        super().__init__(parent, bg=bg, highlightbackground=EDGE, highlightthickness=1)
        self.bgc = bg; p = sc(max(14, pad + 4)); self.pad = p
        if title:
            top = tk.Frame(self, bg=bg); top.pack(fill="x", padx=p, pady=(sc(12), 0))
            tk.Frame(top, bg=accent, width=sc(4), height=sc(15)).pack(side="left", padx=(0, sc(9)))
            tk.Label(top, text=tr(title).upper(), bg=bg, fg=accent, font=font(10, True)).pack(side="left")
            tk.Frame(top, bg=EDGE, height=1).pack(side="left", fill="x", expand=True, padx=(sc(12), 0), pady=1)
            if sub: tk.Label(self, text=tr(sub), bg=bg, fg=MUTED, font=font(9), anchor="w").pack(fill="x", padx=p, pady=(sc(4), 0))
        self.body = tk.Frame(self, bg=bg); self.body.pack(fill="both", expand=True, padx=p, pady=(sc(12) if title else p, p))


class TabView(tk.Frame):
    """Pestañas con subrayado animado. API compatible con lo necesario de ttk.Notebook: add, select, index."""
    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)
        self.bh = sc(50)
        self.bar = tk.Canvas(self, height=self.bh, bg=bg, highlightthickness=0); self.bar.pack(fill="x")
        self.holder = tk.Frame(self, bg=PANEL, highlightbackground=EDGE, highlightthickness=1); self.holder.pack(fill="both", expand=True)
        self.pages = []; self.cur = -1; self.ux = 0.0; self.uw = 0.0; self.tx = 0.0; self.tw = 0.0; self.bgc = bg
        self.bar.bind("<Button-1>", self._click); self.bar.bind("<Configure>", lambda e: self._relayout())
        self.hover = -1; self.bar.bind("<Motion>", self._motion); self.bar.bind("<Leave>", lambda e: self._sethover(-1))

    def page(self, text, pad=16):
        fr = tk.Frame(self.holder, bg=PANEL)
        p = sc(max(pad, 16))
        fr.place(x=p, y=p, relwidth=1, relheight=1, width=-2 * p, height=-2 * p); fr.lower()
        self.pages.append((fr, tr(text)))
        if self.cur < 0: self.select(0)
        self.draw()
        return fr

    def _layout(self):
        f = font(11, True); x = sc(4); out = []; m = tkfont.Font(font=f)
        for i, (fr, text) in enumerate(self.pages):
            w = m.measure(text) + sc(46)
            out.append((x, x + w)); x += w + sc(2)
        return out

    def _relayout(self):
        if self.cur >= 0 and self.pages:
            self.tx, self.tw = self._layout()[self.cur]
            if self.uw == 0: self.ux, self.uw = self.tx, self.tw
        self.draw()

    def _hit(self, x):
        for i, (a, b) in enumerate(self._layout()):
            if a <= x <= b: return i
        return -1

    def _motion(self, e): self._sethover(self._hit(e.x))
    def _sethover(self, i):
        if i != self.hover: self.hover = i; self.draw()
    def _click(self, e):
        i = self._hit(e.x)
        if i >= 0: self.select(i)

    def select(self, which=None):
        if which is None: return self.pages[self.cur][0] if self.cur >= 0 else None
        i = which if isinstance(which, int) else next((k for k, (fr, t) in enumerate(self.pages) if fr is which), self.cur)
        if i == self.cur: return self.pages[i][0]
        self.cur = i; self.pages[i][0].lift(); self.draw()
        lay = self._layout(); self.tx, self.tw = lay[i]
        if self.uw == 0: self.ux, self.uw = self.tx, self.tw
        return self.pages[i][0]

    def index(self, frame=None):
        if frame is None: return self.cur
        return next((k for k, (fr, t) in enumerate(self.pages) if fr is frame or str(fr) == str(frame)), -1)

    def anim(self):
        d1 = self.tx - self.ux; d2 = self.tw - self.uw
        if abs(d1) > 0.5 or abs(d2) > 0.5:
            self.ux += d1 * 0.35; self.uw += d2 * 0.35; self.draw()

    def draw(self):
        c = self.bar; c.delete("all"); w = max(c.winfo_width(), 100); bh = self.bh
        f = font(11, True); lay = self._layout()
        c.create_line(0, bh - 1, w, bh - 1, fill=EDGE)
        for i, ((a, b), (fr, text)) in enumerate(zip(lay, self.pages)):
            act = i == self.cur
            if i == self.hover and not act: rrect(c, a, sc(8), b, bh - sc(4), sc(8), fill=mixc(BG, PANEL2, 0.7), outline="")
            c.create_text((a + b) / 2, bh / 2 - sc(1), text=text, fill=FG if act else (mixc(MUTED, FG, 0.55) if i == self.hover else MUTED), font=f)
        if self.uw > 0:
            c.create_rectangle(self.ux + sc(8), bh - sc(3), self.ux + self.uw - sc(8), bh, fill=CYAN, outline="")
            c.create_rectangle(self.ux + sc(8), bh - sc(5), self.ux + self.uw - sc(8), bh - sc(3), fill=mixc(BG, CYAN, 0.22), outline="")


class Tip:
    """Globo de ayuda al pasar el raton. text puede ser un texto (se traduce) o una funcion que lo devuelve."""
    def __init__(self, widget, text, delay=450):
        self.w = widget; self.text = text; self.delay = delay; self.job = None; self.top = None
        widget.bind("<Enter>", self._enter, add="+"); widget.bind("<Leave>", self._leave, add="+"); widget.bind("<ButtonPress>", self._leave, add="+")

    def _enter(self, e):
        self._leave(); self.job = self.w.after(self.delay, self._show)

    def _leave(self, e=None):
        if self.job: self.w.after_cancel(self.job); self.job = None
        if self.top: self.top.destroy(); self.top = None

    def _show(self):
        self.job = None
        try:
            txt = self.text() if callable(self.text) else tr(self.text)
            x = self.w.winfo_rootx() + sc(10); y = self.w.winfo_rooty() + self.w.winfo_height() + sc(6)
            t = tk.Toplevel(self.w); t.wm_overrideredirect(True); t.attributes("-topmost", True)
            fr = tk.Frame(t, bg=PANEL2, highlightbackground=CYAN, highlightthickness=1); fr.pack()
            tk.Label(fr, text=txt, bg=PANEL2, fg=FG, font=font(10), justify="left", wraplength=sc(340), padx=sc(12), pady=sc(8)).pack()
            t.update_idletasks()
            sw = t.winfo_screenwidth(); sh = t.winfo_screenheight()
            x = min(x, sw - t.winfo_reqwidth() - sc(8))
            if y + t.winfo_reqheight() > sh - sc(8): y = self.w.winfo_rooty() - t.winfo_reqheight() - sc(6)
            t.wm_geometry("+%d+%d" % (x, y)); self.top = t
        except Exception:
            self.top = None


def tip(widget, text):
    Tip(widget, text); return widget


class NScrollbar(tk.Canvas):
    """Barra de desplazamiento fina con el tema. Se usa como yscrollcommand=sb.set y command=canvas.yview."""
    def __init__(self, parent, command, bg=PANEL):
        super().__init__(parent, width=sc(10), bg=bg, highlightthickness=0)
        self.command = command; self.lo = 0.0; self.hi = 1.0; self.bgc = bg; self.drag = None; self.hov = False
        self.bind("<Configure>", lambda e: self.draw()); self.bind("<ButtonPress-1>", self._press); self.bind("<B1-Motion>", self._move)
        self.bind("<ButtonRelease-1>", lambda e: (setattr(self, "drag", None), self.draw()))
        self.bind("<Enter>", lambda e: (setattr(self, "hov", True), self.draw())); self.bind("<Leave>", lambda e: (setattr(self, "hov", False), self.draw()))

    def set(self, lo, hi):
        self.lo, self.hi = float(lo), float(hi); self.draw()

    def _press(self, e):
        h = max(self.winfo_height(), 1); a, b = self.lo * h, self.hi * h
        if a <= e.y <= b: self.drag = e.y - a
        else:
            span = self.hi - self.lo; self.command("moveto", max(0.0, min(1 - span, e.y / h - span / 2))); self.drag = (b - a) / 2
        self.draw()

    def _move(self, e):
        if self.drag is None: return
        h = max(self.winfo_height(), 1); span = self.hi - self.lo
        self.command("moveto", max(0.0, min(1 - span, (e.y - self.drag) / h)))

    def draw(self):
        self.delete("all")
        if self.hi - self.lo >= 0.999: return
        h = self.winfo_height(); w = self.winfo_width(); m = sc(2)
        rrect(self, m, self.lo * h + m, w - m, max(self.lo * h + sc(24), self.hi * h) - m, (w - 2 * m) / 2,
              fill=CYAN if self.drag is not None else (EDGE2 if self.hov else EDGE), outline="")


def _wheel_dispatch(e):
    w = e.widget
    while w is not None:
        fn = getattr(w, "wheel", None)
        if fn: fn(e); return
        w = getattr(w, "master", None)


_wheel_bound = [False]


def enable_wheel(widget, fn):
    """Hace que la rueda del raton sobre `widget` (o sus hijos) llame a fn(evento)."""
    widget.wheel = fn
    if not _wheel_bound[0]:
        widget.bind_all("<MouseWheel>", _wheel_dispatch); _wheel_bound[0] = True


class ScrollFrame(tk.Frame):
    """Marco con barra de desplazamiento vertical. Los hijos se colocan en .body"""
    def __init__(self, parent, bg=PANEL):
        super().__init__(parent, bg=bg)
        self.cv = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.sb = NScrollbar(self, self.cv.yview, bg)
        self.cv.configure(yscrollcommand=self.sb.set)
        self.sb.pack(side="right", fill="y", padx=(sc(4), 0)); self.cv.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(self.cv, bg=bg); self.win = self.cv.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfig(self.win, width=e.width))
        enable_wheel(self, self._wheel)

    def _wheel(self, e):
        if self.body.winfo_reqheight() > self.cv.winfo_height(): self.cv.yview_scroll(-1 if e.delta > 0 else 1, "units")


# ------------------------------------------------------------------ piezas pequeñas
class Keycap(tk.Label):
    """Tecla dibujada (para mostrar atajos)."""
    def __init__(self, parent, text, bg=CARD):
        super().__init__(parent, text=text, bg=PANEL2, fg=FG, font=font(9, True), padx=sc(7), pady=sc(2), highlightbackground=EDGE2, highlightthickness=1)


def divider(parent, bg=EDGE, vertical=False):
    return tk.Frame(parent, bg=bg, width=1 if vertical else 0, height=0 if vertical else 1)


def T(parent, text, fg=FG, size=10, bold=False, bg=None, **kw):
    """Etiqueta de texto con el tema (traduce el texto)."""
    return tk.Label(parent, text=tr(text), fg=fg, bg=bg or parent.cget("bg"), font=font(size, bold), **kw)

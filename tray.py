"""Icono de Lumivex en el area de notificacion de Windows (junto al reloj). Lo crea el motor: mientras el motor esta activo, el icono esta.
Clic derecho: menu (abrir, cambiar de perfil, apagar/encender luces, detener). Doble clic: abre la ventana. Solo ctypes."""
import os, sys, threading, subprocess, ctypes
from ctypes import wintypes as wt
import brand
from i18n import tr

u32 = ctypes.windll.user32; s32 = ctypes.windll.shell32; k32 = ctypes.windll.kernel32
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
WM_USER = 0x400; WM_TRAY = WM_USER + 1; CMD_SHOW = WM_USER + 2; CMD_HIDE = WM_USER + 3; CMD_REFRESH = WM_USER + 4
WM_CLOSE, WM_DESTROY, WM_NULL, WM_LBUTTONDBLCLK, WM_RBUTTONUP, WM_LBUTTONUP = 0x10, 0x2, 0x0, 0x203, 0x205, 0x202
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
MF_STRING, MF_SEPARATOR, MF_CHECKED, MF_POPUP, MF_GRAYED = 0, 0x800, 0x8, 0x10, 0x1
TPM_RETURNCMD, TPM_NONOTIFY, TPM_RIGHTBUTTON = 0x100, 0x80, 0x2


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE),
                ("hIcon", wt.HANDLE), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HANDLE), ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT), ("uCallbackMessage", wt.UINT), ("hIcon", wt.HANDLE),
                ("szTip", wt.WCHAR * 128), ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256), ("uVersion", wt.UINT),
                ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD), ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wt.HANDLE)]


u32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]; u32.DefWindowProcW.restype = LRESULT
u32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.HANDLE, wt.HINSTANCE, wt.LPVOID]
u32.CreateWindowExW.restype = wt.HWND
u32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
u32.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]; u32.LoadImageW.restype = wt.HANDLE
u32.CreatePopupMenu.restype = wt.HANDLE
u32.AppendMenuW.argtypes = [wt.HANDLE, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
u32.TrackPopupMenu.argtypes = [wt.HANDLE, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.LPVOID]
u32.DestroyMenu.argtypes = [wt.HANDLE]; u32.SetForegroundWindow.argtypes = [wt.HWND]
u32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
s32.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]


class Tray:
    """get_state() -> {profiles: [..], active: str, paused: bool}. on_action(kind, arg): 'profile' | 'toggle' | 'quit'."""
    def __init__(self, get_state, on_action):
        self.get_state = get_state; self.on_action = on_action; self.hwnd = None; self.thread = None; self.visible = False
        self.nid = None; self.icons = {}; self.ready = threading.Event(); self.wndproc = WNDPROC(self._proc); self.created_msg = 0

    # ---- API (desde cualquier hilo)
    def start(self):
        try: ctypes.windll.shcore.SetProcessDpiAwareness(1)         # iconos nitidos con escalado de pantalla
        except Exception: pass
        self.thread = threading.Thread(target=self._run, daemon=True); self.thread.start(); self.ready.wait(3)

    def show(self): self._post(CMD_SHOW)
    def hide(self): self._post(CMD_HIDE)
    def refresh(self): self._post(CMD_REFRESH)

    def stop(self):
        if self.hwnd:
            self._post(WM_CLOSE)
            if self.thread: self.thread.join(1.5)

    def _post(self, msg):
        if self.hwnd: u32.PostMessageW(self.hwnd, msg, 0, 0)

    # ---- hilo del icono
    def _load(self, name):
        p = os.path.join(brand.ASSETS, name)
        sz = u32.GetSystemMetrics(49) or 16
        return u32.LoadImageW(None, p, 1, sz, sz, 0x10) if os.path.exists(p) else None

    def _run(self):
        try:
            hinst = k32.GetModuleHandleW(None)
            wc = WNDCLASSW(); wc.lpfnWndProc = self.wndproc; wc.hInstance = hinst; wc.lpszClassName = "LumivexTray"
            u32.RegisterClassW(ctypes.byref(wc))
            self.hwnd = u32.CreateWindowExW(0, "LumivexTray", "LumivexTray", 0, 0, 0, 0, 0, None, None, hinst, None)
            self.created_msg = u32.RegisterWindowMessageW("TaskbarCreated")
            self.icons = {"on": self._load("lumivex.ico"), "off": self._load("lumivex_off.ico") or self._load("lumivex.ico")}
            self._add()
        except Exception:
            self.hwnd = None
        self.ready.set()
        msg = wt.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))

    def _data(self):
        try: st = self.get_state()
        except Exception: st = {"profiles": [], "active": "", "paused": False}
        n = NOTIFYICONDATAW(); n.cbSize = ctypes.sizeof(NOTIFYICONDATAW); n.hWnd = self.hwnd; n.uID = 1
        n.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP; n.uCallbackMessage = WM_TRAY
        n.hIcon = self.icons.get("off" if st.get("paused") else "on")
        tip = brand.APP_NAME + " · " + (tr("luces apagadas") if st.get("paused") else tr("activo"))
        if st.get("active"): tip += "\n" + tr("Perfil") + ": " + st["active"]
        n.szTip = tip[:127]
        return n, st

    def _add(self):
        n, _ = self._data(); s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(n)); self.visible = True

    def _modify(self):
        if self.visible:
            n, _ = self._data(); s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(n))

    def _delete(self):
        if self.visible:
            n, _ = self._data(); s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(n)); self.visible = False

    def _open(self):
        try:
            if brand.FROZEN: cmd = [sys.executable]                              # instalado: Lumivex.exe abre la ventana
            else:
                py = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                cmd = [py if os.path.exists(py) else sys.executable, os.path.join(brand.HERE, "gui.py")]
            subprocess.Popen(cmd, cwd=brand.DATA_DIR, creationflags=0x08000000, close_fds=True)
        except Exception: pass

    def _menu(self):
        _, st = self._data()
        m = u32.CreatePopupMenu(); sub = u32.CreatePopupMenu()
        u32.AppendMenuW(m, MF_STRING, 1, tr("Abrir Lumivex"))
        u32.AppendMenuW(m, MF_SEPARATOR, 0, None)
        for i, name in enumerate(st.get("profiles", [])):
            u32.AppendMenuW(sub, MF_STRING | (MF_CHECKED if name == st.get("active") else 0), 100 + i, name)
        if st.get("profiles"): u32.AppendMenuW(m, MF_STRING | MF_POPUP, sub, tr("Perfil"))
        u32.AppendMenuW(m, MF_STRING, 2, tr("Encender las luces") if st.get("paused") else tr("Apagar las luces"))
        u32.AppendMenuW(m, MF_SEPARATOR, 0, None)
        u32.AppendMenuW(m, MF_STRING, 3, tr("Detener Lumivex"))
        pt = wt.POINT(); u32.GetCursorPos(ctypes.byref(pt))
        u32.SetForegroundWindow(self.hwnd)                           # necesario para que el menu se cierre al hacer clic fuera
        cmd = u32.TrackPopupMenu(m, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, pt.x, pt.y, 0, self.hwnd, None)
        u32.PostMessageW(self.hwnd, WM_NULL, 0, 0); u32.DestroyMenu(m)
        if cmd == 1: self._open()
        elif cmd == 2: self.on_action("toggle", None)
        elif cmd == 3: self.on_action("quit", None)
        elif cmd >= 100:
            try: self.on_action("profile", st["profiles"][cmd - 100])
            except Exception: pass

    def _proc(self, hwnd, msg, wp, lp):
        try:
            if msg == WM_TRAY:
                if lp == WM_RBUTTONUP: self._menu()
                elif lp == WM_LBUTTONDBLCLK: self._open()
                return 0
            if msg == CMD_SHOW:
                if not self.visible: self._add()
                return 0
            if msg == CMD_HIDE: self._delete(); return 0
            if msg == CMD_REFRESH: self._modify(); return 0
            if self.created_msg and msg == self.created_msg:        # el Explorador se reinicio: volver a poner el icono
                self.visible = False; self._add(); return 0
            if msg == WM_CLOSE:
                self._delete(); u32.DestroyWindow(hwnd); return 0
            if msg == WM_DESTROY:
                u32.PostQuitMessage(0); return 0
        except Exception:
            pass
        return u32.DefWindowProcW(hwnd, msg, wp, lp)

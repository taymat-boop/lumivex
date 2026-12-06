"""Acceso HID minimo al teclado Alienware m16 R2 (Darfon, VID 0D62 PID D2B1), coleccion 0xFF89/0xCC (feature 64 bytes).
Solo ctypes; sin instalar nada."""
import ctypes, ctypes.wintypes as w, sys, time

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
hid = ctypes.WinDLL("hid")
sapi = ctypes.WinDLL("setupapi", use_last_error=True)

INVALID = ctypes.c_void_p(-1).value
GENERIC_RW = 0xC0000000
SHARE_RW = 3
OPEN_EXISTING = 3


class GUID(ctypes.Structure):
    _fields_ = [("a", w.DWORD), ("b", w.WORD), ("c", w.WORD), ("d", ctypes.c_ubyte * 8)]


class SPDID(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("Guid", GUID), ("Flags", w.DWORD), ("Reserved", ctypes.c_void_p)]


class HIDD_ATTR(ctypes.Structure):
    _fields_ = [("Size", w.ULONG), ("VendorID", w.USHORT), ("ProductID", w.USHORT), ("Ver", w.USHORT)]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [("Usage", w.USHORT), ("UsagePage", w.USHORT), ("InLen", w.USHORT), ("OutLen", w.USHORT),
                ("FeatLen", w.USHORT), ("Res", w.USHORT * 17), ("NLinkCaps", w.USHORT),
                ("NInVC", w.USHORT), ("NInBC", w.USHORT), ("NInDI", w.USHORT),
                ("NOutVC", w.USHORT), ("NOutBC", w.USHORT), ("NOutDI", w.USHORT),
                ("NFeatVC", w.USHORT), ("NFeatBC", w.USHORT), ("NFeatDI", w.USHORT)]


sapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
sapi.SetupDiGetClassDevsW.argtypes = [ctypes.c_void_p, w.LPCWSTR, w.HWND, w.DWORD]
sapi.SetupDiEnumDeviceInterfaces.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
sapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p]
sapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]
k32.CreateFileW.restype = ctypes.c_void_p
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
k32.CloseHandle.argtypes = [ctypes.c_void_p]
hid.HidD_GetAttributes.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
hid.HidD_GetPreparsedData.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
hid.HidD_SetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.ULONG]
hid.HidD_GetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.ULONG]


def _iter_paths():
    """Rutas de todos los dispositivos HID presentes (sin abrirlos)."""
    g = GUID()
    hid.HidD_GetHidGuid(ctypes.byref(g))
    hdev = sapi.SetupDiGetClassDevsW(ctypes.byref(g), None, None, 0x12)
    i = 0
    while True:
        d = SPDID()
        d.cbSize = ctypes.sizeof(d)
        if not sapi.SetupDiEnumDeviceInterfaces(hdev, None, ctypes.byref(g), i, ctypes.byref(d)):
            break
        i += 1
        need = w.DWORD()
        sapi.SetupDiGetDeviceInterfaceDetailW(hdev, ctypes.byref(d), None, 0, ctypes.byref(need), None)
        buf = ctypes.create_string_buffer(need.value)
        ctypes.cast(buf, ctypes.POINTER(w.DWORD))[0] = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
        if not sapi.SetupDiGetDeviceInterfaceDetailW(hdev, ctypes.byref(d), buf, need.value, None, None):
            continue
        yield ctypes.wstring_at(ctypes.addressof(buf) + 4)
    sapi.SetupDiDestroyDeviceInfoList(ctypes.c_void_p(hdev))


def list_hid_ids():
    """Conjunto {(vid, pid)} de dispositivos HID presentes."""
    import re
    out = set()
    for p in _iter_paths():
        m = re.search(r"vid_([0-9a-f]{4})&pid_([0-9a-f]{4})", p.lower())
        if m: out.add((int(m.group(1), 16), int(m.group(2), 16)))
    return out


def find_paths(vid=0x0D62, pid=0xD2B1):
    res = []
    for path in _iter_paths():
        if ("vid_%04x" % vid) not in path.lower() or ("pid_%04x" % pid) not in path.lower():
            continue
        h = k32.CreateFileW(path, GENERIC_RW, SHARE_RW, None, OPEN_EXISTING, 0, None)
        if h in (None, INVALID):
            h = k32.CreateFileW(path, 0, SHARE_RW, None, OPEN_EXISTING, 0, None)
            if h in (None, INVALID):
                res.append((path, None, None, "no se pudo abrir"))
                continue
        pp = ctypes.c_void_p()
        caps = HIDP_CAPS()
        if hid.HidD_GetPreparsedData(h, ctypes.byref(pp)):
            hid.HidP_GetCaps(pp, ctypes.byref(caps))
            hid.HidD_FreePreparsedData(pp)
        res.append((path, caps.UsagePage, caps.Usage, caps.FeatLen))
        k32.CloseHandle(h)
    return res


def open_ctl(vid=0x0D62, pid=0xD2B1, usage_page=0xFF89, usage=0xCC, feature_len=64):
    for path, up, us, fl in find_paths(vid, pid):
        if up == usage_page and us == usage and fl == feature_len:
            h = k32.CreateFileW(path, GENERIC_RW, SHARE_RW, None, OPEN_EXISTING, 0, None)
            if h in (None, INVALID):
                raise OSError("CreateFile fallo: %d" % ctypes.get_last_error())
            return h, path
    raise OSError("no se encontro la coleccion de control 0x%04X/0x%02X" % (usage_page, usage))


def set_feature(h, data):
    b = (ctypes.c_ubyte * 64)(*data[:64])
    ok = hid.HidD_SetFeature(h, b, 64)
    if not ok:
        raise OSError("SetFeature fallo: %d" % ctypes.get_last_error())


def get_feature(h, first=0xCC):
    b = (ctypes.c_ubyte * 64)()
    b[0] = first
    ok = hid.HidD_GetFeature(h, b, 64)
    if not ok:
        raise OSError("GetFeature fallo: %d" % ctypes.get_last_error())
    return bytes(b)


if __name__ == "__main__":
    for r in find_paths():
        print(r)
    if "--read" in sys.argv:
        h, p = open_ctl()
        print("abierto", p)
        print(get_feature(h).hex(" "))
        # consulta de estado que usa AWCC en StartAnimation: CC 94
        q = [0xCC, 0x94] + [0] * 62
        set_feature(h, q)
        print(get_feature(h).hex(" "))

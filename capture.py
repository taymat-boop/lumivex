"""Herramienta de diagnostico y captura para equipos nuevos.

  python capture.py              -> asistente guiado (escanea, captura mientras cambias colores en la app del fabricante, analiza)
  python capture.py scan         -> lista los dispositivos HID y marca los candidatos de iluminacion (no envia nada)
  python capture.py record       -> captura USB con USBPcap y analiza (requiere administrador)
  python capture.py analyze X.pcap [Y.pcap ...]  -> analiza capturas existentes
  python capture.py identify-zones <vid:pid>      -> enciende cada LED de un controlador AlienFX para nombrarlo
  python capture.py map-keys [perfil.json]        -> asistente: enciende cada LED del teclado y pulsas la tecla (genera el mapa de teclas)
  python capture.py install-profile [perfil.json] -> valida el perfil terminado y lo instala en devices/

Privacidad: de la captura SOLO se conservan los datos que el PC ENVIA a los dispositivos de iluminacion (colores, comandos).
No se guarda nada de lo que los dispositivos envian al PC (aqui viajan las teclas pulsadas) y el .pcap se borra al terminar.
Resultado en la carpeta capture/: informe.txt, informe.json y, si se reconoce el protocolo, un perfil borrador <id>.draft.json."""
import os, sys, json, re, time, struct, subprocess, collections, ctypes, ctypes.wintypes as w

import brand
HERE = brand.APP_DIR
OUT = os.path.join(brand.DATA_DIR, "capture")
USBPCAP = [r"C:\Program Files\USBPcap\USBPcapCMD.exe", r"C:\Program Files (x86)\USBPcap\USBPcapCMD.exe"]


# ============================================================================ escaneo de dispositivos HID
def scan():
    """Lista de colecciones HID: dict(vid, pid, name, path, usage_page, usage, in_len, out_len, feat_len, vendor)."""
    import kbhid
    from kbhid import hid, k32, GENERIC_RW, SHARE_RW, OPEN_EXISTING, INVALID, HIDP_CAPS
    hid.HidD_GetProductString.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.ULONG]
    res = []
    for path in kbhid._iter_paths():
        m = re.search(r"vid_([0-9a-f]{4})&pid_([0-9a-f]{4})", path.lower())
        if not m: continue
        h = k32.CreateFileW(path, 0, SHARE_RW, None, OPEN_EXISTING, 0, None)
        if h in (None, INVALID): continue
        pp = ctypes.c_void_p(); caps = HIDP_CAPS(); name = ""
        if hid.HidD_GetPreparsedData(h, ctypes.byref(pp)):
            hid.HidP_GetCaps(pp, ctypes.byref(caps)); hid.HidD_FreePreparsedData(pp)
        buf = ctypes.create_unicode_buffer(128)
        if hid.HidD_GetProductString(h, buf, 256): name = buf.value
        k32.CloseHandle(h)
        res.append(dict(vid=int(m.group(1), 16), pid=int(m.group(2), 16), name=name, path=path, usage_page=caps.UsagePage,
                        usage=caps.Usage, in_len=caps.InLen, out_len=caps.OutLen, feat_len=caps.FeatLen, vendor=caps.UsagePage >= 0xFF00))
    return res


def print_scan(cols):
    seen = collections.OrderedDict()
    for c in cols: seen.setdefault((c["vid"], c["pid"]), []).append(c)
    print("Dispositivos HID presentes:")
    for (v, p), cs in seen.items():
        cand = any(c["vendor"] for c in cs)
        print("  %04X:%04X  %-34s %s" % (v, p, cs[0]["name"][:34], "<- candidato de iluminacion (pagina de uso propia del fabricante)" if cand else ""))
        for c in cs:
            if c["vendor"]: print("        pagina 0x%04X uso 0x%02X  entrada=%d salida=%d feature=%d" % (c["usage_page"], c["usage"], c["in_len"], c["out_len"], c["feat_len"]))
    return seen


# ============================================================================ captura USBPcap
def is_admin():
    try: return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: return False


def usbpcap_exe():
    return next((p for p in USBPCAP if os.path.exists(p)), None)


def usbpcap_hubs():
    """Controladores raiz USBPcapN presentes (\\\\.\\USBPcap1 ...)."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True); k32.CreateFileW.restype = ctypes.c_void_p
    k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
    out = []
    for n in range(1, 10):
        h = k32.CreateFileW(r"\\.\USBPcap%d" % n, 0, 3, None, 3, 0, None)
        if h not in (None, ctypes.c_void_p(-1).value):
            k32.CloseHandle.argtypes = [ctypes.c_void_p]; k32.CloseHandle(h); out.append(n)
    return out


def record(seconds=0, wait_fn=None):
    """Lanza una captura por cada hub y devuelve las rutas de los .pcap. Se detiene tras `seconds` o cuando wait_fn() vuelve."""
    exe = usbpcap_exe()
    if not exe: raise SystemExit("USBPcap no esta instalado (https://desowin.org/usbpcap/). Instalalo y repite.")
    hubs = usbpcap_hubs()
    if not hubs: raise SystemExit("USBPcap esta instalado pero no hay ningun concentrador USB filtrado. Reinicia el equipo (hace falta tras instalar USBPcap) y repite.")
    if not is_admin(): raise SystemExit("La captura USB exige permisos de administrador. Abre PowerShell como administrador (clic derecho > Ejecutar como administrador) y repite.")
    os.makedirs(OUT, exist_ok=True)
    procs = []
    for n in hubs:
        f = os.path.join(OUT, "_raw_hub%d.pcap" % n)
        procs.append((f, subprocess.Popen([exe, "-d", r"\\.\USBPcap%d" % n, "-o", f, "-A", "--inject-descriptors", "-s", "256"],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)))
    time.sleep(1.0)
    try:
        if seconds: time.sleep(seconds)
        elif wait_fn: wait_fn()
    finally:
        for f, p in procs:
            try: p.terminate()
            except Exception: pass
        time.sleep(0.8)
    return [f for f, _ in procs if os.path.exists(f)]


# ============================================================================ analisis de capturas
def read_pcap(path):
    """Genera paquetes USBPcap (linktype 249) en streaming."""
    with open(path, "rb") as f:
        gh = f.read(24)
        if len(gh) < 24: return
        link = struct.unpack("<I", gh[20:24])[0]
        if link != 249: raise ValueError("%s no es una captura USBPcap" % path)
        while True:
            ph = f.read(16)
            if len(ph) < 16: return
            ts_s, ts_us, incl, orig = struct.unpack("<IIII", ph)
            pk = f.read(incl)
            if len(pk) < 27: continue
            hlen, irp, status, func, info, bus, dev, ep, xfer, dlen = struct.unpack("<HQIHBHHBBI", pk[:27])
            yield dict(t=ts_s + ts_us / 1e6, bus=bus, dev=dev, ep=ep, xfer=xfer, from_dev=bool(info & 1), payload=pk[hlen:], hdr=pk[:hlen])


def analyze(pcaps, only_vidpid=None):
    """Devuelve {(vid,pid) | ('?', addr): {'out': [(t, kind, bm, req, wvalue, windex, data)], ...}}. Solo conserva lo que el PC envia."""
    devs = {}; addr_id = {}; pending = {}; t0 = None; ignored = 0
    for path in pcaps:
        hub = os.path.basename(path)
        for p in read_pcap(path):
            if t0 is None: t0 = p["t"]
            key = (hub, p["dev"]); d = p["payload"]
            if p["from_dev"]:
                # solo se mira para identificar el dispositivo (descriptor de 18 bytes); el resto se descarta sin guardarlo
                if p["xfer"] == 2 and len(d) == 18 and d[0] == 0x12 and d[1] == 1:
                    addr_id[key] = (struct.unpack("<H", d[8:10])[0], struct.unpack("<H", d[10:12])[0])
                continue
            if p["xfer"] == 2:
                if key in pending:                                       # datos de un SET_REPORT cuyo setup llego aparte
                    bm, req, wv, wi, wl = pending.pop(key)
                    if len(d) >= wl: devs.setdefault(key, []).append((p["t"] - t0, "ctrl", bm, req, wv, wi, bytes(d[:wl]))); continue
                if len(d) < 8: continue
                bm, req, wv, wi, wl = struct.unpack("<BBHHH", d[:8])
                if bm != 0x21 or req != 9: continue                      # solo SET_REPORT de clase
                if wl == 0: continue
                if len(d) >= 8 + wl: devs.setdefault(key, []).append((p["t"] - t0, "ctrl", bm, req, wv, wi, bytes(d[8:8 + wl])))
                else: pending[key] = (bm, req, wv, wi, wl)
            elif p["xfer"] == 1 and not (p["ep"] & 0x80) and len(d) >= 4:          # interrupcion OUT (los bulk son de almacenamiento, se ignoran)
                devs.setdefault(key, []).append((p["t"] - t0, "int", 0, 0, 0, p["ep"], bytes(d)))
    # agrupar por VID:PID
    by_id = collections.OrderedDict()
    for key, rows in devs.items():
        vp = addr_id.get(key, ("?", key[1]))
        by_id.setdefault(vp, []).extend(r for r in rows if len(r[6]) >= 4)       # descarta informes de 1-3 bytes (LEDs de bloq mayus, etc.)
    if only_vidpid: by_id = collections.OrderedDict((k, v) for k, v in by_id.items() if k in only_vidpid)
    return by_id


def guess_protocol(rows):
    n = len(rows)
    if n == 0: return None
    cc = sum(1 for r in rows if len(r[6]) == 64 and r[6][0] == 0xCC)
    fx = sum(1 for r in rows if len(r[6]) in (33, 34, 32) and r[6][0] == 0x03 and 0x20 <= r[6][1] <= 0x2F)
    if cc > n * 0.5: return "darfon_cc8c"
    if fx > n * 0.5: return "alienfx_v4"
    return None


def families(rows):
    fam = collections.OrderedDict()
    for t, kind, bm, req, wv, wi, data in rows:
        k = (kind, wv, wi, len(data), data[:2].hex())
        e = fam.setdefault(k, {"count": 0, "example": data.hex(), "t0": t}); e["count"] += 1
    return fam


def darfon_draft(rows, cols):
    """Perfil borrador para el protocolo CC 8C: secuencia de aplicacion (ultima rafaga 05..13) y LEDs activos."""
    ds = [d for t, kind, bm, req, wv, wi, d in rows if kind == "ctrl" and len(d) == 64 and d[0] == 0xCC and d[1] in (0x8B, 0x8C)]   # sin las consultas de estado intercaladas
    cands = []                                           # candidatos: 05,06,07,... hasta el primer 13 (+ un CC 8B opcional)
    for i in range(len(ds) - 2):
        if ds[i][1:3] == bytes([0x8C, 5]) and ds[i + 1][1:3] == bytes([0x8C, 6]) and ds[i + 2][1:3] == bytes([0x8C, 7]):
            j = next((k for k in range(i, min(len(ds), i + 40)) if ds[k][1:3] == bytes([0x8C, 0x13])), None)
            if j is None: continue
            seq = ds[i:j + 1] + ([ds[j + 1]] if j + 1 < len(ds) and ds[j + 1][1] == 0x8B else [])
            cands.append(seq)
    if not cands: return None

    def nleds(seq):
        n = 0
        for d in seq:
            if d[1] == 0x8C and d[2] in (5, 6, 7): n += sum(1 for v in d[4:4 + {5: 60, 6: 60, 7: 20}[d[2]]] if v)
        return n
    seq = max(reversed(cands), key=nleds)               # la que activa mas LEDs; a igualdad, la mas reciente
    # LEDs: las paginas de tabla (CC 8C 02) listan [id, R, G, B] por LED; el LED es id-1
    leds = sorted({d[4 + i] - 1 for d in seq if d[1] == 0x8C and d[2] == 2 for i in range(0, 60, 4) if d[4 + i]})
    return [d.hex() for d in seq], leds


def alienfx_draft(rows):
    leds = sorted({r[6][5] for r in rows if len(r[6]) > 5 and r[6][0] == 3 and r[6][1] == 0x23})
    anims = sorted({r[6][5] for r in rows if len(r[6]) > 5 and r[6][0] == 3 and r[6][1] == 0x22 and r[6][3] in (1, 2, 4)})
    return leds, anims


def build_report(by_id, cols):
    """Devuelve (texto, json, perfiles_borrador)."""
    lines = ["INFORME DE CAPTURA — Lumivex", "Fecha: " + time.strftime("%Y-%m-%d %H:%M"), ""]
    jr = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "dispositivos": []}; drafts = {}
    colinfo = collections.defaultdict(list)
    for c in cols: colinfo[(c["vid"], c["pid"])].append(c)
    if not by_id: lines.append("No se capturo ningun envio del PC a dispositivos USB. ¿Cambiaste colores en la app del fabricante durante la captura?")
    for (v, p), rows in by_id.items():
        vid = "%04X" % v if v != "?" else "????"; pid = "%04X" % p if v != "?" else "dir%s" % p
        proto = guess_protocol(rows); fam = families(rows)
        cs = colinfo.get((v, p), [])
        nm = cs[0]["name"] if cs else ""
        lines += ["== %s:%s  %s ==" % (vid, pid, nm), "envios del PC al dispositivo: %d   protocolo probable: %s" % (len(rows), proto or "DESCONOCIDO")]
        lines.append("familias de mensajes (tipo, wValue, wIndex/endpoint, longitud, 2 primeros bytes -> cuantos):")
        for (kind, wv, wi, ln, h2), e in list(fam.items())[:40]:
            lines.append("   %-5s val=%04X idx=%04X len=%-3d %-5s x%-5d ej: %s" % (kind, wv, wi, ln, h2, e["count"], e["example"][:48]))
        entry = {"vid": vid, "pid": pid, "nombre": nm, "protocolo": proto, "envios": len(rows),
                 "familias": [{"tipo": k[0], "wValue": k[1], "wIndex": k[2], "len": k[3], "inicio": k[4], "veces": e["count"], "ejemplo": e["example"]} for k, e in fam.items()],
                 "colecciones": [{"usage_page": c["usage_page"], "usage": c["usage"], "in": c["in_len"], "out": c["out_len"], "feat": c["feat_len"]} for c in cs if c["vendor"]]}
        if proto == "darfon_cc8c":
            dr = darfon_draft(rows, cols)
            if dr:
                seq, leds = dr; entry["borrador"] = {"apply_seq_paginas": len(seq), "leds": len(leds)}
                lines.append("-> secuencia de aplicacion encontrada: %d paginas; LEDs activos: %d" % (len(seq), len(leds)))
                vc = next((c for c in cs if c["vendor"] and c["feat_len"] == 64), None)
                kb = {"protocol": "darfon_cc8c", "vid": vid, "pid": pid,
                      "usage_page": "%04X" % (vc["usage_page"] if vc else 0xFF89), "usage": "%02X" % (vc["usage"] if vc else 0xCC), "feature_len": 64,
                      "leds": leds, "apply_seq": seq, "layout": "PENDIENTE: mapa de teclas (posiciones) por rellenar; ver devices/alienware_m16_r2.json como ejemplo"}
                drafts[(vid, pid)] = {"keyboard": kb}
            else:
                lines.append("-> no se encontro una secuencia de aplicacion completa (05 .. 13). Pulsa 'aplicar' en la app del fabricante durante la captura.")
        elif proto == "alienfx_v4":
            leds, anims = alienfx_draft(rows)
            entry["borrador"] = {"leds_vistos": leds, "animaciones_energia": anims}
            lines.append("-> LEDs vistos: %s   animaciones de energia vistas: %s" % (leds, anims))
            vc = next((c for c in cs if c["vendor"]), None)
            drafts[(vid, pid)] = {"zones": {"protocol": "alienfx_v4", "vid": vid, "pid": pid,
                                            "usage_page": "%04X" % (vc["usage_page"] if vc else 0xFF00),
                                            "leds_vistos": leds, "leds": "PENDIENTE: nombra cada LED con 'identify-zones'", "power_anims": anims}}
        jr["dispositivos"].append(entry); lines.append("")
    return "\n".join(lines), jr, drafts


def save_report(by_id, cols):
    os.makedirs(OUT, exist_ok=True)
    text, jr, drafts = build_report(by_id, cols)
    open(os.path.join(OUT, "informe.txt"), "w", encoding="utf-8").write(text)
    json.dump(jr, open(os.path.join(OUT, "informe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    files = ["informe.txt", "informe.json"]
    if drafts:
        prof = {"id": "NUEVO_EQUIPO", "name": "NOMBRE DEL EQUIPO", "short": "MODELO", "draft": True, "match": {}}
        for (vid, pid), part in drafts.items():
            if "keyboard" in part: prof["keyboard"] = part["keyboard"]; prof["match"]["keyboard"] = {"vid": vid, "pid": pid}
            if "zones" in part: prof["zones"] = part["zones"]; prof["match"]["zones"] = {"vid": vid, "pid": pid}
        json.dump(prof, open(os.path.join(OUT, "perfil.draft.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        files.append("perfil.draft.json")
    print(text); print("Archivos en %s: %s" % (OUT, ", ".join(files)))
    return files


# ============================================================================ identificar LEDs de zonas
def identify_zones(vidpid):
    """Enciende cada LED visto (blanco) para que el usuario diga que zona es. Solo protocolo alienfx_v4."""
    import fxhid
    v, p = [int(x, 16) for x in vidpid.split(":")]
    path = os.path.join(OUT, "informe.json")
    rep = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"dispositivos": []}
    seen = []
    for d in rep["dispositivos"]:
        if d["vid"] == "%04X" % v and d["pid"] == "%04X" % p: seen = d.get("borrador", {}).get("leds_vistos", [])
    if not seen: raise SystemExit("No hay LEDs en el informe para %s. Ejecuta 'record' primero." % vidpid)
    fx = fxhid.Fx({"vid": "%04X" % v, "pid": "%04X" % p, "usage_page": "FF00"})
    names = {}
    for led in seen:
        fx.set_leds({l: ((255, 255, 255) if l == led else (0, 0, 0)) for l in seen})
        a = input("LED %d encendido en blanco. ¿Que zona es? (touchpad / logo_tapa / logo_teclado / otro / nada): " % led).strip().lower()
        names[led] = a
    fx.set_leds({l: (0, 0, 0) for l in seen}); fx.close()
    json.dump(names, open(os.path.join(OUT, "zonas_identificadas.json"), "w"), indent=1)
    print("Guardado en capture/zonas_identificadas.json:", names)


# ============================================================================ instalar un perfil terminado
def install_profile(path=None):
    """Valida un perfil (capture/perfil.draft.json por defecto) y lo copia a devices/<id>.json para que el programa lo use."""
    import shutil
    path = path or os.path.join(OUT, "perfil.draft.json")
    d = json.load(open(path, encoding="utf-8"))
    errs = []
    if not re.fullmatch(r"[a-z0-9_]+", str(d.get("id", ""))) or d.get("id") == "nuevo_equipo": errs.append("'id' debe ser un nombre en minusculas/numeros/guion bajo, p. ej. alienware_x16_r1")
    if not d.get("name") or d["name"] == "NOMBRE DEL EQUIPO": errs.append("falta 'name' (nombre del modelo)")
    kb = d.get("keyboard") or {}
    lay = kb.get("layout")
    if not isinstance(lay, dict) or not lay.get("keys"): errs.append("el teclado no tiene mapa de teclas ('layout'): ejecuta  python capture.py map-keys")
    need = ("vid", "pid", "usage_page", "layout") if kb.get("protocol") == "alienfx_v4" else ("vid", "pid", "usage_page", "usage", "feature_len", "leds", "apply_seq")
    for k in need:
        if k not in kb: errs.append("falta keyboard.%s" % k)
    z = d.get("zones")
    if z and (not isinstance(z.get("leds"), dict) or not z["leds"]): errs.append("zones.leds sin nombrar: ejecuta  python capture.py identify-zones <vid:pid>, o quita el bloque 'zones'")
    if errs:
        print("El perfil aun no esta listo:"); [print("  -", e) for e in errs]; return False
    d.pop("draft", None)
    import devices
    os.makedirs(devices.USER_DEV_DIR, exist_ok=True)
    dst = os.path.join(devices.USER_DEV_DIR, d["id"] + ".json")
    if os.path.exists(dst): shutil.copy(dst, dst + ".bak")
    json.dump(d, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Perfil instalado en %s. Reinicia Lumivex para que lo detecte." % dst)
    return True


# ============================================================================ asistente
def guided():
    print("=== Lumivex · asistente para equipos nuevos ===\n")
    cols = scan(); seen = print_scan(cols)
    if not any(any(c["vendor"] for c in cs) for cs in seen.values()):
        print("\nNo hay dispositivos con pagina de uso propia del fabricante: este equipo probablemente no se puede controlar por HID."); return
    if not is_admin(): print("\n⚠ No eres administrador: la captura USB probablemente falle. Abre PowerShell como administrador.");
    print("\nPaso 1: abre la aplicacion del fabricante (p. ej. Alienware Command Center).\n"
          "Paso 2: pulsa ENTER aqui, y durante la captura cambia varias veces: color del teclado, brillo, efectos, touchpad y logos, y pulsa 'aplicar'/'guardar'.\n"
          "Paso 3: cuando termines, vuelve a esta ventana y pulsa ENTER.\n"
          "(Solo se guardara lo que el PC envia a los dispositivos de iluminacion; nunca lo que escribes.)")
    input("\nENTER para empezar la captura... ")
    pcaps = record(wait_fn=lambda: input("Capturando... cambia los colores y pulsa ENTER aqui cuando termines. "))
    print("Analizando...")
    vendor_ids = {k for k, cs in seen.items() if any(c["vendor"] for c in cs)}
    try: by_id = analyze(pcaps, only_vidpid=vendor_ids | {("?", d) for d in range(0, 128)})
    finally:
        for f in pcaps:
            try: os.remove(f)
            except Exception: pass
    files = save_report(by_id, cols)
    if "perfil.draft.json" in files and "keyboard" in json.load(open(os.path.join(OUT, "perfil.draft.json"), encoding="utf-8")):
        if input("\n¿Quieres mapear ahora las teclas del teclado (enciende cada LED y tu pulsas la tecla)? [s/N] ").strip().lower() in ("s", "si", "sí", "y"):
            import keymap; keymap.run()
        print("\nPara terminar: abre capture/perfil.draft.json, rellena 'id' y 'name' y ejecuta  python capture.py install-profile")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: guided()
    elif a[0] == "scan": print_scan(scan())
    elif a[0] == "record":
        secs = int(a[1]) if len(a) > 1 else 0
        cols = scan(); seen = print_scan(cols)
        vids = {k for k, cs in seen.items() if any(c["vendor"] for c in cs)}
        pcaps = record(seconds=secs, wait_fn=None if secs else (lambda: input("Capturando... ENTER para terminar. ")))
        try: by_id = analyze(pcaps, only_vidpid=vids | {("?", d) for d in range(0, 128)})
        finally:
            for f in pcaps:
                try: os.remove(f)
                except Exception: pass
        save_report(by_id, cols)
    elif a[0] == "analyze":
        cols = scan(); seen = {}
        by_id = analyze(a[1:]); save_report(by_id, cols)
    elif a[0] == "identify-zones": identify_zones(a[1])
    elif a[0] == "map-keys":
        import keymap; keymap.run(*(a[1:2]), fresh="--fresh" in a)
    elif a[0] == "install-profile": install_profile(a[1] if len(a) > 1 else None)
    else: print(__doc__)

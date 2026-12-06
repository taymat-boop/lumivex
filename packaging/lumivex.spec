# PyInstaller: genera dist/Lumivex/ con Lumivex.exe (ventana + motor, sin consola) y LumivexTools.exe (herramientas, con consola).
# Uso (desde la carpeta del proyecto):  python -m PyInstaller packaging/lumivex.spec --noconfirm --distpath dist --workpath build
import os
ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
ICON = os.path.join(ROOT, "assets", "lumivex.ico")
HIDDEN = ["gui", "engine", "ui_tabs", "ui_kit", "explorer", "keymap", "capture", "devices", "tray", "audio", "core", "core_geo", "core_zones",
          "i18n", "i18n_en", "fxhid", "kbhid", "brand"]
EXCLUDES = ["PIL", "matplotlib", "scipy", "pandas", "pytest", "IPython", "setuptools", "pkg_resources", "numpy.tests", "unittest.mock"]
DATAS = [(os.path.join(ROOT, "assets"), "assets"), (os.path.join(ROOT, "devices"), "devices")]
for f in ("start.ps1", "stop.ps1", "reparar_controlador.ps1", "diagnostico.ps1", "desinstalar.ps1", "_lumivex.ps1", "LICENSE", "README.md"):
    DATAS.append((os.path.join(ROOT, f), "."))

def analysis(script):
    return Analysis([os.path.join(ROOT, script)], pathex=[ROOT], datas=DATAS, hiddenimports=HIDDEN, excludes=EXCLUDES, noarchive=False)

a_main = analysis("launcher.py")
a_tools = analysis("tools_launcher.py")
pyz_main = PYZ(a_main.pure); pyz_tools = PYZ(a_tools.pure)
exe_main = EXE(pyz_main, a_main.scripts, [], exclude_binaries=True, name="Lumivex", icon=ICON, console=False, contents_directory=".")
exe_tools = EXE(pyz_tools, a_tools.scripts, [], exclude_binaries=True, name="LumivexTools", icon=ICON, console=True, contents_directory=".")
COLLECT(exe_main, a_main.binaries, a_main.datas, exe_tools, a_tools.binaries, a_tools.datas, name="Lumivex", strip=False, upx=False)

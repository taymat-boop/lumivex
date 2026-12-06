"""Herramientas de consola del programa instalado (LumivexTools.exe):  LumivexTools.exe keymap | capture [argumentos...]"""
import sys, os, runpy

TOOLS = {"keymap": "keymap", "capture": "capture", "devices": "devices"}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path: sys.path.insert(0, here)
    if len(sys.argv) < 2 or sys.argv[1] not in TOOLS:
        print("Uso: LumivexTools.exe <%s> [argumentos]" % "|".join(TOOLS)); input("Pulsa Enter para salir..."); return
    name = TOOLS[sys.argv[1]]; sys.argv = [name + ".py"] + sys.argv[2:]
    runpy.run_module(name, run_name="__main__")


if __name__ == "__main__":
    main()

"""Punto de entrada del programa instalado (Lumivex.exe).
  Lumivex.exe                 -> ventana de configuracion
  Lumivex.exe --engine [--delay N]  -> motor en segundo plano (luces + icono de bandeja)"""
import sys, os, runpy


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path: sys.path.insert(0, here)
    if "--engine" in sys.argv:
        runpy.run_module("engine", run_name="__main__")
    else:
        import gui
        gui.run()


if __name__ == "__main__":
    main()

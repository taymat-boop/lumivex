# Contribuir a Lumivex / Contributing

¡Gracias por ayudar! / Thanks for helping!

## Lo que más ayuda / What helps most

1. **Probar en tu modelo y contarlo.** Abre una incidencia «Informe de compatibilidad» con EQUIPO → COPIAR INFORME.
   Try it on your model and report back.
2. **Perfiles de equipo** (`devices/*.json`): crea el tuyo con EQUIPO → EXPLORAR LUCES y compártelo con EXPORTAR PERFIL.
   Device profiles: build yours with DEVICE → EXPLORE LIGHTS and share it via EXPORT PROFILE.
3. **Traducciones.** El texto fuente está en español; las traducciones están en `i18n_en.py` (diccionario `EN`). Para añadir un idioma, copia ese fichero, traduce y añade el idioma en `i18n.py`.
   Source strings are Spanish; translations live in `i18n_en.py`.
4. **Errores y mejoras** con código.

## Reglas / Rules

* **Nada de material de terceros:** no subas capturas USB, volcados, binarios ni ficheros del software del fabricante. Los perfiles de equipo deben contener solo datos que hayas obtenido de tu propio equipo.
  No third-party material: no USB captures, dumps, binaries or files from the manufacturer's software.
* **No uses marcas ni logos de Dell/Alienware.**
* **No subas datos personales:** `config.json`, `engine.log` y `repair_last.txt` están en `.gitignore`; no los fuerces.
* Prudencia con el hardware: no escribas al controlador a alta frecuencia ni dejes secuencias abiertas; un controlador bloqueado puede exigir reiniciar el PC.

## Estilo del código / Code style

* Python 3.10+, sin dependencias nuevas salvo que haga falta (hoy solo `numpy`).
* Toda medida en píxeles de la interfaz pasa por `sc()` (escala de pantalla); los textos en puntos (≥ 9).
* Todo texto visible: envuélvelo con `tr()` y añade su traducción a `i18n_en.py`.
* Los ficheros se guardan en UTF-8.

## Probar tus cambios / Testing

```powershell
python -m unittest discover -s tests
```

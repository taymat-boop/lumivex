# Lumivex

**ES** · Control de iluminación para portátiles Alienware, sin Alienware Command Center. Efectos, reacción al teclear, música, touchpad y logos.
**EN** · Lighting control for Alienware laptops, no Alienware Command Center needed. Effects, typing reactions, music, touchpad and logos.

![Lumivex](docs/screenshots/home.png)

> Lumivex es un programa independiente. No está afiliado, patrocinado ni respaldado por Dell ni Alienware. «Alienware» es marca de sus propietarios y se menciona solo para indicar compatibilidad.
> Lumivex is an independent program, not affiliated with, sponsored by or endorsed by Dell or Alienware. "Alienware" is a trademark of its owners, mentioned only to indicate compatibility.

| | |
|---|---|
| ![Effects](docs/screenshots/effects.png) | ![Audio](docs/screenshots/audio.png) |
| ![Zones](docs/screenshots/zones.png) | ![Keys](docs/screenshots/keys.png) |

## Características / Features

* 30 efectos (movimiento, calmados, naturaleza, audio), paletas, velocidad y dirección · 30 effects, palettes, speed and direction.
* Ondas y brillo al pulsar teclas, vista previa en vivo · ripples and glow when typing, live preview.
* Reacción a la música del equipo (captura de la salida de audio, nada se guarda) · reacts to whatever your PC plays (nothing is recorded).
* Touchpad y logos con 18 modos, teclas fijas y pintura por tecla · touchpad and logo modes, fixed keys and per-key painting.
* Perfiles, perfil automático por programa o juego, atajos globales, apagado por inactividad · profiles, per-app profiles, global hotkeys, idle off.
* Icono en la bandeja de Windows mientras el motor está activo · tray icon while the engine runs.
* Interfaz en español e inglés (automática según Windows) · Spanish and English UI.

## Instalación / Install

### Opción 1 · Instalador (recomendado) / Option 1 · Installer (recommended)

Descarga `Lumivex-Setup-<versión>.exe` desde **Releases** y ejecútalo. No necesita Python ni permisos de administrador; instala solo para tu usuario y puedes elegir si arranca con Windows. Tu configuración se guarda aparte, en `%LOCALAPPDATA%\Lumivex`, así que actualizar o reinstalar no la borra.
Download `Lumivex-Setup-<version>.exe` from **Releases** and run it. No Python and no administrator rights needed; it installs for your user only. Your settings live in `%LOCALAPPDATA%\Lumivex`, so updating or reinstalling keeps them.

También hay un **ZIP portátil** (`Lumivex-<versión>-portable.zip`): descomprime y ejecuta `Lumivex.exe`. Cada release incluye `SHA256SUMS.txt` para comprobar la descarga.
There is also a **portable ZIP**: unzip and run `Lumivex.exe`. Every release ships `SHA256SUMS.txt` to verify the download.

> El instalador no está firmado digitalmente: Windows SmartScreen puede mostrar «Windows protegió su PC» (pulsa *Más información → Ejecutar de todas formas*) y algún antivirus puede dar una falsa alarma con programas empaquetados con PyInstaller. Si prefieres no fiarte del binario, instálalo desde el código (opción 2) y revisa todo el código fuente.
> The installer is not code-signed: SmartScreen may warn, and some antivirus tools flag PyInstaller-packed programs. If you prefer, install from source (option 2).

### Opción 2 · Desde el código / Option 2 · From source

Requisitos / Requirements: **Windows 10/11** y **Python 3.10 o superior** ([python.org](https://www.python.org/downloads/) o `winget install Python.Python.3.12`).

```powershell
git clone <este-repositorio>
cd <carpeta>
powershell -ExecutionPolicy Bypass -File instalar.ps1            # añade -Autostart para que arranque con Windows
```

`instalar.ps1` comprueba Python, instala `numpy` (única dependencia, solo para el audio), crea los accesos del Escritorio y del menú Inicio y arranca el motor. No pide permisos de administrador.
It checks Python, installs `numpy` (the only dependency, audio only), creates Desktop and Start Menu shortcuts and starts the engine. No administrator rights needed.

Manual: `pip install -r requirements.txt` y luego `pythonw gui.py` / then `pythonw gui.py`.

**Compilar tu propio instalador / Build your own installer:** `powershell -ExecutionPolicy Bypass -File build.ps1` (PyInstaller + [Inno Setup](https://jrsoftware.org/isinfo.php) opcional). Al subir una etiqueta `v*`, el flujo `.github/workflows/release.yml` lo construye y lo publica en Releases / pushing a `v*` tag builds and publishes it via GitHub Actions.

**Desinstalar / Uninstall:** con el instalador, desde *Configuración → Aplicaciones* (pregunta si borrar tu configuración) / with the installer, from *Settings → Apps*. Desde el código / from source: `powershell -ExecutionPolicy Bypass -File desinstalar.ps1` (añade `-RemoveData` para borrar también tu configuración / add `-RemoveData` to delete your settings too). Quita accesos, inicio con Windows y la tarea de reparación; después puedes borrar la carpeta.

## Uso rápido / Quick start

1. Abre **Lumivex** (Escritorio o menú Inicio) / Open **Lumivex**.
2. **INICIO / HOME** → elige un ambiente. Activa «Iniciar con Windows» / pick a mood and enable "Start with Windows".
3. Si tu equipo sale «no reconocido» / if your device shows as "not recognized": **EQUIPO / DEVICE → EXPLORAR LUCES / EXPLORE LIGHTS**.

Idioma / Language: botones **ES · EN** arriba a la derecha (o AJUSTES → Idioma).

El **motor** (`engine.py`) es el que mueve las luces en segundo plano; la **ventana** (`gui.py`) solo lo configura. Puedes cerrar la ventana y las luces siguen. El icono de la bandeja (junto al reloj) permite abrirla, cambiar de perfil, apagar las luces o detener el motor. En Windows 11 puede quedar dentro del «^»: arrástralo a la barra para fijarlo.
The **engine** drives the lights in the background; the **window** only configures it. Closing the window keeps the lights running. On Windows 11 the tray icon may sit under the "^" overflow: drag it to the taskbar to pin it.

## Pestañas / Tabs

| ES | EN | Qué hace / What it does |
|----|----|--------------------------|
| INICIO | HOME | Ambientes con un clic, estado del equipo, motor e inicio con Windows |
| EFECTOS | EFFECTS | 30 efectos, paletas, velocidad, dirección… |
| REACCIÓN | REACTION | Ondas y brillo al pulsar teclas |
| AUDIO | AUDIO | Reacción a la música y escenas (teclado + touchpad + logos) |
| ZONAS | ZONES | Touchpad y logos: 18 modos, incluidos los de música |
| TECLAS | KEYS | Teclas fijas y pintura por tecla |
| AJUSTES | SETTINGS | Idioma, bandeja, atajos globales, apagado por inactividad, perfil por programa/juego |
| EQUIPO | DEVICE | Compatibilidad, Explorador de luces, asistente de teclas, importar/exportar perfiles, informe, reiniciar controlador |

Atajos con el motor en marcha / Hotkeys while the engine runs: `Ctrl+Alt+← →` perfil/profile · `Ctrl+Alt+↑ ↓` brillo/brightness · `Ctrl+Alt+0` apaga o enciende / off or on.

## Compatibilidad / Compatibility

* **Confirmado / Confirmed:** Alienware m16 R2 (teclado por tecla `0D62:D2B1` + controlador AlienFX `187C:0551`).
* **Alienware con controlador AlienFX v4 (`187C:xxxx`):** usa el **Explorador de luces**: enciende cada luz, dices qué es, y se crea tu perfil (teclado por zonas, touchpad, logos). *Experimental: no verificado en otros modelos / not verified on other models.*
* **Otros teclados por tecla / other per-key keyboards:** `python capture.py` y el **Asistente de teclas**.
* **No compatible todavía / not supported yet:** Alienware antiguos (AlienFX v1–v3) y otras marcas / older Alienware and other brands.

Perfiles de equipo: `devices/*.json`. Para compartir uno: EQUIPO → EXPORTAR PERFIL. Para añadir uno: IMPORTAR PERFIL.

**¿Lo has probado en otro modelo? / Tried it on another model?** Abre una incidencia con el resultado de EQUIPO → **COPIAR INFORME** (es un resumen técnico sin datos personales) y, si lo creaste, tu perfil exportado. Cada modelo confirmado amplía la lista para todos.
Open an issue with the output of DEVICE → **COPY REPORT** (a technical summary with no personal data) and, if you made one, your exported profile.

## Seguridad y privacidad / Safety and privacy

* **Úsalo bajo tu responsabilidad / use at your own risk.** Lumivex escribe directamente en los controladores USB de iluminación. Se ha probado en un solo equipo; el software se entrega «tal cual», sin garantía (ver [LICENSE](LICENSE)).
  Lumivex writes directly to the lighting USB controllers. It has been tested on one machine only and comes with no warranty.
* **Sin red, sin telemetría / No network, no telemetry.** El programa no abre conexiones. El audio se analiza en memoria y no se guarda. Tu configuración está en `config.json` (con el instalador, en `%LOCALAPPDATA%\Lumivex`; desde el código, en la carpeta del programa).
* **Teclas pulsadas / keystrokes.** La reacción al teclear lee el estado de las teclas solo para animar la luz; no se registra ni se guarda lo que escribes.
* **Reparación del controlador / controller repair.** Si el controlador de iluminación deja de responder, EQUIPO → REINICIAR CONTROLADOR lo reinicia sin reiniciar el PC. La primera vez Windows pide permiso de administrador **una vez** para crear la tarea programada «Lumivex Reparar controlador», que ejecuta solo `pnputil /restart-device` sobre dispositivos USB del fabricante `187C`. `desinstalar.ps1` la elimina.
* **Diagnóstico (`capture.py`)** es opcional, para equipos nuevos. Solo conserva lo que el PC envía a los dispositivos de iluminación y borra la captura al terminar; el informe queda en `capture/` para que decidas si lo compartes.

## Problemas conocidos / Known issues

* **Touchpad y logos se quedan sin respuesta** (`SetOutputReport fallo` en `engine.log`): el controlador AlienFX puede bloquearse. Prueba EQUIPO → REINICIAR CONTROLADOR; si Windows indica «reinicio pendiente», solo ayuda **Reiniciar** el PC (no «Apagar» con inicio rápido).
  The AlienFX controller can lock up. Try DEVICE → RESTART CONTROLLER; if Windows says a restart is pending, only a real **Restart** (not Shut down with fast startup) fixes it.
* Cierra Alienware Command Center si lo tienes: dos programas escribiendo a la vez se pisan / close Alienware Command Center, two programs writing at once conflict.
* Sin firma digital: Windows SmartScreen puede avisar de «editor desconocido» al ejecutar scripts descargados / unsigned: SmartScreen may warn about downloaded scripts.

## Archivos / Files

`gui.py` ventana · `ui_tabs.py`, `ui_kit.py` interfaz · `engine.py` motor en segundo plano · `tray.py` icono de bandeja · `core*.py` efectos y perfiles · `devices/` perfiles de equipo · `explorer.py` Explorador de luces · `capture.py`, `keymap.py` herramientas de diagnóstico · `i18n*.py` traducciones · `assets/` logo (generado por `make_logo.py`) · `launcher.py`, `tools_launcher.py` puntos de entrada del programa empaquetado · `packaging/` (PyInstaller e Inno Setup), `build.ps1` · `instalar.ps1`, `desinstalar.ps1`, `start.ps1`, `stop.ps1`, `reparar_controlador.ps1` scripts.

## Contribuir / Contributing

Ver [CONTRIBUTING.md](CONTRIBUTING.md). Las traducciones y los perfiles de nuevos equipos son la ayuda más valiosa / translations and new device profiles are the most valuable help.

## Apoyar el proyecto / Support

Lumivex es gratuito y de código abierto. Si te resulta útil y quieres apoyar su desarrollo, puedes hacerlo con una donación: **[paypal.me/Taymat882](https://paypal.me/Taymat882)** (también en el botón **Sponsor** del repositorio). Una estrella o un informe de compatibilidad ayudan igual de mucho.
Lumivex is free and open source. If it is useful to you, you can support development with a donation: **[paypal.me/Taymat882](https://paypal.me/Taymat882)** (also under the repository's **Sponsor** button). A star or a compatibility report helps just as much.

## Licencia / License

[MIT](LICENSE). Logo y nombre «Lumivex» originales; no usan ningún elemento gráfico de Dell ni Alienware / original logo and name, no Dell or Alienware assets.

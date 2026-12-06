"""Idiomas (español / inglés). El texto fuente está en español; tr() devuelve la traduccion al idioma activo.
Idioma elegido en config.json -> settings.language: "auto" (el de Windows), "es" o "en"."""
import ctypes
from i18n_en import EN

_lang = "es"
LANGS = {"es": "Español", "en": "English"}


def system_lang():
    try:
        return "es" if (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 0x0A else "en"
    except Exception:
        return "en"


def resolve(setting):
    return setting if setting in LANGS else system_lang()


def set_lang(setting):
    """Acepta 'auto' | 'es' | 'en' y devuelve el idioma efectivo."""
    global _lang
    _lang = resolve(setting)
    return _lang


def lang(): return _lang


def tr(s):
    """Traduce un texto fuente (español). Si no hay traduccion, devuelve el original."""
    if _lang == "es" or not isinstance(s, str): return s
    return EN.get(s, s)


def trf(s, *args):
    """tr() + formato con %."""
    return tr(s) % args if args else tr(s)

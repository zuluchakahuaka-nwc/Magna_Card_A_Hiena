"""
Internationalization (i18n) module using gettext.
"""

import gettext
import locale
from pathlib import Path
from typing import Optional, Dict, Callable

_locales_dir: Optional[Path] = None
_current_locale: str = "en"
_translator: Optional[gettext.NullTranslations] = None
_fallback_translator: Optional[gettext.NullTranslations] = None
_supported_languages = {
    "en": "English",
    "ru": "Русский",
    "de": "Deutsch",
    "fr": "Français",
    "es": "Español",
    "zh": "简体中文",
    "ja": "日本語",
    "pt": "Português",
    "it": "Italiano",
    "ko": "한국어",
}
_callbacks: list = []


def setup_i18n(
    locales_dir: Optional[Path] = None, language: Optional[str] = None
) -> None:
    """
    Initialize internationalization.

    Args:
        locales_dir: Directory containing locale files
        language: Language code to use (e.g., 'en', 'ru')
    """
    global _locales_dir, _current_locale, _translator, _fallback_translator

    if locales_dir is None:
        _locales_dir = Path(__file__).parent.parent.parent / "locales"
    else:
        _locales_dir = locales_dir

    if language is None:
        try:
            system_locale = locale.getdefaultlocale()[0]
            if system_locale:
                language = system_locale.split("_")[0].lower()
            else:
                language = "en"
        except Exception:
            language = "en"

    if language not in _supported_languages:
        language = "en"

    _fallback_translator = _load_translation("en")

    _current_locale = language
    _translator = _load_translation(language)


def _load_translation(language: str) -> gettext.NullTranslations:
    """Load translation for the specified language."""
    if _locales_dir is None:
        return gettext.NullTranslations()

    try:
        mo_file = _locales_dir / language / "LC_MESSAGES" / "messages.mo"
        if mo_file.exists():
            with open(mo_file, "rb") as f:
                return gettext.GNUTranslations(f)

        po_file = _locales_dir / language / "LC_MESSAGES" / "messages.po"
        if po_file.exists():
            return _load_po_file(po_file, language)

        return gettext.translation(
            "messages", localedir=str(_locales_dir), languages=[language], fallback=True
        )
    except Exception as e:
        return gettext.NullTranslations()


def _load_po_file(po_path: Path, language: str) -> gettext.NullTranslations:
    """Load translation from .po file by converting to .mo format in memory."""
    try:
        import polib

        po = polib.pofile(str(po_path))

        class PoTranslations(gettext.NullTranslations):
            def __init__(self):
                super().__init__()
                self._catalog = {}
                for entry in po:
                    if entry.msgid and entry.msgstr:
                        self._catalog[entry.msgid] = entry.msgstr

            def gettext(self, message):
                return self._catalog.get(message, message)

            def ngettext(self, singular, plural, n):
                if n == 1:
                    return self._catalog.get(singular, singular)
                return self._catalog.get(plural, plural)

        return PoTranslations()
    except ImportError:

        class SimplePoTranslations(gettext.NullTranslations):
            def __init__(self):
                super().__init__()
                self._catalog = {}
                try:
                    with open(po_path, "r", encoding="utf-8") as f:
                        content = f.read()

                    import re

                    msgid_pattern = (
                        r'msgid\s+"((?:[^"\\]|\\.)*)"\s+msgstr\s+"((?:[^"\\]|\\.)*)"'
                    )
                    for match in re.finditer(msgid_pattern, content):
                        msgid = match.group(1).replace("\\n", "\n").replace('\\"', '"')
                        msgstr = match.group(2).replace("\\n", "\n").replace('\\"', '"')
                        if msgid and msgstr:
                            self._catalog[msgid] = msgstr
                except Exception:
                    pass

            def gettext(self, message):
                return self._catalog.get(message, message)

            def ngettext(self, singular, plural, n):
                if n == 1:
                    return self._catalog.get(singular, singular)
                return self._catalog.get(plural, plural)

        return SimplePoTranslations()
    except Exception:
        return gettext.NullTranslations()


def set_language(language: str) -> bool:
    """
    Change the current language.

    Args:
        language: Language code to switch to

    Returns:
        True if language was changed successfully
    """
    global _current_locale, _translator

    if language not in _supported_languages:
        return False

    _current_locale = language
    _translator = _load_translation(language)

    for callback in _callbacks:
        try:
            callback()
        except Exception:
            pass

    return True


def get_current_language() -> str:
    """Get the current language code."""
    return _current_locale


def get_supported_languages() -> Dict[str, str]:
    """Get dictionary of supported language codes and names."""
    return _supported_languages.copy()


def _(message: str) -> str:
    """
    Translate a message.

    Args:
        message: Message to translate

    Returns:
        Translated message or original if no translation found
    """
    global _translator

    if _translator is None:
        setup_i18n()

    result = _translator.gettext(message)

    if result == message and _fallback_translator and _current_locale != "en":
        result = _fallback_translator.gettext(message)

    return result


def n_(singular: str, plural: str, n: int) -> str:
    """
    Translate a message with plural forms.

    Args:
        singular: Singular form of message
        plural: Plural form of message
        n: Number to determine which form to use

    Returns:
        Translated message in appropriate form
    """
    global _translator

    if _translator is None:
        setup_i18n()

    return _translator.ngettext(singular, plural, n)


def register_callback(callback: Callable[[], None]) -> None:
    """Register a callback to be notified of language changes."""
    if callback not in _callbacks:
        _callbacks.append(callback)


def unregister_callback(callback: Callable[[], None]) -> None:
    """Unregister a language change callback."""
    if callback in _callbacks:
        _callbacks.remove(callback)


class LocalizationManager:
    """
    Manager class for handling localization in GUI.
    """

    def __init__(self):
        self._callbacks = []

    def register_callback(self, callback: Callable[[], None]) -> None:
        """Register a callback to be notified of language changes."""
        register_callback(callback)
        if callback not in self._callbacks:
            self._callbacks.append(callback)

    def unregister_callback(self, callback: Callable[[], None]) -> None:
        """Unregister a language change callback."""
        unregister_callback(callback)
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def change_language(self, language: str) -> bool:
        """
        Change language and notify all registered callbacks.

        Args:
            language: New language code

        Returns:
            True if language was changed
        """
        return set_language(language)


_manager: Optional[LocalizationManager] = None


def get_localization_manager() -> LocalizationManager:
    """Get the global localization manager instance."""
    global _manager
    if _manager is None:
        _manager = LocalizationManager()
    return _manager

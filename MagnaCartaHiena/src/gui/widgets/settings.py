"""
Widget for application settings.
"""

from typing import Optional, Callable

import customtkinter as ctk

from src.gui.themes import ThemeColors, get_theme_names
from src.utils.i18n import (
    _,
    get_supported_languages,
    get_current_language,
    set_language,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SettingsWidget(ctk.CTkFrame):
    """
    Widget for application settings.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_theme_change: Optional[Callable[[str], None]] = None,
        on_language_change: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._on_theme_change = on_theme_change
        self._on_language_change = on_language_change
        self._language_names = get_supported_languages()

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Settings"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._settings_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._settings_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._theme_section = ctk.CTkFrame(self._settings_frame, fg_color="transparent")
        self._theme_section.pack(fill="x", padx=20, pady=20)

        self._theme_label = ctk.CTkLabel(
            self._theme_section,
            text=_("Theme"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._theme_label.pack(anchor="w")

        theme_names = get_theme_names()
        self._theme_var = ctk.StringVar(value="dark")

        for name in theme_names:
            rb = ctk.CTkRadioButton(
                self._theme_section,
                text=name.capitalize(),
                variable=self._theme_var,
                value=name,
                text_color=self._theme.text_primary,
                fg_color=self._theme.accent,
                command=lambda n=name: self._on_theme_selected(n),
            )
            rb.pack(anchor="w", pady=2)

        self._language_section = ctk.CTkFrame(
            self._settings_frame, fg_color="transparent"
        )
        self._language_section.pack(fill="x", padx=20, pady=20)

        self._language_label = ctk.CTkLabel(
            self._language_section,
            text=_("Language"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._language_label.pack(anchor="w")

        current_lang = get_current_language()
        self._language_var = ctk.StringVar(
            value=f"{current_lang} - {self._language_names.get(current_lang, '')}"
        )

        language_display_names = [
            f"{code} - {name}" for code, name in self._language_names.items()
        ]

        self._language_menu = ctk.CTkOptionMenu(
            self._language_section,
            values=language_display_names,
            variable=self._language_var,
            command=self._on_language_selected,
            fg_color=self._theme.bg_tertiary,
            button_color=self._theme.accent,
            button_hover_color=self._theme.accent_hover,
            text_color=self._theme.text_primary,
            width=200,
        )
        self._language_menu.pack(anchor="w", pady=5)

        self._about_section = ctk.CTkFrame(self._settings_frame, fg_color="transparent")
        self._about_section.pack(fill="x", padx=20, pady=20)

        self._about_label = ctk.CTkLabel(
            self._about_section,
            text=_("About"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._about_label.pack(anchor="w")

        self._about_text = ctk.CTkLabel(
            self._about_section,
            text=_(
                "Magna Carta Hiena v1.0.0\n\n"
                "A professional tool for diagnosing flash drives and SD cards.\n\n"
                "Features:\n"
                "- Fake flash detection\n"
                "- Speed benchmarking\n"
                "- Error scanning\n"
                "- Repair tools\n"
                "- Multi-language support"
            ),
            text_color=self._theme.text_secondary,
            justify="left",
        )
        self._about_text.pack(anchor="w", pady=5)

    def _on_theme_selected(self, theme_name: str) -> None:
        """Handle theme selection."""
        if self._on_theme_change:
            self._on_theme_change(theme_name)

    def _on_language_selected(self, selected_value: str) -> None:
        """Handle language selection."""
        try:
            language_code = selected_value.split(" - ")[0].strip()

            if set_language(language_code):
                logger.info(f"Language changed to: {language_code}")

                self._refresh_all_text()

                if self._on_language_change:
                    self._on_language_change(language_code)

        except Exception as e:
            logger.error(f"Error changing language: {e}")

    def _refresh_all_text(self) -> None:
        """Refresh all text in settings widget."""
        self._title.configure(text=_("Settings"))
        self._theme_label.configure(text=_("Theme"))
        self._language_label.configure(text=_("Language"))
        self._about_label.configure(text=_("About"))
        self._about_text.configure(
            text=_(
                "Magna Carta Hiena v1.0.0\n\n"
                "A professional tool for diagnosing flash drives and SD cards.\n\n"
                "Features:\n"
                "- Fake flash detection\n"
                "- Speed benchmarking\n"
                "- Error scanning\n"
                "- Repair tools\n"
                "- Multi-language support"
            )
        )

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._settings_frame.configure(fg_color=theme.bg_secondary)
        self._theme_label.configure(text_color=theme.text_primary)
        self._language_label.configure(text_color=theme.text_primary)
        self._language_menu.configure(
            fg_color=theme.bg_tertiary,
            button_color=theme.accent,
            button_hover_color=theme.accent_hover,
            text_color=theme.text_primary,
        )
        self._about_label.configure(text_color=theme.text_primary)
        self._about_text.configure(text_color=theme.text_secondary)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._refresh_all_text()

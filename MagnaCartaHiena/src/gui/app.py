"""
Main application class for Magna Carta Hiena.
"""

import sys
import threading
from pathlib import Path
from typing import Optional, Callable
import queue
import yaml

import customtkinter as ctk

from src.gui.themes import get_theme, ThemeColors
from src.gui.main_window import MainWindow
from src.utils.logger import setup_logging, get_logger
from src.utils.i18n import (
    setup_i18n,
    get_current_language,
    set_language,
    get_supported_languages,
    get_localization_manager,
)
from src.core.disk_scanner import DiskScanner

logger = get_logger(__name__)


class App(ctk.CTk):
    """
    Main application class.
    """

    APP_NAME = "Magna Carta Hiena"
    VERSION = "1.0.0"

    def __init__(self):
        super().__init__()

        self._settings = self._load_settings()
        self._theme = get_theme(self._settings.get("ui", {}).get("theme", "dark"))
        self._message_queue = queue.Queue()
        self._running = True

        self._setup_i18n()
        self._setup_appearance()
        self._setup_window()
        self._create_widgets()
        self._setup_bindings()
        self._start_message_processor()

        logger.info(f"{self.APP_NAME} v{self.VERSION} started")

    def _load_settings(self) -> dict:
        """Load settings from file."""
        config_path = Path(__file__).parent.parent.parent / "config" / "settings.yaml"

        if config_path.exists():
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    return yaml.safe_load(f) or {}
            except Exception as e:
                logger.warning(f"Could not load settings: {e}")

        return {}

    def _setup_i18n(self) -> None:
        """Setup internationalization."""
        locales_dir = Path(__file__).parent.parent.parent / "locales"
        language = self._settings.get("ui", {}).get("language", "en")
        setup_i18n(locales_dir, language)

        get_localization_manager().register_callback(self._on_language_change)

    def _setup_appearance(self) -> None:
        """Setup appearance mode and default color theme."""
        theme_name = self._settings.get("ui", {}).get("theme", "dark")

        if theme_name == "light":
            ctk.set_appearance_mode("light")
        else:
            ctk.set_appearance_mode("dark")

        ctk.set_default_color_theme("blue")

    def _setup_window(self) -> None:
        """Setup main window properties."""
        from src.utils.i18n import _

        self.title(f"{self.APP_NAME} v{self.VERSION}")

        window_size = self._settings.get("ui", {}).get("window_size", [1200, 800])
        self.geometry(f"{window_size[0]}x{window_size[1]}")

        self.minsize(900, 600)

        self._apply_theme_colors()

        try:
            icon_path = (
                Path(__file__).parent.parent.parent / "resources" / "icons" / "icon.ico"
            )
            if icon_path.exists():
                self.iconbitmap(str(icon_path))
        except Exception:
            pass

    def _apply_theme_colors(self) -> None:
        """Apply current theme colors to window."""
        self.configure(fg_color=self._theme.bg_primary)

    def _create_widgets(self) -> None:
        """Create main widgets."""
        self._main_window = MainWindow(self, self._theme)
        self._main_window.pack(fill="both", expand=True, padx=10, pady=10)

    def _setup_bindings(self) -> None:
        """Setup keyboard and event bindings."""
        self.bind("<Control-q>", lambda e: self.quit_app())
        self.bind("<Control-r>", lambda e: self._refresh_disks())
        self.protocol("WM_DELETE_WINDOW", self.quit_app)

    def _start_message_processor(self) -> None:
        """Start the message processing loop."""
        self._process_messages()

    def _process_messages(self) -> None:
        """Process messages from background threads."""
        if not self._running:
            return

        try:
            while True:
                callback, args, kwargs = self._message_queue.get_nowait()
                try:
                    callback(*args, **kwargs)
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
        except queue.Empty:
            pass

        self.after(50, self._process_messages)

    def queue_message(self, callback: Callable, *args, **kwargs) -> None:
        """
        Queue a message to be processed on the main thread.

        Args:
            callback: Function to call
            *args: Arguments for the function
            **kwargs: Keyword arguments for the function
        """
        self._message_queue.put((callback, args, kwargs))

    def run_in_thread(self, target: Callable, *args, **kwargs) -> threading.Thread:
        """
        Run a function in a background thread.

        Args:
            target: Function to run
            *args: Arguments for the function
            **kwargs: Keyword arguments for the function

        Returns:
            Thread object
        """
        thread = threading.Thread(target=target, args=args, kwargs=kwargs, daemon=True)
        thread.start()
        return thread

    def _on_language_change(self) -> None:
        """Handle language change."""
        self._main_window.refresh_ui()

    def _refresh_disks(self) -> None:
        """Refresh disk list."""
        self._main_window.refresh_disks()

    def set_theme(self, theme_name: str) -> None:
        """
        Change the application theme.

        Args:
            theme_name: Name of the theme (dark, light, cyber)
        """
        self._theme = get_theme(theme_name)

        if theme_name == "light":
            ctk.set_appearance_mode("light")
        else:
            ctk.set_appearance_mode("dark")

        self._apply_theme_colors()
        self._main_window.set_theme(self._theme)

    def set_language(self, language_code: str) -> None:
        """
        Change the application language.

        Args:
            language_code: Language code (e.g., 'en', 'ru')
        """
        set_language(language_code)

    @property
    def theme(self) -> ThemeColors:
        """Get current theme colors."""
        return self._theme

    def quit_app(self) -> None:
        """Quit the application."""
        self._running = False
        logger.info("Application shutting down")
        self.destroy()

    def run(self) -> None:
        """Run the application main loop."""
        self.mainloop()


def create_app() -> App:
    """
    Create and configure the application.

    Returns:
        Configured App instance
    """
    base_path = Path(__file__).parent.parent.parent

    setup_logging(
        config_path=base_path / "config" / "logging.yaml", log_dir=base_path / "logs"
    )

    return App()

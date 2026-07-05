"""
Theme definitions for the application.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass
class ThemeColors:
    """Color scheme for a theme."""

    bg_primary: str
    bg_secondary: str
    bg_tertiary: str
    text_primary: str
    text_secondary: str
    accent: str
    accent_hover: str
    success: str
    warning: str
    error: str
    border: str
    button: str
    button_hover: str
    button_text: str
    progress_bg: str
    progress_fill: str
    chart_bg: str
    chart_line1: str
    chart_line2: str
    chart_line3: str
    chart_line4: str


DARK_THEME = ThemeColors(
    bg_primary="#1a1a2e",
    bg_secondary="#16213e",
    bg_tertiary="#0f3460",
    text_primary="#eaeaea",
    text_secondary="#a0a0a0",
    accent="#e94560",
    accent_hover="#ff6b6b",
    success="#16a34a",
    warning="#f59e0b",
    error="#dc2626",
    border="#2d2d4a",
    button="#0f3460",
    button_hover="#1a4a7a",
    button_text="#ffffff",
    progress_bg="#2d2d4a",
    progress_fill="#e94560",
    chart_bg="#1a1a2e",
    chart_line1="#e94560",
    chart_line2="#16a34a",
    chart_line3="#3b82f6",
    chart_line4="#f59e0b",
)


LIGHT_THEME = ThemeColors(
    bg_primary="#ffffff",
    bg_secondary="#f5f5f5",
    bg_tertiary="#e0e0e0",
    text_primary="#1a1a2e",
    text_secondary="#666666",
    accent="#e94560",
    accent_hover="#d63251",
    success="#16a34a",
    warning="#f59e0b",
    error="#dc2626",
    border="#d0d0d0",
    button="#e94560",
    button_hover="#d63251",
    button_text="#ffffff",
    progress_bg="#e0e0e0",
    progress_fill="#e94560",
    chart_bg="#ffffff",
    chart_line1="#e94560",
    chart_line2="#16a34a",
    chart_line3="#3b82f6",
    chart_line4="#f59e0b",
)


CYBER_THEME = ThemeColors(
    bg_primary="#0a0a0f",
    bg_secondary="#12121a",
    bg_tertiary="#1a1a25",
    text_primary="#00ff88",
    text_secondary="#00aa55",
    accent="#ff00ff",
    accent_hover="#ff66ff",
    success="#00ff88",
    warning="#ffff00",
    error="#ff0044",
    border="#00ff8833",
    button="#00ff88",
    button_hover="#00aa55",
    button_text="#0a0a0f",
    progress_bg="#1a1a25",
    progress_fill="#00ff88",
    chart_bg="#0a0a0f",
    chart_line1="#ff00ff",
    chart_line2="#00ff88",
    chart_line3="#00aaff",
    chart_line4="#ffff00",
)


THEMES = {"dark": DARK_THEME, "light": LIGHT_THEME, "cyber": CYBER_THEME}


def get_theme(name: str) -> ThemeColors:
    """Get theme by name."""
    return THEMES.get(name, DARK_THEME)


def get_theme_names() -> list:
    """Get list of available theme names."""
    return list(THEMES.keys())

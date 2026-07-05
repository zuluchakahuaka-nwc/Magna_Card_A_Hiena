"""
Widget for displaying list of detected disks.
"""

from typing import Optional, List, Callable

import customtkinter as ctk

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.utils.i18n import _
from src.utils.disk_io import format_bytes


class DiskListWidget(ctk.CTkFrame):
    """
    Widget displaying list of removable disks.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_select: Optional[Callable[[DetailedDiskInfo], None]] = None,
    ):
        super().__init__(master, fg_color=theme.bg_secondary)

        self._theme = theme
        self._on_select = on_select
        self._disks: List[DetailedDiskInfo] = []
        self._selected_index = -1
        self._disk_buttons: List[ctk.CTkFrame] = []

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Detected Drives"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._title.pack(pady=10)

        self._scrollable = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scrollable.pack(fill="both", expand=True, padx=5)

        self._empty_label = ctk.CTkLabel(
            self._scrollable,
            text=_("No drives detected"),
            text_color=self._theme.text_secondary,
        )
        self._empty_label.pack(pady=20)

    def set_disks(self, disks: List[DetailedDiskInfo]) -> None:
        """Set the list of disks to display."""
        self._disks = disks
        self._selected_index = -1
        self._refresh_list()

    def _refresh_list(self) -> None:
        """Refresh the disk list display."""
        for frame in self._disk_buttons:
            frame.destroy()
        self._disk_buttons.clear()

        if not self._disks:
            self._empty_label.pack(pady=20)
            return

        self._empty_label.pack_forget()

        for i, disk in enumerate(self._disks):
            frame = ctk.CTkFrame(
                self._scrollable, fg_color=self._theme.bg_tertiary, corner_radius=8
            )
            frame.pack(fill="x", pady=3, padx=2)

            # Main button area
            if disk.has_errors:
                btn_color = self._theme.warning
                status_text = "⚠ " + _("CRC Error")
            elif disk.is_potential_system:
                btn_color = self._theme.bg_tertiary
                status_text = "⚠ " + _("System?")
            else:
                btn_color = self._theme.bg_tertiary
                status_text = ""

            # Drive letter
            letter_label = ctk.CTkLabel(
                frame,
                text=disk.letter,
                font=ctk.CTkFont(size=18, weight="bold"),
                text_color=self._theme.text_primary,
            )
            letter_label.pack(side="left", padx=10, pady=8)

            # Info frame
            info_frame = ctk.CTkFrame(frame, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True, pady=5)

            # Vendor and model
            vendor_label = ctk.CTkLabel(
                info_frame,
                text=f"{disk.vendor} {disk.model}",
                font=ctk.CTkFont(size=12),
                text_color=self._theme.text_primary,
                anchor="w",
            )
            vendor_label.pack(anchor="w")

            # Size and status
            size_text = format_bytes(disk.total_bytes)
            if status_text:
                size_text += f" | {status_text}"

            size_label = ctk.CTkLabel(
                info_frame,
                text=size_text,
                font=ctk.CTkFont(size=11),
                text_color=self._theme.warning
                if disk.has_errors
                else self._theme.text_secondary,
                anchor="w",
            )
            size_label.pack(anchor="w")

            # Make the whole frame clickable
            def make_click_handler(idx):
                return lambda e=None: self._on_disk_click(idx)

            frame.bind("<Button-1>", make_click_handler(i))
            letter_label.bind("<Button-1>", make_click_handler(i))
            info_frame.bind("<Button-1>", make_click_handler(i))
            vendor_label.bind("<Button-1>", make_click_handler(i))
            size_label.bind("<Button-1>", make_click_handler(i))

            # Store reference
            self._disk_buttons.append(frame)

    def _on_disk_click(self, index: int) -> None:
        """Handle disk button click."""
        self._selected_index = index

        for i, frame in enumerate(self._disk_buttons):
            if i == index:
                frame.configure(fg_color=self._theme.accent)
            else:
                if self._disks[i].has_errors:
                    frame.configure(fg_color=self._theme.warning)
                else:
                    frame.configure(fg_color=self._theme.bg_tertiary)

        if self._on_select and index < len(self._disks):
            self._on_select(self._disks[index])

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self.configure(fg_color=theme.bg_secondary)
        self._title.configure(text_color=theme.text_primary)
        self._empty_label.configure(text_color=theme.text_secondary)

        self._refresh_list()

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Detected Drives"))
        self._empty_label.configure(text=_("No drives detected"))
        self._refresh_list()

"""
Widget for displaying disk information.
"""

from typing import Optional

import customtkinter as ctk

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.controller_info import get_controller_info, ControllerInfo
from src.utils.i18n import _
from src.utils.disk_io import format_bytes


class DiskInfoWidget(ctk.CTkFrame):
    """
    Widget displaying detailed disk information.
    """

    def __init__(self, master, theme: ThemeColors):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._controller: Optional[ControllerInfo] = None

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Disk Information"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._info_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_tertiary)
        self._info_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._labels = {}

        info_items = [
            ("drive_letter", _("Drive Letter")),
            ("volume_name", _("Volume Label")),
            ("file_system", _("File System")),
            ("total_size", _("Total Size")),
            ("used_space", _("Used Space")),
            ("free_space", _("Free Space")),
            ("vendor", _("Vendor")),
            ("model", _("Model")),
            ("serial", _("Serial Number")),
            ("vid_pid", _("USB VID/PID")),
            ("controller", _("Controller")),
            ("flash_type", _("Flash Type")),
            ("speed_class", _("Speed Class")),
            ("disk_type", _("Disk Type")),
        ]

        for i, (key, label_text) in enumerate(info_items):
            row_frame = ctk.CTkFrame(self._info_frame, fg_color="transparent")
            row_frame.pack(fill="x", padx=10, pady=5)

            label = ctk.CTkLabel(
                row_frame,
                text=label_text + ":",
                font=ctk.CTkFont(size=13),
                text_color=self._theme.text_secondary,
                width=150,
                anchor="w",
            )
            label.pack(side="left")

            value = ctk.CTkLabel(
                row_frame,
                text="-",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=self._theme.text_primary,
                anchor="w",
            )
            value.pack(side="left", padx=10)

            self._labels[key] = value

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        """Set the disk to display info for."""
        self._disk = disk
        self._controller = get_controller_info(disk)
        self._update_display()

    def _update_display(self) -> None:
        """Update the display with current disk info."""
        if not self._disk:
            for label in self._labels.values():
                label.configure(text="-")
            return

        self._labels["drive_letter"].configure(text=self._disk.letter)
        self._labels["volume_name"].configure(text=self._disk.volume_name or "-")
        self._labels["file_system"].configure(text=self._disk.file_system)
        self._labels["total_size"].configure(text=self._disk.total_bytes_formatted)
        self._labels["used_space"].configure(text=self._disk.used_bytes_formatted)
        self._labels["free_space"].configure(text=self._disk.free_bytes_formatted)
        self._labels["vendor"].configure(text=self._disk.vendor)
        self._labels["model"].configure(text=self._disk.model)
        self._labels["serial"].configure(text=self._disk.serial_number or "-")

        if self._disk.vid and self._disk.pid:
            vid_pid = f"{self._disk.vid:04X}:{self._disk.pid:04X}"
        else:
            vid_pid = "-"
        self._labels["vid_pid"].configure(text=vid_pid)

        if self._controller:
            self._labels["controller"].configure(text=self._controller.full_name)
            self._labels["flash_type"].configure(text=self._controller.flash_type)
        else:
            self._labels["controller"].configure(text="-")
            self._labels["flash_type"].configure(text="-")

        self._labels["speed_class"].configure(text=self._disk.speed_class)

        disk_type_text = {
            "usb_flash": _("USB Flash Drive"),
            "sd_card": _("SD Card"),
            "unknown": _("Unknown"),
        }.get(self._disk.disk_type.value, _("Unknown"))
        self._labels["disk_type"].configure(text=disk_type_text)

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._info_frame.configure(fg_color=theme.bg_tertiary)

        for label in self._labels.values():
            label.configure(text_color=theme.text_primary)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Disk Information"))

        label_texts = {
            "drive_letter": _("Drive Letter"),
            "volume_name": _("Volume Label"),
            "file_system": _("File System"),
            "total_size": _("Total Size"),
            "used_space": _("Used Space"),
            "free_space": _("Free Space"),
            "vendor": _("Vendor"),
            "model": _("Model"),
            "serial": _("Serial Number"),
            "vid_pid": _("USB VID/PID"),
            "controller": _("Controller"),
            "flash_type": _("Flash Type"),
            "speed_class": _("Speed Class"),
            "disk_type": _("Disk Type"),
        }

        for widget in self._info_frame.winfo_children():
            for child in widget.winfo_children():
                if isinstance(child, ctk.CTkLabel):
                    for key, text in label_texts.items():
                        if child.cget("text").endswith(":"):
                            child.configure(text=text + ":")
                            break

        self._update_display()

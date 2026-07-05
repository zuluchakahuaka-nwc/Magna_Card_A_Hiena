"""
Widget for viewing and exporting reports.
"""

from pathlib import Path
from typing import Optional, Callable, Dict, Any
from datetime import datetime

import customtkinter as ctk
from tkinter import filedialog

from src.gui.themes import ThemeColors
from src.utils.i18n import _
from src.utils.disk_io import format_bytes


class ReportWidget(ctk.CTkFrame):
    """
    Widget for viewing and exporting diagnostic reports.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_export: Optional[Callable[[str, Path], None]] = None,
    ):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._on_export = on_export
        self._data: Optional[Dict[str, Any]] = None

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Report"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._summary_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._summary_frame.pack(fill="x", padx=10, pady=10)

        self._status_label = ctk.CTkLabel(
            self._summary_frame,
            text=_("Run tests to generate a report"),
            font=ctk.CTkFont(size=16),
            text_color=self._theme.text_secondary,
        )
        self._status_label.pack(pady=20)

        self._details_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._details_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._details_title = ctk.CTkLabel(
            self._details_frame,
            text=_("Summary"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._details_title.pack(pady=10)

        self._details_text = ctk.CTkTextbox(
            self._details_frame,
            fg_color=self._theme.bg_tertiary,
            text_color=self._theme.text_primary,
            height=200,
        )
        self._details_text.pack(fill="both", expand=True, padx=10, pady=10)

        self._export_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._export_frame.pack(pady=10)

        self._export_label = ctk.CTkLabel(
            self._export_frame,
            text=_("Export as:"),
            text_color=self._theme.text_secondary,
        )
        self._export_label.pack(side="left", padx=5)

        self._json_btn = ctk.CTkButton(
            self._export_frame,
            text="JSON",
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            width=80,
            command=lambda: self._export("json"),
        )
        self._json_btn.pack(side="left", padx=5)

        self._html_btn = ctk.CTkButton(
            self._export_frame,
            text="HTML",
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            width=80,
            command=lambda: self._export("html"),
        )
        self._html_btn.pack(side="left", padx=5)

        self._pdf_btn = ctk.CTkButton(
            self._export_frame,
            text="PDF",
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            width=80,
            command=lambda: self._export("pdf"),
        )
        self._pdf_btn.pack(side="left", padx=5)

    def set_data(self, data: Dict[str, Any]) -> None:
        """Set report data."""
        self._data = data
        self._update_display()

    def _update_display(self) -> None:
        """Update display with current data."""
        if not self._data:
            self._status_label.configure(text=_("Run tests to generate a report"))
            self._details_text.delete("1.0", "end")
            return

        disk_info = self._data.get("disk_info", {})
        capacity_test = self._data.get("capacity_test", {})
        benchmark = self._data.get("benchmark", {})
        error_scan = self._data.get("error_scan", {})

        if capacity_test.get("is_fake"):
            self._status_label.configure(
                text=_("FAKE DRIVE DETECTED!"), text_color=self._theme.error
            )
        else:
            self._status_label.configure(
                text=_("Drive is genuine"), text_color=self._theme.success
            )

        summary_lines = [
            f"{_('Date')}: {self._data.get('timestamp', '-')}",
            "",
            f"=== {_('Disk Information')} ===",
            f"{_('Drive')}: {disk_info.get('letter', '-')}",
            f"{_('Label')}: {disk_info.get('volume_name', '-')}",
            f"{_('Size')}: {disk_info.get('total_bytes_formatted', '-')}",
            f"{_('Vendor')}: {disk_info.get('vendor', '-')}",
            f"{_('Model')}: {disk_info.get('model', '-')}",
            "",
        ]

        if capacity_test:
            summary_lines.extend(
                [
                    f"=== {_('Capacity Test')} ===",
                    f"{_('Claimed')}: {capacity_test.get('claimed_capacity_formatted', '-')}",
                    f"{_('Real')}: {capacity_test.get('real_capacity_formatted', '-')}",
                    f"{_('Errors')}: {capacity_test.get('errors_found', 0)}",
                    "",
                ]
            )

        if benchmark:
            summary_lines.extend(
                [
                    f"=== {_('Benchmark')} ===",
                    f"{_('Seq Read')}: {benchmark.get('seq_read_mbps', 0):.2f} MB/s",
                    f"{_('Seq Write')}: {benchmark.get('seq_write_mbps', 0):.2f} MB/s",
                    f"{_('Rand Read')}: {benchmark.get('rand_read_mbps', 0):.2f} MB/s",
                    f"{_('Rand Write')}: {benchmark.get('rand_write_mbps', 0):.2f} MB/s",
                    f"{_('Score')}: {benchmark.get('score', 0)}/100",
                    "",
                ]
            )

        if error_scan:
            summary_lines.extend(
                [
                    f"=== {_('Error Scan')} ===",
                    f"{_('Bad Sectors')}: {error_scan.get('bad_sectors', 0)}",
                    "",
                ]
            )

        self._details_text.delete("1.0", "end")
        self._details_text.insert("1.0", "\n".join(summary_lines))

    def _export(self, format_type: str) -> None:
        """Export report."""
        if not self._data:
            return

        extensions = {"json": ".json", "html": ".html", "pdf": ".pdf"}

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"report_{timestamp}{extensions[format_type]}"

        file_path = filedialog.asksaveasfilename(
            defaultextension=extensions[format_type],
            filetypes=[
                (f"{format_type.upper()} files", f"*{extensions[format_type]}"),
                (_("All files"), "*.*"),
            ],
            initialfile=default_name,
        )

        if file_path:
            if self._on_export:
                self._on_export(format_type, Path(file_path))

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._summary_frame.configure(fg_color=theme.bg_secondary)
        self._status_label.configure(text_color=theme.text_secondary)
        self._details_frame.configure(fg_color=theme.bg_secondary)
        self._details_title.configure(text_color=theme.text_primary)
        self._details_text.configure(
            fg_color=theme.bg_tertiary, text_color=theme.text_primary
        )
        self._export_label.configure(text_color=theme.text_secondary)
        self._json_btn.configure(fg_color=theme.button, hover_color=theme.button_hover)
        self._html_btn.configure(fg_color=theme.button, hover_color=theme.button_hover)
        self._pdf_btn.configure(fg_color=theme.button, hover_color=theme.button_hover)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Report"))
        self._status_label.configure(text=_("Run tests to generate a report"))
        self._details_title.configure(text=_("Summary"))
        self._export_label.configure(text=_("Export as:"))
        self._update_display()

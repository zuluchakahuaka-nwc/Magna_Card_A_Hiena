"""
Widget for scanning disk errors.
"""

import threading
from typing import Optional, Callable

import customtkinter as ctk

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.error_scan import ErrorScanner, ErrorScanResult, ScanMode
from src.utils.i18n import _


class ErrorScanWidget(ctk.CTkFrame):
    """
    Widget for scanning disk errors.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_scan_complete: Optional[Callable[[ErrorScanResult], None]] = None,
    ):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._scanner: Optional[ErrorScanner] = None
        self._result: Optional[ErrorScanResult] = None
        self._on_scan_complete = on_scan_complete
        self._scanning = False

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Error Scan"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._description = ctk.CTkLabel(
            self,
            text=_("Scan the drive for bad sectors and read errors."),
            text_color=self._theme.text_secondary,
        )
        self._description.pack(pady=5)

        self._options_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._options_frame.pack(fill="x", padx=10, pady=10)

        self._mode_var = ctk.StringVar(value="read")

        self._read_rb = ctk.CTkRadioButton(
            self._options_frame,
            text=_("Read Test"),
            variable=self._mode_var,
            value="read",
            text_color=self._theme.text_primary,
            fg_color=self._theme.accent,
        )
        self._read_rb.pack(side="left", padx=10, pady=10)

        self._write_read_rb = ctk.CTkRadioButton(
            self._options_frame,
            text=_("Write & Read Test"),
            variable=self._mode_var,
            value="write_read",
            text_color=self._theme.text_primary,
            fg_color=self._theme.accent,
        )
        self._write_read_rb.pack(side="left", padx=10, pady=10)

        self._quick_var = ctk.BooleanVar(value=True)
        self._quick_cb = ctk.CTkCheckBox(
            self._options_frame,
            text=_("Quick Scan"),
            variable=self._quick_var,
            text_color=self._theme.text_primary,
            fg_color=self._theme.accent,
        )
        self._quick_cb.pack(side="left", padx=10, pady=10)

        self._button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._button_frame.pack(pady=10)

        self._start_btn = ctk.CTkButton(
            self._button_frame,
            text=_("Start Scan"),
            fg_color=self._theme.success,
            hover_color="#15803d",
            width=150,
            command=self._start_scan,
        )
        self._start_btn.pack(side="left", padx=5)

        self._stop_btn = ctk.CTkButton(
            self._button_frame,
            text=_("Stop"),
            fg_color=self._theme.error,
            hover_color="#b91c1c",
            width=100,
            state="disabled",
            command=self._stop_scan,
        )
        self._stop_btn.pack(side="left", padx=5)

        self._progress_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._progress_frame.pack(fill="x", padx=10, pady=10)

        self._status_label = ctk.CTkLabel(
            self._progress_frame, text=_("Ready"), text_color=self._theme.text_primary
        )
        self._status_label.pack(pady=5)

        self._progress_bar = ctk.CTkProgressBar(
            self._progress_frame,
            fg_color=self._theme.progress_bg,
            progress_color=self._theme.progress_fill,
            width=400,
        )
        self._progress_bar.pack(pady=5)
        self._progress_bar.set(0)

        self._results_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._results_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._results_title = ctk.CTkLabel(
            self._results_frame,
            text=_("Results"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._results_title.pack(pady=10)

        self._status_result = ctk.CTkLabel(
            self._results_frame, text="", font=ctk.CTkFont(size=18, weight="bold")
        )
        self._status_result.pack(pady=5)

        self._details_label = ctk.CTkLabel(
            self._results_frame, text="", text_color=self._theme.text_secondary
        )
        self._details_label.pack(pady=5)

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        """Set the disk to scan."""
        self._disk = disk
        self._result = None

    def _start_scan(self) -> None:
        """Start scan."""
        if not self._disk:
            return

        self._scanning = True
        self._start_btn.configure(state="disabled")
        self._stop_btn.configure(state="normal")

        mode = (
            ScanMode.READ
            if self._mode_var.get() == "read"
            else ScanMode.WRITE_READ_TEST
        )

        self._scanner = ErrorScanner(self._disk)

        thread = threading.Thread(
            target=self._run_scan,
            kwargs={"mode": mode, "quick_scan": self._quick_var.get()},
            daemon=True,
        )
        thread.start()

    def _run_scan(self, mode: ScanMode, quick_scan: bool) -> None:
        """Run scan in background."""
        try:
            self._result = self._scanner.scan(
                progress_callback=self._on_progress, mode=mode, quick_scan=quick_scan
            )
            self.after(0, self._on_scan_finished)
        except Exception as e:
            self.after(0, lambda: self._on_scan_error(str(e)))

    def _stop_scan(self) -> None:
        """Stop scan."""
        if self._scanner:
            self._scanner.stop()

        self._scanning = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")

    def _on_progress(self, percent: float, message: str, good: int, bad: int) -> None:
        """Handle progress update."""

        def update():
            self._progress_bar.set(percent if percent >= 0 else 0)
            self._status_label.configure(text=f"{message} (Good: {good}, Bad: {bad})")

        self.after(0, update)

    def _on_scan_finished(self) -> None:
        """Handle scan completion."""
        self._scanning = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._progress_bar.set(1.0)
        self._status_label.configure(text=_("Complete"))

        self._update_results()

        if self._on_scan_complete and self._result:
            self._on_scan_complete(self._result)

    def _on_scan_error(self, error: str) -> None:
        """Handle scan error."""
        self._scanning = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._status_label.configure(text=_("Error"))

    def _update_results(self) -> None:
        """Update results display."""
        if not self._result:
            return

        if self._result.bad_sectors > 0:
            self._status_result.configure(
                text=_("Errors Detected"), text_color=self._theme.error
            )
        else:
            self._status_result.configure(
                text=_("No Errors"), text_color=self._theme.success
            )

        details = _(
            "Sectors Scanned: {scanned}\n"
            "Bad Sectors: {bad}\n"
            "Health: {health:.1f}%\n"
            "Duration: {duration:.1f}s"
        ).format(
            scanned=self._result.sectors_scanned,
            bad=self._result.bad_sectors,
            health=self._result.health_percentage,
            duration=self._result.duration_seconds,
        )

        self._details_label.configure(text=details)

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._description.configure(text_color=theme.text_secondary)
        self._options_frame.configure(fg_color=theme.bg_secondary)
        self._read_rb.configure(text_color=theme.text_primary, fg_color=theme.accent)
        self._write_read_rb.configure(
            text_color=theme.text_primary, fg_color=theme.accent
        )
        self._quick_cb.configure(text_color=theme.text_primary, fg_color=theme.accent)
        self._progress_frame.configure(fg_color=theme.bg_secondary)
        self._status_label.configure(text_color=theme.text_primary)
        self._progress_bar.configure(
            fg_color=theme.progress_bg, progress_color=theme.progress_fill
        )
        self._results_frame.configure(fg_color=theme.bg_secondary)
        self._results_title.configure(text_color=theme.text_primary)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Error Scan"))
        self._description.configure(
            text=_("Scan the drive for bad sectors and read errors.")
        )
        self._read_rb.configure(text=_("Read Test"))
        self._write_read_rb.configure(text=_("Write & Read Test"))
        self._quick_cb.configure(text=_("Quick Scan"))
        self._start_btn.configure(text=_("Start Scan"))
        self._stop_btn.configure(text=_("Stop"))
        self._status_label.configure(text=_("Ready"))
        self._results_title.configure(text=_("Results"))
        self._update_results()

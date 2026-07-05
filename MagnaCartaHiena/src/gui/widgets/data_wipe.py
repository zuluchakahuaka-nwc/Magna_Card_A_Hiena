"""
Widget for secure data destruction.
"""

import threading
from pathlib import Path
from typing import Optional, Callable

import customtkinter as ctk
from tkinter import messagebox

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.data_wipe import DataWiper, WipeAlgorithm, WipeResult
from src.utils.i18n import _
from src.utils.disk_io import format_bytes
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DataWipeWidget(ctk.CTkFrame):
    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_complete: Optional[Callable[[WipeResult], None]] = None,
    ):
        super().__init__(master, fg_color=theme.bg_secondary)

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._wiper: Optional[DataWiper] = None
        self._on_complete = on_complete
        self._is_wiping = False

        self._create_widgets()

    def _create_widgets(self) -> None:
        self._title = ctk.CTkLabel(
            self,
            text=_("Data Destruction"),
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._title.pack(pady=10)

        self._warning_frame = ctk.CTkFrame(self, fg_color=self._theme.error)
        self._warning_frame.pack(fill="x", padx=20, pady=10)

        self._warning_icon = ctk.CTkLabel(
            self._warning_frame,
            text="⚠",
            font=ctk.CTkFont(size=24),
            text_color="white",
        )
        self._warning_icon.pack(side="left", padx=10, pady=10)

        self._warning_text = ctk.CTkLabel(
            self._warning_frame,
            text=_(
                "WARNING: ALL DATA WILL BE DESTROYED!\nThis operation cannot be undone!"
            ),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white",
            justify="left",
        )
        self._warning_text.pack(side="left", padx=10, pady=10, fill="x", expand=True)

        self._disk_info_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_tertiary)
        self._disk_info_frame.pack(fill="x", padx=20, pady=10)

        self._disk_label = ctk.CTkLabel(
            self._disk_info_frame,
            text=_("Selected disk: None"),
            font=ctk.CTkFont(size=13),
            text_color=self._theme.text_primary,
        )
        self._disk_label.pack(pady=10, padx=10, anchor="w")

        self._algorithm_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._algorithm_frame.pack(fill="x", padx=20, pady=10)

        self._algorithm_label = ctk.CTkLabel(
            self._algorithm_frame,
            text=_("Wipe algorithm:"),
            font=ctk.CTkFont(size=13),
            text_color=self._theme.text_primary,
        )
        self._algorithm_label.pack(side="left", padx=5)

        self._algorithm_var = ctk.StringVar(value="german_police")
        self._algorithm_menu = ctk.CTkOptionMenu(
            self._algorithm_frame,
            variable=self._algorithm_var,
            values=[
                _("German Police (VSITR) - 4 passes"),
                _("Quick Zero - 1 pass"),
                _("DoD 5220.22-M - 7 passes"),
            ],
            fg_color=self._theme.bg_tertiary,
            button_color=self._theme.accent,
            button_hover_color=self._theme.accent_hover,
        )
        self._algorithm_menu.pack(side="left", padx=5, fill="x", expand=True)

        self._algorithm_desc = ctk.CTkLabel(
            self,
            text=_("German Police: Zeros → Ones → Zeros → Random"),
            font=ctk.CTkFont(size=11),
            text_color=self._theme.text_secondary,
        )
        self._algorithm_desc.pack(pady=5)

        self._progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._progress_frame.pack(fill="x", padx=20, pady=10)

        self._progress_bar = ctk.CTkProgressBar(self._progress_frame)
        self._progress_bar.set(0)
        self._progress_bar.pack(fill="x", pady=5)

        self._progress_label = ctk.CTkLabel(
            self._progress_frame,
            text=_("Ready"),
            font=ctk.CTkFont(size=12),
            text_color=self._theme.text_secondary,
        )
        self._progress_label.pack()

        self._pass_label = ctk.CTkLabel(
            self._progress_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=self._theme.text_secondary,
        )
        self._pass_label.pack()

        self._button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._button_frame.pack(fill="x", padx=20, pady=20)

        self._start_button = ctk.CTkButton(
            self._button_frame,
            text=_("START WIPE"),
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self._theme.error,
            hover_color="#CC0000",
            command=self._start_wipe,
        )
        self._start_button.pack(side="left", padx=5, expand=True, fill="x")

        self._stop_button = ctk.CTkButton(
            self._button_frame,
            text=_("Stop"),
            font=ctk.CTkFont(size=14),
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            command=self._stop_wipe,
            state="disabled",
        )
        self._stop_button.pack(side="left", padx=5, expand=True, fill="x")

        self._result_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_tertiary)
        self._result_frame.pack(fill="x", padx=20, pady=10)

        self._result_label = ctk.CTkLabel(
            self._result_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=self._theme.text_primary,
            justify="left",
        )
        self._result_label.pack(pady=10, padx=10, anchor="w")

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        self._disk = disk
        if disk:
            self._disk_label.configure(
                text=_("Selected disk: {letter} ({size}) - {vendor} {model}").format(
                    letter=disk.letter,
                    size=disk.total_bytes_formatted,
                    vendor=disk.vendor,
                    model=disk.model,
                )
            )
        else:
            self._disk_label.configure(text=_("Selected disk: None"))

    def _start_wipe(self) -> None:
        if not self._disk:
            messagebox.showwarning(_("Warning"), _("Please select a disk first"))
            return

        if self._disk.is_potential_system:
            messagebox.showwarning(
                _("Warning"),
                _("This may be a system disk! Be careful!"),
            )

        confirmed = messagebox.askyesno(
            _("CONFIRM DATA DESTRUCTION"),
            _(
                "ALL DATA ON DRIVE {letter} WILL BE PERMANENTLY DESTROYED!\n\n"
                "This includes:\n"
                "• All files and folders\n"
                "• File system structure\n"
                "• Hidden data\n\n"
                "This operation CANNOT be undone!\n\n"
                "Are you ABSOLUTELY sure?"
            ).format(letter=self._disk.letter),
            icon="warning",
        )

        if not confirmed:
            return

        confirmed2 = messagebox.askyesno(
            _("FINAL WARNING"),
            _(
                "LAST CHANCE!\n\n"
                "Drive {letter} will be completely wiped.\n"
                "ALL DATA WILL BE LOST FOREVER!\n\n"
                "Continue?"
            ).format(letter=self._disk.letter),
            icon="warning",
        )

        if not confirmed2:
            return

        algo_choice = self._algorithm_var.get()
        if "German" in algo_choice or "VSITR" in algo_choice:
            algorithm = WipeAlgorithm.GERMAN_POLICE
        elif "Quick" in algo_choice:
            algorithm = WipeAlgorithm.QUICK_ZERO
        else:
            algorithm = WipeAlgorithm.DOD_5220

        self._is_wiping = True
        self._start_button.configure(state="disabled")
        self._stop_button.configure(state="normal")
        self._progress_bar.set(0)
        self._result_label.configure(text="")

        def run_wipe():
            self._wiper = DataWiper(self._disk)

            def progress_callback(
                progress: float, message: str, pass_num: int, total_passes: int
            ):
                self.after(
                    0,
                    lambda: self._update_progress(
                        progress, message, pass_num, total_passes
                    ),
                )

            result = self._wiper.wipe(algorithm, progress_callback)

            self.after(0, lambda: self._wipe_complete(result))

        thread = threading.Thread(target=run_wipe, daemon=True)
        thread.start()

    def _update_progress(
        self, progress: float, message: str, pass_num: int, total_passes: int
    ) -> None:
        self._progress_bar.set(progress)
        self._progress_label.configure(text=message)
        self._pass_label.configure(
            text=_("Pass {current} of {total}").format(
                current=pass_num, total=total_passes
            )
        )

    def _stop_wipe(self) -> None:
        if self._wiper:
            self._wiper.stop()
            self._progress_label.configure(text=_("Stopping..."))

    def _wipe_complete(self, result: WipeResult) -> None:
        self._is_wiping = False
        self._start_button.configure(state="normal")
        self._stop_button.configure(state="disabled")

        if result.cancelled:
            self._progress_label.configure(text=_("Wipe cancelled"))
            self._result_label.configure(text=_("Data wipe was cancelled by user."))
        elif result.result:
            self._progress_bar.set(1)
            self._progress_label.configure(text=_("Wipe complete!"))
            self._result_label.configure(
                text=_(
                    "Data destruction completed successfully!\n"
                    "Algorithm: {algo}\n"
                    "Bytes wiped: {bytes}\n"
                    "Duration: {duration:.1f} seconds\n"
                    "Average speed: {speed:.1f} MB/s"
                ).format(
                    algo=result.algorithm,
                    bytes=format_bytes(result.bytes_wiped),
                    duration=result.duration_seconds,
                    speed=result.write_speed_mbps,
                )
            )
        else:
            self._progress_label.configure(text=_("Error!"))
            self._result_label.configure(
                text=_("Error: {error}").format(error=result.error_message)
            )

        if self._on_complete:
            self._on_complete(result)

    def set_theme(self, theme: ThemeColors) -> None:
        self._theme = theme
        self.configure(fg_color=theme.bg_secondary)
        self._title.configure(text_color=theme.text_primary)
        self._disk_label.configure(text_color=theme.text_primary)
        self._algorithm_label.configure(text_color=theme.text_primary)
        self._progress_label.configure(text_color=theme.text_secondary)
        self._pass_label.configure(text_color=theme.text_secondary)
        self._result_label.configure(text_color=theme.text_primary)
        self._algorithm_menu.configure(
            fg_color=theme.bg_tertiary,
            button_color=theme.accent,
            button_hover_color=theme.accent_hover,
        )
        self._stop_button.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )

    def refresh_ui(self) -> None:
        self._title.configure(text=_("Data Destruction"))
        self._warning_text.configure(
            text=_(
                "WARNING: ALL DATA WILL BE DESTROYED!\nThis operation cannot be undone!"
            )
        )
        self._algorithm_label.configure(text=_("Wipe algorithm:"))
        self._algorithm_menu.configure(
            values=[
                _("German Police (VSITR) - 4 passes"),
                _("Quick Zero - 1 pass"),
                _("DoD 5220.22-M - 7 passes"),
            ]
        )
        self._algorithm_desc.configure(
            text=_("German Police: Zeros → Ones → Zeros → Random")
        )
        self._start_button.configure(text=_("START WIPE"))
        self._stop_button.configure(text=_("Stop"))

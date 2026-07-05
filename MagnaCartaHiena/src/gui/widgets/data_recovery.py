"""
Widget for data recovery.
"""

import threading
from pathlib import Path
from typing import Optional, Callable, List

import customtkinter as ctk
from tkinter import messagebox, filedialog

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.data_recovery import (
    DataRecovery,
    RecoveryResult,
    RecoveredFile,
    FileType,
)
from src.utils.i18n import _
from src.utils.disk_io import format_bytes
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DataRecoveryWidget(ctk.CTkFrame):
    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_complete: Optional[Callable[[RecoveryResult], None]] = None,
    ):
        super().__init__(master, fg_color=theme.bg_secondary)

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._recovery: Optional[DataRecovery] = None
        self._on_complete = on_complete
        self._is_scanning = False
        self._found_files: List[RecoveredFile] = []
        self._selected_files: List[RecoveredFile] = []

        self._create_widgets()

    def _create_widgets(self) -> None:
        self._title = ctk.CTkLabel(
            self,
            text=_("Data Recovery"),
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._title.pack(pady=10)

        self._disk_info_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_tertiary)
        self._disk_info_frame.pack(fill="x", padx=20, pady=10)

        self._disk_label = ctk.CTkLabel(
            self._disk_info_frame,
            text=_("Selected disk: None"),
            font=ctk.CTkFont(size=13),
            text_color=self._theme.text_primary,
        )
        self._disk_label.pack(pady=10, padx=10, anchor="w")

        self._file_types_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._file_types_frame.pack(fill="x", padx=20, pady=5)

        self._file_types_label = ctk.CTkLabel(
            self._file_types_frame,
            text=_("File types to recover:"),
            font=ctk.CTkFont(size=12),
            text_color=self._theme.text_primary,
        )
        self._file_types_label.pack(anchor="w")

        self._checkboxes_frame = ctk.CTkFrame(
            self._file_types_frame, fg_color="transparent"
        )
        self._checkboxes_frame.pack(fill="x", pady=5)

        self._image_var = ctk.BooleanVar(value=True)
        self._doc_var = ctk.BooleanVar(value=True)
        self._archive_var = ctk.BooleanVar(value=True)
        self._media_var = ctk.BooleanVar(value=True)

        self._image_cb = ctk.CTkCheckBox(
            self._checkboxes_frame,
            text=_("Images (JPG, PNG, GIF)"),
            variable=self._image_var,
            fg_color=self._theme.accent,
        )
        self._image_cb.grid(row=0, column=0, padx=10, pady=2, sticky="w")

        self._doc_cb = ctk.CTkCheckBox(
            self._checkboxes_frame,
            text=_("Documents (PDF, DOC, XLS)"),
            variable=self._doc_var,
            fg_color=self._theme.accent,
        )
        self._doc_cb.grid(row=0, column=1, padx=10, pady=2, sticky="w")

        self._archive_cb = ctk.CTkCheckBox(
            self._checkboxes_frame,
            text=_("Archives (ZIP, RAR, 7Z)"),
            variable=self._archive_var,
            fg_color=self._theme.accent,
        )
        self._archive_cb.grid(row=1, column=0, padx=10, pady=2, sticky="w")

        self._media_cb = ctk.CTkCheckBox(
            self._checkboxes_frame,
            text=_("Media (MP3, MP4, AVI)"),
            variable=self._media_var,
            fg_color=self._theme.accent,
        )
        self._media_cb.grid(row=1, column=1, padx=10, pady=2, sticky="w")

        self._progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._progress_frame.pack(fill="x", padx=20, pady=10)

        self._progress_bar = ctk.CTkProgressBar(self._progress_frame)
        self._progress_bar.set(0)
        self._progress_bar.pack(fill="x", pady=5)

        self._progress_label = ctk.CTkLabel(
            self._progress_frame,
            text=_("Ready to scan"),
            font=ctk.CTkFont(size=12),
            text_color=self._theme.text_secondary,
        )
        self._progress_label.pack()

        self._scan_button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._scan_button_frame.pack(fill="x", padx=20, pady=5)

        self._scan_button = ctk.CTkButton(
            self._scan_button_frame,
            text=_("Scan for deleted files"),
            font=ctk.CTkFont(size=14),
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
            command=self._start_scan,
        )
        self._scan_button.pack(side="left", padx=5, expand=True, fill="x")

        self._stop_scan_button = ctk.CTkButton(
            self._scan_button_frame,
            text=_("Stop"),
            font=ctk.CTkFont(size=14),
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            command=self._stop_scan,
            state="disabled",
        )
        self._stop_scan_button.pack(side="left", padx=5, expand=True, fill="x")

        self._results_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_tertiary)
        self._results_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self._results_label = ctk.CTkLabel(
            self._results_frame,
            text=_("Found files will appear here"),
            font=ctk.CTkFont(size=12),
            text_color=self._theme.text_secondary,
        )
        self._results_label.pack(pady=10)

        self._files_scroll = ctk.CTkScrollableFrame(
            self._results_frame, fg_color="transparent"
        )
        self._files_scroll.pack(fill="both", expand=True, padx=5, pady=5)

        self._recover_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._recover_frame.pack(fill="x", padx=20, pady=10)

        self._recover_button = ctk.CTkButton(
            self._recover_frame,
            text=_("Recover selected files"),
            font=ctk.CTkFont(size=14),
            fg_color=self._theme.success,
            hover_color="#228B22",
            command=self._recover_files,
            state="disabled",
        )
        self._recover_button.pack(side="left", padx=5, expand=True, fill="x")

        self._select_all_button = ctk.CTkButton(
            self._recover_frame,
            text=_("Select all"),
            font=ctk.CTkFont(size=14),
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            command=self._select_all,
            state="disabled",
        )
        self._select_all_button.pack(side="left", padx=5, expand=True, fill="x")

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        self._disk = disk
        if disk:
            self._disk_label.configure(
                text=_("Selected disk: {letter} ({size})").format(
                    letter=disk.letter,
                    size=disk.total_bytes_formatted,
                )
            )
        else:
            self._disk_label.configure(text=_("Selected disk: None"))

    def _get_selected_file_types(self) -> List[FileType]:
        types = []
        if self._image_var.get():
            types.extend([FileType.JPEG, FileType.PNG, FileType.GIF, FileType.BMP])
        if self._doc_var.get():
            types.extend(
                [FileType.PDF, FileType.DOC, FileType.DOCX, FileType.XLS, FileType.XLSX]
            )
        if self._archive_var.get():
            types.extend([FileType.ZIP, FileType.RAR, FileType.SEVENZ])
        if self._media_var.get():
            types.extend([FileType.MP3, FileType.MP4, FileType.AVI])
        return types if types else None

    def _start_scan(self) -> None:
        if not self._disk:
            messagebox.showwarning(_("Warning"), _("Please select a disk first"))
            return

        self._is_scanning = True
        self._found_files = []
        self._scan_button.configure(state="disabled")
        self._stop_scan_button.configure(state="normal")
        self._recover_button.configure(state="disabled")
        self._select_all_button.configure(state="disabled")
        self._progress_bar.set(0)

        for widget in self._files_scroll.winfo_children():
            widget.destroy()

        def run_scan():
            self._recovery = DataRecovery(self._disk)

            def progress_callback(progress: float, message: str, found: int):
                self.after(
                    0, lambda: self._update_scan_progress(progress, message, found)
                )

            file_types = self._get_selected_file_types()
            result = self._recovery.scan(progress_callback, file_types)

            self.after(0, lambda: self._scan_complete(result))

        thread = threading.Thread(target=run_scan, daemon=True)
        thread.start()

    def _update_scan_progress(self, progress: float, message: str, found: int) -> None:
        self._progress_bar.set(progress)
        self._progress_label.configure(text=message)

    def _stop_scan(self) -> None:
        if self._recovery:
            self._recovery.stop()
            self._progress_label.configure(text=_("Stopping..."))

    def _scan_complete(self, result: RecoveryResult) -> None:
        self._is_scanning = False
        self._scan_button.configure(state="normal")
        self._stop_scan_button.configure(state="disabled")

        self._found_files = result.recovered_files

        if result.cancelled:
            self._progress_label.configure(text=_("Scan cancelled"))
        elif result.files_found > 0:
            self._progress_bar.set(1)
            self._progress_label.configure(
                text=_("Found {count} recoverable files").format(
                    count=result.files_found
                )
            )
            self._recover_button.configure(state="normal")
            self._select_all_button.configure(state="normal")
            self._display_files()
        else:
            self._progress_bar.set(1)
            self._progress_label.configure(text=_("No recoverable files found"))

        self._results_label.pack_forget()

    def _display_files(self) -> None:
        for widget in self._files_scroll.winfo_children():
            widget.destroy()

        for i, file in enumerate(self._found_files):
            var = ctk.BooleanVar(value=False)

            frame = ctk.CTkFrame(self._files_scroll, fg_color=self._theme.bg_secondary)
            frame.pack(fill="x", pady=2)

            cb = ctk.CTkCheckBox(
                frame,
                text="",
                variable=var,
                fg_color=self._theme.accent,
                width=20,
            )
            cb.pack(side="left", padx=5)

            info_label = ctk.CTkLabel(
                frame,
                text=f"{file.file_type.value.upper()} - {format_bytes(file.size)} - {file.filename}",
                font=ctk.CTkFont(size=11),
                text_color=self._theme.text_primary,
            )
            info_label.pack(side="left", padx=5, fill="x", expand=True)

            def on_check(idx=i, v=var):
                if v.get():
                    if self._found_files[idx] not in self._selected_files:
                        self._selected_files.append(self._found_files[idx])
                else:
                    if self._found_files[idx] in self._selected_files:
                        self._selected_files.remove(self._found_files[idx])

            cb.configure(command=on_check)

    def _select_all(self) -> None:
        self._selected_files = self._found_files.copy()
        for widget in self._files_scroll.winfo_children():
            for child in widget.winfo_children():
                if isinstance(child, ctk.CTkCheckBox):
                    child.select()

    def _recover_files(self) -> None:
        if not self._selected_files:
            messagebox.showwarning(_("Warning"), _("Please select files to recover"))
            return

        output_dir = filedialog.askdirectory(
            title=_("Select output directory"),
        )

        if not output_dir:
            return

        output_path = Path(output_dir)

        self._scan_button.configure(state="disabled")
        self._recover_button.configure(state="disabled")
        self._progress_bar.set(0)

        def run_recovery():
            from src.core.data_recovery import recover_files

            def progress_callback(
                progress: float, message: str, current: int, total: int
            ):
                self.after(
                    0,
                    lambda: self._update_recovery_progress(
                        progress, message, current, total
                    ),
                )

            result = recover_files(
                self._disk,
                self._selected_files,
                output_path,
                progress_callback,
            )

            self.after(0, lambda: self._recovery_complete(result, output_path))

        thread = threading.Thread(target=run_recovery, daemon=True)
        thread.start()

    def _update_recovery_progress(
        self, progress: float, message: str, current: int, total: int
    ) -> None:
        self._progress_bar.set(progress)
        self._progress_label.configure(text=f"{message} ({current}/{total})")

    def _recovery_complete(self, result: RecoveryResult, output_path: Path) -> None:
        self._scan_button.configure(state="normal")
        self._recover_button.configure(state="normal")

        if result.files_recovered > 0:
            self._progress_bar.set(1)
            self._progress_label.configure(
                text=_("Recovered {count} files to {path}").format(
                    count=result.files_recovered,
                    path=output_path,
                )
            )
            messagebox.showinfo(
                _("Recovery Complete"),
                _(
                    "Successfully recovered {count} files ({size})\nSaved to: {path}"
                ).format(
                    count=result.files_recovered,
                    size=format_bytes(result.bytes_recovered),
                    path=output_path,
                ),
            )
        else:
            self._progress_label.configure(text=_("No files were recovered"))

        if self._on_complete:
            self._on_complete(result)

    def set_theme(self, theme: ThemeColors) -> None:
        self._theme = theme
        self.configure(fg_color=theme.bg_secondary)
        self._title.configure(text_color=theme.text_primary)
        self._disk_label.configure(text_color=theme.text_primary)
        self._file_types_label.configure(text_color=theme.text_primary)
        self._progress_label.configure(text_color=theme.text_secondary)
        self._results_label.configure(text_color=theme.text_secondary)
        self._scan_button.configure(
            fg_color=theme.accent, hover_color=theme.accent_hover
        )
        self._stop_scan_button.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )
        self._recover_button.configure(fg_color=theme.success)
        self._select_all_button.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )
        for cb in [self._image_cb, self._doc_cb, self._archive_cb, self._media_cb]:
            cb.configure(fg_color=theme.accent)

    def refresh_ui(self) -> None:
        self._title.configure(text=_("Data Recovery"))
        self._disk_label.configure(text=_("Selected disk: None"))
        self._file_types_label.configure(text=_("File types to recover:"))
        self._image_cb.configure(text=_("Images (JPG, PNG, GIF)"))
        self._doc_cb.configure(text=_("Documents (PDF, DOC, XLS)"))
        self._archive_cb.configure(text=_("Archives (ZIP, RAR, 7Z)"))
        self._media_cb.configure(text=_("Media (MP3, MP4, AVI)"))
        self._progress_label.configure(text=_("Ready to scan"))
        self._scan_button.configure(text=_("Scan for deleted files"))
        self._stop_scan_button.configure(text=_("Stop"))
        self._recover_button.configure(text=_("Recover selected files"))
        self._select_all_button.configure(text=_("Select all"))
        self._results_label.configure(text=_("Found files will appear here"))

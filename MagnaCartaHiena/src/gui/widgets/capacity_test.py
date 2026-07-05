"""
Widget for capacity testing (fake flash detection).
"""

import threading
import queue
from typing import Optional, Callable

import customtkinter as ctk

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.capacity_test import (
    CapacityTester,
    CapacityTestResult,
    TestPhase,
    TestMode,
    UnifiedCapacityTester,
    UnifiedTestResult,
)
from src.utils.i18n import _
from src.utils.disk_io import format_bytes
from src.utils.logger import get_logger
from typing import Union

logger = get_logger(__name__)


class CapacityTestWidget(ctk.CTkFrame):
    """
    Widget for running capacity tests.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_test_complete: Optional[
            Callable[[Union[CapacityTestResult, UnifiedTestResult]], None]
        ] = None,
    ):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._tester: Optional[UnifiedCapacityTester] = None
        self._result: Optional[UnifiedTestResult] = None
        self._on_test_complete = on_test_complete
        self._testing = False
        self._progress_queue: queue.Queue = queue.Queue()
        self._poll_id: Optional[str] = None

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Capacity Test"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._description = ctk.CTkLabel(
            self,
            text=_(
                "This test detects fake flash drives by writing and verifying data patterns across the entire drive."
            ),
            text_color=self._theme.text_secondary,
            wraplength=600,
        )
        self._description.pack(pady=5)

        self._warning = ctk.CTkLabel(
            self,
            text=_(
                "WARNING: This test will write to the drive. Backup important data first!"
            ),
            text_color=self._theme.warning,
            font=ctk.CTkFont(weight="bold"),
        )
        self._warning.pack(pady=10)

        # Show if disk has errors
        self._error_warning = ctk.CTkLabel(
            self,
            text="",
            text_color=self._theme.error,
            font=ctk.CTkFont(weight="bold"),
            wraplength=600,
        )
        self._error_warning.pack(pady=5)

        self._options_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._options_frame.pack(fill="x", padx=10, pady=10)

        self._quick_test_var = ctk.BooleanVar(value=True)
        self._quick_test_cb = ctk.CTkCheckBox(
            self._options_frame,
            text=_("Quick Test (10% of drive)"),
            variable=self._quick_test_var,
            text_color=self._theme.text_primary,
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
        )
        self._quick_test_cb.pack(side="left", padx=10, pady=10)

        self._test_mode_var = ctk.StringVar(value="auto")
        self._test_mode_label = ctk.CTkLabel(
            self._options_frame,
            text=_("Test Mode:"),
            text_color=self._theme.text_primary,
        )
        self._test_mode_label.pack(side="left", padx=10, pady=10)

        self._test_mode_combo = ctk.CTkComboBox(
            self._options_frame,
            values=["auto", "file_system", "raw_disk"],
            variable=self._test_mode_var,
            width=150,
            command=self._on_test_mode_changed,
        )
        self._test_mode_combo.pack(side="left", padx=10, pady=10)

        self._mode_info_label = ctk.CTkLabel(
            self._options_frame,
            text=_("Auto: Automatically select best mode based on disk condition"),
            text_color=self._theme.text_secondary,
            wraplength=400,
        )
        self._mode_info_label.pack(side="left", padx=10, pady=10)

        self._button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._button_frame.pack(pady=10)

        self._start_btn = ctk.CTkButton(
            self._button_frame,
            text=_("Start Test"),
            fg_color=self._theme.success,
            hover_color="#15803d",
            width=150,
            command=self._on_start_clicked,
        )
        self._start_btn.pack(side="left", padx=5)

        self._stop_btn = ctk.CTkButton(
            self._button_frame,
            text=_("Stop"),
            fg_color=self._theme.error,
            hover_color="#b91c1c",
            width=100,
            state="disabled",
            command=self._stop_test,
        )
        self._stop_btn.pack(side="left", padx=5)

        self._progress_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._progress_frame.pack(fill="x", padx=10, pady=10)

        self._phase_label = ctk.CTkLabel(
            self._progress_frame,
            text=_("Select a drive to test"),
            text_color=self._theme.text_primary,
        )
        self._phase_label.pack(pady=5)

        self._progress_bar = ctk.CTkProgressBar(
            self._progress_frame,
            fg_color=self._theme.progress_bg,
            progress_color=self._theme.progress_fill,
            width=400,
        )
        self._progress_bar.pack(pady=5)
        self._progress_bar.set(0)

        self._status_label = ctk.CTkLabel(
            self._progress_frame, text="", text_color=self._theme.text_secondary
        )
        self._status_label.pack(pady=5)

        self._results_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._results_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._result_title = ctk.CTkLabel(
            self._results_frame,
            text=_("Results"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._result_title.pack(pady=10)

        self._status_result = ctk.CTkLabel(
            self._results_frame, text="", font=ctk.CTkFont(size=18, weight="bold")
        )
        self._status_result.pack(pady=5)

        self._details_label = ctk.CTkLabel(
            self._results_frame, text="", text_color=self._theme.text_secondary
        )
        self._details_label.pack(pady=5)

    def _on_test_mode_changed(self, mode: str) -> None:
        """Handle test mode change."""
        mode_info = {
            "auto": _("Auto: Automatically select best mode based on disk condition"),
            "file_system": _("File System: Create test files (standard mode)"),
            "raw_disk": _("Raw Disk: Direct sector access (for corrupted drives)"),
        }
        self._mode_info_label.configure(text=mode_info.get(mode, ""))

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        """Set the disk to test."""
        self._disk = disk
        self._result = None
        self._update_results_display()

        # Show error warning if disk has CRC errors
        if disk.has_errors:
            self._error_warning.configure(
                text=_(
                    "WARNING: This drive has errors: {error}\nThe test will try to work with it anyway."
                ).format(error=disk.error_message)
            )
            self._error_warning.pack(pady=5)
        else:
            self._error_warning.pack_forget()

        self._phase_label.configure(
            text=_("Ready to test {drive} ({size})").format(
                drive=disk.letter, size=format_bytes(disk.total_bytes)
            )
        )

    def _on_start_clicked(self) -> None:
        """Handle start button click."""
        logger.info("Start button clicked")

        if not self._disk:
            logger.warning("No disk selected")
            self._phase_label.configure(text=_("Please select a drive first!"))
            return

        logger.info(f"Starting test for disk: {self._disk.letter}")
        self._start_test()

    def _start_test(self) -> None:
        """Start the capacity test."""
        if not self._disk:
            logger.error("Cannot start test: no disk selected")
            return

        if self._testing:
            logger.warning("Test already in progress")
            return

        self._testing = True
        self._start_btn.configure(state="disabled")
        self._stop_btn.configure(state="normal")
        self._result = None
        self._update_results_display()

        while not self._progress_queue.empty():
            try:
                self._progress_queue.get_nowait()
            except queue.Empty:
                break

        test_mode = TestMode(self._test_mode_var.get())
        self._tester = UnifiedCapacityTester(self._disk.to_disk_info(), test_mode)

        logger.info(
            f"Starting capacity test thread for {self._disk.letter} with mode {test_mode}"
        )

        thread = threading.Thread(target=self._run_test, daemon=True)
        thread.start()

        self._poll_progress()

    def _poll_progress(self) -> None:
        """Poll progress queue and update UI (called from main thread)."""
        if not self._testing and self._progress_queue.empty():
            return

        try:
            while True:
                msg = self._progress_queue.get_nowait()
                if msg is None:
                    self._on_test_finished()
                    return
                msg_type = msg.get("type")
                if msg_type == "progress":
                    self._update_progress_ui(
                        msg.get("percent", 0),
                        msg.get("message", ""),
                        msg.get("phase"),
                    )
                elif msg_type == "error":
                    self._on_test_error(msg.get("error", "Unknown error"))
                    return
                elif msg_type == "complete":
                    self._result = msg.get("result")
                    self._on_test_finished()
                    return
        except queue.Empty:
            pass

        self._poll_id = self.after(100, self._poll_progress)

    def _update_progress_ui(
        self, percent: float, message: str, phase: TestPhase
    ) -> None:
        """Update progress UI elements (called from main thread)."""
        try:
            self._progress_bar.set(max(0, min(1, percent)) if percent >= 0 else 0)
            self._phase_label.configure(text=message)
            self._status_label.configure(text=f"{max(0, percent) * 100:.1f}%")
        except Exception as e:
            logger.error(f"Error updating progress: {e}")

    def _run_test(self) -> None:
        """Run the test in background thread."""
        try:
            logger.info("Test thread started")

            def progress_callback(percent: float, message: str, phase: object):
                self._progress_queue.put(
                    {
                        "type": "progress",
                        "percent": percent,
                        "message": message,
                        "phase": phase,
                    }
                )

            result = self._tester.run_test(
                progress_callback=progress_callback,
                quick_test=self._quick_test_var.get(),
            )

            logger.info("Test completed, sending result to main thread")
            self._progress_queue.put({"type": "complete", "result": result})

        except Exception as e:
            logger.error(f"Test error: {e}")
            import traceback

            traceback.print_exc()
            self._progress_queue.put({"type": "error", "error": str(e)})

    def _stop_test(self) -> None:
        """Stop the test."""
        if self._tester:
            self._tester.stop()

        self._testing = False
        if self._poll_id:
            self.after_cancel(self._poll_id)
            self._poll_id = None
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._phase_label.configure(text=_("Test stopped"))

    def _on_test_finished(self) -> None:
        """Handle test completion."""
        logger.info("Test finished callback")

        self._testing = False
        if self._poll_id:
            self.after_cancel(self._poll_id)
            self._poll_id = None
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._progress_bar.set(1.0)
        self._phase_label.configure(text=_("Test Complete"))

        self._update_results_display()

        if self._on_test_complete and self._result:
            logger.info("Calling completion callback")
            self._on_test_complete(self._result)

    def _on_test_error(self, error: str) -> None:
        """Handle test error."""
        logger.error(f"Test error callback: {error}")

        self._testing = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._phase_label.configure(text=_("Error"))
        self._status_label.configure(text=error)
        self._status_result.configure(
            text=_("Test Failed"), text_color=self._theme.error
        )

    def _update_results_display(self) -> None:
        """Update results display."""
        if not self._result:
            self._status_result.configure(text="", text_color=self._theme.text_primary)
            self._details_label.configure(text="")
            return

        logger.info(f"Updating results display: is_fake={self._result.is_fake}")

        if self._result.is_fake:
            self._status_result.configure(
                text=_("FAKE DRIVE DETECTED!"), text_color=self._theme.error
            )
        else:
            self._status_result.configure(
                text=_("Genuine Drive"), text_color=self._theme.success
            )

        details = _(
            "Claimed: {claimed}\n"
            "Real: {real}\n"
            "Duration: {duration:.1f}s\n"
            "Errors: {errors}"
        ).format(
            claimed=self._result.claimed_capacity_formatted,
            real=self._result.real_capacity_formatted,
            duration=self._result.duration_seconds,
            errors=self._result.errors_found,
        )

        self._details_label.configure(text=details)

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._description.configure(text_color=theme.text_secondary)
        self._warning.configure(text_color=theme.warning)
        self._options_frame.configure(fg_color=theme.bg_secondary)
        self._quick_test_cb.configure(
            text_color=theme.text_primary,
            fg_color=theme.accent,
            hover_color=theme.accent_hover,
        )
        self._progress_frame.configure(fg_color=theme.bg_secondary)
        self._phase_label.configure(text_color=theme.text_primary)
        self._progress_bar.configure(
            fg_color=theme.progress_bg, progress_color=theme.progress_fill
        )
        self._results_frame.configure(fg_color=theme.bg_secondary)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Capacity Test"))
        self._description.configure(
            text=_(
                "This test detects fake flash drives by writing and verifying data patterns across the entire drive."
            )
        )
        self._warning.configure(
            text=_(
                "WARNING: This test will write to the drive. Backup important data first!"
            )
        )
        self._quick_test_cb.configure(text=_("Quick Test (10% of drive)"))
        self._start_btn.configure(text=_("Start Test"))
        self._stop_btn.configure(text=_("Stop"))
        self._result_title.configure(text=_("Results"))
        self._update_results_display()

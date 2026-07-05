"""
Widget for benchmarking disk speed.
"""

import threading
from typing import Optional, Callable

import customtkinter as ctk

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.benchmark import Benchmarker, FullBenchmarkResult, BenchmarkType
from src.utils.i18n import _


class BenchmarkWidget(ctk.CTkFrame):
    """
    Widget for running disk benchmarks.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_test_complete: Optional[Callable[[FullBenchmarkResult], None]] = None,
    ):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._benchmarker: Optional[Benchmarker] = None
        self._result: Optional[FullBenchmarkResult] = None
        self._on_test_complete = on_test_complete
        self._testing = False

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Benchmark"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._description = ctk.CTkLabel(
            self,
            text=_("Measure read and write speeds of your drive."),
            text_color=self._theme.text_secondary,
        )
        self._description.pack(pady=5)

        self._button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._button_frame.pack(pady=10)

        self._start_btn = ctk.CTkButton(
            self._button_frame,
            text=_("Start Benchmark"),
            fg_color=self._theme.success,
            hover_color="#15803d",
            width=150,
            command=self._start_benchmark,
        )
        self._start_btn.pack(side="left", padx=5)

        self._stop_btn = ctk.CTkButton(
            self._button_frame,
            text=_("Stop"),
            fg_color=self._theme.error,
            hover_color="#b91c1c",
            width=100,
            state="disabled",
            command=self._stop_benchmark,
        )
        self._stop_btn.pack(side="left", padx=5)

        self._progress_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._progress_frame.pack(fill="x", padx=10, pady=10)

        self._phase_label = ctk.CTkLabel(
            self._progress_frame, text=_("Ready"), text_color=self._theme.text_primary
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

        self._results_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._results_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._results_title = ctk.CTkLabel(
            self._results_frame,
            text=_("Results"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._results_title.pack(pady=10)

        self._results_grid = ctk.CTkFrame(self._results_frame, fg_color="transparent")
        self._results_grid.pack(fill="x", padx=20)

        self._result_labels = {}
        results_items = [
            ("seq_read", _("Sequential Read")),
            ("seq_write", _("Sequential Write")),
            ("rand_read", _("Random 4K Read")),
            ("rand_write", _("Random 4K Write")),
            ("score", _("Score")),
        ]

        for key, label_text in results_items:
            row = ctk.CTkFrame(self._results_grid, fg_color="transparent")
            row.pack(fill="x", pady=2)

            label = ctk.CTkLabel(
                row,
                text=label_text + ":",
                text_color=self._theme.text_secondary,
                width=200,
                anchor="w",
            )
            label.pack(side="left")

            value = ctk.CTkLabel(
                row,
                text="-",
                text_color=self._theme.text_primary,
                font=ctk.CTkFont(weight="bold"),
            )
            value.pack(side="left", padx=10)

            self._result_labels[key] = value

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        """Set the disk to benchmark."""
        self._disk = disk
        self._result = None
        self._clear_results()

    def _clear_results(self) -> None:
        """Clear results display."""
        for label in self._result_labels.values():
            label.configure(text="-")

    def _start_benchmark(self) -> None:
        """Start benchmark."""
        if not self._disk:
            return

        self._testing = True
        self._start_btn.configure(state="disabled")
        self._stop_btn.configure(state="normal")

        self._benchmarker = Benchmarker(self._disk)

        thread = threading.Thread(target=self._run_benchmark, daemon=True)
        thread.start()

    def _run_benchmark(self) -> None:
        """Run benchmark in background."""
        try:
            self._result = self._benchmarker.run_full_benchmark(
                progress_callback=self._on_progress
            )
            self.after(0, self._on_benchmark_finished)
        except Exception as e:
            self.after(0, lambda: self._on_benchmark_error(str(e)))

    def _stop_benchmark(self) -> None:
        """Stop benchmark."""
        if self._benchmarker:
            self._benchmarker.stop()

        self._testing = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")

    def _on_progress(self, percent: float, message: str, phase: BenchmarkType) -> None:
        """Handle progress update."""

        def update():
            self._progress_bar.set(percent if percent >= 0 else 0)
            self._phase_label.configure(text=message)

        self.after(0, update)

    def _on_benchmark_finished(self) -> None:
        """Handle benchmark completion."""
        self._testing = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._progress_bar.set(1.0)
        self._phase_label.configure(text=_("Complete"))

        self._update_results()

        if self._on_test_complete and self._result:
            self._on_test_complete(self._result)

    def _on_benchmark_error(self, error: str) -> None:
        """Handle benchmark error."""
        self._testing = False
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._phase_label.configure(text=_("Error"))

    def _update_results(self) -> None:
        """Update results display."""
        if not self._result:
            return

        self._result_labels["seq_read"].configure(
            text=f"{self._result.seq_read_mbps:.2f} MB/s"
        )
        self._result_labels["seq_write"].configure(
            text=f"{self._result.seq_write_mbps:.2f} MB/s"
        )
        self._result_labels["rand_read"].configure(
            text=f"{self._result.rand_read_mbps:.2f} MB/s"
        )
        self._result_labels["rand_write"].configure(
            text=f"{self._result.rand_write_mbps:.2f} MB/s"
        )

        score = self._result.get_score()
        self._result_labels["score"].configure(
            text=f"{score}/100 ({self._result.score_rating})"
        )

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._description.configure(text_color=theme.text_secondary)
        self._progress_frame.configure(fg_color=theme.bg_secondary)
        self._phase_label.configure(text_color=theme.text_primary)
        self._progress_bar.configure(
            fg_color=theme.progress_bg, progress_color=theme.progress_fill
        )
        self._results_frame.configure(fg_color=theme.bg_secondary)
        self._results_title.configure(text_color=theme.text_primary)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Benchmark"))
        self._description.configure(
            text=_("Measure read and write speeds of your drive.")
        )
        self._start_btn.configure(text=_("Start Benchmark"))
        self._stop_btn.configure(text=_("Stop"))
        self._phase_label.configure(text=_("Ready"))
        self._results_title.configure(text=_("Results"))

        labels_text = {
            "seq_read": _("Sequential Read"),
            "seq_write": _("Sequential Write"),
            "rand_read": _("Random 4K Read"),
            "rand_write": _("Random 4K Write"),
            "score": _("Score"),
        }

        for key, text in labels_text.items():
            parent = self._result_labels[key].master
            for child in parent.winfo_children():
                if (
                    isinstance(child, ctk.CTkLabel)
                    and child != self._result_labels[key]
                ):
                    child.configure(text=text + ":")

        self._update_results()

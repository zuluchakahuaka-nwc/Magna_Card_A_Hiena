"""
Main window with tabbed interface.
"""

import threading
from pathlib import Path
from typing import Optional, List, Callable
from datetime import datetime

import customtkinter as ctk
from tkinter import messagebox, filedialog

from src.gui.themes import ThemeColors
from src.gui.widgets.disk_list import DiskListWidget
from src.gui.widgets.disk_info import DiskInfoWidget
from src.gui.widgets.capacity_test import CapacityTestWidget
from src.gui.widgets.benchmark import BenchmarkWidget
from src.gui.widgets.error_scan import ErrorScanWidget
from src.gui.widgets.repair import RepairWidget
from src.gui.widgets.crc_error import CRCErrorWidget
from src.gui.widgets.settings import SettingsWidget
from src.gui.widgets.report import ReportWidget
from src.gui.widgets.data_wipe import DataWipeWidget
from src.gui.widgets.data_recovery import DataRecoveryWidget
from src.core.disk_scanner import DiskScanner, DetailedDiskInfo
from src.core.capacity_test import CapacityTestResult
from src.core.benchmark import FullBenchmarkResult
from src.core.error_scan import ErrorScanResult
from src.core.controller_info import ControllerInfo
from src.utils.i18n import _, get_supported_languages
from src.utils.logger import get_logger
from src.utils.export import ReportExporter, create_report_data

logger = get_logger(__name__)


class MainWindow(ctk.CTkFrame):
    """
    Main window with tabbed interface.
    """

    def __init__(self, master, theme: ThemeColors):
        super().__init__(master, fg_color=theme.bg_primary)

        self._theme = theme
        self._scanner = DiskScanner()
        self._selected_disk: Optional[DetailedDiskInfo] = None
        self._capacity_result: Optional[CapacityTestResult] = None
        self._benchmark_result: Optional[FullBenchmarkResult] = None
        self._error_scan_result: Optional[ErrorScanResult] = None
        self._controller_info: Optional[ControllerInfo] = None

        self._create_widgets()
        self._load_disks()

    def _create_widgets(self) -> None:
        """Create all widgets."""
        self._create_header()
        self._create_main_layout()

    def _create_header(self) -> None:
        """Create header section."""
        self._header_frame = ctk.CTkFrame(
            self, fg_color=self._theme.bg_secondary, height=60
        )
        self._header_frame.pack(fill="x", pady=(0, 10))
        self._header_frame.pack_propagate(False)

        self._title_label = ctk.CTkLabel(
            self._header_frame,
            text=_("Magna Carta Hiena"),
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title_label.pack(side="left", padx=20, pady=10)

        self._subtitle_label = ctk.CTkLabel(
            self._header_frame,
            text=_("Flash Card Diagnostic Tool"),
            font=ctk.CTkFont(size=14),
            text_color=self._theme.text_secondary,
        )
        self._subtitle_label.pack(side="left", padx=10, pady=10)

        self._refresh_btn = ctk.CTkButton(
            self._header_frame,
            text=_("Refresh"),
            width=100,
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            command=self.refresh_disks,
        )
        self._refresh_btn.pack(side="right", padx=20, pady=15)

    def _create_main_layout(self) -> None:
        """Create main layout with sidebar and content."""
        self._main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._main_frame.pack(fill="both", expand=True)

        self._sidebar = ctk.CTkFrame(
            self._main_frame, width=300, fg_color=self._theme.bg_secondary
        )
        self._sidebar.pack(side="left", fill="y", padx=(0, 10))
        self._sidebar.pack_propagate(False)

        self._disk_list = DiskListWidget(
            self._sidebar, self._theme, on_select=self._on_disk_selected
        )
        self._disk_list.pack(fill="both", expand=True, padx=5, pady=5)

        self._content = ctk.CTkFrame(self._main_frame, fg_color="transparent")
        self._content.pack(side="left", fill="both", expand=True)

        self._create_tabs()

    def _create_tabs(self) -> None:
        """Create tabbed interface."""
        self._tabview = ctk.CTkTabview(
            self._content,
            fg_color=self._theme.bg_secondary,
            segmented_button_fg_color=self._theme.bg_tertiary,
            segmented_button_selected_color=self._theme.accent,
            segmented_button_selected_hover_color=self._theme.accent_hover,
            segmented_button_unselected_color=self._theme.bg_tertiary,
            segmented_button_unselected_hover_color=self._theme.border,
        )
        self._tabview.pack(fill="both", expand=True)

        self._tab_info = self._tabview.add(_("Info"))
        self._tab_capacity = self._tabview.add(_("Capacity Test"))
        self._tab_benchmark = self._tabview.add(_("Benchmark"))
        self._tab_errors = self._tabview.add(_("Error Scan"))
        self._tab_crc = self._tabview.add(_("CRC Error"))
        self._tab_repair = self._tabview.add(_("Repair"))
        self._tab_data_wipe = self._tabview.add(_("Data Wipe"))
        self._tab_data_recovery = self._tabview.add(_("Data Recovery"))
        self._tab_report = self._tabview.add(_("Report"))
        self._tab_settings = self._tabview.add(_("Settings"))

        self._info_widget = DiskInfoWidget(self._tab_info, self._theme)
        self._info_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._capacity_widget = CapacityTestWidget(
            self._tab_capacity,
            self._theme,
            on_test_complete=self._on_capacity_test_complete,
        )
        self._capacity_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._benchmark_widget = BenchmarkWidget(
            self._tab_benchmark,
            self._theme,
            on_test_complete=self._on_benchmark_complete,
        )
        self._benchmark_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._error_scan_widget = ErrorScanWidget(
            self._tab_errors,
            self._theme,
            on_scan_complete=self._on_error_scan_complete,
        )
        self._error_scan_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._crc_widget = CRCErrorWidget(
            self._tab_crc,
            self._theme,
            on_fix_complete=self._on_crc_fix_complete,
        )
        self._crc_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._repair_widget = RepairWidget(self._tab_repair, self._theme)
        self._repair_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._data_wipe_widget = DataWipeWidget(
            self._tab_data_wipe,
            self._theme,
            on_complete=self._on_data_wipe_complete,
        )
        self._data_wipe_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._data_recovery_widget = DataRecoveryWidget(
            self._tab_data_recovery,
            self._theme,
            on_complete=self._on_data_recovery_complete,
        )
        self._data_recovery_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._report_widget = ReportWidget(
            self._tab_report, self._theme, on_export=self._on_export_report
        )
        self._report_widget.pack(fill="both", expand=True, padx=10, pady=10)

        self._settings_widget = SettingsWidget(
            self._tab_settings,
            self._theme,
            on_theme_change=self._on_theme_change,
            on_language_change=self._on_language_change,
        )
        self._settings_widget.pack(fill="both", expand=True, padx=10, pady=10)

    def _load_disks(self) -> None:
        """Load disk list."""
        disks = self._scanner.scan_all()
        self._disk_list.set_disks(disks)

    def refresh_disks(self) -> None:
        """Refresh disk list."""
        self._scanner = DiskScanner()
        self._load_disks()

    def _on_disk_selected(self, disk: DetailedDiskInfo) -> None:
        """Handle disk selection."""
        self._selected_disk = disk
        self._info_widget.set_disk(disk)
        self._capacity_widget.set_disk(disk)
        self._benchmark_widget.set_disk(disk)
        self._error_scan_widget.set_disk(disk)
        self._crc_widget.set_disk(disk)
        self._repair_widget.set_disk(disk)
        self._data_wipe_widget.set_disk(disk)
        self._data_recovery_widget.set_disk(disk)

        from src.core.controller_info import get_controller_info

        self._controller_info = get_controller_info(disk)

    def _on_capacity_test_complete(self, result: CapacityTestResult) -> None:
        """Handle capacity test completion."""
        self._capacity_result = result
        self._update_report()

    def _on_benchmark_complete(self, result: FullBenchmarkResult) -> None:
        """Handle benchmark completion."""
        self._benchmark_result = result
        self._update_report()

    def _on_error_scan_complete(self, result: ErrorScanResult) -> None:
        """Handle error scan completion."""
        self._error_scan_result = result
        self._update_report()

    def _on_crc_fix_complete(self) -> None:
        """Handle CRC fix completion - refresh disk list."""
        self.refresh_disks()

    def _on_data_wipe_complete(self, result) -> None:
        """Handle data wipe completion."""
        logger.info(f"Data wipe completed: {result.result}")

    def _on_data_recovery_complete(self, result) -> None:
        """Handle data recovery completion."""
        logger.info(f"Data recovery completed: {result.files_recovered} files")

    def _update_report(self) -> None:
        """Update report widget with results."""
        if self._selected_disk:
            capacity_dict = None
            if self._capacity_result:
                capacity_dict = {
                    "is_fake": self._capacity_result.is_fake,
                    "claimed_capacity": self._capacity_result.claimed_capacity,
                    "claimed_capacity_formatted": self._capacity_result.claimed_capacity_formatted,
                    "real_capacity": self._capacity_result.real_capacity,
                    "real_capacity_formatted": self._capacity_result.real_capacity_formatted,
                    "blocks_tested": self._capacity_result.blocks_tested,
                    "blocks_passed": self._capacity_result.blocks_passed,
                    "blocks_failed": self._capacity_result.blocks_failed,
                    "errors_found": self._capacity_result.errors_found,
                    "duration_seconds": self._capacity_result.duration_seconds,
                    "write_speed_mbps": self._capacity_result.write_speed_mbps,
                    "read_speed_mbps": self._capacity_result.read_speed_mbps,
                }

            benchmark_dict = None
            if self._benchmark_result:
                benchmark_dict = {
                    "seq_read_mbps": self._benchmark_result.seq_read_mbps,
                    "seq_write_mbps": self._benchmark_result.seq_write_mbps,
                    "rand_read_mbps": self._benchmark_result.rand_read_mbps,
                    "rand_write_mbps": self._benchmark_result.rand_write_mbps,
                    "score": self._benchmark_result.get_score(),
                }

            error_dict = None
            if self._error_scan_result:
                error_dict = {
                    "total_sectors": self._error_scan_result.total_sectors,
                    "bad_sectors": self._error_scan_result.bad_sectors,
                    "duration_seconds": self._error_scan_result.duration_seconds,
                }

            report_data = create_report_data(
                self._selected_disk, capacity_dict, benchmark_dict, error_dict
            )

            self._report_widget.set_data(report_data)

    def _on_export_report(self, format_type: str, path: Path) -> None:
        """Handle report export."""
        if not self._selected_disk:
            return

        exporter = ReportExporter()

        capacity_dict = None
        if self._capacity_result:
            capacity_dict = {
                "is_fake": self._capacity_result.is_fake,
                "claimed_capacity_formatted": self._capacity_result.claimed_capacity_formatted,
                "real_capacity_formatted": self._capacity_result.real_capacity_formatted,
                "blocks_tested": self._capacity_result.blocks_tested,
                "errors_found": self._capacity_result.errors_found,
                "duration_seconds": self._capacity_result.duration_seconds,
            }

        benchmark_dict = None
        if self._benchmark_result:
            benchmark_dict = {
                "seq_read_mbps": self._benchmark_result.seq_read_mbps,
                "seq_write_mbps": self._benchmark_result.seq_write_mbps,
                "rand_read_mbps": self._benchmark_result.rand_read_mbps,
                "rand_write_mbps": self._benchmark_result.rand_write_mbps,
            }

        error_dict = None
        if self._error_scan_result:
            error_dict = {
                "total_sectors": self._error_scan_result.total_sectors,
                "bad_sectors": self._error_scan_result.bad_sectors,
                "duration_seconds": self._error_scan_result.duration_seconds,
            }

        report_data = create_report_data(
            self._selected_disk, capacity_dict, benchmark_dict, error_dict
        )

        if format_type == "json":
            success = exporter.export_json(report_data, path)
        elif format_type == "html":
            success = exporter.export_html(report_data, path)
        elif format_type == "pdf":
            success = exporter.export_pdf(report_data, path)
        else:
            success = False

        if success:
            messagebox.showinfo(_("Export"), _("Report exported successfully"))
        else:
            messagebox.showerror(_("Export"), _("Failed to export report"))

    def _on_theme_change(self, theme_name: str) -> None:
        """Handle theme change."""
        app = self.master
        if hasattr(app, "set_theme"):
            app.set_theme(theme_name)

    def _on_language_change(self, language_code: str) -> None:
        """Handle language change."""
        app = self.master
        if hasattr(app, "set_language"):
            app.set_language(language_code)

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self.configure(fg_color=theme.bg_primary)
        self._header_frame.configure(fg_color=theme.bg_secondary)
        self._title_label.configure(text_color=theme.accent)
        self._subtitle_label.configure(text_color=theme.text_secondary)
        self._refresh_btn.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )
        self._sidebar.configure(fg_color=theme.bg_secondary)
        self._disk_list.set_theme(theme)
        self._info_widget.set_theme(theme)
        self._capacity_widget.set_theme(theme)
        self._benchmark_widget.set_theme(theme)
        self._error_scan_widget.set_theme(theme)
        self._crc_widget.set_theme(theme)
        self._repair_widget.set_theme(theme)
        self._data_wipe_widget.set_theme(theme)
        self._data_recovery_widget.set_theme(theme)
        self._report_widget.set_theme(theme)
        self._settings_widget.set_theme(theme)

    def refresh_ui(self) -> None:
        """Refresh UI after language change."""
        self._title_label.configure(text=_("Magna Carta Hiena"))
        self._subtitle_label.configure(text=_("Flash Card Diagnostic Tool"))
        self._refresh_btn.configure(text=_("Refresh"))

        self._disk_list.refresh_ui()
        self._info_widget.refresh_ui()
        self._capacity_widget.refresh_ui()
        self._benchmark_widget.refresh_ui()
        self._error_scan_widget.refresh_ui()
        self._crc_widget.refresh_ui()
        self._repair_widget.refresh_ui()
        self._data_wipe_widget.refresh_ui()
        self._data_recovery_widget.refresh_ui()
        self._report_widget.refresh_ui()
        self._settings_widget.refresh_ui()

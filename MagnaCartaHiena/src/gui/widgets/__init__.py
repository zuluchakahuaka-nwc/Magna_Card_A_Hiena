"""
GUI widgets package.
"""

from src.gui.widgets.disk_list import DiskListWidget
from src.gui.widgets.disk_info import DiskInfoWidget
from src.gui.widgets.capacity_test import CapacityTestWidget
from src.gui.widgets.benchmark import BenchmarkWidget
from src.gui.widgets.error_scan import ErrorScanWidget
from src.gui.widgets.repair import RepairWidget
from src.gui.widgets.crc_error import CRCErrorWidget
from src.gui.widgets.settings import SettingsWidget
from src.gui.widgets.report import ReportWidget

__all__ = [
    "DiskListWidget",
    "DiskInfoWidget",
    "CapacityTestWidget",
    "BenchmarkWidget",
    "ErrorScanWidget",
    "RepairWidget",
    "CRCErrorWidget",
    "SettingsWidget",
    "ReportWidget",
]

"""
Tests for disk scanner module.
"""

import pytest
from unittest.mock import patch, MagicMock

from src.core.disk_scanner import DiskScanner, DiskType
from src.utils.disk_io import DiskInfo


class TestDiskScanner:
    def test_scanner_initialization(self):
        scanner = DiskScanner()
        assert scanner._cached_disks == []
        assert scanner._cache_ttl == 2.0

    def test_determine_disk_type_usb(self, mock_disk_info):
        scanner = DiskScanner()

        mock_disk_info.is_usb = True
        mock_disk_info.is_sd = False

        result = scanner._determine_disk_type(mock_disk_info)
        assert result == DiskType.USB_FLASH

    def test_determine_disk_type_sd(self, mock_disk_info):
        scanner = DiskScanner()

        mock_disk_info.is_usb = False
        mock_disk_info.is_sd = True

        result = scanner._determine_disk_type(mock_disk_info)
        assert result == DiskType.SD_CARD

    def test_determine_disk_type_unknown(self, mock_disk_info):
        scanner = DiskScanner()

        mock_disk_info.is_usb = False
        mock_disk_info.is_sd = False

        result = scanner._determine_disk_type(mock_disk_info)
        assert result == DiskType.UNKNOWN

    @patch("src.core.disk_scanner.get_removable_disks")
    def test_scan_all_empty(self, mock_get_disks):
        mock_get_disks.return_value = []

        scanner = DiskScanner()
        result = scanner.scan_all()

        assert result == []

    @patch("src.core.disk_scanner.get_removable_disks")
    @patch("src.core.disk_scanner.get_sector_info")
    def test_scan_all_with_disks(
        self, mock_sector_info, mock_get_disks, mock_disk_info
    ):
        mock_get_disks.return_value = [mock_disk_info]
        mock_sector_info.return_value = MagicMock()

        scanner = DiskScanner()
        result = scanner.scan_all()

        assert len(result) == 1
        assert result[0].letter == "E:"

    @patch("src.core.disk_scanner.get_removable_disks")
    def test_get_disk_by_letter_found(self, mock_get_disks, mock_disk_info):
        from src.core.disk_scanner import DetailedDiskInfo
        import time

        detailed = DetailedDiskInfo(
            letter=mock_disk_info.letter,
            device_path=mock_disk_info.device_path,
            volume_name=mock_disk_info.volume_name,
            file_system=mock_disk_info.file_system,
            total_bytes=mock_disk_info.total_bytes,
            used_bytes=mock_disk_info.used_bytes,
            free_bytes=mock_disk_info.free_bytes,
            is_removable=mock_disk_info.is_removable,
            is_usb=mock_disk_info.is_usb,
            is_sd=mock_disk_info.is_sd,
            vendor=mock_disk_info.vendor,
            model=mock_disk_info.model,
            serial_number=mock_disk_info.serial_number,
            vid=mock_disk_info.vid,
            pid=mock_disk_info.pid,
        )

        mock_get_disks.return_value = [mock_disk_info]

        scanner = DiskScanner()
        scanner._cached_disks = [detailed]
        scanner._last_scan_time = time.time()

        result = scanner.get_disk_by_letter("E:")
        assert result is not None
        assert result.letter == "E:"

    def test_get_disk_by_letter_not_found(self):
        scanner = DiskScanner()
        scanner._cached_disks = []

        result = scanner.get_disk_by_letter("Z:")
        assert result is None

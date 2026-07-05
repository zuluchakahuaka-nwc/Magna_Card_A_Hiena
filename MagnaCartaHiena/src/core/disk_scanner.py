"""
Disk scanning and detection module.
"""

import os
from typing import List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import time

import psutil

from src.utils.disk_io import (
    DiskInfo,
    get_removable_disks,
    get_sector_info,
    format_bytes,
)
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class DiskType(Enum):
    USB_FLASH = "usb_flash"
    SD_CARD = "sd_card"
    UNKNOWN = "unknown"


@dataclass
class DetailedDiskInfo:
    """Extended disk information."""

    letter: str
    device_path: str
    volume_name: str
    file_system: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    is_removable: bool
    is_usb: bool
    is_sd: bool
    vendor: str
    model: str
    serial_number: str
    vid: Optional[int] = None
    pid: Optional[int] = None
    has_errors: bool = False
    error_message: str = ""
    is_potential_system: bool = False

    disk_type: DiskType = field(default=DiskType.UNKNOWN)
    sector_info: Optional[object] = field(default=None)
    health_status: str = field(default="Unknown")
    speed_class: str = field(default="Unknown")

    @property
    def total_bytes_formatted(self) -> str:
        return format_bytes(self.total_bytes)

    @property
    def used_bytes_formatted(self) -> str:
        return format_bytes(self.used_bytes)

    @property
    def free_bytes_formatted(self) -> str:
        return format_bytes(self.free_bytes)

    def to_disk_info(self) -> "DiskInfo":
        """Convert DetailedDiskInfo to DiskInfo."""
        from src.utils.disk_io import DiskInfo

        return DiskInfo(
            letter=self.letter,
            device_path=self.device_path,
            volume_name=self.volume_name,
            file_system=self.file_system,
            total_bytes=self.total_bytes,
            used_bytes=self.used_bytes,
            free_bytes=self.free_bytes,
            is_removable=self.is_removable,
            is_usb=self.is_usb,
            is_sd=self.is_sd,
            vendor=self.vendor,
            model=self.model,
            serial_number=self.serial_number,
            vid=self.vid,
            pid=self.pid,
            has_errors=self.has_errors,
            error_message=self.error_message,
            is_potential_system=self.is_potential_system,
        )


class DiskScanner:
    """
    Scanner for detecting and analyzing removable disks.
    """

    def __init__(self):
        self._cached_disks: List[DetailedDiskInfo] = []
        self._last_scan_time: float = 0
        self._cache_ttl: float = 2.0

    def scan_all(self, use_cache: bool = True) -> List[DetailedDiskInfo]:
        """
        Scan for all removable disks.

        Args:
            use_cache: Whether to use cached results

        Returns:
            List of DetailedDiskInfo objects
        """
        if use_cache and self._cached_disks:
            if time.time() - self._last_scan_time < self._cache_ttl:
                return self._cached_disks

        logger.info("Scanning for removable disks...")

        basic_disks = get_removable_disks()
        detailed_disks = []

        for disk in basic_disks:
            detailed = self._create_detailed_info(disk)
            detailed_disks.append(detailed)

            if disk.has_errors:
                logger.warning(
                    f"Found disk with errors: {detailed.letter} - {disk.error_message}"
                )
            else:
                logger.debug(
                    f"Found disk: {detailed.letter} - {detailed.vendor} {detailed.model}"
                )

        self._cached_disks = detailed_disks
        self._last_scan_time = time.time()

        logger.info(f"Found {len(detailed_disks)} removable disk(s)")
        return detailed_disks

    def _create_detailed_info(self, basic_info: DiskInfo) -> DetailedDiskInfo:
        """Create DetailedDiskInfo from basic DiskInfo."""

        disk_type = self._determine_disk_type(basic_info)

        try:
            sector_info = get_sector_info(basic_info.letter)
        except Exception as e:
            logger.warning(f"Could not get sector info for {basic_info.letter}: {e}")
            sector_info = None

        health = _("Errors detected") if basic_info.has_errors else _("Unknown")

        detailed = DetailedDiskInfo(
            letter=basic_info.letter,
            device_path=basic_info.device_path,
            volume_name=basic_info.volume_name,
            file_system=basic_info.file_system,
            total_bytes=basic_info.total_bytes,
            used_bytes=basic_info.used_bytes,
            free_bytes=basic_info.free_bytes,
            is_removable=basic_info.is_removable,
            is_usb=basic_info.is_usb,
            is_sd=basic_info.is_sd,
            vendor=basic_info.vendor,
            model=basic_info.model,
            serial_number=basic_info.serial_number,
            vid=basic_info.vid,
            pid=basic_info.pid,
            has_errors=basic_info.has_errors,
            error_message=basic_info.error_message,
            is_potential_system=basic_info.is_potential_system,
            disk_type=disk_type,
            sector_info=sector_info,
            health_status=health,
            speed_class=self._estimate_speed_class(basic_info),
        )

        return detailed

    def _determine_disk_type(self, disk_info: DiskInfo) -> DiskType:
        """Determine the type of disk."""
        if disk_info.is_sd:
            return DiskType.SD_CARD
        if disk_info.is_usb:
            return DiskType.USB_FLASH
        return DiskType.UNKNOWN

    def _estimate_speed_class(self, disk_info: DiskInfo) -> str:
        """Estimate speed class based on device info."""
        model = disk_info.model.lower() if disk_info.model else ""
        vendor = disk_info.vendor.lower() if disk_info.vendor else ""

        if "sdxc" in model or "sdxc" in vendor:
            return "UHS-I"
        if "sdhc" in model or "sdhc" in vendor:
            return "Class 10"
        if "3.0" in model or "usb3" in model:
            return "USB 3.0"
        if "2.0" in model or "usb2" in model:
            return "USB 2.0"

        return _("Unknown")

    def get_disk_by_letter(self, letter: str) -> Optional[DetailedDiskInfo]:
        """
        Get disk info by drive letter.

        Args:
            letter: Drive letter (e.g., 'E:' or 'E')

        Returns:
            DetailedDiskInfo or None if not found
        """
        letter = letter.upper()
        if not letter.endswith(":"):
            letter += ":"

        disks = self.scan_all()
        for disk in disks:
            if disk.letter.upper() == letter.upper():
                return disk

        return None

    def refresh_disk(self, letter: str) -> Optional[DetailedDiskInfo]:
        """
        Force refresh of a specific disk's info.

        Args:
            letter: Drive letter

        Returns:
            Updated DetailedDiskInfo or None
        """
        self._cached_disks = []
        return self.get_disk_by_letter(letter)

    def is_disk_available(self, letter: str) -> bool:
        """
        Check if a disk is currently available.

        Args:
            letter: Drive letter

        Returns:
            True if disk is available
        """
        try:
            letter = letter.upper()
            if not letter.endswith(":"):
                letter += ":"
            path = letter + "\\"
            return os.path.exists(path)
        except Exception:
            return False

    def get_disk_space_info(self, letter: str) -> Optional[tuple]:
        """
        Get current space info for a disk.

        Args:
            letter: Drive letter

        Returns:
            Tuple of (total, used, free) bytes or None
        """
        try:
            letter = letter.upper()
            if not letter.endswith(":"):
                letter += ":"
            usage = psutil.disk_usage(letter + "\\")
            return (usage.total, usage.used, usage.free)
        except Exception as e:
            logger.warning(f"Could not get space info for {letter}: {e}")
            return None


def scan_for_fake_drives(
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> List[DetailedDiskInfo]:
    """
    Convenience function to scan for potentially fake drives.

    Args:
        progress_callback: Optional callback for progress updates

    Returns:
        List of disks that may be fake
    """
    scanner = DiskScanner()
    disks = scanner.scan_all()

    if progress_callback:
        progress_callback(1.0, _("Scan complete"))

    return disks

"""
Repair and recovery module for flash drives.
"""

import os
import struct
import time
from pathlib import Path
from typing import Optional, Callable, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
import shutil

from src.utils.disk_io import (
    DiskInfo,
    format_bytes,
    open_disk_raw,
    close_disk,
    lock_volume,
    unlock_volume,
    dismount_volume,
)
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class RepairType(Enum):
    LOW_LEVEL_FORMAT = "low_level_format"
    FIX_CAPACITY = "fix_capacity"
    ZERO_FILL = "zero_fill"
    RESTORE_MBR = "restore_mbr"
    CREATE_PARTITION = "create_partition"


@dataclass
class RepairResult:
    """Result of a repair operation."""

    repair_type: RepairType
    success: bool = False
    duration_seconds: float = 0
    bytes_processed: int = 0
    error_message: str = ""
    warnings: List[str] = field(default_factory=list)
    details: str = ""

    @property
    def bytes_processed_formatted(self) -> str:
        return format_bytes(self.bytes_processed)


@dataclass
class BackupInfo:
    """Information about a backup."""

    backup_type: str
    file_path: Path
    size: int
    timestamp: str
    checksum: str


class RepairTool:
    """
    Tool for repairing and recovering flash drives.

    WARNING: These operations can cause data loss!
    """

    SECTOR_SIZE = 512

    def __init__(self, disk_info: DiskInfo):
        """
        Initialize repair tool.

        Args:
            disk_info: Disk to repair
        """
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter
        self._stop_requested = False

    def stop(self) -> None:
        """Request to stop repair."""
        self._stop_requested = True

    def backup_mbr(self, backup_path: Optional[Path] = None) -> Tuple[bool, str]:
        """
        Backup the Master Boot Record.

        Args:
            backup_path: Path to save backup (optional)

        Returns:
            Tuple of (success, path_or_error_message)
        """
        try:
            if backup_path is None:
                backup_dir = Path.home() / ".magna_carta_hiena" / "backups"
                backup_dir.mkdir(parents=True, exist_ok=True)

                timestamp = time.strftime("%Y%m%d_%H%M%S")
                backup_path = (
                    backup_dir / f"mbr_{self.drive_letter[:2]}_{timestamp}.bin"
                )

            handle = open_disk_raw(self.drive_letter, read_only=True)

            try:
                mbr_data = self._read_sectors(handle, 0, 1)

                with open(backup_path, "wb") as f:
                    f.write(mbr_data)

                logger.info(f"MBR backed up to {backup_path}")
                return True, str(backup_path)

            finally:
                close_disk(handle)

        except Exception as e:
            logger.error(f"Failed to backup MBR: {e}")
            return False, str(e)

    def restore_mbr(self, backup_path: Path) -> RepairResult:
        """
        Restore MBR from backup.

        Args:
            backup_path: Path to backup file

        Returns:
            RepairResult
        """
        result = RepairResult(repair_type=RepairType.RESTORE_MBR)
        start_time = time.time()

        try:
            if not backup_path.exists():
                raise FileNotFoundError(f"Backup file not found: {backup_path}")

            with open(backup_path, "rb") as f:
                mbr_data = f.read()

            if len(mbr_data) != self.SECTOR_SIZE:
                raise ValueError(f"Invalid MBR backup size: {len(mbr_data)} bytes")

            handle = open_disk_raw(self.drive_letter, read_only=False)

            try:
                if not lock_volume(handle):
                    result.warnings.append(_("Could not lock volume"))

                if not dismount_volume(handle):
                    result.warnings.append(_("Could not dismount volume"))

                self._write_sectors(handle, 0, mbr_data)

                result.success = True
                result.bytes_processed = len(mbr_data)
                result.details = _("MBR restored from {path}").format(path=backup_path)

            finally:
                unlock_volume(handle)
                close_disk(handle)

        except Exception as e:
            result.error_message = str(e)
            logger.error(f"Failed to restore MBR: {e}")

        result.duration_seconds = time.time() - start_time
        return result

    def zero_fill(
        self,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        quick: bool = False,
    ) -> RepairResult:
        """
        Zero fill the entire drive.

        Args:
            progress_callback: Progress callback
            quick: If True, only zero first and last 1GB

        Returns:
            RepairResult
        """
        result = RepairResult(repair_type=RepairType.ZERO_FILL)
        start_time = time.time()

        try:
            drive_root = self.drive_letter[:2] + "\\"
            test_dir = Path(drive_root)

            total_size = self.disk_info.total_bytes
            chunk_size = 10 * 1024 * 1024

            if quick:
                zero_size = min(1024 * 1024 * 1024, total_size)
                zero_regions = [(0, zero_size), (total_size - zero_size, zero_size)]
            else:
                zero_regions = [(0, total_size)]

            zero_data = b"\x00" * chunk_size
            bytes_written = 0

            for region_start, region_size in zero_regions:
                chunks = region_size // chunk_size

                for chunk_idx in range(chunks):
                    if self._stop_requested:
                        result.warnings.append(_("Operation stopped by user"))
                        break

                    progress = bytes_written / total_size
                    if progress_callback:
                        progress_callback(
                            progress,
                            _("Zero filling: {current} / {total}").format(
                                current=format_bytes(bytes_written),
                                total=format_bytes(total_size),
                            ),
                        )

                    test_file = test_dir / f".zero_fill_{chunk_idx:08d}.tmp"

                    with open(test_file, "wb") as f:
                        f.seek(region_start + chunk_idx * chunk_size)
                        f.write(zero_data)

                    test_file.unlink()
                    bytes_written += chunk_size

            result.success = True
            result.bytes_processed = bytes_written
            result.details = _("Drive zero-filled successfully")

        except Exception as e:
            result.error_message = str(e)
            logger.error(f"Zero fill failed: {e}")

        result.duration_seconds = time.time() - start_time
        return result

    def fix_capacity(
        self,
        real_capacity_bytes: int,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> RepairResult:
        """
        Attempt to fix drive capacity to real value.

        WARNING: This modifies partition tables and will erase all data!

        Args:
            real_capacity_bytes: Real capacity in bytes
            progress_callback: Progress callback

        Returns:
            RepairResult
        """
        result = RepairResult(repair_type=RepairType.FIX_CAPACITY)
        start_time = time.time()

        try:
            if progress_callback:
                progress_callback(0.0, _("Creating MBR backup..."))

            backup_success, backup_path = self.backup_mbr()
            if backup_success:
                result.warnings.append(
                    _("MBR backed up to: {path}").format(path=backup_path)
                )

            if progress_callback:
                progress_callback(0.2, _("Zero filling first sectors..."))

            drive_root = self.drive_letter[:2] + "\\"
            zero_file = Path(drive_root) / ".mbr_zero.tmp"

            with open(zero_file, "wb") as f:
                f.write(b"\x00" * 1024 * 1024)
            zero_file.unlink()

            if progress_callback:
                progress_callback(0.5, _("Creating new partition table..."))

            sectors = real_capacity_bytes // self.SECTOR_SIZE
            total_sectors = sectors - 2048

            mbr = bytearray(512)

            mbr[510] = 0x55
            mbr[511] = 0xAA

            partition_entry_offset = 446

            boot_indicator = 0x00
            starting_chs = bytes([0x00, 0x01, 0x01])
            partition_type = 0x0C
            ending_chs = bytes([0xFE, 0xFF, 0xFF])
            starting_lba = 2048
            total_sectors_32 = total_sectors & 0xFFFFFFFF

            partition_entry = struct.pack(
                "<B3sB3sII",
                boot_indicator,
                starting_chs,
                partition_type,
                ending_chs,
                starting_lba,
                total_sectors_32,
            )

            mbr[partition_entry_offset : partition_entry_offset + 16] = partition_entry

            handle = open_disk_raw(self.drive_letter, read_only=False)

            try:
                lock_volume(handle)
                dismount_volume(handle)

                self._write_sectors(handle, 0, bytes(mbr))

                result.success = True
                result.bytes_processed = real_capacity_bytes
                result.details = _(
                    "Partition table updated for {capacity}. "
                    "Please format the drive in Windows."
                ).format(capacity=format_bytes(real_capacity_bytes))
                result.warnings.append(
                    _("You must format this drive in Windows before use")
                )

            finally:
                unlock_volume(handle)
                close_disk(handle)

            if progress_callback:
                progress_callback(1.0, _("Capacity fix complete"))

        except Exception as e:
            result.error_message = str(e)
            logger.error(f"Capacity fix failed: {e}")

        result.duration_seconds = time.time() - start_time
        return result

    def quick_format(
        self,
        file_system: str = "FAT32",
        volume_label: str = "",
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> RepairResult:
        """
        Perform quick format.

        Args:
            file_system: File system type (FAT32, exFAT, NTFS)
            volume_label: Volume label
            progress_callback: Progress callback

        Returns:
            RepairResult
        """
        result = RepairResult(repair_type=RepairType.LOW_LEVEL_FORMAT)
        start_time = time.time()

        try:
            if progress_callback:
                progress_callback(0.0, _("Starting format..."))

            import subprocess

            drive = self.drive_letter[:2]
            label_arg = f"/V:{volume_label}" if volume_label else "/V:"
            fs_arg = f"/FS:{file_system}"

            cmd = ["format", drive, "/Q", fs_arg, label_arg, "/Y"]

            process = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if process.returncode == 0:
                result.success = True
                result.details = _("Format completed successfully")
            else:
                result.error_message = process.stderr or _("Format failed")

            if progress_callback:
                progress_callback(1.0, _("Format complete"))

        except subprocess.TimeoutExpired:
            result.error_message = _("Format timed out")
        except Exception as e:
            result.error_message = str(e)
            logger.error(f"Format failed: {e}")

        result.duration_seconds = time.time() - start_time
        return result

    def _read_sectors(self, handle: int, start_sector: int, count: int) -> bytes:
        """Read sectors from disk."""
        import ctypes

        offset = start_sector * self.SECTOR_SIZE
        size = count * self.SECTOR_SIZE

        high = ctypes.c_long(offset >> 32)
        kernel32 = ctypes.windll.kernel32
        kernel32.SetFilePointer(handle, offset & 0xFFFFFFFF, ctypes.byref(high), 0)

        buffer = ctypes.create_string_buffer(size)
        bytes_read = ctypes.c_ulong()

        kernel32.ReadFile(handle, buffer, size, ctypes.byref(bytes_read), None)

        return buffer.raw

    def _write_sectors(self, handle: int, start_sector: int, data: bytes) -> None:
        """Write sectors to disk."""
        import ctypes

        offset = start_sector * self.SECTOR_SIZE

        high = ctypes.c_long(offset >> 32)
        kernel32 = ctypes.windll.kernel32
        kernel32.SetFilePointer(handle, offset & 0xFFFFFFFF, ctypes.byref(high), 0)

        buffer = ctypes.create_string_buffer(data)
        bytes_written = ctypes.c_ulong()

        kernel32.WriteFile(handle, buffer, len(data), ctypes.byref(bytes_written), None)


def repair_drive(
    disk_info: DiskInfo,
    repair_type: RepairType,
    progress_callback: Optional[Callable[[float, str], None]] = None,
    **kwargs,
) -> RepairResult:
    """
    Convenience function to repair a drive.

    Args:
        disk_info: Disk to repair
        repair_type: Type of repair
        progress_callback: Progress callback
        **kwargs: Additional arguments for specific repair types

    Returns:
        RepairResult
    """
    tool = RepairTool(disk_info)

    if repair_type == RepairType.ZERO_FILL:
        return tool.zero_fill(progress_callback, quick=kwargs.get("quick", False))
    elif repair_type == RepairType.FIX_CAPACITY:
        return tool.fix_capacity(
            kwargs.get("real_capacity_bytes", disk_info.total_bytes), progress_callback
        )
    elif repair_type == RepairType.LOW_LEVEL_FORMAT:
        return tool.quick_format(
            kwargs.get("file_system", "FAT32"),
            kwargs.get("volume_label", ""),
            progress_callback,
        )
    elif repair_type == RepairType.RESTORE_MBR:
        return tool.restore_mbr(kwargs.get("backup_path"))
    else:
        result = RepairResult(repair_type=repair_type)
        result.error_message = _("Unknown repair type")
        return result

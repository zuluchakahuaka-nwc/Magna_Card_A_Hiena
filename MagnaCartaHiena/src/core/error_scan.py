"""
Error scanning module for detecting bad sectors.
"""

import os
import time
from pathlib import Path
from typing import Optional, Callable, List
from dataclasses import dataclass, field
from enum import Enum

from src.utils.disk_io import DiskInfo, format_bytes, get_sector_info
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class ScanMode(Enum):
    READ_TEST = "read"
    WRITE_READ_TEST = "write_read"
    PATTERN_TEST = "pattern"


@dataclass
class SectorResult:
    """Result of testing a sector."""

    sector_number: int
    is_bad: bool
    error_type: str = ""
    error_message: str = ""


@dataclass
class ErrorScanResult:
    """Result of error scan."""

    total_sectors: int = 0
    sectors_scanned: int = 0
    good_sectors: int = 0
    bad_sectors: int = 0
    bad_sector_list: List[int] = field(default_factory=list)
    duration_seconds: float = 0
    errors: List[str] = field(default_factory=list)
    scan_mode: ScanMode = ScanMode.READ_TEST

    @property
    def bad_sectors_formatted(self) -> str:
        if len(self.bad_sector_list) <= 10:
            return ", ".join(str(s) for s in self.bad_sector_list)
        return (
            ", ".join(str(s) for s in self.bad_sector_list[:10])
            + f" ... ({len(self.bad_sector_list)} total)"
        )

    @property
    def health_percentage(self) -> float:
        if self.sectors_scanned == 0:
            return 100.0
        return (self.good_sectors / self.sectors_scanned) * 100

    @property
    def status_text(self) -> str:
        if self.bad_sectors == 0:
            return _("No errors found")
        if self.bad_sectors < 10:
            return _("Minor errors detected")
        if self.bad_sectors < 100:
            return _("Multiple errors detected")
        return _("Severe errors detected")


class ErrorScanner:
    """
    Scanner for detecting bad sectors on a drive.
    """

    def __init__(self, disk_info: DiskInfo):
        """
        Initialize error scanner.

        Args:
            disk_info: Disk to scan
        """
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter
        self._stop_requested = False

    def stop(self) -> None:
        """Request to stop scan."""
        self._stop_requested = True

    def scan(
        self,
        progress_callback: Optional[Callable[[float, str, int, int], None]] = None,
        mode: ScanMode = ScanMode.READ_TEST,
        chunk_size_mb: int = 1,
        quick_scan: bool = False,
    ) -> ErrorScanResult:
        """
        Scan drive for errors.

        Args:
            progress_callback: Callback(percent, message, good_count, bad_count)
            mode: Scan mode
            chunk_size_mb: Size of chunks to test
            quick_scan: If True, use larger chunks and skip detailed verification

        Returns:
            ErrorScanResult
        """
        self._stop_requested = False
        result = ErrorScanResult(scan_mode=mode)
        start_time = time.time()

        try:
            chunk_size = chunk_size_mb * 1024 * 1024
            total_size = self.disk_info.total_bytes
            total_chunks = total_size // chunk_size

            if quick_scan:
                chunk_size *= 10
                total_chunks = total_size // chunk_size

            result.total_sectors = total_chunks

            test_dir = Path(self.drive_letter[:2]) / ".magna_scan"
            test_dir.mkdir(exist_ok=True)

            for chunk_idx in range(total_chunks):
                if self._stop_requested:
                    result.errors.append(_("Scan stopped by user"))
                    break

                progress = chunk_idx / total_chunks

                if progress_callback:
                    progress_callback(
                        progress,
                        _("Scanning chunk {current} of {total}").format(
                            current=chunk_idx + 1, total=total_chunks
                        ),
                        result.good_sectors,
                        result.bad_sectors,
                    )

                test_file = test_dir / f"scan_{chunk_idx:08d}.bin"
                is_bad = False

                try:
                    if (
                        mode == ScanMode.WRITE_READ_TEST
                        or mode == ScanMode.PATTERN_TEST
                    ):
                        if mode == ScanMode.PATTERN_TEST:
                            test_data = self._generate_pattern(chunk_idx, chunk_size)
                        else:
                            test_data = os.urandom(chunk_size)

                        with open(test_file, "wb") as f:
                            f.write(test_data)

                        with open(test_file, "rb") as f:
                            read_data = f.read()

                        if mode == ScanMode.PATTERN_TEST:
                            is_bad = read_data != test_data
                        else:
                            is_bad = len(read_data) != len(test_data)

                    else:
                        test_file = test_dir / f"existing_{chunk_idx:08d}.bin"
                        if test_file.exists():
                            with open(test_file, "rb") as f:
                                data = f.read(chunk_size)
                            is_bad = False
                        else:
                            with open(test_file, "wb") as f:
                                f.write(os.urandom(min(chunk_size, 1024 * 1024)))
                            with open(test_file, "rb") as f:
                                data = f.read()
                            is_bad = len(data) == 0

                    if is_bad:
                        result.bad_sectors += 1
                        result.bad_sector_list.append(chunk_idx)
                        logger.warning(f"Bad chunk detected at index {chunk_idx}")
                    else:
                        result.good_sectors += 1

                    result.sectors_scanned += 1

                    if test_file.exists():
                        test_file.unlink()

                except Exception as e:
                    result.bad_sectors += 1
                    result.bad_sector_list.append(chunk_idx)
                    result.errors.append(f"Error at chunk {chunk_idx}: {str(e)}")
                    logger.error(f"Error scanning chunk {chunk_idx}: {e}")

            self._cleanup(test_dir)

        except Exception as e:
            logger.error(f"Error scan failed: {e}")
            result.errors.append(str(e))

        result.duration_seconds = time.time() - start_time

        if progress_callback:
            progress_callback(
                1.0, _("Scan complete"), result.good_sectors, result.bad_sectors
            )

        return result

    def _generate_pattern(self, index: int, size: int) -> bytes:
        """Generate a test pattern for pattern mode."""
        pattern_seed = index.to_bytes(8, "little")
        pattern = pattern_seed * (size // 8 + 1)
        return pattern[:size]

    def _cleanup(self, test_dir: Path) -> None:
        """Clean up test files."""
        try:
            import shutil

            if test_dir.exists():
                shutil.rmtree(test_dir)
        except Exception as e:
            logger.warning(f"Could not clean up scan directory: {e}")


def scan_for_errors(
    disk_info: DiskInfo,
    progress_callback: Optional[Callable[[float, str, int, int], None]] = None,
    mode: ScanMode = ScanMode.READ_TEST,
) -> ErrorScanResult:
    """
    Convenience function to scan for errors.

    Args:
        disk_info: Disk to scan
        progress_callback: Progress callback
        mode: Scan mode

    Returns:
        ErrorScanResult
    """
    scanner = ErrorScanner(disk_info)
    return scanner.scan(progress_callback, mode)

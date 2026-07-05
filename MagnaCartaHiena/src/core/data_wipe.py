"""
Data destruction module implementing secure wipe algorithms.

German Police Algorithm (VSITR):
1. Pass 1: Write all zeros (0x00)
2. Pass 2: Write all ones (0xFF)
3. Pass 3: Write all zeros again (0x00)
4. Pass 4: Write random data
"""

import os
import time
import random
from pathlib import Path
from typing import Optional, Callable
from dataclasses import dataclass
from enum import Enum

from src.utils.disk_io import DiskInfo, format_bytes
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class WipeAlgorithm(Enum):
    GERMAN_POLICE = "german_police"
    QUICK_ZERO = "quick_zero"
    DOD_5220 = "dod_5220"


@dataclass
class WipeResult:
    result: bool = False
    algorithm: str = ""
    bytes_wiped: int = 0
    passes_completed: int = 0
    total_passes: int = 0
    duration_seconds: float = 0
    write_speed_mbps: float = 0
    error_message: str = ""
    cancelled: bool = False


class DataWiper:
    GERMAN_POLICE_PASSES = 4
    DOD_PASSES = 7

    def __init__(self, disk_info: DiskInfo):
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True
        logger.info("Stop requested for data wipe")

    def wipe(
        self,
        algorithm: WipeAlgorithm = WipeAlgorithm.GERMAN_POLICE,
        progress_callback: Optional[Callable[[float, str, int, int], None]] = None,
    ) -> WipeResult:
        self._stop_requested = False

        if algorithm == WipeAlgorithm.GERMAN_POLICE:
            return self._wipe_german_police(progress_callback)
        elif algorithm == WipeAlgorithm.QUICK_ZERO:
            return self._wipe_quick_zero(progress_callback)
        elif algorithm == WipeAlgorithm.DOD_5220:
            return self._wipe_dod(progress_callback)
        else:
            return WipeResult(result=False, error_message=_("Unknown algorithm"))

    def _wipe_german_police(
        self, progress_callback: Optional[Callable[[float, str, int, int], None]]
    ) -> WipeResult:
        result = WipeResult(
            algorithm="German Police (VSITR)",
            total_passes=self.GERMAN_POLICE_PASSES,
        )

        start_time = time.time()
        total_bytes = 0
        drive_root = self.drive_letter[:2] + "\\"
        wipe_file = Path(drive_root) / ".wipe_data.bin"

        passes = [
            (b"\x00", _("Pass 1: Writing zeros...")),
            (b"\xff", _("Pass 2: Writing ones...")),
            (b"\x00", _("Pass 3: Writing zeros...")),
            (None, _("Pass 4: Writing random data...")),
        ]

        try:
            for pass_num, (pattern, message) in enumerate(passes, 1):
                if self._stop_requested:
                    result.cancelled = True
                    result.error_message = _("Wipe cancelled by user")
                    break

                if progress_callback:
                    progress_callback((pass_num - 1) / 4, message, pass_num, 4)

                pass_bytes = self._write_pass(wipe_file, pattern)
                total_bytes += pass_bytes
                result.passes_completed = pass_num

            if not result.cancelled:
                if wipe_file.exists():
                    wipe_file.unlink()
                result.result = True

        except Exception as e:
            result.error_message = str(e)
            logger.error(f"Data wipe failed: {e}")

        result.duration_seconds = time.time() - start_time
        result.bytes_wiped = total_bytes

        if result.duration_seconds > 0:
            result.write_speed_mbps = (total_bytes / result.duration_seconds) / (
                1024 * 1024
            )

        return result

    def _wipe_quick_zero(
        self, progress_callback: Optional[Callable[[float, str, int, int], None]]
    ) -> WipeResult:
        result = WipeResult(algorithm="Quick Zero", total_passes=1)

        start_time = time.time()
        drive_root = self.drive_letter[:2] + "\\"
        wipe_file = Path(drive_root) / ".wipe_data.bin"

        try:
            if progress_callback:
                progress_callback(0, _("Writing zeros..."), 1, 1)

            total_bytes = self._write_pass(wipe_file, b"\x00")
            result.passes_completed = 1
            result.bytes_wiped = total_bytes
            result.result = True

            if wipe_file.exists():
                wipe_file.unlink()

        except Exception as e:
            result.error_message = str(e)

        result.duration_seconds = time.time() - start_time

        if result.duration_seconds > 0:
            result.write_speed_mbps = (result.bytes_wiped / result.duration_seconds) / (
                1024 * 1024
            )

        return result

    def _wipe_dod(
        self, progress_callback: Optional[Callable[[float, str, int, int], None]]
    ) -> WipeResult:
        result = WipeResult(algorithm="DoD 5220.22-M", total_passes=self.DOD_PASSES)

        start_time = time.time()
        total_bytes = 0
        drive_root = self.drive_letter[:2] + "\\"
        wipe_file = Path(drive_root) / ".wipe_data.bin"

        passes = [
            (b"\x00", _("Pass 1: Writing zeros...")),
            (b"\xff", _("Pass 2: Writing ones...")),
            (None, _("Pass 3: Writing random data...")),
            (b"\x00", _("Pass 4: Writing zeros...")),
            (b"\xff", _("Pass 5: Writing ones...")),
            (None, _("Pass 6: Writing random data...")),
            (b"\x00", _("Pass 7: Writing zeros...")),
        ]

        try:
            for pass_num, (pattern, message) in enumerate(passes, 1):
                if self._stop_requested:
                    result.cancelled = True
                    result.error_message = _("Wipe cancelled by user")
                    break

                if progress_callback:
                    progress_callback((pass_num - 1) / 7, message, pass_num, 7)

                pass_bytes = self._write_pass(wipe_file, pattern)
                total_bytes += pass_bytes
                result.passes_completed = pass_num

            if not result.cancelled:
                if wipe_file.exists():
                    wipe_file.unlink()
                result.result = True

        except Exception as e:
            result.error_message = str(e)

        result.duration_seconds = time.time() - start_time
        result.bytes_wiped = total_bytes

        if result.duration_seconds > 0:
            result.write_speed_mbps = (total_bytes / result.duration_seconds) / (
                1024 * 1024
            )

        return result

    def _write_pass(self, file_path: Path, pattern: Optional[bytes]) -> int:
        chunk_size = 1024 * 1024
        free_space = self.disk_info.free_bytes

        if pattern is None:
            chunk = os.urandom(chunk_size)
        else:
            chunk = pattern * chunk_size

        bytes_written = 0

        with open(file_path, "wb") as f:
            while bytes_written < free_space:
                if self._stop_requested:
                    break

                write_size = min(chunk_size, free_space - bytes_written)

                if pattern is None:
                    data = os.urandom(write_size)
                else:
                    data = (pattern * (write_size // len(pattern) + 1))[:write_size]

                f.write(data)
                bytes_written += write_size

        return bytes_written


def wipe_data(
    disk_info: DiskInfo,
    algorithm: WipeAlgorithm = WipeAlgorithm.GERMAN_POLICE,
    progress_callback: Optional[Callable[[float, str, int, int], None]] = None,
) -> WipeResult:
    wiper = DataWiper(disk_info)
    return wiper.wipe(algorithm, progress_callback)

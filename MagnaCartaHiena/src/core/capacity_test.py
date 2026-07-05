"""
Fake flash detection module.

This module implements the algorithm to detect fake flash drives
that report false capacity. The algorithm works by:
1. Writing unique signatures to blocks across the drive
2. Reading back and verifying each signature
3. Detecting cyclic overwrite patterns (signature of fake drives)
"""

import os
import struct
import time
import hashlib
import subprocess
import re
from pathlib import Path
from typing import Optional, Callable, Dict, List, Tuple, BinaryIO, Union
from dataclasses import dataclass, field
from enum import Enum
import tempfile
import json

from src.utils.disk_io import DiskInfo, format_bytes
from src.utils.logger import get_logger
from src.utils.i18n import _, n_

logger = get_logger(__name__)

try:
    from src.core.raw_capacity_test import (
        RawDiskCapacityTester,
        RawCapacityTestResult,
        RawTestPhase,
    )

    RAW_ACCESS_AVAILABLE = True
except ImportError:
    RAW_ACCESS_AVAILABLE = False
    logger.warning("Raw disk access not available")


class TestMode(Enum):
    """Test mode selection."""

    AUTO = "auto"
    FILE_SYSTEM = "file_system"
    RAW_DISK = "raw_disk"


@dataclass
class UnifiedTestResult:
    """Unified result for both file system and raw disk tests."""

    is_fake: bool = False
    claimed_capacity: int = 0
    real_capacity: int = 0
    claimed_capacity_formatted: str = ""
    real_capacity_formatted: str = ""
    blocks_tested: int = 0
    blocks_passed: int = 0
    blocks_failed: int = 0
    errors_found: int = 0
    first_failure_offset: int = 0
    duration_seconds: float = 0
    write_speed_mbps: float = 0
    read_speed_mbps: float = 0
    test_mode: TestMode = TestMode.AUTO
    use_raw_access: bool = False
    volume_locked: bool = False
    volume_dismounted: bool = False
    error_messages: List[str] = field(default_factory=list)

    @property
    def status_text(self) -> str:
        if self.is_fake:
            return _("FAKE DETECTED")
        return _("GENUINE")

    @property
    def summary(self) -> str:
        mode_str = "Raw Disk" if self.use_raw_access else "File System"
        if self.is_fake:
            return _(
                "{mode}: Fake drive detected! Claimed: {claimed}, Real: ~{real}"
            ).format(
                mode=mode_str,
                claimed=self.claimed_capacity_formatted,
                real=self.real_capacity_formatted,
            )
        return _("{mode}: Drive is genuine. Capacity: {capacity}").format(
            mode=mode_str, capacity=self.claimed_capacity_formatted
        )


class UnifiedCapacityTester:
    """
    Unified capacity tester that automatically selects between file system
    and raw disk access based on disk conditions.
    """

    def __init__(self, disk_info: DiskInfo, test_mode: TestMode = TestMode.AUTO):
        """
        Initialize unified capacity tester.

        Args:
            disk_info: DiskInfo object for the drive to test
            test_mode: Test mode to use (AUTO, FILE_SYSTEM, or RAW_DISK)
        """
        self.disk_info = disk_info
        self.test_mode = test_mode
        self._stop_requested = False

    def stop(self) -> None:
        """Request to stop the test."""
        self._stop_requested = True
        logger.info("Stop requested for unified capacity test")

    def _should_use_raw_access(self) -> bool:
        """Determine if raw disk access should be used."""
        if not RAW_ACCESS_AVAILABLE:
            logger.info("Raw disk access not available, using file system mode")
            return False

        if self.test_mode == TestMode.RAW_DISK:
            logger.info("Raw disk access explicitly requested")
            return True

        if self.test_mode == TestMode.FILE_SYSTEM:
            logger.info("File system mode explicitly requested")
            return False

        # Auto mode: check disk conditions
        if self.disk_info.has_errors:
            logger.info("Disk has errors, using raw disk access")
            return True

        if self.disk_info.free_bytes == 0:
            logger.info("Disk is full, using raw disk access")
            return True

        logger.info("Disk appears healthy, using file system mode")
        return False

    def run_test(
        self,
        progress_callback: Optional[Callable[[float, str, object], None]] = None,
        block_size_mb: int = 1,
        quick_test: bool = False,
    ) -> UnifiedTestResult:
        """
        Run capacity test with automatic mode selection.

        Args:
            progress_callback: Callback for progress updates
            block_size_mb: Block size in MB
            quick_test: If True, only test first 10% of drive

        Returns:
            UnifiedTestResult with test results
        """
        use_raw = self._should_use_raw_access()
        logger.info(f"Test mode selected: {'Raw Disk' if use_raw else 'File System'}")

        if use_raw:
            return self._run_raw_test(progress_callback, block_size_mb, quick_test)
        else:
            return self._run_filesystem_test(
                progress_callback, block_size_mb, quick_test
            )

    def _run_raw_test(
        self,
        progress_callback: Optional[Callable[[float, str, object], None]],
        block_size_mb: int,
        quick_test: bool,
    ) -> UnifiedTestResult:
        """Run raw disk capacity test."""
        if not RAW_ACCESS_AVAILABLE:
            raise RuntimeError("Raw disk access not available")

        from src.core.raw_capacity_test import RawDiskCapacityTester, RawTestPhase

        tester = RawDiskCapacityTester(self.disk_info)

        def wrapper_callback(percent: float, message: str, phase: object):
            if progress_callback:
                progress_callback(percent, message, phase)

        raw_result = tester.run_full_test(
            progress_callback=wrapper_callback,
            block_size_mb=block_size_mb,
            quick_test=quick_test,
        )

        return UnifiedTestResult(
            is_fake=raw_result.is_fake,
            claimed_capacity=raw_result.claimed_capacity,
            real_capacity=raw_result.real_capacity,
            claimed_capacity_formatted=raw_result.claimed_capacity_formatted,
            real_capacity_formatted=raw_result.real_capacity_formatted,
            blocks_tested=raw_result.blocks_tested,
            blocks_passed=raw_result.blocks_passed,
            blocks_failed=raw_result.blocks_failed,
            errors_found=raw_result.errors_found,
            first_failure_offset=raw_result.first_failure_offset,
            duration_seconds=raw_result.duration_seconds,
            write_speed_mbps=raw_result.write_speed_mbps,
            read_speed_mbps=raw_result.read_speed_mbps,
            test_mode=TestMode.RAW_DISK,
            use_raw_access=True,
            volume_locked=raw_result.volume_locked,
            volume_dismounted=raw_result.volume_dismounted,
            error_messages=raw_result.error_messages,
        )

    def _run_filesystem_test(
        self,
        progress_callback: Optional[Callable[[float, str, object], None]],
        block_size_mb: int,
        quick_test: bool,
    ) -> UnifiedTestResult:
        """Run file system capacity test."""
        tester = CapacityTester(self.disk_info)

        def wrapper_callback(percent: float, message: str, phase: TestPhase):
            if progress_callback:
                progress_callback(percent, message, phase)

        fs_result = tester.run_full_test(
            progress_callback=wrapper_callback,
            block_size_mb=block_size_mb,
            quick_test=quick_test,
        )

        return UnifiedTestResult(
            is_fake=fs_result.is_fake,
            claimed_capacity=fs_result.claimed_capacity,
            real_capacity=fs_result.real_capacity,
            claimed_capacity_formatted=fs_result.claimed_capacity_formatted,
            real_capacity_formatted=fs_result.real_capacity_formatted,
            blocks_tested=fs_result.blocks_tested,
            blocks_passed=fs_result.blocks_passed,
            blocks_failed=fs_result.blocks_failed,
            errors_found=fs_result.errors_found,
            first_failure_offset=fs_result.first_failure_offset,
            duration_seconds=fs_result.duration_seconds,
            write_speed_mbps=fs_result.write_speed_mbps,
            read_speed_mbps=fs_result.read_speed_mbps,
            test_mode=TestMode.FILE_SYSTEM,
            use_raw_access=False,
            volume_locked=False,
            volume_dismounted=False,
            error_messages=fs_result.error_messages,
        )


def test_capacity_unified(
    disk_info: DiskInfo,
    progress_callback: Optional[Callable[[float, str, object], None]] = None,
    quick: bool = False,
    test_mode: TestMode = TestMode.AUTO,
) -> UnifiedTestResult:
    """
    Convenience function to run capacity test with automatic mode selection.

    Args:
        disk_info: Disk to test
        progress_callback: Progress callback
        quick: Run quick test
        test_mode: Test mode (AUTO, FILE_SYSTEM, RAW_DISK)

    Returns:
        UnifiedTestResult
    """
    tester = UnifiedCapacityTester(disk_info, test_mode)
    return tester.run_test(progress_callback, block_size_mb=1, quick_test=quick)


class TestPhase(Enum):
    IDLE = "idle"
    PREPARING = "preparing"
    WRITING = "writing"
    VERIFYING = "verifying"
    ANALYZING = "analyzing"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class BlockResult:
    """Result of testing a single block."""

    block_index: int
    offset: int
    signature: bytes
    write_success: bool
    read_success: bool
    verified: bool
    error_message: str = ""
    write_time_ms: float = 0
    read_time_ms: float = 0


@dataclass
class CapacityTestResult:
    """Result of capacity test."""

    is_fake: bool = False
    claimed_capacity: int = 0
    real_capacity: int = 0
    claimed_capacity_formatted: str = ""
    real_capacity_formatted: str = ""
    blocks_tested: int = 0
    blocks_passed: int = 0
    blocks_failed: int = 0
    errors_found: int = 0
    first_failure_offset: int = 0
    cycle_detected_at: int = 0
    duration_seconds: float = 0
    write_speed_mbps: float = 0
    read_speed_mbps: float = 0
    error_messages: List[str] = field(default_factory=list)
    block_results: List[BlockResult] = field(default_factory=list)

    @property
    def status_text(self) -> str:
        if self.is_fake:
            return _("FAKE DETECTED")
        return _("GENUINE")

    @property
    def summary(self) -> str:
        if self.is_fake:
            return _(
                "Fake drive detected! Claimed capacity: {claimed}, Real capacity: ~{real}"
            ).format(
                claimed=self.claimed_capacity_formatted,
                real=self.real_capacity_formatted,
            )
        return _("Drive is genuine. Capacity: {capacity}").format(
            capacity=self.claimed_capacity_formatted
        )


class CapacityTester:
    """
    Tester for detecting fake flash drives.
    """

    SIGNATURE_SIZE = 55
    BLOCK_SIZE = 1024 * 1024

    def __init__(self, disk_info: DiskInfo):
        """
        Initialize capacity tester.

        Args:
            disk_info: DiskInfo object for the drive to test
        """
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter

        self._phase = TestPhase.IDLE
        self._stop_requested = False
        self._results: List[BlockResult] = []
        self._signatures: Dict[int, bytes] = {}
        self._temp_file = None

    @property
    def phase(self) -> TestPhase:
        return self._phase

    def stop(self) -> None:
        """Request to stop the test."""
        self._stop_requested = True
        logger.info("Stop requested for capacity test")

    def run_full_test(
        self,
        progress_callback: Optional[Callable[[float, str, TestPhase], None]] = None,
        block_size_mb: int = 1,
        quick_test: bool = False,
    ) -> CapacityTestResult:
        """
        Run full capacity test with immediate verification.

        Writes and immediately verifies each block to detect fake drives quickly.

        Args:
            progress_callback: Callback for progress updates (percent, message, phase)
            block_size_mb: Block size in MB
            quick_test: If True, only test first 10% of drive

        Returns:
            CapacityTestResult with test results
        """
        self._stop_requested = False
        self._results = []
        self._signatures = {}

        result = CapacityTestResult(
            claimed_capacity=self.disk_info.total_bytes,
            claimed_capacity_formatted=format_bytes(self.disk_info.total_bytes),
        )

        start_time = time.time()
        total_write_time = 0.0
        total_read_time = 0.0
        bytes_written = 0
        bytes_read = 0
        early_stop = False
        consecutive_errors = 0
        MAX_CONSECUTIVE_ERRORS = 10
        LOG_INTERVAL = 100

        try:
            drive_root = self.drive_letter[:2] + "\\"
            test_dir = Path(drive_root) / ".magna_test"

            self._set_phase(
                TestPhase.PREPARING, progress_callback, _("Preparing test...")
            )

            if progress_callback:
                progress_callback(
                    0.0, _("Creating test directory..."), TestPhase.PREPARING
                )

            test_dir.mkdir(exist_ok=True)

            block_size = block_size_mb * 1024 * 1024
            total_blocks = self.disk_info.total_bytes // block_size

            if quick_test:
                total_blocks = max(1, int(total_blocks * 0.1))

            result.blocks_tested = total_blocks
            logger.info(
                f"Starting capacity test: {total_blocks} blocks, {block_size_mb}MB each"
            )

            self._set_phase(
                TestPhase.WRITING, progress_callback, _("Writing and verifying...")
            )

            for block_idx in range(total_blocks):
                if self._stop_requested:
                    result.error_messages.append(_("Test stopped by user"))
                    logger.info("Test stopped by user request")
                    break

                if early_stop:
                    logger.info(f"Early stop triggered at block {block_idx}")
                    break

                progress = (block_idx / total_blocks) * 0.9
                if progress_callback:
                    progress_callback(
                        progress,
                        _("Testing block {current} of {total}").format(
                            current=block_idx + 1, total=total_blocks
                        ),
                        TestPhase.WRITING,
                    )

                if block_idx % LOG_INTERVAL == 0:
                    logger.info(
                        f"Progress: block {block_idx}/{total_blocks} ({progress * 100:.1f}%)"
                    )

                offset = block_idx * block_size
                signature = self._generate_signature(block_idx, offset)
                self._signatures[block_idx] = signature

                test_file = test_dir / f"test_{block_idx:08d}.bin"

                block_result = BlockResult(
                    block_index=block_idx,
                    offset=offset,
                    signature=signature,
                    write_success=False,
                    read_success=False,
                    verified=False,
                )

                try:
                    write_start = time.perf_counter()

                    with open(test_file, "wb") as f:
                        f.write(signature)
                        padding_size = block_size - len(signature)
                        if padding_size > 0:
                            f.write(os.urandom(padding_size))

                    write_time = (time.perf_counter() - write_start) * 1000
                    block_result.write_success = True
                    block_result.write_time_ms = write_time
                    total_write_time += write_time / 1000
                    bytes_written += block_size

                    read_start = time.perf_counter()

                    with open(test_file, "rb") as f:
                        read_data = f.read(len(signature))

                    read_time = (time.perf_counter() - read_start) * 1000
                    block_result.read_success = True
                    block_result.read_time_ms = read_time
                    total_read_time += read_time / 1000
                    bytes_read += len(read_data)

                    if read_data == signature:
                        block_result.verified = True
                        result.blocks_passed += 1
                        consecutive_errors = 0
                    else:
                        block_result.verified = False
                        result.blocks_failed += 1
                        result.errors_found += 1
                        consecutive_errors += 1

                        if result.first_failure_offset == 0:
                            result.first_failure_offset = offset

                        result.error_messages.append(
                            f"Verification failed at block {block_idx}"
                        )
                        logger.warning(f"Verification failed at block {block_idx}")

                        if self._check_for_cycle(block_idx, read_data, result):
                            early_stop = True
                            logger.info(
                                f"Fake drive cycle detected, stopping test at block {block_idx}"
                            )
                        elif consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                            logger.warning(
                                f"Too many consecutive verification errors ({consecutive_errors}), stopping test"
                            )
                            early_stop = True
                            result.is_fake = True
                            result.real_capacity = result.blocks_passed * block_size
                            result.real_capacity_formatted = format_bytes(
                                result.real_capacity
                            )

                except Exception as e:
                    block_result.write_success = False
                    block_result.error_message = str(e)
                    result.errors_found += 1
                    result.blocks_failed += 1
                    consecutive_errors += 1
                    result.error_messages.append(f"Error at block {block_idx}: {e}")
                    logger.error(f"Error at block {block_idx}: {e}")

                    if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                        logger.warning(
                            f"Too many consecutive errors ({consecutive_errors}), stopping test"
                        )
                        early_stop = True
                        result.is_fake = True
                        result.real_capacity = result.blocks_passed * block_size
                        result.real_capacity_formatted = format_bytes(
                            result.real_capacity
                        )
                        result.error_messages.append(
                            f"Fake drive detected: write errors after {result.blocks_passed} blocks (~{result.real_capacity_formatted})"
                        )

                self._results.append(block_result)

            if result.errors_found > 0 and not result.is_fake:
                self._run_chkdsk_analysis(result, block_size)

            self._set_phase(
                TestPhase.ANALYZING, progress_callback, _("Analyzing results...")
            )

            self._analyze_results(result)

            self._cleanup(test_dir)

            self._set_phase(TestPhase.COMPLETE, progress_callback, _("Test complete"))
            logger.info(
                f"Capacity test completed: {result.blocks_passed} passed, {result.blocks_failed} failed, is_fake={result.is_fake}"
            )

        except Exception as e:
            logger.error(f"Capacity test failed: {e}")
            result.error_messages.append(str(e))
            self._set_phase(TestPhase.ERROR, progress_callback, str(e))

        result.duration_seconds = time.time() - start_time
        result.block_results = self._results

        if total_write_time > 0:
            result.write_speed_mbps = (bytes_written / total_write_time) / (1024 * 1024)
        if total_read_time > 0:
            result.read_speed_mbps = (bytes_read / total_read_time) / (1024 * 1024)

        return result

    def run_quick_test(
        self,
        progress_callback: Optional[Callable[[float, str, TestPhase], None]] = None,
    ) -> CapacityTestResult:
        """
        Run quick test (10% of drive).

        Args:
            progress_callback: Progress callback

        Returns:
            CapacityTestResult
        """
        return self.run_full_test(progress_callback, quick_test=True)

    def _generate_signature(self, block_index: int, offset: int) -> bytes:
        """Generate unique signature for a block."""
        magic = b"MCHTEST"
        timestamp = int(time.time())
        random_bytes = os.urandom(16)

        data = struct.pack(
            "<7sIIQ16s", magic, block_index, timestamp, offset, random_bytes
        )

        checksum = hashlib.sha256(data).digest()[:16]

        return data + checksum

    def _check_for_cycle(
        self, failed_block_idx: int, read_data: bytes, result: CapacityTestResult
    ) -> bool:
        """Check if read data matches a previous block's signature (cycle detection).

        Returns:
            True if cycle detected (fake drive), False otherwise
        """
        for prev_idx, prev_signature in self._signatures.items():
            if prev_idx < failed_block_idx and read_data == prev_signature:
                result.is_fake = True
                result.cycle_detected_at = failed_block_idx

                if result.real_capacity == 0:
                    block_size = self.BLOCK_SIZE
                    result.real_capacity = prev_idx * block_size
                    result.real_capacity_formatted = format_bytes(result.real_capacity)

                result.error_messages.append(
                    f"Cycle detected: Block {failed_block_idx} contains data from block {prev_idx}"
                )
                logger.warning(
                    f"Fake flash cycle detected at block {failed_block_idx}, "
                    f"matches block {prev_idx}"
                )
                return True
        return False

    def _analyze_results(self, result: CapacityTestResult) -> None:
        """Analyze test results to determine if drive is fake."""
        if result.is_fake:
            return

        failure_threshold = 0.05
        failure_rate = result.blocks_failed / max(1, result.blocks_tested)

        if failure_rate > failure_threshold:
            result.is_fake = True

            for block_result in self._results:
                if not block_result.verified:
                    block_size = self.BLOCK_SIZE
                    result.real_capacity = block_result.block_index * block_size
                    result.real_capacity_formatted = format_bytes(result.real_capacity)
                    break

            if result.real_capacity == 0:
                result.real_capacity = result.blocks_passed * self.BLOCK_SIZE
                result.real_capacity_formatted = format_bytes(result.real_capacity)

            logger.warning(
                f"High failure rate ({failure_rate * 100:.1f}%) suggests fake drive. "
                f"Estimated real capacity: {result.real_capacity_formatted}"
            )
        else:
            result.real_capacity = result.claimed_capacity
            result.real_capacity_formatted = result.claimed_capacity_formatted
            result.is_fake = False

    def _cleanup(self, test_dir: Path) -> None:
        """Clean up test files."""
        try:
            import shutil

            if test_dir.exists():
                shutil.rmtree(test_dir)
            logger.debug(f"Cleaned up test directory: {test_dir}")
        except Exception as e:
            logger.warning(f"Could not clean up test directory: {e}")

    def _run_chkdsk_analysis(self, result: CapacityTestResult, block_size: int) -> None:
        """
        Run chkdsk to find first corrupted file and determine real capacity.
        """
        drive_letter = self.drive_letter[:2]

        try:
            logger.info(
                f"Running chkdsk on {drive_letter} to analyze disk integrity..."
            )

            proc = subprocess.run(
                ["chkdsk", drive_letter],
                capture_output=True,
                text=True,
                timeout=300,
                encoding="cp866",
                errors="replace",
            )

            output = proc.stdout + proc.stderr

            pattern = r"\.magna_test[^)]*\((\d+)\)"
            matches = re.findall(pattern, output)

            if matches:
                first_corrupted = int(matches[0])
                real_capacity = first_corrupted * block_size
                result.real_capacity = real_capacity
                result.real_capacity_formatted = format_bytes(real_capacity)
                result.is_fake = True
                result.error_messages.append(
                    f"chkdsk found first corrupted file at block {first_corrupted} (~{result.real_capacity_formatted})"
                )
                logger.info(
                    f"chkdsk: first corrupted at block {first_corrupted}, real capacity ~{result.real_capacity_formatted}"
                )
            else:
                logger.warning("chkdsk did not find corrupted test files in output")

        except subprocess.TimeoutExpired:
            logger.error("chkdsk timed out")
        except Exception as e:
            logger.error(f"Error running chkdsk: {e}")

    def _count_written_files(self, test_dir: Path) -> int:
        """Count how many test files were successfully written."""
        try:
            if not test_dir.exists():
                return 0
            files = list(test_dir.glob("test_*.bin"))
            return len(files)
        except Exception as e:
            logger.error(f"Error counting files: {e}")
            return 0

    def _set_phase(
        self,
        phase: TestPhase,
        progress_callback: Optional[Callable[[float, str, TestPhase], None]],
        message: str = "",
    ) -> None:
        """Set current test phase."""
        self._phase = phase
        if progress_callback:
            progress_callback(-1, message, phase)


def test_capacity(
    disk_info: DiskInfo,
    progress_callback: Optional[Callable[[float, str, TestPhase], None]] = None,
    quick: bool = False,
) -> CapacityTestResult:
    """
    Convenience function to run capacity test.

    Args:
        disk_info: Disk to test
        progress_callback: Progress callback
        quick: Run quick test

    Returns:
        CapacityTestResult
    """
    tester = CapacityTester(disk_info)
    return tester.run_full_test(progress_callback, quick_test=quick)

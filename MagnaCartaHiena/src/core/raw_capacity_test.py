"""
Raw disk capacity testing module.

This module implements low-level capacity testing by writing directly to disk sectors,
bypassing the file system. This is useful for:
- Testing drives with corrupted file systems
- Detecting fake flash drives more reliably
- Working with unformatted drives
"""

import os
import struct
import time
import hashlib
from pathlib import Path
from typing import Optional, Callable, Dict, List, Tuple
from dataclasses import dataclass, field
from enum import Enum

from src.utils.disk_io import (
    open_disk_raw,
    close_disk,
    read_sector,
    write_sector,
    lock_volume,
    unlock_volume,
    dismount_volume,
    format_bytes,
    DiskInfo,
)
from src.utils.logger import get_logger
from src.utils.i18n import _, n_

logger = get_logger(__name__)


class RawTestPhase(Enum):
    IDLE = "idle"
    PREPARING = "preparing"
    LOCKING = "locking"
    WRITING = "writing"
    VERIFYING = "verifying"
    ANALYZING = "analyzing"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class RawBlockResult:
    """Result of testing a single block via raw disk access."""

    block_index: int
    sector: int
    signature: bytes
    write_success: bool
    read_success: bool
    verified: bool
    error_message: str = ""
    write_time_ms: float = 0
    read_time_ms: float = 0


@dataclass
class RawCapacityTestResult:
    """Result of raw disk capacity test."""

    is_fake: bool = False
    claimed_capacity: int = 0
    real_capacity: int = 0
    claimed_capacity_formatted: str = ""
    real_capacity_formatted: str = ""
    blocks_tested: int = 0
    blocks_passed: int = 0
    blocks_failed: int = 0
    sectors_tested: int = 0
    errors_found: int = 0
    first_failure_offset: int = 0
    first_failure_sector: int = 0
    cycle_detected_at: int = 0
    duration_seconds: float = 0
    write_speed_mbps: float = 0
    read_speed_mbps: float = 0
    use_raw_access: bool = True
    volume_locked: bool = False
    volume_dismounted: bool = False
    error_messages: List[str] = field(default_factory=list)
    block_results: List[RawBlockResult] = field(default_factory=list)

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


class RawDiskCapacityTester:
    """
    Raw disk capacity tester that writes directly to disk sectors.
    """

    SIGNATURE_SIZE = 64
    DEFAULT_BLOCK_SIZE_SECTORS = 2048  # 1MB (2048 * 512 bytes)
    SECTOR_SIZE = 512
    MAX_CONSECUTIVE_ERRORS = 5

    def __init__(self, disk_info: DiskInfo):
        """
        Initialize raw disk capacity tester.

        Args:
            disk_info: DiskInfo object for the drive to test
        """
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter
        self.device_path = f"\\\\.\\{self.drive_letter[:2]}"

        self._phase = RawTestPhase.IDLE
        self._stop_requested = False
        self._results: List[RawBlockResult] = []
        self._signatures: Dict[int, bytes] = {}
        self._handle: Optional[int] = None
        self._volume_locked = False
        self._volume_dismounted = False

    @property
    def phase(self) -> RawTestPhase:
        return self._phase

    def stop(self) -> None:
        """Request to stop the test."""
        self._stop_requested = True
        logger.info("Stop requested for raw capacity test")

    def run_full_test(
        self,
        progress_callback: Optional[Callable[[float, str, RawTestPhase], None]] = None,
        block_size_mb: int = 1,
        quick_test: bool = False,
        max_blocks: Optional[int] = None,
    ) -> RawCapacityTestResult:
        """
        Run full raw disk capacity test.

        Writes and verifies data directly to disk sectors, bypassing the file system.

        Args:
            progress_callback: Callback for progress updates (percent, message, phase)
            block_size_mb: Block size in MB (default 1MB)
            quick_test: If True, only test first 10% of drive
            max_blocks: Maximum number of blocks to test (None = test all)

        Returns:
            RawCapacityTestResult with test results
        """
        self._stop_requested = False
        self._results = []
        self._signatures = {}

        result = RawCapacityTestResult(
            claimed_capacity=self.disk_info.total_bytes,
            claimed_capacity_formatted=format_bytes(self.disk_info.total_bytes),
            use_raw_access=True,
        )

        start_time = time.time()
        total_write_time = 0.0
        total_read_time = 0.0
        bytes_written = 0
        bytes_read = 0
        early_stop = False
        consecutive_errors = 0

        try:
            self._set_phase(
                RawTestPhase.PREPARING,
                progress_callback,
                _("Preparing raw disk test..."),
            )

            if progress_callback:
                progress_callback(0.0, _("Opening disk..."), RawTestPhase.PREPARING)

            # Open disk for raw access
            self._handle = open_disk_raw(self.drive_letter, read_only=False)
            logger.info(f"Opened disk {self.drive_letter} for raw access")

            # Lock and dismount volume
            self._set_phase(
                RawTestPhase.LOCKING, progress_callback, _("Locking volume...")
            )

            if progress_callback:
                progress_callback(
                    0.0, _("Locking and dismounting volume..."), RawTestPhase.LOCKING
                )

            if lock_volume(self._handle):
                self._volume_locked = True
                logger.info("Volume locked successfully")
            else:
                logger.warning("Failed to lock volume, continuing anyway")

            if dismount_volume(self._handle):
                self._volume_dismounted = True
                logger.info("Volume dismounted successfully")
            else:
                logger.warning("Failed to dismount volume, continuing anyway")

            result.volume_locked = self._volume_locked
            result.volume_dismounted = self._volume_dismounted

            # Calculate test parameters
            block_size_bytes = block_size_mb * 1024 * 1024
            sectors_per_block = block_size_bytes // self.SECTOR_SIZE
            total_capacity = self.disk_info.total_bytes
            total_sectors = total_capacity // self.SECTOR_SIZE
            total_blocks = total_sectors // sectors_per_block

            if quick_test:
                total_blocks = max(1, int(total_blocks * 0.1))

            if max_blocks:
                total_blocks = min(total_blocks, max_blocks)

            result.blocks_tested = total_blocks
            result.sectors_tested = total_blocks * sectors_per_block

            logger.info(
                f"Starting raw disk capacity test: {total_blocks} blocks, "
                f"{block_size_mb}MB each, {sectors_per_block} sectors per block"
            )

            self._set_phase(
                RawTestPhase.WRITING, progress_callback, _("Writing and verifying...")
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
                        RawTestPhase.WRITING,
                    )

                start_sector = block_idx * sectors_per_block
                offset = start_sector * self.SECTOR_SIZE
                signature = self._generate_signature(block_idx, offset)
                self._signatures[block_idx] = signature

                block_result = RawBlockResult(
                    block_index=block_idx,
                    sector=start_sector,
                    signature=signature,
                    write_success=False,
                    read_success=False,
                    verified=False,
                )

                try:
                    # Write signature to first sector of the block
                    write_start = time.perf_counter()

                    signature_padded = signature.ljust(self.SECTOR_SIZE, b"\x00")
                    write_sector(self._handle, start_sector, signature_padded)

                    write_time = (time.perf_counter() - write_start) * 1000
                    block_result.write_success = True
                    block_result.write_time_ms = write_time
                    total_write_time += write_time / 1000
                    bytes_written += self.SECTOR_SIZE

                    # Read back and verify
                    read_start = time.perf_counter()

                    read_data = read_sector(
                        self._handle, start_sector, self.SECTOR_SIZE
                    )
                    read_data = read_data[
                        : self.SIGNATURE_SIZE
                    ]  # Only compare signature part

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
                            result.first_failure_sector = start_sector

                        result.error_messages.append(
                            f"Verification failed at block {block_idx} (sector {start_sector})"
                        )
                        logger.warning(
                            f"Verification failed at block {block_idx} (sector {start_sector})"
                        )

                        if self._check_for_cycle(block_idx, read_data, result):
                            early_stop = True
                            logger.info(
                                f"Fake drive cycle detected, stopping test at block {block_idx}"
                            )
                        elif consecutive_errors >= self.MAX_CONSECUTIVE_ERRORS:
                            logger.warning(
                                f"Too many consecutive verification errors ({consecutive_errors}), stopping test"
                            )
                            early_stop = True
                            result.is_fake = True
                            result.real_capacity = (
                                result.blocks_passed * block_size_bytes
                            )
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

                    if consecutive_errors >= self.MAX_CONSECUTIVE_ERRORS:
                        logger.warning(
                            f"Too many consecutive errors ({consecutive_errors}), stopping test"
                        )
                        early_stop = True
                        result.is_fake = True
                        result.real_capacity = result.blocks_passed * block_size_bytes
                        result.real_capacity_formatted = format_bytes(
                            result.real_capacity
                        )
                        result.error_messages.append(
                            f"Fake drive detected: write errors after {result.blocks_passed} blocks (~{result.real_capacity_formatted})"
                        )

                self._results.append(block_result)

            self._set_phase(
                RawTestPhase.ANALYZING, progress_callback, _("Analyzing results...")
            )

            self._analyze_results(result)

            self._set_phase(
                RawTestPhase.COMPLETE, progress_callback, _("Test complete")
            )
            logger.info(
                f"Raw disk capacity test completed: {result.blocks_passed} passed, "
                f"{result.blocks_failed} failed, is_fake={result.is_fake}"
            )

        except Exception as e:
            logger.error(f"Raw disk capacity test failed: {e}")
            result.error_messages.append(str(e))
            self._set_phase(RawTestPhase.ERROR, progress_callback, str(e))

        finally:
            # Cleanup: unlock and close
            self._cleanup()

        result.duration_seconds = time.time() - start_time
        result.block_results = self._results

        if total_write_time > 0:
            result.write_speed_mbps = (bytes_written / total_write_time) / (1024 * 1024)
        if total_read_time > 0:
            result.read_speed_mbps = (bytes_read / total_read_time) / (1024 * 1024)

        return result

    def _generate_signature(self, block_index: int, offset: int) -> bytes:
        """Generate unique signature for a block."""
        magic = b"RAWTEST"
        timestamp = int(time.time())
        random_bytes = os.urandom(32)

        data = struct.pack(
            "<7sIIQ32s", magic, block_index, timestamp, offset, random_bytes
        )

        checksum = hashlib.sha256(data).digest()[:23]

        return data + checksum

    def _check_for_cycle(
        self, failed_block_idx: int, read_data: bytes, result: RawCapacityTestResult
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
                    result.real_capacity = (
                        prev_idx * self.DEFAULT_BLOCK_SIZE_SECTORS * self.SECTOR_SIZE
                    )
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

    def _analyze_results(self, result: RawCapacityTestResult) -> None:
        """Analyze test results to determine if drive is fake."""
        if result.is_fake:
            return

        failure_threshold = 0.05
        failure_rate = result.blocks_failed / max(1, result.blocks_tested)

        if failure_rate > failure_threshold:
            result.is_fake = True

            for block_result in self._results:
                if not block_result.verified:
                    result.real_capacity = (
                        block_result.block_index
                        * self.DEFAULT_BLOCK_SIZE_SECTORS
                        * self.SECTOR_SIZE
                    )
                    result.real_capacity_formatted = format_bytes(result.real_capacity)
                    break

            if result.real_capacity == 0:
                result.real_capacity = (
                    result.blocks_passed
                    * self.DEFAULT_BLOCK_SIZE_SECTORS
                    * self.SECTOR_SIZE
                )
                result.real_capacity_formatted = format_bytes(result.real_capacity)

            logger.warning(
                f"High failure rate ({failure_rate * 100:.1f}%) suggests fake drive. "
                f"Estimated real capacity: {result.real_capacity_formatted}"
            )
        else:
            result.real_capacity = result.claimed_capacity
            result.real_capacity_formatted = result.claimed_capacity_formatted
            result.is_fake = False

    def _cleanup(self) -> None:
        """Clean up and release resources."""
        try:
            if self._volume_dismounted and self._handle:
                if unlock_volume(self._handle):
                    logger.info("Volume unlocked successfully")
                else:
                    logger.warning("Failed to unlock volume")

            if self._handle:
                close_disk(self._handle)
                self._handle = None
                logger.info("Disk handle closed")
        except Exception as e:
            logger.warning(f"Cleanup error: {e}")

    def _set_phase(
        self,
        phase: RawTestPhase,
        progress_callback: Optional[Callable[[float, str, RawTestPhase], None]],
        message: str = "",
    ) -> None:
        """Set current test phase."""
        self._phase = phase
        if progress_callback:
            progress_callback(-1, message, phase)


def test_raw_capacity(
    disk_info: DiskInfo,
    progress_callback: Optional[Callable[[float, str, RawTestPhase], None]] = None,
    quick: bool = False,
    max_blocks: Optional[int] = None,
) -> RawCapacityTestResult:
    """
    Convenience function to run raw disk capacity test.

    Args:
        disk_info: Disk to test
        progress_callback: Progress callback
        quick: Run quick test
        max_blocks: Maximum blocks to test

    Returns:
        RawCapacityTestResult
    """
    tester = RawDiskCapacityTester(disk_info)
    return tester.run_full_test(
        progress_callback, quick_test=quick, max_blocks=max_blocks
    )

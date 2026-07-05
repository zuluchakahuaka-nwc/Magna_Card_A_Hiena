"""
Disk benchmark module for measuring read/write speeds.
"""

import os
import time
import random
from pathlib import Path
from typing import Optional, Callable, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
import threading

from src.utils.disk_io import DiskInfo, format_bytes
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class BenchmarkType(Enum):
    SEQUENTIAL_READ = "sequential_read"
    SEQUENTIAL_WRITE = "sequential_write"
    RANDOM_READ = "random_read"
    RANDOM_WRITE = "random_write"


@dataclass
class BenchmarkPoint:
    """Single benchmark measurement point."""

    timestamp: float
    offset: int
    size: int
    duration_ms: float
    speed_mbps: float


@dataclass
class BenchmarkResult:
    """Result of a single benchmark type."""

    benchmark_type: BenchmarkType
    total_bytes: int = 0
    total_time_seconds: float = 0
    avg_speed_mbps: float = 0
    min_speed_mbps: float = 0
    max_speed_mbps: float = 0
    points: List[BenchmarkPoint] = field(default_factory=list)
    error: str = ""

    @property
    def total_bytes_formatted(self) -> str:
        return format_bytes(self.total_bytes)


@dataclass
class FullBenchmarkResult:
    """Result of full benchmark suite."""

    seq_read: Optional[BenchmarkResult] = None
    seq_write: Optional[BenchmarkResult] = None
    rand_read: Optional[BenchmarkResult] = None
    rand_write: Optional[BenchmarkResult] = None
    duration_seconds: float = 0
    error_messages: List[str] = field(default_factory=list)

    @property
    def seq_read_mbps(self) -> float:
        return self.seq_read.avg_speed_mbps if self.seq_read else 0

    @property
    def seq_write_mbps(self) -> float:
        return self.seq_write.avg_speed_mbps if self.seq_write else 0

    @property
    def rand_read_mbps(self) -> float:
        return self.rand_read.avg_speed_mbps if self.rand_read else 0

    @property
    def rand_write_mbps(self) -> float:
        return self.rand_write.avg_speed_mbps if self.rand_write else 0

    def get_score(self) -> int:
        """Calculate overall performance score (0-100)."""
        score = 0

        if self.seq_read:
            score += min(25, self.seq_read.avg_speed_mbps / 4)
        if self.seq_write:
            score += min(25, self.seq_write.avg_speed_mbps / 4)
        if self.rand_read:
            score += min(25, self.rand_read.avg_speed_mbps * 10)
        if self.rand_write:
            score += min(25, self.rand_write.avg_speed_mbps * 10)

        return int(min(100, score))

    @property
    def score_rating(self) -> str:
        """Get rating text based on score."""
        score = self.get_score()
        if score >= 80:
            return _("Excellent")
        if score >= 60:
            return _("Good")
        if score >= 40:
            return _("Average")
        if score >= 20:
            return _("Below Average")
        return _("Poor")


class Benchmarker:
    """
    Disk benchmark utility.
    """

    def __init__(self, disk_info: DiskInfo):
        """
        Initialize benchmarker.

        Args:
            disk_info: Disk to benchmark
        """
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter
        self._stop_requested = False

    def stop(self) -> None:
        """Request to stop benchmark."""
        self._stop_requested = True

    def run_full_benchmark(
        self,
        progress_callback: Optional[Callable[[float, str, BenchmarkType], None]] = None,
        test_size_mb: int = 256,
        block_size_kb: int = 1024,
        random_block_size_kb: int = 4,
        iterations: int = 3,
    ) -> FullBenchmarkResult:
        """
        Run full benchmark suite.

        Args:
            progress_callback: Callback for progress updates
            test_size_mb: Total size to test in MB
            block_size_kb: Block size for sequential tests in KB
            random_block_size_kb: Block size for random tests in KB
            iterations: Number of iterations for each test

        Returns:
            FullBenchmarkResult with all results
        """
        self._stop_requested = False
        result = FullBenchmarkResult()
        start_time = time.time()

        test_dir = Path(self.drive_letter[:2]) / ".magna_bench"

        try:
            test_dir.mkdir(exist_ok=True)

            if progress_callback:
                progress_callback(
                    0.0,
                    _("Starting sequential write test..."),
                    BenchmarkType.SEQUENTIAL_WRITE,
                )
            result.seq_write = self._run_sequential_write(
                test_dir,
                test_size_mb,
                block_size_kb,
                iterations,
                lambda p, m: progress_callback(
                    p * 0.25, m, BenchmarkType.SEQUENTIAL_WRITE
                )
                if progress_callback
                else None,
            )

            if self._stop_requested:
                return result

            if progress_callback:
                progress_callback(
                    0.25,
                    _("Starting sequential read test..."),
                    BenchmarkType.SEQUENTIAL_READ,
                )
            result.seq_read = self._run_sequential_read(
                test_dir,
                test_size_mb,
                block_size_kb,
                iterations,
                lambda p, m: progress_callback(
                    0.25 + p * 0.25, m, BenchmarkType.SEQUENTIAL_READ
                )
                if progress_callback
                else None,
            )

            if self._stop_requested:
                return result

            if progress_callback:
                progress_callback(
                    0.5, _("Starting random write test..."), BenchmarkType.RANDOM_WRITE
                )
            result.rand_write = self._run_random_write(
                test_dir,
                test_size_mb // 4,
                random_block_size_kb,
                iterations,
                lambda p, m: progress_callback(
                    0.5 + p * 0.25, m, BenchmarkType.RANDOM_WRITE
                )
                if progress_callback
                else None,
            )

            if self._stop_requested:
                return result

            if progress_callback:
                progress_callback(
                    0.75, _("Starting random read test..."), BenchmarkType.RANDOM_READ
                )
            result.rand_read = self._run_random_read(
                test_dir,
                test_size_mb // 4,
                random_block_size_kb,
                iterations,
                lambda p, m: progress_callback(
                    0.75 + p * 0.25, m, BenchmarkType.RANDOM_READ
                )
                if progress_callback
                else None,
            )

        except Exception as e:
            logger.error(f"Benchmark failed: {e}")
            result.error_messages.append(str(e))

        finally:
            self._cleanup(test_dir)

        result.duration_seconds = time.time() - start_time

        if progress_callback:
            progress_callback(
                1.0, _("Benchmark complete"), BenchmarkType.SEQUENTIAL_READ
            )

        return result

    def _run_sequential_write(
        self,
        test_dir: Path,
        test_size_mb: int,
        block_size_kb: int,
        iterations: int,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> BenchmarkResult:
        """Run sequential write benchmark."""
        result = BenchmarkResult(benchmark_type=BenchmarkType.SEQUENTIAL_WRITE)

        block_size = block_size_kb * 1024
        total_size = test_size_mb * 1024 * 1024
        blocks_per_iter = total_size // block_size

        test_file = test_dir / "seq_write_test.bin"

        all_speeds = []

        for iteration in range(iterations):
            if self._stop_requested:
                break

            if progress_callback:
                progress_callback(
                    iteration / iterations,
                    _("Sequential write: iteration {i}/{n}").format(
                        i=iteration + 1, n=iterations
                    ),
                )

            iter_start = time.time()
            iter_bytes = 0

            with open(test_file, "wb") as f:
                for block_idx in range(blocks_per_iter):
                    if self._stop_requested:
                        break

                    data = os.urandom(block_size)

                    block_start = time.perf_counter()
                    f.write(data)
                    block_time = time.perf_counter() - block_start

                    speed = (block_size / block_time) / (1024 * 1024)
                    result.points.append(
                        BenchmarkPoint(
                            timestamp=time.time(),
                            offset=block_idx * block_size,
                            size=block_size,
                            duration_ms=block_time * 1000,
                            speed_mbps=speed,
                        )
                    )

                    all_speeds.append(speed)
                    iter_bytes += block_size

            iter_time = time.time() - iter_start
            result.total_bytes += iter_bytes
            result.total_time_seconds += iter_time

        if all_speeds:
            result.avg_speed_mbps = sum(all_speeds) / len(all_speeds)
            result.min_speed_mbps = min(all_speeds)
            result.max_speed_mbps = max(all_speeds)

        logger.debug(f"Sequential write: {result.avg_speed_mbps:.2f} MB/s")
        return result

    def _run_sequential_read(
        self,
        test_dir: Path,
        test_size_mb: int,
        block_size_kb: int,
        iterations: int,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> BenchmarkResult:
        """Run sequential read benchmark."""
        result = BenchmarkResult(benchmark_type=BenchmarkType.SEQUENTIAL_READ)

        block_size = block_size_kb * 1024
        test_file = test_dir / "seq_write_test.bin"

        if not test_file.exists():
            result.error = "Test file not found"
            return result

        file_size = test_file.stat().st_size
        blocks_per_iter = file_size // block_size

        all_speeds = []

        for iteration in range(iterations):
            if self._stop_requested:
                break

            if progress_callback:
                progress_callback(
                    iteration / iterations,
                    _("Sequential read: iteration {i}/{n}").format(
                        i=iteration + 1, n=iterations
                    ),
                )

            iter_start = time.time()
            iter_bytes = 0

            with open(test_file, "rb") as f:
                for block_idx in range(blocks_per_iter):
                    if self._stop_requested:
                        break

                    block_start = time.perf_counter()
                    data = f.read(block_size)
                    block_time = time.perf_counter() - block_start

                    if not data:
                        break

                    speed = (len(data) / block_time) / (1024 * 1024)
                    result.points.append(
                        BenchmarkPoint(
                            timestamp=time.time(),
                            offset=block_idx * block_size,
                            size=len(data),
                            duration_ms=block_time * 1000,
                            speed_mbps=speed,
                        )
                    )

                    all_speeds.append(speed)
                    iter_bytes += len(data)

            iter_time = time.time() - iter_start
            result.total_bytes += iter_bytes
            result.total_time_seconds += iter_time

        if all_speeds:
            result.avg_speed_mbps = sum(all_speeds) / len(all_speeds)
            result.min_speed_mbps = min(all_speeds)
            result.max_speed_mbps = max(all_speeds)

        logger.debug(f"Sequential read: {result.avg_speed_mbps:.2f} MB/s")
        return result

    def _run_random_write(
        self,
        test_dir: Path,
        test_size_mb: int,
        block_size_kb: int,
        iterations: int,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> BenchmarkResult:
        """Run random write benchmark."""
        result = BenchmarkResult(benchmark_type=BenchmarkType.RANDOM_WRITE)

        block_size = block_size_kb * 1024
        total_blocks = (test_size_mb * 1024 * 1024) // block_size

        test_file = test_dir / "rand_write_test.bin"

        all_speeds = []

        with open(test_file, "wb") as f:
            f.seek(total_blocks * block_size)
            f.write(b"\0")

        for iteration in range(iterations):
            if self._stop_requested:
                break

            if progress_callback:
                progress_callback(
                    iteration / iterations,
                    _("Random write: iteration {i}/{n}").format(
                        i=iteration + 1, n=iterations
                    ),
                )

            iter_start = time.time()
            iter_bytes = 0

            with open(test_file, "r+b") as f:
                for _ in range(total_blocks):
                    if self._stop_requested:
                        break

                    offset = random.randint(0, total_blocks - 1) * block_size
                    data = os.urandom(block_size)

                    f.seek(offset)

                    block_start = time.perf_counter()
                    f.write(data)
                    block_time = time.perf_counter() - block_start

                    speed = (block_size / block_time) / (1024 * 1024)
                    result.points.append(
                        BenchmarkPoint(
                            timestamp=time.time(),
                            offset=offset,
                            size=block_size,
                            duration_ms=block_time * 1000,
                            speed_mbps=speed,
                        )
                    )

                    all_speeds.append(speed)
                    iter_bytes += block_size

            iter_time = time.time() - iter_start
            result.total_bytes += iter_bytes
            result.total_time_seconds += iter_time

        if all_speeds:
            result.avg_speed_mbps = sum(all_speeds) / len(all_speeds)
            result.min_speed_mbps = min(all_speeds)
            result.max_speed_mbps = max(all_speeds)

        logger.debug(f"Random write: {result.avg_speed_mbps:.2f} MB/s")
        return result

    def _run_random_read(
        self,
        test_dir: Path,
        test_size_mb: int,
        block_size_kb: int,
        iterations: int,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> BenchmarkResult:
        """Run random read benchmark."""
        result = BenchmarkResult(benchmark_type=BenchmarkType.RANDOM_READ)

        block_size = block_size_kb * 1024
        total_blocks = (test_size_mb * 1024 * 1024) // block_size

        test_file = test_dir / "rand_write_test.bin"

        if not test_file.exists():
            result.error = "Test file not found"
            return result

        all_speeds = []

        for iteration in range(iterations):
            if self._stop_requested:
                break

            if progress_callback:
                progress_callback(
                    iteration / iterations,
                    _("Random read: iteration {i}/{n}").format(
                        i=iteration + 1, n=iterations
                    ),
                )

            iter_start = time.time()
            iter_bytes = 0

            with open(test_file, "rb") as f:
                for _ in range(total_blocks):
                    if self._stop_requested:
                        break

                    offset = random.randint(0, total_blocks - 1) * block_size
                    f.seek(offset)

                    block_start = time.perf_counter()
                    data = f.read(block_size)
                    block_time = time.perf_counter() - block_start

                    if not data:
                        break

                    speed = (len(data) / block_time) / (1024 * 1024)
                    result.points.append(
                        BenchmarkPoint(
                            timestamp=time.time(),
                            offset=offset,
                            size=len(data),
                            duration_ms=block_time * 1000,
                            speed_mbps=speed,
                        )
                    )

                    all_speeds.append(speed)
                    iter_bytes += len(data)

            iter_time = time.time() - iter_start
            result.total_bytes += iter_bytes
            result.total_time_seconds += iter_time

        if all_speeds:
            result.avg_speed_mbps = sum(all_speeds) / len(all_speeds)
            result.min_speed_mbps = min(all_speeds)
            result.max_speed_mbps = max(all_speeds)

        logger.debug(f"Random read: {result.avg_speed_mbps:.2f} MB/s")
        return result

    def _cleanup(self, test_dir: Path) -> None:
        """Clean up test files."""
        try:
            import shutil

            if test_dir.exists():
                shutil.rmtree(test_dir)
        except Exception as e:
            logger.warning(f"Could not clean up benchmark directory: {e}")


def run_benchmark(
    disk_info: DiskInfo,
    progress_callback: Optional[Callable[[float, str, BenchmarkType], None]] = None,
) -> FullBenchmarkResult:
    """
    Convenience function to run benchmark.

    Args:
        disk_info: Disk to benchmark
        progress_callback: Progress callback

    Returns:
        FullBenchmarkResult
    """
    benchmarker = Benchmarker(disk_info)
    return benchmarker.run_full_benchmark(progress_callback)

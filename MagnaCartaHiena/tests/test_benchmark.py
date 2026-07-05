"""
Tests for benchmark module.
"""

import pytest
from unittest.mock import patch, MagicMock

from src.core.benchmark import (
    Benchmarker,
    BenchmarkResult,
    FullBenchmarkResult,
    BenchmarkType,
    BenchmarkPoint,
)
from src.utils.disk_io import DiskInfo


class TestBenchmarker:
    def test_initialization(self, mock_disk_info):
        benchmarker = Benchmarker(mock_disk_info)

        assert benchmarker.disk_info == mock_disk_info
        assert benchmarker.drive_letter == "E:"

    def test_stop_request(self, mock_disk_info):
        benchmarker = Benchmarker(mock_disk_info)

        assert benchmarker._stop_requested == False

        benchmarker.stop()
        assert benchmarker._stop_requested == True


class TestBenchmarkResult:
    def test_result_properties(self):
        result = BenchmarkResult(
            benchmark_type=BenchmarkType.SEQUENTIAL_READ,
            total_bytes=1024 * 1024 * 100,
            total_time_seconds=1.0,
            avg_speed_mbps=100.0,
            min_speed_mbps=80.0,
            max_speed_mbps=120.0,
        )

        assert result.avg_speed_mbps == 100.0
        assert result.min_speed_mbps == 80.0
        assert result.max_speed_mbps == 120.0
        assert "100.0 MB" in result.total_bytes_formatted


class TestFullBenchmarkResult:
    def test_score_calculation(self):
        result = FullBenchmarkResult()

        result.seq_read = BenchmarkResult(
            benchmark_type=BenchmarkType.SEQUENTIAL_READ, avg_speed_mbps=100.0
        )
        result.seq_write = BenchmarkResult(
            benchmark_type=BenchmarkType.SEQUENTIAL_WRITE, avg_speed_mbps=80.0
        )
        result.rand_read = BenchmarkResult(
            benchmark_type=BenchmarkType.RANDOM_READ, avg_speed_mbps=2.0
        )
        result.rand_write = BenchmarkResult(
            benchmark_type=BenchmarkType.RANDOM_WRITE, avg_speed_mbps=1.5
        )

        score = result.get_score()
        assert 0 <= score <= 100

    @patch("src.core.benchmark._", side_effect=lambda x: x)
    def test_score_rating(self, mock_i18n):
        result = FullBenchmarkResult()

        result.seq_read = BenchmarkResult(
            benchmark_type=BenchmarkType.SEQUENTIAL_READ, avg_speed_mbps=200.0
        )

        rating = result.score_rating
        assert rating in ["Excellent", "Good", "Average", "Below Average", "Poor"]

    def test_empty_result_properties(self):
        result = FullBenchmarkResult()

        assert result.seq_read_mbps == 0
        assert result.seq_write_mbps == 0
        assert result.rand_read_mbps == 0
        assert result.rand_write_mbps == 0


class TestBenchmarkPoint:
    def test_point_creation(self):
        point = BenchmarkPoint(
            timestamp=1234567890.0,
            offset=1024 * 1024,
            size=1024 * 1024,
            duration_ms=10.0,
            speed_mbps=100.0,
        )

        assert point.speed_mbps == 100.0
        assert point.duration_ms == 10.0

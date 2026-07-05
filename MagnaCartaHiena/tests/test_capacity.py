"""
Tests for capacity test module.
"""

import pytest
from unittest.mock import patch, MagicMock
import tempfile
import os

from src.core.capacity_test import (
    CapacityTester,
    CapacityTestResult,
    TestPhase,
    BlockResult,
)
from src.utils.disk_io import DiskInfo


class TestCapacityTester:
    def test_initialization(self, mock_disk_info):
        tester = CapacityTester(mock_disk_info)

        assert tester.disk_info == mock_disk_info
        assert tester.drive_letter == "E:"
        assert tester.phase == TestPhase.IDLE

    def test_generate_signature(self, mock_disk_info):
        tester = CapacityTester(mock_disk_info)

        sig1 = tester._generate_signature(0, 0)
        sig2 = tester._generate_signature(1, 1024 * 1024)

        assert len(sig1) == tester.SIGNATURE_SIZE
        assert len(sig2) == tester.SIGNATURE_SIZE
        assert sig1 != sig2

    def test_generate_signature_reproducible(self, mock_disk_info):
        tester = CapacityTester(mock_disk_info)

        sig1 = tester._generate_signature(5, 5 * 1024 * 1024)
        sig2 = tester._generate_signature(5, 5 * 1024 * 1024)

        assert sig1[:16] == sig2[:16]

    def test_phase_changes(self, mock_disk_info):
        tester = CapacityTester(mock_disk_info)

        assert tester.phase == TestPhase.IDLE

        tester._set_phase(TestPhase.PREPARING, None)
        assert tester.phase == TestPhase.PREPARING

        tester._set_phase(TestPhase.WRITING, None)
        assert tester.phase == TestPhase.WRITING


class TestCapacityTestResult:
    def test_result_properties_fake(self):
        result = CapacityTestResult(
            is_fake=True,
            claimed_capacity=64 * 1024 * 1024 * 1024,
            real_capacity=8 * 1024 * 1024 * 1024,
            claimed_capacity_formatted="64.0 GB",
            real_capacity_formatted="8.0 GB",
        )

        assert result.is_fake == True
        assert result.status_text == "FAKE DETECTED"
        assert "Fake drive detected" in result.summary

    def test_result_properties_genuine(self):
        result = CapacityTestResult(
            is_fake=False,
            claimed_capacity=64 * 1024 * 1024 * 1024,
            real_capacity=64 * 1024 * 1024 * 1024,
            claimed_capacity_formatted="64.0 GB",
            real_capacity_formatted="64.0 GB",
        )

        assert result.is_fake == False
        assert result.status_text == "GENUINE"
        assert "genuine" in result.summary.lower()


class TestBlockResult:
    def test_successful_block(self):
        result = BlockResult(
            block_index=0,
            offset=0,
            signature=b"test",
            write_success=True,
            read_success=True,
            verified=True,
        )

        assert result.verified == True
        assert result.error_message == ""

    def test_failed_block(self):
        result = BlockResult(
            block_index=5,
            offset=5 * 1024 * 1024,
            signature=b"test",
            write_success=True,
            read_success=True,
            verified=False,
            error_message="Verification failed",
        )

        assert result.verified == False
        assert "Verification failed" in result.error_message

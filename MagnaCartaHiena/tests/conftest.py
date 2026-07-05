"""
Test configuration and fixtures.
"""

import pytest
import sys
from pathlib import Path

src_path = Path(__file__).parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))


@pytest.fixture
def mock_disk_info():
    """Create a mock DiskInfo for testing."""
    from src.utils.disk_io import DiskInfo

    return DiskInfo(
        letter="E:",
        device_path="\\\\?\\E:",
        volume_name="TEST_DRIVE",
        file_system="FAT32",
        total_bytes=64 * 1024 * 1024 * 1024,
        used_bytes=32 * 1024 * 1024 * 1024,
        free_bytes=32 * 1024 * 1024 * 1024,
        is_removable=True,
        is_usb=True,
        is_sd=False,
        vendor="Test Vendor",
        model="Test Model",
        serial_number="12345678",
        vid=0x1234,
        pid=0x5678,
    )

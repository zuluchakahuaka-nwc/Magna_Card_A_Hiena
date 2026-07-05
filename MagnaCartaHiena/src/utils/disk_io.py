"""
Low-level disk I/O operations using Windows API.
"""

import ctypes
import os
import struct
from pathlib import Path
from typing import Optional, Tuple, List
from dataclasses import dataclass
from enum import IntFlag

import psutil

from src.utils.logger import get_logger

logger = get_logger(__name__)

kernel32 = ctypes.windll.kernel32


class DiskAccess(IntFlag):
    GENERIC_READ = 0x80000000
    GENERIC_WRITE = 0x40000000
    GENERIC_EXECUTE = 0x20000000
    GENERIC_ALL = 0x10000000


class FileShare(IntFlag):
    FILE_SHARE_READ = 0x00000001
    FILE_SHARE_WRITE = 0x00000002
    FILE_SHARE_DELETE = 0x00000004


class CreationDisposition(IntFlag):
    CREATE_NEW = 1
    CREATE_ALWAYS = 2
    OPEN_EXISTING = 3
    OPEN_ALWAYS = 4
    TRUNCATE_EXISTING = 5


DRIVE_REMOVABLE = 2
DRIVE_FIXED = 3
DRIVE_CDROM = 5


@dataclass
class DiskInfo:
    """Information about a disk drive."""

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


@dataclass
class SectorInfo:
    """Information about disk sectors."""

    bytes_per_sector: int
    sectors_per_cluster: int
    total_sectors: int
    total_clusters: int


def get_removable_disks() -> List[DiskInfo]:
    """
    Get list of all removable disk drives.
    Includes drives with CRC errors for repair.
    Also includes potential system drives with warning flag.

    Returns:
        List of DiskInfo objects for removable drives
    """
    disks = []

    for partition in psutil.disk_partitions(all=True):
        try:
            mountpoint = partition.mountpoint

            drive_type = kernel32.GetDriveTypeW(mountpoint)

            if drive_type not in [DRIVE_REMOVABLE, DRIVE_FIXED]:
                continue

            usage = None
            has_errors = False
            error_message = ""

            try:
                usage = psutil.disk_usage(mountpoint)
            except OSError as e:
                has_errors = True
                error_message = str(e)
                logger.warning(f"Error accessing {mountpoint}: {e}")

                try:
                    total_bytes = _get_disk_capacity(mountpoint)
                    usage = type(
                        "obj",
                        (object,),
                        {"total": total_bytes, "used": 0, "free": total_bytes},
                    )()
                except Exception as cap_err:
                    logger.warning(
                        f"Could not get capacity for {mountpoint}: {cap_err}"
                    )
                    usage = type(
                        "obj",
                        (object,),
                        {"total": 0, "used": 0, "free": 0},
                    )()

            if usage is None:
                usage = type(
                    "obj",
                    (object,),
                    {"total": 0, "used": 0, "free": 0},
                )()

            device_info = _get_device_info_simple(mountpoint)

            is_removable = (drive_type == DRIVE_REMOVABLE) or _is_likely_removable(
                mountpoint, device_info
            )

            is_usb = device_info.get("is_usb", False)
            is_sd = device_info.get("is_sd", False)

            is_potential_system = False
            if not is_removable:
                if not is_usb and not is_sd:
                    is_potential_system = True
                    is_removable = True

            if not is_removable:
                continue

            disk_info = DiskInfo(
                letter=mountpoint[:2],
                device_path=partition.device,
                volume_name=device_info.get("volume_name", ""),
                file_system=partition.fstype,
                total_bytes=usage.total,
                used_bytes=usage.used,
                free_bytes=usage.free,
                is_removable=True,
                is_usb=is_usb,
                is_sd=is_sd,
                vendor=device_info.get("vendor", "Unknown"),
                model=device_info.get("model", "Storage Device"),
                serial_number=device_info.get("serial", ""),
                vid=device_info.get("vid"),
                pid=device_info.get("pid"),
                has_errors=has_errors,
                error_message=error_message,
                is_potential_system=is_potential_system,
            )

            disks.append(disk_info)

            if is_potential_system:
                logger.info(
                    f"Found potential system disk: {disk_info.letter} ({format_bytes(disk_info.total_bytes)})"
                )
            elif has_errors:
                logger.info(
                    f"Found disk with errors: {disk_info.letter} - {error_message}"
                )
            else:
                logger.info(
                    f"Found removable disk: {disk_info.letter} ({format_bytes(disk_info.total_bytes)})"
                )

        except Exception as e:
            logger.error(f"Error scanning partition {partition}: {e}")

    return disks


def _get_disk_capacity(drive_letter: str) -> int:
    """Get disk capacity using Windows API."""
    drive_root = drive_letter[:2] + "\\"

    free_bytes_available = ctypes.c_ulonglong()
    total_bytes = ctypes.c_ulonglong()
    free_bytes = ctypes.c_ulonglong()

    result = kernel32.GetDiskFreeSpaceExW(
        drive_root,
        ctypes.byref(free_bytes_available),
        ctypes.byref(total_bytes),
        ctypes.byref(free_bytes),
    )

    if result:
        return total_bytes.value

    # Fallback: try to get from IOCTL
    try:
        handle = open_disk_raw(drive_letter, read_only=True)

        DISK_GEOMETRY = struct.Struct("QQQQQQII")
        IOCTL_DISK_GET_DRIVE_GEOMETRY = 0x00070000

        output_buffer = ctypes.create_string_buffer(DISK_GEOMETRY.size)
        bytes_returned = ctypes.c_ulong()

        result = kernel32.DeviceIoControl(
            handle,
            IOCTL_DISK_GET_DRIVE_GEOMETRY,
            None,
            0,
            output_buffer,
            DISK_GEOMETRY.size,
            ctypes.byref(bytes_returned),
            None,
        )

        close_disk(handle)

        if result:
            geometry = DISK_GEOMETRY.unpack(output_buffer.raw)
            cylinders = geometry[0]
            tracks_per_cylinder = geometry[2]
            sectors_per_track = geometry[3]
            bytes_per_sector = geometry[4]

            return (
                cylinders * tracks_per_cylinder * sectors_per_track * bytes_per_sector
            )
    except Exception:
        pass

    return 64 * 1024 * 1024 * 1024  # Default to 64GB


def _is_likely_removable(drive_letter: str, device_info: dict) -> bool:
    """Check if a drive is likely removable based on various factors."""
    drive_root = drive_letter[:2] + "\\"

    # Check if it's not on the same physical disk as C:
    try:
        import win32file

        c_drive = win32file.GetDriveType("C:\\")
        test_drive = win32file.GetDriveType(drive_root)

        if test_drive == DRIVE_REMOVABLE:
            return True
    except Exception:
        pass

    # Check device info
    if device_info.get("is_usb") or device_info.get("is_sd"):
        return True

    # Check volume name for hints
    volume_name = device_info.get("volume_name", "").lower()
    model = device_info.get("model", "").lower()

    removable_hints = [
        "usb",
        "sd",
        "card",
        "flash",
        "removable",
        " Kingston",
        "sandisk",
        "samsung",
        "transcend",
    ]

    for hint in removable_hints:
        if hint in volume_name or hint in model:
            return True

    return False


def _get_device_info_simple(drive_letter: str) -> dict:
    """
    Get device information using simple methods.

    Args:
        drive_letter: Drive letter with colon (e.g., 'E:')

    Returns:
        Dictionary with device information
    """
    info = {
        "volume_name": "",
        "vendor": "Unknown",
        "model": "Storage Device",
        "serial": "",
        "is_usb": True,
        "is_sd": False,
        "vid": None,
        "pid": None,
    }

    drive_root = drive_letter[:2] + "\\"

    try:
        volume_name_buffer = ctypes.create_unicode_buffer(256)
        file_system_buffer = ctypes.create_unicode_buffer(256)
        serial_number = ctypes.c_ulong()

        result = kernel32.GetVolumeInformationW(
            drive_root,
            volume_name_buffer,
            256,
            ctypes.byref(serial_number),
            None,
            None,
            file_system_buffer,
            256,
        )

        if result:
            info["volume_name"] = volume_name_buffer.value or ""
            info["serial"] = f"{serial_number.value:08X}"
    except Exception as e:
        logger.debug(f"GetVolumeInformation failed: {e}")

    try:
        import win32api

        volume_info = win32api.GetVolumeInformation(drive_root)
        if volume_info and volume_info[0]:
            info["volume_name"] = volume_info[0]
    except Exception:
        pass

    try:
        import wmi

        c = wmi.WMI()

        drive_letter_clean = drive_letter[:2].replace(":", "")

        for disk_drive in c.Win32_DiskDrive():
            is_removable_disk = (
                disk_drive.InterfaceType == "USB"
                or disk_drive.MediaType == "Removable Media"
            )

            if is_removable_disk or disk_drive.InterfaceType == "USB":
                for partition in disk_drive.associators(
                    "Win32_DiskDriveToDiskPartition"
                ):
                    for logical_disk in partition.associators(
                        "Win32_LogicalDiskToPartition"
                    ):
                        if logical_disk.DeviceID.replace(":", "") == drive_letter_clean:
                            info["vendor"] = disk_drive.Manufacturer or "Unknown"
                            info["model"] = disk_drive.Model or "USB Storage"
                            info["is_usb"] = disk_drive.InterfaceType == "USB"
                            info["is_sd"] = (
                                "SD" in (disk_drive.Model or "").upper()
                                or "SD" in (disk_drive.Caption or "").upper()
                            )

                            pnp_id = disk_drive.PNPDeviceID or ""
                            if "VID_" in pnp_id and "PID_" in pnp_id:
                                try:
                                    vid_str = pnp_id.split("VID_")[1][:4]
                                    pid_str = pnp_id.split("PID_")[1][:4]
                                    info["vid"] = int(vid_str, 16)
                                    info["pid"] = int(pid_str, 16)
                                except Exception:
                                    pass
                            break

    except ImportError:
        logger.debug("WMI not available")
    except Exception as e:
        logger.debug(f"WMI query failed: {e}")

    volume_lower = info["volume_name"].lower()
    model_lower = info["model"].lower()

    if (
        "sd" in volume_lower
        or "sdhc" in model_lower
        or "sdxc" in model_lower
        or "sd card" in model_lower
    ):
        info["is_sd"] = True

    if info["vid"] is None or info["pid"] is None:
        vid, pid, vendor, model = get_usb_vid_pid(drive_letter)
        if vid is not None:
            info["vid"] = vid
        if pid is not None:
            info["pid"] = pid
        if vendor and vendor != "Unknown":
            info["vendor"] = vendor
        if model and model != "Storage Device":
            info["model"] = model
        if "SD" in model.upper() or "READER" in model.upper():
            info["is_sd"] = True

    return info


def get_sector_info(drive_letter: str) -> SectorInfo:
    """
    Get sector information for a drive.

    Args:
        drive_letter: Drive letter (e.g., 'E:')

    Returns:
        SectorInfo object with sector details
    """
    drive_root = drive_letter[:2] + "\\"

    sectors_per_cluster = ctypes.c_ulong()
    bytes_per_sector = ctypes.c_ulong()
    free_clusters = ctypes.c_ulong()
    total_clusters = ctypes.c_ulong()

    result = kernel32.GetDiskFreeSpaceW(
        drive_root,
        ctypes.byref(sectors_per_cluster),
        ctypes.byref(bytes_per_sector),
        ctypes.byref(free_clusters),
        ctypes.byref(total_clusters),
    )

    if not result:
        # Return defaults
        return SectorInfo(
            bytes_per_sector=512,
            sectors_per_cluster=8,
            total_sectors=0,
            total_clusters=0,
        )

    total_sectors = total_clusters.value * sectors_per_cluster.value

    return SectorInfo(
        bytes_per_sector=bytes_per_sector.value,
        sectors_per_cluster=sectors_per_cluster.value,
        total_sectors=total_sectors,
        total_clusters=total_clusters.value,
    )


def open_disk_raw(drive_letter: str, read_only: bool = True) -> int:
    """
    Open a disk for raw access.

    Args:
        drive_letter: Drive letter (e.g., 'E:')
        read_only: If True, open for reading only

    Returns:
        Handle to the disk
    """
    drive_path = f"\\\\.\\{drive_letter[:2]}"

    access = DiskAccess.GENERIC_READ
    if not read_only:
        access |= DiskAccess.GENERIC_WRITE

    handle = kernel32.CreateFileW(
        drive_path,
        access,
        FileShare.FILE_SHARE_READ | FileShare.FILE_SHARE_WRITE,
        None,
        CreationDisposition.OPEN_EXISTING,
        0,
        None,
    )

    if handle == -1:
        error = kernel32.GetLastError()
        raise OSError(f"Failed to open disk {drive_letter}: Error {error}")

    return handle


def close_disk(handle: int) -> None:
    """
    Close a disk handle.

    Args:
        handle: Disk handle to close
    """
    kernel32.CloseHandle(handle)


def read_sector(handle: int, sector: int, bytes_per_sector: int = 512) -> bytes:
    """
    Read a single sector from disk.
    """
    offset = sector * bytes_per_sector

    high = ctypes.c_long(offset >> 32)
    low = kernel32.SetFilePointer(handle, offset & 0xFFFFFFFF, ctypes.byref(high), 0)

    if low == 0xFFFFFFFF and kernel32.GetLastError():
        raise OSError("Failed to seek to sector")

    buffer = ctypes.create_string_buffer(bytes_per_sector)
    bytes_read = ctypes.c_ulong()

    result = kernel32.ReadFile(
        handle, buffer, bytes_per_sector, ctypes.byref(bytes_read), None
    )

    if not result or bytes_read.value != bytes_per_sector:
        raise OSError("Failed to read sector")

    return buffer.raw


def write_sector(handle: int, sector: int, data: bytes) -> None:
    """
    Write a single sector to disk.
    """
    bytes_per_sector = len(data)
    offset = sector * bytes_per_sector

    high = ctypes.c_long(offset >> 32)
    low = kernel32.SetFilePointer(handle, offset & 0xFFFFFFFF, ctypes.byref(high), 0)

    if low == 0xFFFFFFFF and kernel32.GetLastError():
        raise OSError("Failed to seek to sector")

    buffer = ctypes.create_string_buffer(data)
    bytes_written = ctypes.c_ulong()

    result = kernel32.WriteFile(
        handle, buffer, bytes_per_sector, ctypes.byref(bytes_written), None
    )

    if not result or bytes_written.value != bytes_per_sector:
        raise OSError("Failed to write sector")


def generate_test_pattern(size: int, seed: Optional[int] = None) -> bytes:
    """
    Generate a test pattern for writing.
    """
    if seed is not None:
        import random

        random.seed(seed)

    if size < 16:
        return os.urandom(size)

    header = struct.pack("<QQ", size, seed or 0)
    random_bytes = os.urandom(size - 16)

    return header + random_bytes


def verify_pattern(
    data: bytes, expected_size: int, seed: Optional[int] = None
) -> Tuple[bool, str]:
    """
    Verify if data matches expected pattern.
    """
    if len(data) < 16:
        return False, "Data too short"

    stored_size, stored_seed = struct.unpack("<QQ", data[:16])

    if stored_size != expected_size:
        return False, f"Size mismatch: expected {expected_size}, got {stored_size}"

    if seed is not None and stored_seed != seed:
        return False, f"Seed mismatch: expected {seed}, got {stored_seed}"

    return True, ""


def lock_volume(handle: int) -> bool:
    """
    Lock a volume for exclusive access.
    """
    FSCTL_LOCK_VOLUME = 0x00090018
    bytes_returned = ctypes.c_ulong()

    result = kernel32.DeviceIoControl(
        handle, FSCTL_LOCK_VOLUME, None, 0, None, 0, ctypes.byref(bytes_returned), None
    )

    return bool(result)


def unlock_volume(handle: int) -> bool:
    """
    Unlock a previously locked volume.
    """
    FSCTL_UNLOCK_VOLUME = 0x0009001C
    bytes_returned = ctypes.c_ulong()

    result = kernel32.DeviceIoControl(
        handle,
        FSCTL_UNLOCK_VOLUME,
        None,
        0,
        None,
        0,
        ctypes.byref(bytes_returned),
        None,
    )

    return bool(result)


def dismount_volume(handle: int) -> bool:
    """
    Dismount a volume.
    """
    FSCTL_DISMOUNT_VOLUME = 0x00090020
    bytes_returned = ctypes.c_ulong()

    result = kernel32.DeviceIoControl(
        handle,
        FSCTL_DISMOUNT_VOLUME,
        None,
        0,
        None,
        0,
        ctypes.byref(bytes_returned),
        None,
    )

    return bool(result)


def format_bytes(size: int) -> str:
    """
    Format bytes to human readable string.
    """
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(size) < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def get_usb_vid_pid(drive_letter: str) -> Tuple[Optional[int], Optional[int], str, str]:
    """
    Get USB VID/PID using Windows APIs.

    Args:
        drive_letter: Drive letter (e.g., 'F:')

    Returns:
        Tuple of (vid, pid, vendor, model)
    """
    import re
    import subprocess

    drive_letter = drive_letter[:2].upper()
    vid = None
    pid = None
    vendor = "Unknown"
    model = "Storage Device"

    try:
        result = subprocess.run(
            [
                "wmic",
                "path",
                "Win32_DiskDrive",
                "get",
                "PNPDeviceID,Model,Manufacturer",
                "/format:csv",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )

        for line in result.stdout.strip().split("\n"):
            if not line.strip() or line.startswith("Node"):
                continue
            parts = line.split(",")
            if len(parts) >= 3:
                pnp = parts[-1] if parts[-1] else parts[-2]
                vid_match = re.search(r"VID_([0-9A-Fa-f]{4})", pnp)
                pid_match = re.search(r"PID_([0-9A-Fa-f]{4})", pnp)
                if vid_match and pid_match:
                    vid = int(vid_match.group(1), 16)
                    pid = int(pid_match.group(1), 16)
                    for p in parts:
                        if p and "VID_" not in p and "SCSI" not in p and "USB" not in p:
                            model = p
                            break
                    logger.info(f"WMIC detected VID/PID: {vid:04X}:{pid:04X}")
                    return vid, pid, vendor, model

    except Exception as e:
        logger.debug(f"WMIC method failed: {e}")

    try:
        result = subprocess.run(
            [
                "powershell",
                "-Command",
                "Get-CimInstance Win32_DiskDrive | Select-Object PNPDeviceID,Model | ConvertTo-Json",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )

        import json

        data = json.loads(result.stdout)
        if isinstance(data, dict):
            data = [data]

        for disk in data:
            pnp = disk.get("PNPDeviceID", "")
            vid_match = re.search(r"VID_([0-9A-Fa-f]{4})", pnp)
            pid_match = re.search(r"PID_([0-9A-Fa-f]{4})", pnp)
            if vid_match and pid_match:
                vid = int(vid_match.group(1), 16)
                pid = int(pid_match.group(1), 16)
                model = disk.get("Model", model)
                logger.info(f"PowerShell detected VID/PID: {vid:04X}:{pid:04X}")
                return vid, pid, vendor, model

    except Exception as e:
        logger.debug(f"PowerShell method failed: {e}")

    logger.debug(f"Could not detect VID/PID for {drive_letter}")
    return None, None, vendor, model

"""
Quick test script to verify disk detection.
Run this to check if the program can see your USB/SD drives.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import ctypes

kernel32 = ctypes.windll.kernel32

print("=" * 60)
print("MAGNA CARTA HIENA - Disk Detection Test")
print("=" * 60)

DRIVE_REMOVABLE = 2
DRIVE_FIXED = 3
DRIVE_CDROM = 5

print("\n1. Testing psutil disk partitions:")
import psutil

for partition in psutil.disk_partitions(all=True):
    try:
        usage = psutil.disk_usage(partition.mountpoint)
        drive_type = kernel32.GetDriveTypeW(partition.mountpoint)
        type_name = {2: "Removable", 3: "Fixed", 5: "CD-ROM"}.get(
            drive_type, f"Unknown({drive_type})"
        )
        print(
            f"  {partition.mountpoint} | {type_name} | {partition.fstype} | {usage.total // (1024**3)} GB"
        )
    except Exception as e:
        drive_type = kernel32.GetDriveTypeW(partition.mountpoint)
        type_name = {2: "Removable", 3: "Fixed", 5: "CD-ROM"}.get(
            drive_type, f"Unknown({drive_type})"
        )
        print(
            f"  {partition.mountpoint} | {type_name} | {partition.fstype} | ERROR: {e}"
        )

print("\n2. Testing removable disks (including with errors):")
for partition in psutil.disk_partitions(all=True):
    mountpoint = partition.mountpoint
    drive_type = kernel32.GetDriveTypeW(mountpoint)

    # Check both Removable AND Fixed drives (some SD readers report as Fixed)
    if drive_type in [DRIVE_REMOVABLE, DRIVE_FIXED] and partition.fstype:
        # Skip common system drives
        if mountpoint.upper().startswith("C:"):
            continue

        try:
            usage = psutil.disk_usage(mountpoint)
            print(f"  {mountpoint} | Size: {usage.total // (1024**3)} GB | OK")
        except Exception as e:
            print(f"  {mountpoint} | ERROR: {e}")
            print(f"       -> This drive may have CRC errors or be corrupted!")
            print(f"       -> The program will try to work with it anyway.")

print("\n3. Testing disk_io module:")
try:
    from src.utils.disk_io import get_removable_disks, format_bytes

    disks = get_removable_disks()
    if disks:
        for disk in disks:
            print(
                f"  {disk.letter} | {disk.vendor} {disk.model} | {format_bytes(disk.total_bytes)}"
            )
    else:
        print("  No removable disks found by disk_io module")
except Exception as e:
    print(f"  Error: {e}")
    import traceback

    traceback.print_exc()

print("\n" + "=" * 60)
print("CRC ERROR DETECTED?")
print("This means your SD card has data corruption or bad sectors.")
print("The program can help by:")
print("  1. Running Error Scan to find bad sectors")
print("  2. Trying to format the drive")
print("  3. If it's a fake drive - detecting real capacity")
print("=" * 60)

input("\nPress Enter to exit...")

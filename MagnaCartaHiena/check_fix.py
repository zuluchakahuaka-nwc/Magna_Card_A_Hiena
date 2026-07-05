import sys
import os

# Force utf-8 for output
sys.stdout.reconfigure(encoding="utf-8")

print("=" * 50)
print("MAGNA CARTA HIENA - Check Fix")
print("=" * 50)

try:
    import psutil

    print("psutil OK")
except ImportError as e:
    print(f"psutil FAILED: {e}")

print("\nTesting disk_io module...")
sys.path.insert(0, ".")
try:
    from src.utils.disk_io import get_removable_disks, format_bytes

    print("Calling get_removable_disks()...")
    disks = get_removable_disks()
    print(f"Found {len(disks)} removable disks")
    for d in disks:
        print(f"- {d.letter} Size: {format_bytes(d.total_bytes)}")
        print(f"  FS: '{d.file_system}'")
        print(f"  Errors: {d.has_errors}")
        if d.has_errors:
            print(f"  Error msg: {d.error_message}")
        print("-" * 20)

    # Check if we found a disk with empty FS
    found_empty_fs = any(d.file_system == "" for d in disks)
    if found_empty_fs:
        print("\nSUCCESS: Found disk with empty filesystem!")
    else:
        # Check if we found a disk with errors
        found_errors = any(d.has_errors for d in disks)
        if found_errors:
            print("\nSUCCESS: Found disk with errors!")
        else:
            print(
                "\nWARNING: Only normal disks found. Ensure the test environment has a problematic disk."
            )

except Exception as e:
    print(f"ERROR: {e}")
    import traceback

    traceback.print_exc()

print("\n" + "=" * 50)
print("Test completed!")
print("=" * 50)

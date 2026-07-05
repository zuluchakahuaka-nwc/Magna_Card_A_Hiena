import sys

sys.stdout.reconfigure(encoding="utf-8")
print("=" * 50)
print("MAGNA CARTA HIENA - Quick Test")
print("=" * 50)

print("\n1. Testing imports...")
try:
    import customtkinter

    print("   customtkinter OK")
except ImportError as e:
    print(f"   customtkinter FAILED: {e}")

try:
    import psutil

    print("   psutil OK")
except ImportError as e:
    print(f"   psutil FAILED: {e}")

try:
    import ctypes

    kernel32 = ctypes.windll.kernel32
    print("   ctypes/kernel32 OK")
except Exception as e:
    print(f"   ctypes FAILED: {e}")

print("\n2. Testing disk detection...")
import ctypes

kernel32 = ctypes.windll.kernel32

DRIVE_REMOVABLE = 2
for p in psutil.disk_partitions(all=True):
    drive_type = kernel32.GetDriveTypeW(p.mountpoint)
    type_name = {2: "Removable", 3: "Fixed", 5: "CD-ROM"}.get(
        drive_type, f"Unknown({drive_type})"
    )
    print(f"   {p.mountpoint} - {type_name} - {p.fstype}")

print("\n3. Testing disk_io module...")
sys.path.insert(0, ".")
try:
    from src.utils.disk_io import get_removable_disks, format_bytes

    disks = get_removable_disks()
    print(f"   Found {len(disks)} removable disks")
    for d in disks:
        print(f"   - {d.letter} ({format_bytes(d.total_bytes)}) errors={d.has_errors}")
except Exception as e:
    print(f"   ERROR: {e}")
    import traceback

    traceback.print_exc()

print("\n4. Testing i18n...")
try:
    from src.utils.i18n import setup_i18n, _

    setup_i18n(language="en")
    print(f"   English: '{_('Settings')}'")
    from src.utils.i18n import set_language

    set_language("ru")
    print(f"   Russian: '{_('Settings')}'")
except Exception as e:
    print(f"   ERROR: {e}")

print("\n5. Testing GUI import...")
try:
    from src.gui.app import create_app

    print("   GUI import OK")
except Exception as e:
    print(f"   ERROR: {e}")
    import traceback

    traceback.print_exc()

print("\n" + "=" * 50)
print("All tests completed!")
print("=" * 50)

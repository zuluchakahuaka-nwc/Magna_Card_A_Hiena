"""
USB Descriptor Reader - reads USB device information directly via Windows SetupAPI.
Replaces ChipGenius functionality.
"""

import ctypes
from ctypes import wintypes
from typing import Optional, Tuple, List, Dict
from dataclasses import dataclass
import re

from src.utils.logger import get_logger

logger = get_logger(__name__)

kernel32 = ctypes.windll.kernel32
setupapi = ctypes.windll.setupapi

DIGCF_PRESENT = 0x00000002
DIGCF_DEVICEINTERFACE = 0x00000010

GUID_DEVINTERFACE_USB_DEVICE = ctypes.c_byte(16)
ctypes.memmove(
    ctypes.byref(GUID_DEVINTERFACE_USB_DEVICE),
    (ctypes.c_byte * 16)(
        0xA5,
        0xDC,
        0xBF,
        0x10,
        0x65,
        0x30,
        0x11,
        0xD2,
        0x90,
        0x1F,
        0x00,
        0xC0,
        0x4F,
        0xB9,
        0x51,
        0xED,
    ),
    16,
)

SP_DEVINFO_DATA = ctypes.c_byte * 28

USB_REQUEST_GET_DESCRIPTOR = 0x06
USB_DEVICE_DESCRIPTOR_TYPE = 0x01
USB_CONFIGURATION_DESCRIPTOR_TYPE = 0x02
USB_STRING_DESCRIPTOR_TYPE = 0x03


@dataclass
class USBDeviceDescriptor:
    vid: int
    pid: int
    serial: str
    manufacturer: str
    product: str
    device_path: str
    instance_id: str


@dataclass
class FlashControllerInfo:
    vid: int
    pid: int
    vid_hex: str
    pid_hex: str
    serial: str
    manufacturer: str
    product: str
    controller_vendor: str
    controller_model: str
    flash_type: str
    flash_id: str
    firmware_version: str
    is_fake_risk: bool
    recommended_tool: str
    tool_url: str


CONTROLLER_VENDORS = {
    0x1F75: ("Phison", "https://usbdev.ru/files/phison/"),
    0x0951: ("Kingston/Phison", "https://usbdev.ru/files/phison/"),
    0x13FE: ("Kingston/Phison", "https://usbdev.ru/files/phison/"),
    0x058F: ("Alcor Micro", "https://usbdev.ru/files/alcor/"),
    0x090C: ("Silicon Motion", "https://usbdev.ru/files/smi/"),
    0x1E3D: ("Chipsbank", "https://usbdev.ru/files/cb/"),
    0x0BDA: ("Realtek", "https://usbdev.ru/files/realtek/"),
    0x0CF2: ("ENE", "https://usbdev.ru/files/ene/"),
    0x0781: ("SanDisk", "https://kb.sandisk.com/"),
    0x125F: ("ADATA", "https://usbdev.ru/files/phison/"),
    0x0DC6: ("Netac", "https://flashboot.ru/iflash/"),
    0x0C76: ("Micov", "https://flashboot.ru/iflash/"),
    0x1457: ("Firstopper", "https://flashboot.ru/iflash/"),
    0x3538: ("Patriot", "https://usbdev.ru/files/phison/"),
}

FAKE_DRIVE_CONTROLLERS = {
    (0x090C, 0x1000): "SMI SM3257 - VERY COMMON IN FAKES",
    (0x090C, 0x3000): "SMI SM3267 - VERY COMMON IN FAKES",
    (0x090C, 0x6000): "SMI SM328x - COMMON IN FAKES",
    (0x058F, 0x6387): "Alcor AU6987 - VERY COMMON IN FAKES",
    (0x058F, 0x6388): "Alcor AU6988 - COMMON IN FAKES",
    (0x058F, 0x6389): "Alcor AU6989 - COMMON IN FAKES",
    (0x1F75, 0x0916): "Phison PS2251-67 - VERY COMMON IN FAKES",
    (0x1F75, 0x0917): "Phison PS2251-68 - COMMON IN FAKES",
    (0x1E3D, 0x2096): "Chipsbank CBM2096 - COMMON IN FAKES",
    (0x1E3D, 0x2098): "Chipsbank CBM2098 - COMMON IN FAKES",
    (0x1E3D, 0x2198): "Chipsbank CBM2198 - COMMON IN FAKES",
    (0x0DC6, 0x1206): "Netac U208 - COMMON IN FAKES",
    (0x0C76, 0x0005): "Micov MUVI - COMMON IN FAKES",
    (0x1457, 0x1002): "Firstopper FSU30X - COMMON IN FAKES",
}


def get_usb_devices() -> List[USBDeviceDescriptor]:
    """
    Enumerate all USB devices using Windows SetupAPI.

    Returns:
        List of USB device descriptors
    """
    devices = []

    try:
        h_info = setupapi.SetupDiGetClassDevsW(
            ctypes.byref(GUID_DEVINTERFACE_USB_DEVICE),
            None,
            None,
            DIGCF_PRESENT | DIGCF_DEVICEINTERFACE,
        )

        if h_info == -1:
            logger.error("SetupDiGetClassDevsW failed")
            return devices

        index = 0
        while True:
            dev_info_data = (ctypes.c_byte * 28)()
            ctypes.memset(dev_info_data, 0, 28)
            ctypes.memmove(dev_info_data, ctypes.c_ulong(28), 4)

            if not setupapi.SetupDiEnumDeviceInfo(h_info, index, dev_info_data):
                break

            device_path = _get_device_path(h_info, index)
            instance_id = _get_device_instance_id(h_info, dev_info_data)

            if device_path and instance_id:
                vid, pid = _parse_vid_pid(instance_id)
                if vid and pid:
                    serial = _parse_serial(instance_id)
                    manufacturer = _get_device_registry_property(
                        h_info, dev_info_data, "Mfg"
                    )
                    product = _get_device_registry_property(
                        h_info, dev_info_data, "FriendlyName"
                    )

                    if not product:
                        product = _get_device_registry_property(
                            h_info, dev_info_data, "DeviceDesc"
                        )
                        if product and ";" in product:
                            product = product.split(";")[-1]

                    devices.append(
                        USBDeviceDescriptor(
                            vid=vid,
                            pid=pid,
                            serial=serial,
                            manufacturer=manufacturer or "Unknown",
                            product=product or "USB Device",
                            device_path=device_path,
                            instance_id=instance_id,
                        )
                    )

            index += 1

        setupapi.SetupDiDestroyDeviceInfoList(h_info)

    except Exception as e:
        logger.error(f"Error enumerating USB devices: {e}")

    logger.info(f"Found {len(devices)} USB devices")
    return devices


def _get_device_path(h_info, index: int) -> Optional[str]:
    """Get device interface path."""
    try:

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", ctypes.c_ulong),
                ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_byte * 8),
            ]

        interface_data = ctypes.c_byte * 32
        dev_interface_data = interface_data()
        ctypes.memset(dev_interface_data, 0, 32)
        ctypes.memmove(dev_interface_data, ctypes.c_ulong(32), 4)

        if not setupapi.SetupDiEnumDeviceInterfaces(
            h_info,
            None,
            ctypes.byref(GUID_DEVINTERFACE_USB_DEVICE),
            index,
            dev_interface_data,
        ):
            return None

        required_size = ctypes.c_ulong()
        setupapi.SetupDiGetDeviceInterfaceDetailW(
            h_info, dev_interface_data, None, 0, ctypes.byref(required_size), None
        )

        class DeviceInterfaceDetailData(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_ulong),
                ("DevicePath", ctypes.c_wchar * (required_size.value - 4)),
            ]

        detail_data = DeviceInterfaceDetailData()
        detail_data.cbSize = 6 if ctypes.sizeof(ctypes.c_void_p) == 4 else 8

        if setupapi.SetupDiGetDeviceInterfaceDetailW(
            h_info,
            dev_interface_data,
            ctypes.byref(detail_data),
            required_size,
            None,
            None,
        ):
            return detail_data.DevicePath

    except Exception as e:
        logger.debug(f"Error getting device path: {e}")

    return None


def _get_device_instance_id(h_info, dev_info_data) -> Optional[str]:
    """Get device instance ID."""
    try:
        required_size = ctypes.c_ulong()
        setupapi.SetupDiGetDeviceInstanceIdW(
            h_info, dev_info_data, None, 0, ctypes.byref(required_size)
        )

        buffer = ctypes.create_unicode_buffer(required_size.value)
        if setupapi.SetupDiGetDeviceInstanceIdW(
            h_info, dev_info_data, buffer, required_size, None
        ):
            return buffer.value

    except Exception as e:
        logger.debug(f"Error getting instance ID: {e}")

    return None


def _get_device_registry_property(
    h_info, dev_info_data, property_name: str
) -> Optional[str]:
    """Get device property from registry."""
    try:
        SPDRP_MFG = 0x0000000C
        SPDRP_FRIENDLYNAME = 0x0000000D
        SPDRP_DEVICEDESC = 0x00000000

        prop_map = {
            "Mfg": SPDRP_MFG,
            "FriendlyName": SPDRP_FRIENDLYNAME,
            "DeviceDesc": SPDRP_DEVICEDESC,
        }

        prop_id = prop_map.get(property_name, 0)

        required_size = ctypes.c_ulong()
        property_type = ctypes.c_ulong()

        setupapi.SetupDiGetDeviceRegistryPropertyW(
            h_info,
            dev_info_data,
            prop_id,
            ctypes.byref(property_type),
            None,
            0,
            ctypes.byref(required_size),
        )

        buffer = ctypes.create_unicode_buffer(required_size.value // 2)
        if setupapi.SetupDiGetDeviceRegistryPropertyW(
            h_info,
            dev_info_data,
            prop_id,
            ctypes.byref(property_type),
            buffer,
            required_size,
            None,
        ):
            return buffer.value

    except Exception as e:
        logger.debug(f"Error getting registry property {property_name}: {e}")

    return None


def _parse_vid_pid(instance_id: str) -> Tuple[Optional[int], Optional[int]]:
    """Parse VID and PID from instance ID."""
    vid = None
    pid = None

    vid_match = re.search(r"VID_([0-9A-Fa-f]{4})", instance_id, re.IGNORECASE)
    pid_match = re.search(r"PID_([0-9A-Fa-f]{4})", instance_id, re.IGNORECASE)

    if vid_match:
        vid = int(vid_match.group(1), 16)
    if pid_match:
        pid = int(pid_match.group(1), 16)

    return vid, pid


def _parse_serial(instance_id: str) -> str:
    """Parse serial number from instance ID."""
    parts = instance_id.split("\\")
    if len(parts) >= 3:
        serial_part = parts[2]
        serial_match = re.match(r"([0-9A-Fa-f]+)", serial_part, re.IGNORECASE)
        if serial_match:
            return serial_match.group(1)
    return ""


def get_flash_controller_info(drive_letter: str) -> Optional[FlashControllerInfo]:
    """
    Get detailed flash controller information for a drive.

    Args:
        drive_letter: Drive letter (e.g., 'F:')

    Returns:
        FlashControllerInfo or None
    """
    drive_letter = drive_letter[:2].upper()

    try:
        import subprocess

        result = subprocess.run(
            [
                "powershell",
                "-Command",
                f"""
$d = "{drive_letter}"
$vol = Get-CimInstance Win32_Volume | Where-Object {{ $_.DriveLetter -eq $d }}
if ($vol) {{
    Get-CimInstance Win32_DiskDrive | ForEach-Object {{
        $_.PNPDeviceID
    }}
}}
""",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )

        pnp_ids = result.stdout.strip().split("\n")

        for pnp_id in pnp_ids:
            if "USB\\" in pnp_id:
                vid, pid = _parse_vid_pid(pnp_id)
                if vid and pid:
                    return _build_controller_info(vid, pid, pnp_id)

    except Exception as e:
        logger.debug(f"PowerShell method failed: {e}")

    usb_devices = get_usb_devices()
    for device in usb_devices:
        if (
            "STORAGE" in device.product.upper()
            or "FLASH" in device.product.upper()
            or "USB" in device.product.upper()
        ):
            return _build_controller_info(device.vid, device.pid, device.instance_id)

    return None


def _build_controller_info(vid: int, pid: int, instance_id: str) -> FlashControllerInfo:
    """Build FlashControllerInfo from VID/PID."""
    vendor_info = CONTROLLER_VENDORS.get(
        vid, ("Unknown", "https://flashboot.ru/iflash/")
    )
    controller_vendor, tool_url = vendor_info

    fake_info = FAKE_DRIVE_CONTROLLERS.get((vid, pid))
    is_fake_risk = fake_info is not None

    controller_model = "Unknown"
    if fake_info:
        controller_model = fake_info.split(" - ")[0]
    elif vid == 0x1F75:
        controller_model = f"PS2251-{pid:04X}"
    elif vid == 0x058F:
        controller_model = f"AU{pid:04X}"
    elif vid == 0x090C:
        controller_model = f"SMI SM{pid:04X}"
    elif vid == 0x1E3D:
        controller_model = f"CBM{pid:04X}"

    recommended_tool = "Unknown"
    if vid == 0x1F75 or vid in [0x0951, 0x13FE, 0x125F, 0x3538]:
        recommended_tool = "Phison MPALL"
    elif vid == 0x058F:
        recommended_tool = "AlcorMP"
    elif vid == 0x090C:
        recommended_tool = "SMI MPTool"
    elif vid == 0x1E3D:
        recommended_tool = "Chipsbank MPTool"
    elif vid == 0x0BDA:
        recommended_tool = "Realtek MPTool"
    elif vid == 0x0CF2:
        recommended_tool = "ENE UT165 MPTool"

    serial = _parse_serial(instance_id)

    return FlashControllerInfo(
        vid=vid,
        pid=pid,
        vid_hex=f"{vid:04X}",
        pid_hex=f"{pid:04X}",
        serial=serial,
        manufacturer=controller_vendor,
        product="",
        controller_vendor=controller_vendor,
        controller_model=controller_model,
        flash_type="Unknown",
        flash_id="",
        firmware_version="",
        is_fake_risk=is_fake_risk,
        recommended_tool=recommended_tool,
        tool_url=tool_url,
    )


def get_all_usb_storage_devices() -> List[FlashControllerInfo]:
    """
    Get all USB storage devices with controller info.

    Returns:
        List of FlashControllerInfo
    """
    devices = get_usb_devices()
    storage_devices = []

    for device in devices:
        keywords = ["STORAGE", "FLASH", "DISK", "USB", "DRIVE", "CARD", "READER"]
        product_upper = device.product.upper()

        if any(kw in product_upper for kw in keywords):
            info = _build_controller_info(device.vid, device.pid, device.instance_id)
            info.product = device.product
            info.manufacturer = device.manufacturer
            storage_devices.append(info)

    return storage_devices

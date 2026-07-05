"""
Controller information module for detecting USB/SD controller details.
"""

from typing import Optional, Dict, List
from dataclasses import dataclass
import re

from src.utils.disk_io import DiskInfo
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


@dataclass
class ControllerInfo:
    """Information about flash controller."""

    vid: int
    pid: int
    vendor_name: str
    controller_name: str
    flash_type: str
    possible_repair_tools: List[str]
    notes: str
    tool_url: str = ""
    flashboot_url: str = ""

    @property
    def vid_pid_hex(self) -> str:
        return f"{self.vid:04X}:{self.pid:04X}"

    @property
    def full_name(self) -> str:
        if self.vendor_name and self.controller_name:
            return f"{self.vendor_name} {self.controller_name}"
        return self.vid_pid_hex


TOOL_DOWNLOADS = {
    "SMI MPTool": "https://usbdev.ru/files/smi/",
    "Phison MPALL": "https://usbdev.ru/files/phison/",
    "AlcorMP": "https://usbdev.ru/files/alcor/",
    "Chipsbank MPTool": "https://usbdev.ru/files/cb/",
    "Realtek MPTool": "https://usbdev.ru/files/realtek/",
    "ENE UT165 MPTool": "https://usbdev.ru/files/ene/",
    "ChipGenius": "https://usbdev.ru/files/chipgenius/",
    "Flash Drive Information Extractor": "https://usbdev.ru/files/fdiew/",
    "H2testw": "https://www.heise.de/download/product/h2testw",
    "SD Formatter": "https://www.sdcard.org/downloads/formatter/",
}

CONTROLLER_DATABASE: Dict[tuple, Dict] = {
    (0x0951, 0x1666): {
        "vendor": "Kingston",
        "controller": "DataTraveler",
        "flash_type": "MLC/TLC",
        "tools": ["Phison MPALL"],
        "notes": "Common Kingston flash drive",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
    (0x0951, 0x1653): {
        "vendor": "Kingston",
        "controller": "DT100 G3",
        "flash_type": "TLC",
        "tools": ["Phison MPALL"],
        "notes": "Kingston DataTraveler 100 G3",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
    (0x0781, 0x5567): {
        "vendor": "SanDisk",
        "controller": "Cruzer",
        "flash_type": "TLC",
        "tools": ["SanDisk Dashboard"],
        "notes": "Common SanDisk flash drive",
    },
    (0x0781, 0x5591): {
        "vendor": "SanDisk",
        "controller": "Ultra USB 3.0",
        "flash_type": "TLC",
        "tools": ["SanDisk Dashboard"],
        "notes": "SanDisk Ultra USB 3.0",
    },
    (0x090C, 0x1000): {
        "vendor": "Silicon Motion",
        "controller": "SMI SM3257",
        "flash_type": "Various",
        "tools": ["SMI MPTool"],
        "notes": "FAKE DRIVE WARNING - Common fake drive controller",
        "tool_url": "https://usbdev.ru/files/smi/",
    },
    (0x090C, 0x3000): {
        "vendor": "Silicon Motion",
        "controller": "SMI SM3267",
        "flash_type": "Various",
        "tools": ["SMI MPTool"],
        "notes": "FAKE DRIVE WARNING - Often used in fake drives",
        "tool_url": "https://usbdev.ru/files/smi/",
    },
    (0x090C, 0x6000): {
        "vendor": "Silicon Motion",
        "controller": "SMI SM328x",
        "flash_type": "Various",
        "tools": ["SMI MPTool"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://usbdev.ru/files/smi/",
    },
    (0x0CF2, 0x6250): {
        "vendor": "ENE",
        "controller": "UB6250",
        "flash_type": "Various",
        "tools": ["ENE UT165 MPTool"],
        "notes": "SD card reader controller",
        "tool_url": "https://usbdev.ru/files/ene/",
    },
    (0x058F, 0x6387): {
        "vendor": "Alcor Micro",
        "controller": "AU6987",
        "flash_type": "Various",
        "tools": ["AlcorMP"],
        "notes": "FAKE DRIVE WARNING - Very common in fake drives",
        "tool_url": "https://usbdev.ru/files/alcor/",
    },
    (0x058F, 0x6366): {
        "vendor": "Alcor Micro",
        "controller": "AU6366",
        "flash_type": "Various",
        "tools": ["AlcorMP"],
        "notes": "SD card reader controller",
        "tool_url": "https://usbdev.ru/files/alcor/",
    },
    (0x058F, 0x6388): {
        "vendor": "Alcor Micro",
        "controller": "AU6988",
        "flash_type": "Various",
        "tools": ["AlcorMP"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://usbdev.ru/files/alcor/",
    },
    (0x058F, 0x6389): {
        "vendor": "Alcor Micro",
        "controller": "AU6989",
        "flash_type": "Various",
        "tools": ["AlcorMP"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://usbdev.ru/files/alcor/",
    },
    (0x1F75, 0x0916): {
        "vendor": "Phison",
        "controller": "PS2251-67",
        "flash_type": "Various",
        "tools": ["Phison MPALL"],
        "notes": "FAKE DRIVE WARNING - Very common fake drive controller",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
    (0x1F75, 0x0917): {
        "vendor": "Phison",
        "controller": "PS2251-68",
        "flash_type": "Various",
        "tools": ["Phison MPALL"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
    (0x1E3D, 0x2096): {
        "vendor": "Chipsbank",
        "controller": "CBM2096",
        "flash_type": "Various",
        "tools": ["Chipsbank MPTool"],
        "notes": "FAKE DRIVE WARNING - Common in cheap/fake drives",
        "tool_url": "https://usbdev.ru/files/cb/",
    },
    (0x1E3D, 0x2098): {
        "vendor": "Chipsbank",
        "controller": "CBM2098",
        "flash_type": "Various",
        "tools": ["Chipsbank MPTool"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://usbdev.ru/files/cb/",
    },
    (0x1E3D, 0x2198): {
        "vendor": "Chipsbank",
        "controller": "CBM2198",
        "flash_type": "Various",
        "tools": ["Chipsbank MPTool"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://usbdev.ru/files/cb/",
    },
    (0x0BDA, 0x0129): {
        "vendor": "Realtek",
        "controller": "RTL8129",
        "flash_type": "Various",
        "tools": ["Realtek MPTool"],
        "notes": "Realtek card reader",
        "tool_url": "https://usbdev.ru/files/realtek/",
    },
    (0x0BDA, 0x0156): {
        "vendor": "Realtek",
        "controller": "RTL9210",
        "flash_type": "Various",
        "tools": ["Realtek MPTool"],
        "notes": "Realtek USB 3.2 card reader",
        "tool_url": "https://usbdev.ru/files/realtek/",
    },
    (0x13FE, 0x4100): {
        "vendor": "Kingston",
        "controller": "Phison PS2307",
        "flash_type": "Various",
        "tools": ["Phison MPALL"],
        "notes": "Kingston/Phison controller",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
    (0x125F, 0xC96A): {
        "vendor": "ADATA",
        "controller": "UV128",
        "flash_type": "TLC",
        "tools": ["Phison MPALL"],
        "notes": "ADATA UV128",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
    (0x0DC6, 0x1206): {
        "vendor": "Netac",
        "controller": "U208",
        "flash_type": "Various",
        "tools": ["Netac MPTool"],
        "notes": "FAKE DRIVE WARNING - Netac controller",
        "tool_url": "https://flashboot.ru/iflash/",
    },
    (0x1457, 0x1002): {
        "vendor": "Firstopper",
        "controller": "FSU30X",
        "flash_type": "Various",
        "tools": ["Firstopper MPTool"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://flashboot.ru/iflash/",
    },
    (0x0C76, 0x0005): {
        "vendor": "Micov",
        "controller": "MUVI",
        "flash_type": "Various",
        "tools": ["Micov MPTool"],
        "notes": "FAKE DRIVE WARNING",
        "tool_url": "https://flashboot.ru/iflash/",
    },
    (0x3538, 0x0054): {
        "vendor": "Patriot",
        "controller": "PS2251",
        "flash_type": "Various",
        "tools": ["Phison MPALL"],
        "notes": "Patriot USB drive",
        "tool_url": "https://usbdev.ru/files/phison/",
    },
}

SD_CARD_READERS = {
    "GLREADER": {
        "vendor": "Genesys Logic",
        "controller": "GL823K/SD Reader",
        "flash_type": "SD Card",
        "tools": ["SD Formatter", "H2testw"],
        "notes": "Built-in SD card reader - use SD Formatter for best results",
        "tool_url": "https://www.sdcard.org/downloads/formatter/",
    },
    "REALTEK": {
        "vendor": "Realtek",
        "controller": "RTS5129/RTS5139",
        "flash_type": "SD Card",
        "tools": ["SD Formatter", "Realtek MPTool"],
        "notes": "Realtek SD card reader",
        "tool_url": "https://www.sdcard.org/downloads/formatter/",
    },
    "RICOH": {
        "vendor": "Ricoh",
        "controller": "R5U822",
        "flash_type": "SD Card",
        "tools": ["SD Formatter"],
        "notes": "Ricoh SD card reader",
        "tool_url": "https://www.sdcard.org/downloads/formatter/",
    },
}


def get_controller_info(disk_info: DiskInfo) -> Optional[ControllerInfo]:
    """
    Get controller information for a disk.

    Args:
        disk_info: Disk to analyze

    Returns:
        ControllerInfo or None if not detected
    """
    if disk_info.vid is not None and disk_info.pid is not None:
        vid_pid = (disk_info.vid, disk_info.pid)

        if vid_pid in CONTROLLER_DATABASE:
            data = CONTROLLER_DATABASE[vid_pid]

            info = ControllerInfo(
                vid=disk_info.vid,
                pid=disk_info.pid,
                vendor_name=data.get("vendor", _("Unknown")),
                controller_name=data.get("controller", _("Unknown")),
                flash_type=data.get("flash_type", _("Unknown")),
                possible_repair_tools=data.get("tools", []),
                notes=data.get("notes", ""),
                tool_url=data.get("tool_url", ""),
            )

            logger.info(f"Detected controller: {info.full_name}")
            return info

    if disk_info.is_sd or "SD" in disk_info.model.upper():
        info = ControllerInfo(
            vid=disk_info.vid or 0,
            pid=disk_info.pid or 0,
            vendor_name="SD Card",
            controller_name="SD Card Reader",
            flash_type="SD Card",
            possible_repair_tools=["SD Formatter", "H2testw"],
            notes=_("SD Card detected. Use SD Formatter for best results."),
            tool_url="https://www.sdcard.org/downloads/formatter/",
        )
        return info

    if disk_info.vid is None or disk_info.pid is None:
        logger.warning(f"Could not detect VID/PID for {disk_info.letter}")
        info = ControllerInfo(
            vid=0,
            pid=0,
            vendor_name=disk_info.vendor or _("Unknown"),
            controller_name=disk_info.model or _("Unknown"),
            flash_type=_("Unknown"),
            possible_repair_tools=["ChipGenius", "Flash Drive Information Extractor"],
            notes=_("Use ChipGenius to detect controller info"),
            tool_url="https://usbdev.ru/files/chipgenius/",
        )
        return info

    info = ControllerInfo(
        vid=disk_info.vid,
        pid=disk_info.pid,
        vendor_name=disk_info.vendor or _("Unknown"),
        controller_name=disk_info.model or _("Unknown"),
        flash_type=_("Unknown"),
        possible_repair_tools=[_("Unknown - check flashboot.ru or usbdev.ru")],
        notes=_("Unknown controller. Check VID/PID on flashboot.ru"),
        tool_url="https://flashboot.ru/iflash/",
    )

    logger.info(f"Unknown controller: {info.vid_pid_hex}")
    return info


def get_sd_card_reader_info(reader_type: str) -> Optional[ControllerInfo]:
    """
    Get SD card reader info by type.

    Args:
        reader_type: Reader type string (e.g., 'GLREADER')

    Returns:
        ControllerInfo or None
    """
    reader_type_upper = reader_type.upper()
    for key, data in SD_CARD_READERS.items():
        if key in reader_type_upper:
            return ControllerInfo(
                vid=0,
                pid=0,
                vendor_name=data.get("vendor", _("Unknown")),
                controller_name=data.get("controller", _("Unknown")),
                flash_type=data.get("flash_type", _("Unknown")),
                possible_repair_tools=data.get("tools", []),
                notes=data.get("notes", ""),
                tool_url=data.get("tool_url", ""),
            )
    return None


def search_controller_by_vid_pid(vid: int, pid: int) -> Optional[Dict]:
    """
    Search controller database by VID/PID.

    Args:
        vid: Vendor ID
        pid: Product ID

    Returns:
        Controller data dict or None
    """
    return CONTROLLER_DATABASE.get((vid, pid))


def get_recommended_tools(controller_info: ControllerInfo) -> List[str]:
    """
    Get recommended repair tools for a controller.

    Args:
        controller_info: Controller information

    Returns:
        List of tool names/URLs
    """
    tools = controller_info.possible_repair_tools.copy()

    tools.append("ChipGenius - for detailed controller info")
    tools.append("Flash Drive Information Extractor")
    tools.append("Check flashboot.ru for MPTools")
    tools.append("Check usbdev.ru for firmware")

    return tools


def is_known_fake_controller(controller_info: Optional[ControllerInfo]) -> bool:
    """
    Check if controller is commonly used in fake drives.

    Args:
        controller_info: Controller information

    Returns:
        True if commonly associated with fake drives
    """
    if controller_info is None:
        return False

    fake_keywords = ["fake", "common fake", "cheap/fake"]

    notes_lower = controller_info.notes.lower()

    for keyword in fake_keywords:
        if keyword in notes_lower:
            return True

    return False

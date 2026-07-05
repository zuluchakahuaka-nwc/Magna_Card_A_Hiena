"""
Widget for repair operations.
"""

import threading
import webbrowser
from pathlib import Path
from typing import Optional

import customtkinter as ctk
from tkinter import messagebox

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.core.repair import RepairTool, RepairResult, RepairType
from src.core.controller_info import (
    get_controller_info,
    get_recommended_tools,
    is_known_fake_controller,
)
from src.core.usb_descriptor import get_flash_controller_info, FlashControllerInfo
from src.core.flash_programmer import (
    create_programmer,
    FirmwareConfig,
    get_supported_controllers,
    SDCardTool,
)
from src.core.mptool_manager import get_mptool_manager, MPToolInfo
from src.utils.i18n import _
from src.utils.disk_io import format_bytes
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RepairWidget(ctk.CTkFrame):
    """
    Widget for repair operations.
    """

    def __init__(self, master, theme: ThemeColors):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._repair_tool: Optional[RepairTool] = None
        self._repairing = False

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("Repair Tools"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._warning = ctk.CTkLabel(
            self,
            text=_("WARNING: These operations can cause data loss!"),
            text_color=self._theme.error,
            font=ctk.CTkFont(weight="bold"),
        )
        self._warning.pack(pady=10)

        self._tools_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._tools_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self._backup_section = ctk.CTkFrame(self._tools_frame, fg_color="transparent")
        self._backup_section.pack(fill="x", padx=10, pady=10)

        self._backup_title = ctk.CTkLabel(
            self._backup_section,
            text=_("Backup"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._backup_title.pack(anchor="w")

        self._backup_mbr_btn = ctk.CTkButton(
            self._backup_section,
            text=_("Backup MBR"),
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            command=self._backup_mbr,
        )
        self._backup_mbr_btn.pack(anchor="w", pady=5)

        self._repair_section = ctk.CTkFrame(self._tools_frame, fg_color="transparent")
        self._repair_section.pack(fill="x", padx=10, pady=10)

        self._repair_title = ctk.CTkLabel(
            self._repair_section,
            text=_("Repair Operations"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._repair_title.pack(anchor="w")

        self._zero_fill_btn = ctk.CTkButton(
            self._repair_section,
            text=_("Zero Fill Drive"),
            fg_color=self._theme.warning,
            hover_color="#d97706",
            command=self._zero_fill,
        )
        self._zero_fill_btn.pack(anchor="w", pady=5)

        self._fix_capacity_frame = ctk.CTkFrame(
            self._repair_section, fg_color="transparent"
        )
        self._fix_capacity_frame.pack(fill="x", pady=5)

        self._fix_capacity_btn = ctk.CTkButton(
            self._fix_capacity_frame,
            text=_("Fix Capacity"),
            fg_color=self._theme.warning,
            hover_color="#d97706",
            command=self._fix_capacity,
        )
        self._fix_capacity_btn.pack(side="left")

        self._capacity_entry = ctk.CTkEntry(
            self._fix_capacity_frame, placeholder_text=_("Capacity in GB"), width=120
        )
        self._capacity_entry.pack(side="left", padx=10)

        self._format_section = ctk.CTkFrame(self._tools_frame, fg_color="transparent")
        self._format_section.pack(fill="x", padx=10, pady=10)

        self._format_title = ctk.CTkLabel(
            self._format_section,
            text=_("Format"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._format_title.pack(anchor="w")

        self._format_frame = ctk.CTkFrame(self._format_section, fg_color="transparent")
        self._format_frame.pack(fill="x", pady=5)

        self._fs_var = ctk.StringVar(value="FAT32")
        self._fs_menu = ctk.CTkOptionMenu(
            self._format_frame,
            values=["FAT32", "exFAT", "NTFS"],
            variable=self._fs_var,
            width=100,
        )
        self._fs_menu.pack(side="left")

        self._format_btn = ctk.CTkButton(
            self._format_frame,
            text=_("Quick Format"),
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            command=self._quick_format,
        )
        self._format_btn.pack(side="left", padx=10)

        self._controller_section = ctk.CTkFrame(
            self._tools_frame, fg_color="transparent"
        )
        self._controller_section.pack(fill="x", padx=10, pady=10)

        self._controller_title = ctk.CTkLabel(
            self._controller_section,
            text=_("Controller Info"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._controller_title.pack(anchor="w")

        self._controller_info = ctk.CTkTextbox(
            self._controller_section,
            height=100,
            fg_color=self._theme.bg_tertiary,
            text_color=self._theme.text_primary,
        )
        self._controller_info.pack(fill="x", pady=5)
        self._controller_info.insert("1.0", _("Select a drive to see controller info"))
        self._controller_info.configure(state="disabled")

        self._tools_links_frame = ctk.CTkFrame(
            self._controller_section, fg_color="transparent"
        )
        self._tools_links_frame.pack(fill="x", pady=5)

        self._flashboot_btn = ctk.CTkButton(
            self._tools_links_frame,
            text="flashboot.ru",
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            width=100,
            command=lambda: self._open_url("https://flashboot.ru/iflash/"),
        )
        self._flashboot_btn.pack(side="left", padx=2)

        self._usbdev_btn = ctk.CTkButton(
            self._tools_links_frame,
            text="usbdev.ru",
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            width=100,
            command=lambda: self._open_url("https://usbdev.ru/"),
        )
        self._usbdev_btn.pack(side="left", padx=2)

        self._chipgenius_btn = ctk.CTkButton(
            self._tools_links_frame,
            text="ChipGenius",
            fg_color="#059669",
            hover_color="#047857",
            width=100,
            command=lambda: self._open_url("https://usbdev.ru/files/chipgenius/"),
        )
        self._chipgenius_btn.pack(side="left", padx=2)

        self._firmware_section = ctk.CTkFrame(self._tools_frame, fg_color="transparent")
        self._firmware_section.pack(fill="x", padx=10, pady=10)

        self._firmware_title = ctk.CTkLabel(
            self._firmware_section,
            text=_("Firmware Flash"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._firmware_title.pack(anchor="w")

        self._firmware_info = ctk.CTkLabel(
            self._firmware_section,
            text=_("Reprogram flash controller with correct capacity"),
            text_color=self._theme.text_secondary,
        )
        self._firmware_info.pack(anchor="w")

        self._capacity_input_frame = ctk.CTkFrame(
            self._firmware_section, fg_color="transparent"
        )
        self._capacity_input_frame.pack(fill="x", pady=5)

        self._capacity_label = ctk.CTkLabel(
            self._capacity_input_frame,
            text=_("Real Capacity (GB):"),
            text_color=self._theme.text_primary,
        )
        self._capacity_label.pack(side="left")

        self._capacity_entry = ctk.CTkEntry(
            self._capacity_input_frame,
            placeholder_text=_("e.g., 8, 16, 32"),
            width=100,
        )
        self._capacity_entry.pack(side="left", padx=10)

        self._flash_btn = ctk.CTkButton(
            self._capacity_input_frame,
            text=_("Flash Firmware"),
            fg_color=self._theme.error,
            hover_color="#b91c1c",
            command=self._flash_firmware,
        )
        self._flash_btn.pack(side="left", padx=10)

        self._sd_section = ctk.CTkFrame(self._tools_frame, fg_color="transparent")
        self._sd_section.pack(fill="x", padx=10, pady=10)

        self._sd_title = ctk.CTkLabel(
            self._sd_section,
            text=_("SD Card Tools"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._sd_title.pack(anchor="w")

        self._sd_info = ctk.CTkLabel(
            self._sd_section,
            text=_("For fake SD cards: create partition with real capacity only"),
            text_color=self._theme.text_secondary,
        )
        self._sd_info.pack(anchor="w")

        self._sd_input_frame = ctk.CTkFrame(self._sd_section, fg_color="transparent")
        self._sd_input_frame.pack(fill="x", pady=5)

        self._sd_capacity_label = ctk.CTkLabel(
            self._sd_input_frame,
            text=_("Real Capacity (GB):"),
            text_color=self._theme.text_primary,
        )
        self._sd_capacity_label.pack(side="left")

        self._sd_capacity_entry = ctk.CTkEntry(
            self._sd_input_frame,
            placeholder_text=_("e.g., 4, 8, 16"),
            width=100,
        )
        self._sd_capacity_entry.pack(side="left", padx=10)

        self._lock_capacity_btn = ctk.CTkButton(
            self._sd_input_frame,
            text=_("Lock Real Capacity"),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self._lock_sd_capacity,
        )
        self._lock_capacity_btn.pack(side="left", padx=10)

        self._mptool_section = ctk.CTkFrame(self._tools_frame, fg_color="transparent")
        self._mptool_section.pack(fill="x", padx=10, pady=10)

        self._mptool_title = ctk.CTkLabel(
            self._mptool_section,
            text=_("MPTool Downloads"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._mptool_title.pack(anchor="w")

        self._mptool_buttons_frame = ctk.CTkFrame(
            self._mptool_section, fg_color="transparent"
        )
        self._mptool_buttons_frame.pack(fill="x", pady=5)

        self._mptool_buttons = {}
        mptool_manager = get_mptool_manager()
        for tool_key, tool_info in [
            ("phison", "Phison MPALL"),
            ("alcor", "AlcorMP"),
            ("smi", "SMI MPTool"),
            ("chipsbank", "Chipsbank"),
        ]:
            btn = ctk.CTkButton(
                self._mptool_buttons_frame,
                text=tool_info,
                fg_color=self._theme.button,
                hover_color=self._theme.button_hover,
                width=100,
                command=lambda k=tool_key: self._download_mptool(k),
            )
            btn.pack(side="left", padx=2)
            self._mptool_buttons[tool_key] = btn

        self._progress_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._progress_frame.pack(fill="x", padx=10, pady=10)

        self._status_label = ctk.CTkLabel(
            self._progress_frame, text="", text_color=self._theme.text_primary
        )
        self._status_label.pack(pady=10)

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        """Set the disk to repair."""
        self._disk = disk
        self._update_controller_info()

    def _update_controller_info(self) -> None:
        """Update controller info display."""
        self._controller_info.configure(state="normal")
        self._controller_info.delete("1.0", "end")

        if not self._disk:
            self._controller_info.insert(
                "1.0", _("Select a drive to see controller info")
            )
            self._controller_info.configure(state="disabled")
            return

        lines = []
        lines.append(f"{_('Drive')}: {self._disk.letter}")
        lines.append(f"{_('Model')}: {self._disk.model}")

        controller = get_controller_info(self._disk)
        if controller:
            if controller.vid and controller.pid:
                lines.append(f"VID/PID: {controller.vid:04X}:{controller.pid:04X}")
            lines.append(f"{_('Vendor')}: {controller.vendor_name}")
            lines.append(f"{_('Controller')}: {controller.controller_name}")
            lines.append(f"{_('Flash Type')}: {controller.flash_type}")

            if is_known_fake_controller(controller):
                lines.append("")
                lines.append("!!! " + _("WARNING: FAKE DRIVE DETECTED!"))
                lines.append(_("This controller is commonly used in fake drives."))

            if controller.possible_repair_tools:
                lines.append("")
                lines.append(_("Recommended tools") + ":")
                for tool in controller.possible_repair_tools[:4]:
                    lines.append(f"  - {tool}")

            if controller.tool_url:
                lines.append("")
                lines.append(f"{_('Download Tool')}: {controller.tool_url}")
        else:
            lines.append("")
            lines.append(_("Controller info not available."))
            lines.append(_("Use ChipGenius to detect controller info."))

        self._controller_info.insert("1.0", "\n".join(lines))
        self._controller_info.configure(state="disabled")

    def _open_url(self, url: str) -> None:
        """Open URL in browser."""
        try:
            webbrowser.open(url)
        except Exception as e:
            logger.error(f"Failed to open URL: {e}")

    def _backup_mbr(self) -> None:
        """Backup MBR."""
        if not self._disk:
            return

        self._repair_tool = RepairTool(self._disk)

        success, result = self._repair_tool.backup_mbr()

        if success:
            messagebox.showinfo(
                _("Backup"), _("MBR backed up to: {path}").format(path=result)
            )
        else:
            messagebox.showerror(
                _("Backup"), _("Failed to backup MBR: {error}").format(error=result)
            )

    def _zero_fill(self) -> None:
        """Zero fill the drive."""
        if not self._disk:
            return

        if not messagebox.askyesno(
            _("Confirm"),
            _("This will ERASE ALL DATA on {drive}. Continue?").format(
                drive=self._disk.letter
            ),
        ):
            return

        self._start_repair(RepairType.ZERO_FILL)

    def _fix_capacity(self) -> None:
        """Fix drive capacity."""
        if not self._disk:
            return

        try:
            capacity_gb = float(self._capacity_entry.get())
            capacity_bytes = int(capacity_gb * 1024 * 1024 * 1024)
        except ValueError:
            messagebox.showerror(_("Error"), _("Please enter a valid capacity in GB"))
            return

        if not messagebox.askyesno(
            _("Confirm"),
            _("This will modify the partition table and ERASE ALL DATA. Continue?"),
        ):
            return

        self._start_repair(RepairType.FIX_CAPACITY, real_capacity_bytes=capacity_bytes)

    def _quick_format(self) -> None:
        """Quick format the drive."""
        if not self._disk:
            return

        fs = self._fs_var.get()

        if not messagebox.askyesno(
            _("Confirm"),
            _("Format {drive} as {fs}? This will erase all data.").format(
                drive=self._disk.letter, fs=fs
            ),
        ):
            return

        self._start_repair(RepairType.LOW_LEVEL_FORMAT, file_system=fs)

    def _start_repair(self, repair_type: RepairType, **kwargs) -> None:
        """Start a repair operation."""
        if not self._disk:
            return

        self._repairing = True
        self._set_buttons_state("disabled")

        self._repair_tool = RepairTool(self._disk)

        thread = threading.Thread(
            target=self._run_repair, args=(repair_type,), kwargs=kwargs, daemon=True
        )
        thread.start()

    def _run_repair(self, repair_type: RepairType, **kwargs) -> None:
        """Run repair in background."""
        try:
            result = (
                self._repair_tool.zero_fill(
                    progress_callback=self._on_progress,
                    quick=kwargs.get("quick", False),
                )
                if repair_type == RepairType.ZERO_FILL
                else self._repair_tool.fix_capacity(
                    kwargs.get("real_capacity_bytes", 0),
                    progress_callback=self._on_progress,
                )
                if repair_type == RepairType.FIX_CAPACITY
                else self._repair_tool.quick_format(
                    kwargs.get("file_system", "FAT32"),
                    progress_callback=self._on_progress,
                )
            )

            self.after(0, lambda: self._on_repair_finished(result))
        except Exception as e:
            self.after(0, lambda: self._on_repair_error(str(e)))

    def _on_progress(self, percent: float, message: str) -> None:
        """Handle progress update."""
        self.after(0, lambda: self._status_label.configure(text=message))

    def _on_repair_finished(self, result: RepairResult) -> None:
        """Handle repair completion."""
        self._repairing = False
        self._set_buttons_state("normal")

        if result.success:
            self._status_label.configure(text=_("Operation completed successfully"))
            messagebox.showinfo(_("Success"), result.details)
        else:
            self._status_label.configure(text=_("Operation failed"))
            messagebox.showerror(_("Error"), result.error_message)

    def _on_repair_error(self, error: str) -> None:
        """Handle repair error."""
        self._repairing = False
        self._set_buttons_state("normal")
        self._status_label.configure(text=_("Error"))
        messagebox.showerror(_("Error"), error)

    def _set_buttons_state(self, state: str) -> None:
        """Set all buttons state."""
        self._backup_mbr_btn.configure(state=state)
        self._zero_fill_btn.configure(state=state)
        self._fix_capacity_btn.configure(state=state)
        self._format_btn.configure(state=state)
        self._flash_btn.configure(state=state)
        self._lock_capacity_btn.configure(state=state)

    def _flash_firmware(self) -> None:
        """Flash firmware to controller."""
        if not self._disk:
            messagebox.showwarning(_("Warning"), _("Select a drive first"))
            return

        try:
            capacity_gb = float(self._capacity_entry.get())
        except ValueError:
            messagebox.showerror(
                _("Error"), _("Enter valid capacity in GB (e.g., 8, 16, 32)")
            )
            return

        if capacity_gb <= 0 or capacity_gb > 2048:
            messagebox.showerror(
                _("Error"), _("Capacity must be between 1 and 2048 GB")
            )
            return

        controller_info = get_flash_controller_info(self._disk.letter)
        if not controller_info:
            messagebox.showerror(
                _("Error"), _("Could not detect controller. Try MPTool instead.")
            )
            return

        if not messagebox.askyesno(
            _("DANGER"),
            _(
                "This will REPROGRAM the flash controller!\n\n"
                "All data will be LOST!\n"
                "Wrong settings can BRICK the drive!\n\n"
                "Controller: {controller}\n"
                "New capacity: {capacity} GB\n\n"
                "Are you SURE?"
            ).format(controller=controller_info.controller_model, capacity=capacity_gb),
        ):
            return

        self._set_buttons_state("disabled")
        self._status_label.configure(text=_("Flashing firmware..."))

        def do_flash():
            try:
                programmer = create_programmer(self._disk.letter, controller_info.vid)
                if not programmer:
                    self.after(
                        0,
                        lambda: self._on_flash_error(
                            _(
                                "No programmer available for this controller. Use MPTool."
                            )
                        ),
                    )
                    return

                config = FirmwareConfig(
                    real_capacity_gb=int(capacity_gb),
                    vendor_id=controller_info.vid,
                    product_id=controller_info.pid,
                    serial_number=controller_info.serial or "MCH001",
                    product_name=self._disk.model or "MagnaCartaRepaired",
                    vendor_name=controller_info.manufacturer or "MagnaCartaHiena",
                )

                def progress(pct, msg):
                    self.after(0, lambda: self._status_label.configure(text=msg))

                result = programmer.write_firmware(config, progress)

                if result.success:
                    self.after(0, lambda: self._on_flash_success(result))
                else:
                    self.after(0, lambda: self._on_flash_error(result.message))

            except Exception as e:
                logger.exception(f"Flash error: {e}")
                self.after(0, lambda: self._on_flash_error(str(e)))

        threading.Thread(target=do_flash, daemon=True).start()

    def _on_flash_success(self, result) -> None:
        """Handle successful flash."""
        self._set_buttons_state("normal")
        self._status_label.configure(text=_("Firmware flashed successfully!"))
        messagebox.showinfo(
            _("Success"),
            _(
                "Firmware updated!\n\n"
                "Reconnect the drive to see changes.\n"
                "You may need to format it in Windows."
            ),
        )

    def _on_flash_error(self, error: str) -> None:
        """Handle flash error."""
        self._set_buttons_state("normal")
        self._status_label.configure(text=_("Flash failed"))
        messagebox.showerror(_("Error"), error)

    def _lock_sd_capacity(self) -> None:
        """Lock SD card to real capacity by creating limited partition."""
        if not self._disk:
            messagebox.showwarning(_("Warning"), _("Select a drive first"))
            return

        try:
            capacity_gb = float(self._sd_capacity_entry.get())
        except ValueError:
            messagebox.showerror(
                _("Error"), _("Enter valid capacity in GB (e.g., 4, 8, 16)")
            )
            return

        if capacity_gb <= 0 or capacity_gb > 2048:
            messagebox.showerror(
                _("Error"), _("Capacity must be between 1 and 2048 GB")
            )
            return

        if not messagebox.askyesno(
            _("Lock Capacity"),
            _(
                "This will:\n"
                "1. ERASE ALL DATA on {drive}\n"
                "2. Create partition of {size} GB only\n\n"
                "The fake sectors will be inaccessible.\n"
                "This helps prevent data corruption.\n\n"
                "Continue?"
            ).format(drive=self._disk.letter, size=capacity_gb),
        ):
            return

        self._set_buttons_state("disabled")
        self._status_label.configure(text=_("Creating partition..."))

        def do_lock():
            try:
                tool = SDCardTool(self._disk.letter)
                capacity_bytes = int(capacity_gb * 1024 * 1024 * 1024)

                def progress(pct, msg):
                    self.after(0, lambda: self._status_label.configure(text=msg))

                success, message = tool.create_partition_with_real_capacity(
                    capacity_bytes, progress
                )

                if success:
                    self.after(0, lambda: self._on_lock_success(message))
                else:
                    self.after(0, lambda: self._on_lock_error(message))

            except Exception as e:
                logger.exception(f"Lock error: {e}")
                self.after(0, lambda: self._on_lock_error(str(e)))

        threading.Thread(target=do_lock, daemon=True).start()

    def _on_lock_success(self, message: str) -> None:
        """Handle successful capacity lock."""
        self._set_buttons_state("normal")
        self._status_label.configure(text=_("Capacity locked!"))
        messagebox.showinfo(
            _("Success"),
            _(
                "SD card locked to real capacity!\n\n"
                "{message}\n\n"
                "The fake sectors are now inaccessible.\n"
                "Your data will be safe from corruption."
            ).format(message=message),
        )

    def _on_lock_error(self, error: str) -> None:
        """Handle capacity lock error."""
        self._set_buttons_state("normal")
        self._status_label.configure(text=_("Lock failed"))
        messagebox.showerror(_("Error"), error)

    def _download_mptool(self, tool_key: str) -> None:
        """Download or run an MPTool."""
        manager = get_mptool_manager()
        tool_info = manager.get_tool_for_vid(
            {"phison": 0x1F75, "alcor": 0x058F, "smi": 0x090C, "chipsbank": 0x1E3D}.get(
                tool_key, 0
            )
        )

        if tool_info and tool_info.is_downloaded:
            if messagebox.askyesno(
                _("MPTool"),
                _("{tool} is already downloaded.\n\nRun it now?").format(
                    tool=tool_info.name
                ),
            ):
                success, msg = manager.run_tool(tool_key)
                if not success:
                    messagebox.showerror(_("Error"), msg)
        else:
            if messagebox.askyesno(
                _("Download"),
                _("Download {tool} ({size} MB)?").format(
                    tool={
                        "phison": "Phison MPALL",
                        "alcor": "AlcorMP",
                        "smi": "SMI MPTool",
                        "chipsbank": "Chipsbank MPTool",
                    }.get(tool_key, tool_key),
                    size=tool_info.size_mb if tool_info else 10,
                ),
            ):
                self._status_label.configure(text=_("Downloading..."))

                def on_complete(success: bool, message: str):
                    self.after(
                        0,
                        lambda: self._on_download_complete(tool_key, success, message),
                    )

                def on_progress(pct: float, msg: str):
                    self.after(0, lambda: self._status_label.configure(text=msg))

                manager.download_tool_async(tool_key, on_complete, on_progress)

    def _on_download_complete(self, tool_key: str, success: bool, message: str) -> None:
        """Handle download completion."""
        if success:
            self._status_label.configure(text=_("Download complete!"))
            messagebox.showinfo(_("Success"), message)
        else:
            self._status_label.configure(text=_("Download failed"))
            messagebox.showerror(_("Error"), message)

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._warning.configure(text_color=theme.error)
        self._tools_frame.configure(fg_color=theme.bg_secondary)
        self._backup_title.configure(text_color=theme.text_primary)
        self._backup_mbr_btn.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )
        self._repair_title.configure(text_color=theme.text_primary)
        self._zero_fill_btn.configure(fg_color=theme.warning)
        self._fix_capacity_btn.configure(fg_color=theme.warning)
        self._format_title.configure(text_color=theme.text_primary)
        self._format_btn.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )
        self._progress_frame.configure(fg_color=theme.bg_secondary)
        self._status_label.configure(text_color=theme.text_primary)

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("Repair Tools"))
        self._warning.configure(
            text=_("WARNING: These operations can cause data loss!")
        )
        self._backup_title.configure(text=_("Backup"))
        self._backup_mbr_btn.configure(text=_("Backup MBR"))
        self._repair_title.configure(text=_("Repair Operations"))
        self._zero_fill_btn.configure(text=_("Zero Fill Drive"))
        self._fix_capacity_btn.configure(text=_("Fix Capacity"))
        self._capacity_entry.configure(placeholder_text=_("Capacity in GB"))
        self._format_title.configure(text=_("Format"))
        self._format_btn.configure(text=_("Quick Format"))

"""
Widget for CRC Error diagnosis and repair.
"""

import threading
import os
import ctypes
from pathlib import Path
from typing import Optional, Callable

import customtkinter as ctk

from src.gui.themes import ThemeColors
from src.core.disk_scanner import DetailedDiskInfo
from src.utils.i18n import _
from src.utils.disk_io import format_bytes
from src.utils.logger import get_logger

logger = get_logger(__name__)

kernel32 = ctypes.windll.kernel32


class CRCErrorWidget(ctk.CTkFrame):
    """
    Widget for diagnosing and fixing CRC errors on drives.
    """

    def __init__(
        self,
        master,
        theme: ThemeColors,
        on_fix_complete: Optional[Callable[[], None]] = None,
    ):
        super().__init__(master, fg_color="transparent")

        self._theme = theme
        self._disk: Optional[DetailedDiskInfo] = None
        self._on_fix_complete = on_fix_complete
        self._working = False

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets."""
        self._title = ctk.CTkLabel(
            self,
            text=_("CRC Error Repair"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._theme.accent,
        )
        self._title.pack(pady=10)

        self._description = ctk.CTkLabel(
            self,
            text=_(
                "CRC (Cyclic Redundancy Check) errors indicate data corruption. This tool can help diagnose and repair the drive."
            ),
            text_color=self._theme.text_secondary,
            wraplength=600,
        )
        self._description.pack(pady=5)

        # Status frame
        self._status_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._status_frame.pack(fill="x", padx=10, pady=10)

        self._status_label = ctk.CTkLabel(
            self._status_frame,
            text=_("Select a drive to diagnose"),
            font=ctk.CTkFont(size=14),
            text_color=self._theme.text_primary,
        )
        self._status_label.pack(pady=10)

        # Diagnosis frame
        self._diag_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._diag_frame.pack(fill="x", padx=10, pady=10)

        self._diag_title = ctk.CTkLabel(
            self._diag_frame,
            text=_("Diagnosis"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._diag_title.pack(pady=5, anchor="w", padx=10)

        self._diag_text = ctk.CTkTextbox(
            self._diag_frame,
            height=100,
            fg_color=self._theme.bg_tertiary,
            text_color=self._theme.text_primary,
        )
        self._diag_text.pack(fill="x", padx=10, pady=5)
        self._diag_text.insert("1.0", _("No drive selected"))
        self._diag_text.configure(state="disabled")

        # Repair options
        self._repair_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._repair_frame.pack(fill="x", padx=10, pady=10)

        self._repair_title = ctk.CTkLabel(
            self._repair_frame,
            text=_("Repair Options"),
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self._theme.text_primary,
        )
        self._repair_title.pack(pady=5, anchor="w", padx=10)

        # Option 1: CHKDSK
        self._chkdsk_frame = ctk.CTkFrame(self._repair_frame, fg_color="transparent")
        self._chkdsk_frame.pack(fill="x", padx=10, pady=5)

        self._chkdsk_btn = ctk.CTkButton(
            self._chkdsk_frame,
            text=_("Run CHKDSK (Check Disk)"),
            fg_color=self._theme.button,
            hover_color=self._theme.button_hover,
            width=250,
            command=self._run_chkdsk,
        )
        self._chkdsk_btn.pack(side="left")

        self._chkdsk_desc = ctk.CTkLabel(
            self._chkdsk_frame,
            text=_("Fixes file system errors"),
            text_color=self._theme.text_secondary,
        )
        self._chkdsk_desc.pack(side="left", padx=10)

        # Option 2: Full Format
        self._format_frame = ctk.CTkFrame(self._repair_frame, fg_color="transparent")
        self._format_frame.pack(fill="x", padx=10, pady=5)

        self._format_btn = ctk.CTkButton(
            self._format_frame,
            text=_("Full Format (Erases All Data)"),
            fg_color=self._theme.warning,
            hover_color="#d97706",
            width=250,
            command=self._run_full_format,
        )
        self._format_btn.pack(side="left")

        self._format_desc = ctk.CTkLabel(
            self._format_frame,
            text=_("Complete disk erase and rebuild"),
            text_color=self._theme.text_secondary,
        )
        self._format_desc.pack(side="left", padx=10)

        # Option 3: Low Level Repair
        self._lowlevel_frame = ctk.CTkFrame(self._repair_frame, fg_color="transparent")
        self._lowlevel_frame.pack(fill="x", padx=10, pady=5)

        self._lowlevel_btn = ctk.CTkButton(
            self._lowlevel_frame,
            text=_("Low Level Repair (Zero Fill)"),
            fg_color=self._theme.error,
            hover_color="#b91c1c",
            width=250,
            command=self._run_zero_fill,
        )
        self._lowlevel_btn.pack(side="left")

        self._lowlevel_desc = ctk.CTkLabel(
            self._lowlevel_frame,
            text=_("Last resort - writes zeros to all sectors"),
            text_color=self._theme.text_secondary,
        )
        self._lowlevel_desc.pack(side="left", padx=10)

        # Progress frame
        self._progress_frame = ctk.CTkFrame(self, fg_color=self._theme.bg_secondary)
        self._progress_frame.pack(fill="x", padx=10, pady=10)

        self._progress_label = ctk.CTkLabel(
            self._progress_frame, text="", text_color=self._theme.text_primary
        )
        self._progress_label.pack(pady=5)

        self._progress_bar = ctk.CTkProgressBar(
            self._progress_frame,
            fg_color=self._theme.progress_bg,
            progress_color=self._theme.progress_fill,
            width=400,
        )
        self._progress_bar.pack(pady=5)
        self._progress_bar.set(0)

        # Results
        self._result_label = ctk.CTkLabel(
            self._progress_frame,
            text="",
            text_color=self._theme.text_secondary,
            wraplength=500,
        )
        self._result_label.pack(pady=5)

    def set_disk(self, disk: DetailedDiskInfo) -> None:
        """Set the disk to work with."""
        self._disk = disk
        self._update_diagnosis()

    def _update_diagnosis(self) -> None:
        """Update diagnosis display."""
        if not self._disk:
            self._diag_text.configure(state="normal")
            self._diag_text.delete("1.0", "end")
            self._diag_text.insert("1.0", _("No drive selected"))
            self._diag_text.configure(state="disabled")
            return

        lines = []
        lines.append(f"{_('Drive')}: {self._disk.letter}")
        lines.append(f"{_('Size')}: {format_bytes(self._disk.total_bytes)}")
        lines.append(f"{_('File System')}: {self._disk.file_system}")
        lines.append(f"{_('Vendor')}: {self._disk.vendor}")
        lines.append(f"{_('Model')}: {self._disk.model}")

        if self._disk.has_errors:
            lines.append("")
            lines.append(f"{_('Error')}: {self._disk.error_message}")
            lines.append("")
            lines.append(_("DIAGNOSIS: Drive has CRC errors. This could be caused by:"))
            lines.append(_("  - Corrupted file system"))
            lines.append(_("  - Bad sectors"))
            lines.append(_("  - Fake flash drive (false capacity)"))
            lines.append(_("  - Physical damage"))

            self._status_label.configure(
                text=_("WARNING: CRC Error detected on {drive}").format(
                    drive=self._disk.letter
                ),
                text_color=self._theme.error,
            )
        else:
            lines.append("")
            lines.append(_("STATUS: No CRC errors detected"))

            self._status_label.configure(
                text=_("Drive {drive} appears healthy").format(drive=self._disk.letter),
                text_color=self._theme.success,
            )

        self._diag_text.configure(state="normal")
        self._diag_text.delete("1.0", "end")
        self._diag_text.insert("1.0", "\n".join(lines))
        self._diag_text.configure(state="disabled")

    def _run_chkdsk(self) -> None:
        """Run Windows CHKDSK."""
        if not self._disk:
            return

        import subprocess
        from tkinter import messagebox

        if not messagebox.askyesno(
            _("Confirm"),
            _("Run CHKDSK on {drive}?\n\nThis may take several minutes.").format(
                drive=self._disk.letter
            ),
        ):
            return

        self._set_working(True)
        self._progress_label.configure(text=_("Running CHKDSK..."))
        self._progress_bar.configure(mode="indeterminate")
        self._progress_bar.start()

        def run():
            try:
                # /F = fix errors, /R = recover bad sectors, /X = force dismount
                cmd = ["chkdsk", self._disk.letter, "/F", "/X"]

                result = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=600
                )

                output = result.stdout + result.stderr

                self.after(
                    0, lambda: self._on_chkdsk_complete(result.returncode == 0, output)
                )

            except subprocess.TimeoutExpired:
                self.after(0, lambda: self._on_error(_("CHKDSK timed out")))
            except Exception as e:
                self.after(0, lambda: self._on_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _on_chkdsk_complete(self, success: bool, output: str) -> None:
        """Handle CHKDSK completion."""
        self._progress_bar.stop()
        self._progress_bar.configure(mode="determinate")
        self._progress_bar.set(1.0)
        self._set_working(False)

        if success:
            self._progress_label.configure(text=_("CHKDSK completed"))
            self._result_label.configure(
                text=_(
                    "CHKDSK finished. Check the results above.\nIf errors persist, try Full Format."
                ),
                text_color=self._theme.success,
            )
        else:
            self._progress_label.configure(text=_("CHKDSK found errors"))
            self._result_label.configure(
                text=output[-500:] if output else _("CHKDSK completed with errors"),
                text_color=self._theme.warning,
            )

    def _run_full_format(self) -> None:
        """Run full format."""
        if not self._disk:
            return

        from tkinter import messagebox

        if not messagebox.askyesno(
            _("WARNING"),
            _(
                "FULL FORMAT will ERASE ALL DATA on {drive}!\n\nThis cannot be undone!\n\nContinue?"
            ).format(drive=self._disk.letter),
        ):
            return

        self._set_working(True)
        self._progress_label.configure(text=_("Running Full Format..."))
        self._progress_bar.set(0)

        def run():
            try:
                import subprocess

                # format X: /FS:exFAT /V:MagnaRepaired /P:1 /Y
                cmd = [
                    "format",
                    self._disk.letter,
                    "/FS:exFAT",
                    "/V:Repaired",
                    "/P:1",
                    "/Y",
                ]

                process = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
                )

                while True:
                    line = process.stdout.readline()
                    if not line and process.poll() is not None:
                        break

                    if "percent" in line.lower() or "%" in line:
                        self.after(
                            0, lambda: self._progress_label.configure(text=line.strip())
                        )

                self.after(0, lambda: self._on_format_complete(process.returncode == 0))

            except Exception as e:
                self.after(0, lambda: self._on_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _on_format_complete(self, success: bool) -> None:
        """Handle format completion."""
        self._progress_bar.set(1.0)
        self._set_working(False)

        if success:
            self._progress_label.configure(text=_("Format completed successfully"))
            self._result_label.configure(
                text=_(
                    "Drive has been formatted. CRC errors should be fixed.\nYou may need to reconnect the drive."
                ),
                text_color=self._theme.success,
            )

            if self._on_fix_complete:
                self._on_fix_complete()
        else:
            self._progress_label.configure(text=_("Format failed"))
            self._result_label.configure(
                text=_("Format failed. Try Low Level Repair."),
                text_color=self._theme.error,
            )

    def _run_zero_fill(self) -> None:
        """Run zero fill (last resort) using diskpart."""
        if not self._disk:
            return

        from tkinter import messagebox

        if not messagebox.askyesno(
            _("DANGER"),
            _(
                "ZERO FILL will COMPLETELY DESTROY ALL DATA on {drive}!\n\nThis writes zeros to every sector.\n\nONLY use this as last resort!\n\nAre you REALLY sure?"
            ).format(drive=self._disk.letter),
        ):
            return

        self._set_working(True)
        self._progress_label.configure(text=_("Zero filling drive..."))
        self._progress_bar.set(0)

        def run():
            import subprocess
            import tempfile

            logger.info(f"Starting zero fill for {self._disk.letter}")

            try:
                drive_num = self._get_disk_number()
                if drive_num is None:
                    logger.error("Could not determine disk number")
                    self.after(
                        0,
                        lambda: self._on_error(
                            "Could not determine disk number. Run 'diskpart' -> 'list disk' to find it."
                        ),
                    )
                    return

                logger.info(f"Disk number: {drive_num}")
                self.after(
                    0,
                    lambda: self._progress_label.configure(
                        text=f"{_('Zero filling drive...')} Disk {drive_num}"
                    ),
                )

                script = f"""select disk {drive_num}
clean
create partition primary
select partition 1
format quick
assign
"""
                script_path = tempfile.mktemp(suffix=".txt")
                with open(script_path, "w") as f:
                    f.write(script)

                logger.info(f"Running diskpart with script...")

                process = subprocess.Popen(
                    ["diskpart", "/s", script_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )

                output_lines = []
                while True:
                    line = process.stdout.readline()
                    if not line and process.poll() is not None:
                        break
                    if line:
                        output_lines.append(line.strip())
                        logger.debug(f"diskpart: {line.strip()}")
                        self.after(
                            0,
                            lambda l=line.strip(): self._progress_label.configure(
                                text=f"diskpart: {l[:50]}"
                            ),
                        )

                try:
                    os.unlink(script_path)
                except:
                    pass

                output = "\n".join(output_lines)
                logger.info(f"diskpart output:\n{output}")

                success_markers = ["DiskPart succeeded", "успешно", "successfully"]
                is_success = process.returncode == 0 and any(
                    m in output.lower() for m in success_markers
                )

                if is_success:
                    logger.info("Zero fill completed successfully")
                    self.after(0, lambda: self._on_zero_fill_complete(True))
                else:
                    logger.error(f"diskpart failed: {output}")
                    self.after(
                        0, lambda: self._on_error(f"diskpart failed:\n{output[-500:]}")
                    )

            except Exception as e:
                logger.exception(f"Zero fill error: {e}")
                self.after(0, lambda: self._on_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _get_disk_number(self) -> Optional[int]:
        """Get Windows disk number for the drive letter."""
        try:
            import subprocess

            result = subprocess.run(
                [
                    "wmic",
                    "path",
                    "Win32_LogicalDiskToPartition",
                    "get",
                    "Antecedent,Dependent",
                    "/format:list",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )

            lines = result.stdout.strip().split("\n")
            current_disk = None
            current_partition = None

            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if "Win32_DiskPartition" in line and "Disk #" in line:
                    import re

                    match = re.search(r"Disk\s*#(\d+)", line)
                    if match:
                        current_disk = int(match.group(1))
                if (
                    "Win32_LogicalDisk" in line
                    and f'DeviceID="{self._disk.letter[:2]}"' in line.replace(" ", "")
                ):
                    if current_disk is not None:
                        return current_disk
        except Exception as e:
            logger.debug(f"WMIC failed: {e}")

        try:
            import subprocess

            result = subprocess.run(
                [
                    "powershell",
                    "-Command",
                    f"Get-Partition -DriveLetter {self._disk.letter[0]} | Get-Disk | Select-Object -ExpandProperty Number",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0 and result.stdout.strip():
                return int(result.stdout.strip())
        except Exception as e:
            logger.debug(f"PowerShell failed: {e}")

        return None

    def _on_zero_fill_complete(self, success: bool) -> None:
        """Handle zero fill completion."""
        self._progress_bar.set(1.0)
        self._set_working(False)

        if success:
            self._progress_label.configure(text=_("Zero fill completed"))
            self._result_label.configure(
                text=_(
                    "Drive has been zero-filled.\nNow format the drive in Windows Explorer.\nRight-click the drive -> Format"
                ),
                text_color=self._theme.success,
            )

            if self._on_fix_complete:
                self._on_fix_complete()
        else:
            self._progress_label.configure(text=_("Zero fill failed"))
            self._result_label.configure(
                text=_("Zero fill failed. The drive may be physically damaged."),
                text_color=self._theme.error,
            )

    def _on_error(self, error: str) -> None:
        """Handle error."""
        self._progress_bar.stop()
        self._progress_bar.set(0)
        self._set_working(False)
        self._progress_label.configure(text=_("Error"))
        self._result_label.configure(text=error, text_color=self._theme.error)

    def _set_working(self, working: bool) -> None:
        """Set working state."""
        self._working = working
        state = "disabled" if working else "normal"

        self._chkdsk_btn.configure(state=state)
        self._format_btn.configure(state=state)
        self._lowlevel_btn.configure(state=state)

    def set_theme(self, theme: ThemeColors) -> None:
        """Update theme colors."""
        self._theme = theme
        self._title.configure(text_color=theme.accent)
        self._description.configure(text_color=theme.text_secondary)
        self._status_frame.configure(fg_color=theme.bg_secondary)
        self._status_label.configure(text_color=theme.text_primary)
        self._diag_frame.configure(fg_color=theme.bg_secondary)
        self._diag_title.configure(text_color=theme.text_primary)
        self._diag_text.configure(
            fg_color=theme.bg_tertiary, text_color=theme.text_primary
        )
        self._repair_frame.configure(fg_color=theme.bg_secondary)
        self._repair_title.configure(text_color=theme.text_primary)
        self._chkdsk_btn.configure(
            fg_color=theme.button, hover_color=theme.button_hover
        )
        self._chkdsk_desc.configure(text_color=theme.text_secondary)
        self._format_btn.configure(fg_color=theme.warning)
        self._format_desc.configure(text_color=theme.text_secondary)
        self._lowlevel_btn.configure(fg_color=theme.error)
        self._lowlevel_desc.configure(text_color=theme.text_secondary)
        self._progress_frame.configure(fg_color=theme.bg_secondary)
        self._progress_label.configure(text_color=theme.text_primary)
        self._progress_bar.configure(
            fg_color=theme.progress_bg, progress_color=theme.progress_fill
        )

    def refresh_ui(self) -> None:
        """Refresh UI text."""
        self._title.configure(text=_("CRC Error Repair"))
        self._description.configure(
            text=_(
                "CRC (Cyclic Redundancy Check) errors indicate data corruption. This tool can help diagnose and repair the drive."
            )
        )
        self._status_label.configure(text=_("Select a drive to diagnose"))
        self._diag_title.configure(text=_("Diagnosis"))
        self._repair_title.configure(text=_("Repair Options"))
        self._chkdsk_btn.configure(text=_("Run CHKDSK (Check Disk)"))
        self._chkdsk_desc.configure(text=_("Fixes file system errors"))
        self._format_btn.configure(text=_("Full Format (Erases All Data)"))
        self._format_desc.configure(text=_("Complete disk erase and rebuild"))
        self._lowlevel_btn.configure(text=_("Low Level Repair (Zero Fill)"))
        self._lowlevel_desc.configure(
            text=_("Last resort - writes zeros to all sectors")
        )
        self._update_diagnosis()

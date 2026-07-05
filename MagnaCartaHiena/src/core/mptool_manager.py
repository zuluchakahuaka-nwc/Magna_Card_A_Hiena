"""
MPTool Manager - downloads and manages Mass Production Tools for flash controllers.
"""

import os
import json
import tempfile
import zipfile
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, List, Dict, Callable, Tuple
from dataclasses import dataclass
import subprocess
import threading

from src.utils.logger import get_logger

logger = get_logger(__name__)

MPTOOL_DATABASE = {
    "phison": {
        "name": "Phison MPALL",
        "version": "v5.03.0D",
        "url": "https://usbdev.ru/files/phison/MPALL_v5.03.0D.zip",
        "mirror": "https://flashboot.ru/tag/MPALL",
        "filename": "MPALL_v5.03.0D.zip",
        "executable": "MPALL_F1_9000_v50300D_00.exe",
        "controllers": [0x1F75, 0x0951, 0x13FE, 0x125F, 0x3538],
        "size_mb": 15,
    },
    "alcor": {
        "name": "AlcorMP",
        "version": "v21.07.01.00",
        "url": "https://usbdev.ru/files/alcor/AlcorMP_v21.07.01.00.zip",
        "mirror": "https://flashboot.ru/tag/AlcorMP",
        "filename": "AlcorMP_v21.07.01.00.zip",
        "executable": "AlcorMP.exe",
        "controllers": [0x058F],
        "size_mb": 8,
    },
    "smi": {
        "name": "SMI MPTool",
        "version": "v2.5.66",
        "url": "https://usbdev.ru/files/smi/SMI_MPTool_v2.5.66.zip",
        "mirror": "https://flashboot.ru/tag/SMI",
        "filename": "SMI_MPTool_v2.5.66.zip",
        "executable": "SMI MPTool v2.5.66.exe",
        "controllers": [0x090C],
        "size_mb": 12,
    },
    "chipsbank": {
        "name": "Chipsbank MPTool",
        "version": "v4.0.0.0",
        "url": "https://usbdev.ru/files/cb/CBM209x_MPTool_v4.0.0.0.zip",
        "mirror": "https://flashboot.ru/tag/Chipsbank",
        "filename": "CBM209x_MPTool_v4.0.0.0.zip",
        "executable": "CBM209x_MPTool.exe",
        "controllers": [0x1E3D],
        "size_mb": 5,
    },
    "realtek": {
        "name": "Realtek MPTool",
        "version": "v1.0.0",
        "url": "https://usbdev.ru/files/realtek/Realtek_MPTool.zip",
        "mirror": "https://flashboot.ru/tag/Realtek",
        "filename": "Realtek_MPTool.zip",
        "executable": "Realtek_MPTool.exe",
        "controllers": [0x0BDA],
        "size_mb": 10,
    },
    "ene": {
        "name": "ENE UT165 MPTool",
        "version": "v1.0.0",
        "url": "https://usbdev.ru/files/ene/ENE_UT165_MPTool.zip",
        "mirror": "https://flashboot.ru/tag/ENE",
        "filename": "ENE_UT165_MPTool.zip",
        "executable": "UT165_MP.exe",
        "controllers": [0x0CF2],
        "size_mb": 3,
    },
}

BUILTIN_TOOLS_DIR = Path(__file__).parent.parent.parent / "tools"


@dataclass
class MPToolInfo:
    name: str
    version: str
    url: str
    filename: str
    executable: str
    size_mb: int
    is_downloaded: bool
    local_path: Optional[str]


class MPToolManager:
    """Manages MPTool downloads and execution."""

    def __init__(self):
        self.tools_dir = BUILTIN_TOOLS_DIR
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        self._load_cache()

    def _load_cache(self) -> None:
        """Load download cache."""
        cache_file = self.tools_dir / "cache.json"
        if cache_file.exists():
            try:
                with open(cache_file, "r") as f:
                    self.cache = json.load(f)
            except:
                self.cache = {}
        else:
            self.cache = {}

    def _save_cache(self) -> None:
        """Save download cache."""
        cache_file = self.tools_dir / "cache.json"
        with open(cache_file, "w") as f:
            json.dump(self.cache, f, indent=2)

    def get_tool_for_vid(self, vid: int) -> Optional[MPToolInfo]:
        """
        Get appropriate MPTool for a vendor ID.

        Args:
            vid: USB Vendor ID

        Returns:
            MPToolInfo or None
        """
        for tool_key, tool_data in MPTOOL_DATABASE.items():
            if vid in tool_data.get("controllers", []):
                tool_dir = self.tools_dir / tool_key
                exe_path = tool_dir / tool_data["executable"]
                is_downloaded = exe_path.exists()

                return MPToolInfo(
                    name=tool_data["name"],
                    version=tool_data["version"],
                    url=tool_data["url"],
                    filename=tool_data["filename"],
                    executable=tool_data["executable"],
                    size_mb=tool_data["size_mb"],
                    is_downloaded=is_downloaded,
                    local_path=str(exe_path) if is_downloaded else None,
                )

        return None

    def list_available_tools(self) -> List[MPToolInfo]:
        """List all available MPTools."""
        tools = []

        for tool_key, tool_data in MPTOOL_DATABASE.items():
            tool_dir = self.tools_dir / tool_key
            exe_path = tool_dir / tool_data["executable"]
            is_downloaded = exe_path.exists()

            tools.append(
                MPToolInfo(
                    name=tool_data["name"],
                    version=tool_data["version"],
                    url=tool_data["url"],
                    filename=tool_data["filename"],
                    executable=tool_data["executable"],
                    size_mb=tool_data["size_mb"],
                    is_downloaded=is_downloaded,
                    local_path=str(exe_path) if is_downloaded else None,
                )
            )

        return tools

    def download_tool(
        self,
        tool_name: str,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> Tuple[bool, str]:
        """
        Download an MPTool.

        Args:
            tool_name: Tool key (e.g., 'phison', 'alcor')
            progress_callback: Progress callback (percent, message)

        Returns:
            Tuple of (success, message)
        """
        tool_data = MPTOOL_DATABASE.get(tool_name)
        if not tool_data:
            return False, f"Unknown tool: {tool_name}"

        tool_dir = self.tools_dir / tool_name
        tool_dir.mkdir(parents=True, exist_ok=True)

        zip_path = tool_dir / tool_data["filename"]

        if progress_callback:
            progress_callback(0, f"Downloading {tool_data['name']}...")

        try:
            url = tool_data["url"]

            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            )

            with urllib.request.urlopen(req, timeout=60) as response:
                total_size = int(response.headers.get("Content-Length", 0))
                downloaded = 0
                chunk_size = 8192

                with open(zip_path, "wb") as f:
                    while True:
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)

                        if total_size > 0 and progress_callback:
                            percent = (downloaded / total_size) * 0.9
                            progress_callback(
                                percent,
                                f"Downloaded {downloaded // 1024}KB / {total_size // 1024}KB",
                            )

            if progress_callback:
                progress_callback(0.9, "Extracting...")

            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(tool_dir)

            zip_path.unlink()

            self.cache[tool_name] = {
                "downloaded": True,
                "version": tool_data["version"],
            }
            self._save_cache()

            exe_path = tool_dir / tool_data["executable"]
            if exe_path.exists():
                if progress_callback:
                    progress_callback(1.0, "Download complete!")
                return True, f"Downloaded to {exe_path}"
            else:
                return False, f"Downloaded but executable not found at {exe_path}"

        except urllib.error.URLError as e:
            logger.error(f"Download failed: {e}")
            return False, f"Download failed: {e}"
        except zipfile.BadZipFile as e:
            logger.error(f"Bad zip file: {e}")
            return False, f"Bad zip file: {e}"
        except Exception as e:
            logger.exception(f"Download error: {e}")
            return False, str(e)

    def download_tool_async(
        self,
        tool_name: str,
        complete_callback: Callable[[bool, str], None],
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> None:
        """Download tool asynchronously."""

        def _download():
            success, message = self.download_tool(tool_name, progress_callback)
            complete_callback(success, message)

        thread = threading.Thread(target=_download, daemon=True)
        thread.start()

    def run_tool(
        self, tool_name: str, drive_letter: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Run an MPTool.

        Args:
            tool_name: Tool key
            drive_letter: Optional drive letter to repair

        Returns:
            Tuple of (success, message)
        """
        tool_data = MPTOOL_DATABASE.get(tool_name)
        if not tool_data:
            return False, f"Unknown tool: {tool_name}"

        tool_dir = self.tools_dir / tool_name
        exe_path = tool_dir / tool_data["executable"]

        if not exe_path.exists():
            return False, f"Tool not downloaded. Download it first."

        try:
            if drive_letter:
                logger.info(f"Running {tool_data['name']} for drive {drive_letter}")
            else:
                logger.info(f"Running {tool_data['name']}")

            process = subprocess.Popen(
                [str(exe_path)],
                cwd=str(tool_dir),
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )

            return True, f"Started {tool_data['name']} (PID: {process.pid})"

        except Exception as e:
            logger.exception(f"Error running tool: {e}")
            return False, str(e)

    def get_tool_status(self, tool_name: str) -> Dict:
        """Get status of a tool."""
        tool_data = MPTOOL_DATABASE.get(tool_name)
        if not tool_data:
            return {"exists": False}

        tool_dir = self.tools_dir / tool_name
        exe_path = tool_dir / tool_data["executable"]
        zip_path = tool_dir / tool_data["filename"]

        return {
            "exists": exe_path.exists(),
            "downloaded": self.cache.get(tool_name, {}).get("downloaded", False),
            "version": tool_data["version"],
            "size_mb": tool_data["size_mb"],
            "exe_path": str(exe_path) if exe_path.exists() else None,
        }

    def delete_tool(self, tool_name: str) -> bool:
        """Delete a downloaded tool."""
        import shutil

        tool_dir = self.tools_dir / tool_name
        if tool_dir.exists():
            try:
                shutil.rmtree(tool_dir)
                if tool_name in self.cache:
                    del self.cache[tool_name]
                    self._save_cache()
                return True
            except Exception as e:
                logger.error(f"Error deleting tool: {e}")
                return False
        return True


def get_mptool_manager() -> MPToolManager:
    """Get global MPTool manager instance."""
    return MPToolManager()

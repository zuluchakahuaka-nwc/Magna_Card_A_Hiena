"""
Data recovery module for scanning and recovering deleted files.

Uses file carving techniques to find and recover deleted files
from flash drives and SD cards.
"""

import os
import time
from pathlib import Path
from typing import Optional, Callable, List, Dict, Tuple
from dataclasses import dataclass, field
from enum import Enum
import struct

from src.utils.disk_io import DiskInfo, format_bytes
from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class RecoveryStatus(Enum):
    PENDING = "pending"
    SCANNING = "scanning"
    RECOVERING = "recovering"
    COMPLETE = "complete"
    ERROR = "error"


class FileType(Enum):
    JPEG = "jpeg"
    PNG = "png"
    GIF = "gif"
    BMP = "bmp"
    PDF = "pdf"
    DOC = "doc"
    DOCX = "docx"
    XLS = "xls"
    XLSX = "xlsx"
    ZIP = "zip"
    RAR = "rar"
    SEVENZ = "7z"
    MP3 = "mp3"
    MP4 = "mp4"
    AVI = "avi"
    TXT = "txt"
    UNKNOWN = "unknown"


@dataclass
class RecoveredFile:
    file_type: FileType
    start_offset: int
    size: int
    filename: str = ""
    recovered: bool = False
    recovery_path: str = ""
    error_message: str = ""


@dataclass
class RecoveryResult:
    status: RecoveryStatus = RecoveryStatus.PENDING
    files_found: int = 0
    files_recovered: int = 0
    bytes_recovered: int = 0
    duration_seconds: float = 0
    recovered_files: List[RecoveredFile] = field(default_factory=list)
    error_message: str = ""
    cancelled: bool = False


FILE_SIGNATURES = {
    b"\xff\xd8\xff": (FileType.JPEG, [b"\xff\xd9"]),
    b"\x89PNG\r\n\x1a\n": (FileType.PNG, [b"IEND\xc2\xa5`\x42"]),
    b"GIF87a": (FileType.GIF, [b"\x00\x3b"]),
    b"GIF89a": (FileType.GIF, [b"\x00\x3b"]),
    b"BM": (FileType.BMP, []),
    b"%PDF": (FileType.PDF, [b"%%EOF"]),
    b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1": (FileType.DOC, []),
    b"PK\x03\x04": (FileType.ZIP, []),
    b"PK\x05\x06": (FileType.ZIP, []),
    b"Rar!\x1a\x07": (FileType.RAR, []),
    b"7z\xbc\xaf\x27\x1c": (FileType.SEVENZ, []),
    b"ID3": (FileType.MP3, []),
    b"\xff\xfb": (FileType.MP3, []),
    b"\x00\x00\x00\x20ftypisom": (FileType.MP4, []),
    b"\x00\x00\x00\x18ftypmp42": (FileType.MP4, []),
    b"RIFF": (FileType.AVI, []),
}


class DataRecovery:
    MAX_FILE_SIZE = 100 * 1024 * 1024
    CHUNK_SIZE = 64 * 1024

    def __init__(self, disk_info: DiskInfo):
        self.disk_info = disk_info
        self.drive_letter = disk_info.letter
        self._stop_requested = False
        self._found_files: List[RecoveredFile] = []

    def stop(self) -> None:
        self._stop_requested = True
        logger.info("Stop requested for data recovery")

    def scan(
        self,
        progress_callback: Optional[Callable[[float, str, int], None]] = None,
        file_types: Optional[List[FileType]] = None,
    ) -> RecoveryResult:
        self._stop_requested = False
        self._found_files = []

        result = RecoveryResult(status=RecoveryStatus.SCANNING)
        start_time = time.time()

        try:
            drive_root = self.drive_letter[:2] + "\\"
            total_size = self.disk_info.total_bytes
            scanned_bytes = 0

            with open(drive_root, "rb") as f:
                buffer = b""
                offset = 0

                while offset < total_size:
                    if self._stop_requested:
                        result.cancelled = True
                        break

                    chunk = f.read(self.CHUNK_SIZE)
                    if not chunk:
                        break

                    buffer += chunk
                    scanned_bytes += len(chunk)

                    progress = scanned_bytes / total_size
                    if progress_callback:
                        progress_callback(
                            progress,
                            _("Scanning... Found: {count} files").format(
                                count=len(self._found_files)
                            ),
                            len(self._found_files),
                        )

                    self._scan_buffer(buffer, offset, file_types)

                    buffer = buffer[-1024:]
                    offset += len(chunk)

            result.files_found = len(self._found_files)
            result.recovered_files = self._found_files
            result.status = RecoveryStatus.COMPLETE

        except Exception as e:
            result.status = RecoveryStatus.ERROR
            result.error_message = str(e)
            logger.error(f"Data recovery scan failed: {e}")

        result.duration_seconds = time.time() - start_time
        return result

    def _scan_buffer(
        self, buffer: bytes, base_offset: int, file_types: Optional[List[FileType]]
    ) -> None:
        for sig, (ftype, end_sigs) in FILE_SIGNATURES.items():
            if file_types and ftype not in file_types:
                continue

            pos = 0
            while True:
                idx = buffer.find(sig, pos)
                if idx == -1:
                    break

                file_offset = base_offset + idx
                if self._is_duplicate(file_offset):
                    pos = idx + 1
                    continue

                file_size = self._estimate_file_size(buffer, idx, ftype, end_sigs)

                if 0 < file_size <= self.MAX_FILE_SIZE:
                    filename = f"recovered_{file_offset}_{ftype.value}"

                    self._found_files.append(
                        RecoveredFile(
                            file_type=ftype,
                            start_offset=file_offset,
                            size=file_size,
                            filename=filename,
                        )
                    )

                pos = idx + 1

    def _is_duplicate(self, offset: int) -> bool:
        for f in self._found_files:
            if abs(f.start_offset - offset) < 1024:
                return True
        return False

    def _estimate_file_size(
        self,
        buffer: bytes,
        start_idx: int,
        file_type: FileType,
        end_signatures: List[bytes],
    ) -> int:
        if not end_signatures:
            return 1024 * 1024

        for end_sig in end_signatures:
            end_idx = buffer.find(end_sig, start_idx)
            if end_idx != -1:
                return end_idx - start_idx + len(end_sig)

        return min(len(buffer) - start_idx, self.MAX_FILE_SIZE)

    def recover_files(
        self,
        files: List[RecoveredFile],
        output_dir: Path,
        progress_callback: Optional[Callable[[float, str, int, int], None]] = None,
    ) -> RecoveryResult:
        self._stop_requested = False

        result = RecoveryResult(status=RecoveryStatus.RECOVERING)
        start_time = time.time()

        try:
            output_dir.mkdir(parents=True, exist_ok=True)

            drive_root = self.drive_letter[:2] + "\\"

            with open(drive_root, "rb") as src:
                for i, rec_file in enumerate(files):
                    if self._stop_requested:
                        result.cancelled = True
                        break

                    if progress_callback:
                        progress_callback(
                            i / len(files),
                            _("Recovering: {name}").format(name=rec_file.filename),
                            i + 1,
                            len(files),
                        )

                    try:
                        src.seek(rec_file.start_offset)
                        data = src.read(rec_file.size)

                        ext = self._get_extension(rec_file.file_type)
                        out_path = output_dir / f"{rec_file.filename}{ext}"

                        with open(out_path, "wb") as dst:
                            dst.write(data)

                        rec_file.recovered = True
                        rec_file.recovery_path = str(out_path)
                        result.files_recovered += 1
                        result.bytes_recovered += rec_file.size

                    except Exception as e:
                        rec_file.error_message = str(e)
                        logger.warning(f"Failed to recover {rec_file.filename}: {e}")

            result.recovered_files = files
            result.status = RecoveryStatus.COMPLETE

        except Exception as e:
            result.status = RecoveryStatus.ERROR
            result.error_message = str(e)
            logger.error(f"File recovery failed: {e}")

        result.duration_seconds = time.time() - start_time
        return result

    def _get_extension(self, file_type: FileType) -> str:
        extensions = {
            FileType.JPEG: ".jpg",
            FileType.PNG: ".png",
            FileType.GIF: ".gif",
            FileType.BMP: ".bmp",
            FileType.PDF: ".pdf",
            FileType.DOC: ".doc",
            FileType.DOCX: ".docx",
            FileType.XLS: ".xls",
            FileType.XLSX: ".xlsx",
            FileType.ZIP: ".zip",
            FileType.RAR: ".rar",
            FileType.SEVENZ: ".7z",
            FileType.MP3: ".mp3",
            FileType.MP4: ".mp4",
            FileType.AVI: ".avi",
            FileType.TXT: ".txt",
            FileType.UNKNOWN: ".bin",
        }
        return extensions.get(file_type, ".bin")


def scan_for_recoverable_files(
    disk_info: DiskInfo,
    progress_callback: Optional[Callable[[float, str, int], None]] = None,
    file_types: Optional[List[FileType]] = None,
) -> RecoveryResult:
    recovery = DataRecovery(disk_info)
    return recovery.scan(progress_callback, file_types)


def recover_files(
    disk_info: DiskInfo,
    files: List[RecoveredFile],
    output_dir: Path,
    progress_callback: Optional[Callable[[float, str, int, int], None]] = None,
) -> RecoveryResult:
    recovery = DataRecovery(disk_info)
    return recovery.recover_files(files, output_dir, progress_callback)

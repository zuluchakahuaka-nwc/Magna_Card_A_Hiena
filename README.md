# Magna Carta Hiena — USB Flash Drive & SD Card Management Suite

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**A complete desktop utility for the full lifecycle of USB flash drives and SD cards — diagnostics, firmware-level repair, data recovery and secure wiping.**

> Windows 10/11 only · Python 3.11+ · CustomTkinter GUI · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2. Administrator rights required for low-level disk access.

## Features

- **Fake-capacity detection** — identifies drives that falsely report their storage size
- **Speed benchmark** — sequential read/write throughput test
- **Error scan & CRC tools** — bad-block surface scan, CHKDSK, format, zero-fill
- **USB descriptor reading** — full device enumeration (a free ChipGenius replacement)
- **Firmware repair / programming** for popular flash controllers: Phison (PS2251, PS2303), Alcor Micro (AU6987–AU6989), Silicon Motion/SMI (SM3257, SM3267, SM328x), Chipsbank (CBM2096, CBM2098, CBM2198); downloads mass-production (MP) tools: Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool
- **SD card real-capacity lock** — creates a partition limited to the true usable capacity
- **Data recovery** — file carving to recover deleted or lost files
- **Secure wipe** — irreversible data destruction
- **Multi-language GUI** — 10 interface languages, dark/light themes, PDF / HTML / JSON report export

## Install & Quick start

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

Alternatively, run `install.bat` (install dependencies) or `run.bat` (create a virtual environment and launch). Build a portable executable with `python build.py --all`.

## Usage

1. Launch the application **as administrator**.
2. Insert a USB flash drive or SD card.
3. Select the device in the sidebar.
4. Switch between tabs: Info · Capacity Test · Benchmark · Error Scan · CRC · Repair · Data Recovery · Wipe · Report · Settings.

## Warnings

This tool performs low-level disk operations. **Secure wipe, repair and firmware features can permanently destroy data.** Use it only on drives you own, and **always back up your data first**. Use at your own risk.

## License

MIT — see [LICENSE](LICENSE).

# Magna Carta Hiena — Suite zur Verwaltung von USB-Sticks und SD-Karten

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**Ein Desktop-Werkzeug für den gesamten Lebenszyklus von USB-Sticks und SD-Karten – Diagnose, Firmware-Reparatur, Datenwiederherstellung und sicheres Löschen.**

> Nur Windows 10/11 · Python 3.11+ · CustomTkinter-Oberfläche · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2. Für Low-Level-Festplattenoperationen sind Administratorrechte erforderlich.

## Funktionen

- **Erkennung gefälschter Kapazität** — erkennt Laufwerke mit falscher Kapazitätsangabe
- **Geschwindigkeitstest** — sequenzielle Lese-/Schreib-Messung
- **Fehlerprüfung & CRC-Tools** — Suche nach fehlerhaften Blöcken, CHKDSK, Formatierung, Nullen schreiben
- **USB-Deskriptoren lesen** — vollständige Gerätezählung (kostenloser ChipGenius-Ersatz)
- **Firmware-Reparatur/Programmierung** für beliebte Controller: Phison (PS2251, PS2303), Alcor Micro (AU6987–AU6989), Silicon Motion/SMI (SM3257, SM3267, SM328x), Chipsbank (CBM2096, CBM2098, CBM2198); Download von Mass-Production-Tools (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool
- **Echte SD-Kapazität sperren** — Partition auf die reale Kapazität beschränkt
- **Datenwiederherstellung** — Wiederherstellung gelöschter oder verlorener Dateien
- **Sicheres Löschen** — unwiderrufliche Datenvernichtung
- **Mehrsprachige Oberfläche** — 10 Sprachen, dunkles/helles Design, Berichtexport in PDF / HTML / JSON

## Installation & Schnellstart

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

Alternativ führe `install.bat` (Abhängigkeiten installieren) oder `run.bat` (virtuelle Umgebung erstellen und starten) aus. Portablen exe bauen: `python build.py --all`.

## Verwendung

1. Starte die Anwendung **als Administrator**.
2. USB-Stick oder SD-Karte einstecken.
3. Gerät in der Seitenleiste wählen.
4. Zwischen Tabs wechseln: Info · Kapazitätstest · Geschwindigkeit · Fehler · CRC · Reparatur · Wiederherstellung · Löschen · Bericht · Einstellungen.

## Warnhinweise

Dieses Tool führt Low-Level-Festplattenoperationen durch. **Löschen, Reparatur und Firmware können Daten unwiderruflich zerstören.** Verwende es nur auf eigenen Laufwerken und **erstelle immer ein Backup** im Voraus. Verwendung auf eigene Gefahr.

## Lizenz

MIT — siehe [LICENSE](LICENSE).

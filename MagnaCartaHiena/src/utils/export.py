"""
Report export utilities for PDF, HTML, and JSON formats.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import asdict

from src.utils.logger import get_logger
from src.utils.i18n import _

logger = get_logger(__name__)


class ReportExporter:
    """
    Export diagnostic reports in various formats.
    """

    def __init__(self, template_dir: Optional[Path] = None):
        """
        Initialize report exporter.

        Args:
            template_dir: Directory containing report templates
        """
        if template_dir is None:
            template_dir = (
                Path(__file__).parent.parent.parent / "resources" / "report_templates"
            )
        self.template_dir = template_dir

    def export_json(self, data: Dict[str, Any], output_path: Path) -> bool:
        """
        Export report as JSON.

        Args:
            data: Report data dictionary
            output_path: Output file path

        Returns:
            True if successful
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)

            logger.info(f"JSON report exported to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export JSON report: {e}")
            return False

    def export_html(
        self, data: Dict[str, Any], output_path: Path, include_charts: bool = True
    ) -> bool:
        """
        Export report as HTML.

        Args:
            data: Report data dictionary
            output_path: Output file path
            include_charts: Whether to include chart images

        Returns:
            True if successful
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)

            html_content = self._generate_html_report(data, include_charts)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html_content)

            logger.info(f"HTML report exported to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export HTML report: {e}")
            return False

    def export_pdf(self, data: Dict[str, Any], output_path: Path) -> bool:
        """
        Export report as PDF.

        Args:
            data: Report data dictionary
            output_path: Output file path

        Returns:
            True if successful
        """
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import (
                SimpleDocTemplate,
                Paragraph,
                Spacer,
                Table,
                TableStyle,
                Image,
            )
            from reportlab.lib.enums import TA_CENTER, TA_LEFT

            output_path.parent.mkdir(parents=True, exist_ok=True)

            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=72,
            )

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                "CustomTitle",
                parent=styles["Heading1"],
                fontSize=24,
                alignment=TA_CENTER,
                spaceAfter=30,
            )
            heading_style = ParagraphStyle(
                "CustomHeading", parent=styles["Heading2"], fontSize=14, spaceAfter=12
            )

            story = []

            story.append(Paragraph("Magna Carta Hiena", title_style))
            story.append(Paragraph(_("Diagnostic Report"), styles["Heading2"]))
            story.append(Spacer(1, 12))

            report_time = data.get("timestamp", datetime.now().isoformat())
            story.append(Paragraph(f"{_('Date')}: {report_time}", styles["Normal"]))
            story.append(Spacer(1, 24))

            if "disk_info" in data:
                story.append(Paragraph(_("Disk Information"), heading_style))
                disk_data = data["disk_info"]

                disk_table_data = [
                    [_("Drive"), disk_data.get("letter", "N/A")],
                    [_("Label"), disk_data.get("volume_name", "N/A")],
                    [_("File System"), disk_data.get("file_system", "N/A")],
                    [_("Total Size"), disk_data.get("total_bytes_formatted", "N/A")],
                    [_("Vendor"), disk_data.get("vendor", "N/A")],
                    [_("Model"), disk_data.get("model", "N/A")],
                ]

                disk_table = Table(disk_table_data, colWidths=[2 * inch, 4 * inch])
                disk_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
                            ("GRID", (0, 0), (-1, -1), 1, colors.black),
                            ("PADDING", (0, 0), (-1, -1), 6),
                        ]
                    )
                )
                story.append(disk_table)
                story.append(Spacer(1, 24))

            if "capacity_test" in data:
                story.append(Paragraph(_("Capacity Test Results"), heading_style))
                cap_data = data["capacity_test"]

                is_fake = cap_data.get("is_fake", False)
                status = _("FAKE DETECTED") if is_fake else _("GENUINE")
                status_color = colors.red if is_fake else colors.green

                cap_table_data = [
                    [_("Status"), status],
                    [
                        _("Claimed Capacity"),
                        cap_data.get("claimed_capacity_formatted", "N/A"),
                    ],
                    [
                        _("Real Capacity"),
                        cap_data.get("real_capacity_formatted", "N/A"),
                    ],
                    [_("Test Duration"), f"{cap_data.get('duration_seconds', 0):.1f}s"],
                    [_("Blocks Tested"), str(cap_data.get("blocks_tested", 0))],
                    [_("Errors Found"), str(cap_data.get("errors_found", 0))],
                ]

                cap_table = Table(cap_table_data, colWidths=[2 * inch, 4 * inch])
                cap_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
                            ("GRID", (0, 0), (-1, -1), 1, colors.black),
                            ("TEXTCOLOR", (1, 0), (1, 0), status_color),
                            ("PADDING", (0, 0), (-1, -1), 6),
                        ]
                    )
                )
                story.append(cap_table)
                story.append(Spacer(1, 24))

            if "benchmark" in data:
                story.append(Paragraph(_("Benchmark Results"), heading_style))
                bench_data = data["benchmark"]

                bench_table_data = [
                    [
                        _("Sequential Read"),
                        f"{bench_data.get('seq_read_mbps', 0):.2f} MB/s",
                    ],
                    [
                        _("Sequential Write"),
                        f"{bench_data.get('seq_write_mbps', 0):.2f} MB/s",
                    ],
                    [
                        _("Random 4K Read"),
                        f"{bench_data.get('rand_read_mbps', 0):.2f} MB/s",
                    ],
                    [
                        _("Random 4K Write"),
                        f"{bench_data.get('rand_write_mbps', 0):.2f} MB/s",
                    ],
                ]

                bench_table = Table(bench_table_data, colWidths=[2 * inch, 4 * inch])
                bench_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
                            ("GRID", (0, 0), (-1, -1), 1, colors.black),
                            ("PADDING", (0, 0), (-1, -1), 6),
                        ]
                    )
                )
                story.append(bench_table)
                story.append(Spacer(1, 24))

            if "error_scan" in data:
                story.append(Paragraph(_("Error Scan Results"), heading_style))
                err_data = data["error_scan"]

                err_table_data = [
                    [_("Total Sectors"), str(err_data.get("total_sectors", 0))],
                    [_("Bad Sectors"), str(err_data.get("bad_sectors", 0))],
                    [_("Scan Duration"), f"{err_data.get('duration_seconds', 0):.1f}s"],
                ]

                err_table = Table(err_table_data, colWidths=[2 * inch, 4 * inch])
                err_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
                            ("GRID", (0, 0), (-1, -1), 1, colors.black),
                            ("PADDING", (0, 0), (-1, -1), 6),
                        ]
                    )
                )
                story.append(err_table)

            doc.build(story)

            logger.info(f"PDF report exported to {output_path}")
            return True

        except ImportError:
            logger.error("reportlab not installed, cannot export PDF")
            return False
        except Exception as e:
            logger.error(f"Failed to export PDF report: {e}")
            return False

    def _generate_html_report(self, data: Dict[str, Any], include_charts: bool) -> str:
        """Generate HTML report content."""

        disk_info = data.get("disk_info", {})
        capacity_test = data.get("capacity_test", {})
        benchmark = data.get("benchmark", {})
        error_scan = data.get("error_scan", {})

        is_fake = capacity_test.get("is_fake", False)
        status_class = "status-fake" if is_fake else "status-genuine"
        status_text = _("FAKE DETECTED") if is_fake else _("GENUINE")

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Magna Carta Hiena - {_("Diagnostic Report")}</title>
    <style>
        :root {{
            --bg-color: #1a1a2e;
            --text-color: #eee;
            --accent-color: #0f3460;
            --highlight-color: #e94560;
            --success-color: #16a34a;
            --warning-color: #f59e0b;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0;
            padding: 20px;
            line-height: 1.6;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: linear-gradient(145deg, #1e1e3f, #16162b);
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.5);
        }}
        h1 {{
            text-align: center;
            color: var(--highlight-color);
            margin-bottom: 10px;
            font-size: 2.5em;
        }}
        .subtitle {{
            text-align: center;
            color: #888;
            margin-bottom: 30px;
        }}
        .section {{
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255,255,255,0.05);
            border-radius: 10px;
        }}
        h2 {{
            color: var(--highlight-color);
            border-bottom: 2px solid var(--accent-color);
            padding-bottom: 10px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        th {{
            background-color: var(--accent-color);
            color: white;
        }}
        tr:hover {{
            background-color: rgba(255,255,255,0.05);
        }}
        .status {{
            font-size: 1.5em;
            font-weight: bold;
            padding: 10px 20px;
            border-radius: 5px;
            display: inline-block;
        }}
        .status-fake {{
            background-color: var(--highlight-color);
            color: white;
        }}
        .status-genuine {{
            background-color: var(--success-color);
            color: white;
        }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            color: #666;
            font-size: 0.9em;
        }}
        .chart-container {{
            margin: 20px 0;
            text-align: center;
        }}
        .chart-container img {{
            max-width: 100%;
            border-radius: 10px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Magna Carta Hiena</h1>
        <p class="subtitle">{_("Flash Card Diagnostic Report")}</p>
        
        <div class="section">
            <h2>{_("Summary")}</h2>
            <p><strong>{_("Date")}:</strong> {data.get("timestamp", "")}</p>
            <p><strong>{_("Status")}:</strong> <span class="status {status_class}">{status_text}</span></p>
        </div>
        
        <div class="section">
            <h2>{_("Disk Information")}</h2>
            <table>
                <tr><th>{_("Property")}</th><th>{_("Value")}</th></tr>
                <tr><td>{_("Drive Letter")}</td><td>{disk_info.get("letter", "N/A")}</td></tr>
                <tr><td>{_("Volume Label")}</td><td>{disk_info.get("volume_name", "N/A")}</td></tr>
                <tr><td>{_("File System")}</td><td>{disk_info.get("file_system", "N/A")}</td></tr>
                <tr><td>{_("Total Size")}</td><td>{disk_info.get("total_bytes_formatted", "N/A")}</td></tr>
                <tr><td>{_("Vendor")}</td><td>{disk_info.get("vendor", "N/A")}</td></tr>
                <tr><td>{_("Model")}</td><td>{disk_info.get("model", "N/A")}</td></tr>
                <tr><td>{_("Serial Number")}</td><td>{disk_info.get("serial_number", "N/A")}</td></tr>
                <tr><td>{_("USB VID/PID")}</td><td>{disk_info.get("vid_pid", "N/A")}</td></tr>
            </table>
        </div>
"""

        if capacity_test:
            html += f"""
        <div class="section">
            <h2>{_("Capacity Test Results")}</h2>
            <table>
                <tr><th>{_("Property")}</th><th>{_("Value")}</th></tr>
                <tr><td>{_("Claimed Capacity")}</td><td>{capacity_test.get("claimed_capacity_formatted", "N/A")}</td></tr>
                <tr><td>{_("Real Capacity")}</td><td>{capacity_test.get("real_capacity_formatted", "N/A")}</td></tr>
                <tr><td>{_("Blocks Tested")}</td><td>{capacity_test.get("blocks_tested", 0)}</td></tr>
                <tr><td>{_("Errors Found")}</td><td>{capacity_test.get("errors_found", 0)}</td></tr>
                <tr><td>{_("Test Duration")}</td><td>{capacity_test.get("duration_seconds", 0):.1f}s</td></tr>
            </table>
        </div>
"""

        if benchmark:
            html += f"""
        <div class="section">
            <h2>{_("Benchmark Results")}</h2>
            <table>
                <tr><th>{_("Test")}</th><th>{_("Speed")}</th></tr>
                <tr><td>{_("Sequential Read")}</td><td>{benchmark.get("seq_read_mbps", 0):.2f} MB/s</td></tr>
                <tr><td>{_("Sequential Write")}</td><td>{benchmark.get("seq_write_mbps", 0):.2f} MB/s</td></tr>
                <tr><td>{_("Random 4K Read")}</td><td>{benchmark.get("rand_read_mbps", 0):.2f} MB/s</td></tr>
                <tr><td>{_("Random 4K Write")}</td><td>{benchmark.get("rand_write_mbps", 0):.2f} MB/s</td></tr>
            </table>
        </div>
"""

        if error_scan:
            html += f"""
        <div class="section">
            <h2>{_("Error Scan Results")}</h2>
            <table>
                <tr><th>{_("Property")}</th><th>{_("Value")}</th></tr>
                <tr><td>{_("Total Sectors")}</td><td>{error_scan.get("total_sectors", 0)}</td></tr>
                <tr><td>{_("Bad Sectors")}</td><td>{error_scan.get("bad_sectors", 0)}</td></tr>
                <tr><td>{_("Scan Duration")}</td><td>{error_scan.get("duration_seconds", 0):.1f}s</td></tr>
            </table>
        </div>
"""

        html += f"""
        <div class="footer">
            <p>{_("Generated by Magna Carta Hiena v1.0.0")}</p>
            <p>{_("For more information visit: github.com/magna-carta-hiena")}</p>
        </div>
    </div>
</body>
</html>
"""

        return html


def create_report_data(
    disk_info: Any,
    capacity_test: Optional[Dict] = None,
    benchmark: Optional[Dict] = None,
    error_scan: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Create standardized report data structure.

    Args:
        disk_info: DiskInfo object
        capacity_test: Capacity test results
        benchmark: Benchmark results
        error_scan: Error scan results

    Returns:
        Report data dictionary
    """
    from src.utils.disk_io import format_bytes

    data = {
        "timestamp": datetime.now().isoformat(),
        "app_version": "1.0.0",
        "disk_info": {
            "letter": disk_info.letter,
            "volume_name": disk_info.volume_name,
            "file_system": disk_info.file_system,
            "total_bytes": disk_info.total_bytes,
            "total_bytes_formatted": format_bytes(disk_info.total_bytes),
            "used_bytes": disk_info.used_bytes,
            "free_bytes": disk_info.free_bytes,
            "vendor": disk_info.vendor,
            "model": disk_info.model,
            "serial_number": disk_info.serial_number,
            "is_usb": disk_info.is_usb,
            "is_sd": disk_info.is_sd,
            "vid": disk_info.vid,
            "pid": disk_info.pid,
            "vid_pid": f"{disk_info.vid:04X}:{disk_info.pid:04X}"
            if disk_info.vid and disk_info.pid
            else "N/A",
        },
    }

    if capacity_test:
        data["capacity_test"] = capacity_test

    if benchmark:
        data["benchmark"] = benchmark

    if error_scan:
        data["error_scan"] = error_scan

    return data

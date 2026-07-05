#!/usr/bin/env python3
"""
Magna Carta Hiena - Flash Card Diagnostic Tool

Main entry point for the application.
"""

import sys
from pathlib import Path

src_path = Path(__file__).parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))


def main():
    """Main entry point."""
    from src.gui.app import create_app

    app = create_app()
    app.run()


if __name__ == "__main__":
    main()

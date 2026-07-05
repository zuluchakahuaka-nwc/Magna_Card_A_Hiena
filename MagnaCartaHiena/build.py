#!/usr/bin/env python3
"""
Build script for Magna Carta Hiena.
Creates a portable executable using PyInstaller.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


PROJECT_DIR = Path(__file__).parent
DIST_DIR = PROJECT_DIR / "dist"
BUILD_DIR = PROJECT_DIR / "build"


def clean():
    """Clean build artifacts."""
    print("Cleaning build artifacts...")

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
        print(f"  Removed {DIST_DIR}")

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
        print(f"  Removed {BUILD_DIR}")

    spec_file = PROJECT_DIR / "MagnaCartaHiena.spec"
    if spec_file.exists():
        spec_file.unlink()
        print(f"  Removed {spec_file}")


def build():
    """Build the executable."""
    print("Building Magna Carta Hiena...")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name=MagnaCartaHiena",
        "--onefile",
        "--windowed",
        "--clean",
        "--noconfirm",
        "--add-data=locales;locales",
        "--add-data=config;config",
        "--hidden-import=customtkinter",
        "--hidden-import=psutil",
        "--hidden-import=PIL",
        "--hidden-import=matplotlib",
        "--hidden-import=reportlab",
        "--hidden-import=jinja2",
        "--hidden-import=yaml",
        "--collect-all=customtkinter",
        str(PROJECT_DIR / "main.py"),
    ]

    print(f"Running: {' '.join(cmd)}")

    result = subprocess.run(cmd, cwd=PROJECT_DIR)

    if result.returncode == 0:
        print("\nBuild successful!")
        print(f"Executable: {DIST_DIR / 'MagnaCartaHiena.exe'}")
    else:
        print("\nBuild failed!")
        sys.exit(1)


def copy_resources():
    """Copy additional resources to dist folder."""
    print("Copying resources...")

    locales_src = PROJECT_DIR / "locales"
    locales_dst = DIST_DIR / "locales"

    if locales_src.exists():
        if locales_dst.exists():
            shutil.rmtree(locales_dst)
        shutil.copytree(locales_src, locales_dst)
        print(f"  Copied locales")

    config_src = PROJECT_DIR / "config"
    config_dst = DIST_DIR / "config"

    if config_src.exists():
        if config_dst.exists():
            shutil.rmtree(config_dst)
        shutil.copytree(config_src, config_dst)
        print(f"  Copied config")


def create_portable():
    """Create portable distribution."""
    print("Creating portable distribution...")

    portable_dir = DIST_DIR / "MagnaCartaHiena_Portable"

    if portable_dir.exists():
        shutil.rmtree(portable_dir)

    portable_dir.mkdir(parents=True)

    exe_src = DIST_DIR / "MagnaCartaHiena.exe"
    if exe_src.exists():
        shutil.copy(exe_src, portable_dir / "MagnaCartaHiena.exe")

    if (PROJECT_DIR / "locales").exists():
        shutil.copytree(PROJECT_DIR / "locales", portable_dir / "locales")

    if (PROJECT_DIR / "config").exists():
        shutil.copytree(PROJECT_DIR / "config", portable_dir / "config")

    portable_dir.mkdir(exist_ok=True)
    logs_dir = portable_dir / "logs"
    logs_dir.mkdir(exist_ok=True)

    print(f"Portable distribution: {portable_dir}")


def main():
    """Main build function."""
    import argparse

    parser = argparse.ArgumentParser(description="Build Magna Carta Hiena")
    parser.add_argument("--clean", action="store_true", help="Clean build artifacts")
    parser.add_argument("--build", action="store_true", help="Build executable")
    parser.add_argument(
        "--portable", action="store_true", help="Create portable distribution"
    )
    parser.add_argument("--all", action="store_true", help="Run all build steps")

    args = parser.parse_args()

    if args.all:
        clean()
        build()
        create_portable()
    elif args.clean:
        clean()
    elif args.build:
        build()
    elif args.portable:
        create_portable()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

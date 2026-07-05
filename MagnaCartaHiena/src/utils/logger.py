"""
Logging configuration and utilities.
"""

import logging
import logging.config
import sys
from pathlib import Path
from typing import Optional

import yaml


_configured = False


def setup_logging(
    config_path: Optional[Path] = None,
    log_dir: Optional[Path] = None,
    level: str = "INFO",
) -> None:
    """
    Setup logging configuration from YAML file.

    Args:
        config_path: Path to logging.yaml configuration file
        log_dir: Directory for log files
        level: Default logging level if config not found
    """
    global _configured

    if config_path is None:
        config_path = Path(__file__).parent.parent.parent / "config" / "logging.yaml"

    if log_dir is None:
        log_dir = Path(__file__).parent.parent.parent / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)

    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        if "handlers" in config and "file" in config["handlers"]:
            config["handlers"]["file"]["filename"] = str(
                log_dir / "magna_carta_hiena.log"
            )

        logging.config.dictConfig(config)
    else:
        logging.basicConfig(
            level=getattr(logging, level.upper()),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(
                    log_dir / "magna_carta_hiena.log", encoding="utf-8"
                ),
            ],
        )

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for the given module name.

    Args:
        name: Module name (typically __name__)

    Returns:
        Configured logger instance
    """
    if not _configured:
        setup_logging()

    return logging.getLogger(name)


class LoggerAdapter(logging.LoggerAdapter):
    """
    Custom logger adapter for adding context information.
    """

    def process(self, msg, kwargs):
        extra = kwargs.get("extra", {})
        extra.update(self.extra)
        kwargs["extra"] = extra
        return msg, kwargs


def create_disk_logger(disk_letter: str) -> logging.Logger:
    """
    Create a logger specifically for disk operations.

    Args:
        disk_letter: Drive letter being operated on

    Returns:
        Logger instance with disk context
    """
    logger = get_logger(f"disk.{disk_letter}")
    return logger

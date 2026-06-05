"""
Minimal utilities for the standalone HID control package.

This file intentionally avoids vision-related dependencies so mouse/keyboard
control can be tested without importing cv2/numpy.
"""

import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import yaml


def setup_logging(level: str = "INFO", log_dir: str = "logs/") -> logging.Logger:
    """Configure console and file logging."""
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("hid_control")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    if logger.handlers:
        return logger

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_handler = logging.FileHandler(os.path.join(log_dir, f"hid_{timestamp}.log"))
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    ))

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
    console_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S"
    ))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


log = logging.getLogger("hid_control")


def load_config(config_path: str = "config.yaml") -> dict:
    """Load YAML config."""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

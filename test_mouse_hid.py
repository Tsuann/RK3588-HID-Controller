#!/usr/bin/env python3
"""Manual HID test for keyboard + mouse (movement, click, long press, keys)."""

import argparse
import os
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from controller import (
    KeyboardController,
    MouseController,
    find_keyboard_hid,
    find_mouse_hid,
    hid_transport_ready,
)
from utils import setup_logging


def test_mouse(mouse: MouseController):
    """Run mouse movement, click, and long-press tests."""
    print("--- Mouse Tests ---")

    print("1/4 move right-left")
    for dx, dy in [(180, 0), (-180, 0)]:
        for _ in range(18):
            mouse.move(dx // 18, dy // 18)
            time.sleep(0.025)

    time.sleep(0.5)
    print("2/4 move square")
    for dx, dy in [(160, 0), (0, 120), (-160, 0), (0, -120)]:
        for _ in range(16):
            mouse.move(dx // 16, dy // 16)
            time.sleep(0.025)

    time.sleep(0.5)
    print("3/4 left short click")
    mouse.click("left", duration=0.08)

    time.sleep(0.8)
    print("4/4 left long press, 1.5s")
    mouse.hold_for("left", duration=1.5)

    print("mouse HID test done\n")


def test_keyboard(kbd: KeyboardController):
    """Run keyboard tap, combo, and type tests."""
    print("--- Keyboard Tests ---")

    print("1/4 single key tap (W)")
    kbd.tap("w", duration=0.1)
    time.sleep(0.3)

    print("2/4 combo (Shift+A)")
    kbd.combo(["shift", "a"], duration=0.08)
    time.sleep(0.3)

    print("3/4 type text 'hello'")
    kbd.type_text("hello", interval=0.05)
    time.sleep(0.3)

    print("4/4 arrow keys")
    for key in ["up", "down", "left", "right"]:
        kbd.tap(key, duration=0.08)
        time.sleep(0.15)

    print("keyboard HID test done\n")


def main():
    parser = argparse.ArgumentParser(description="Test HID keyboard + mouse reports")
    parser.add_argument(
        "--mouse-device",
        default=None,
        help="HID mouse device path. Defaults to auto-detecting hid.mouse",
    )
    parser.add_argument(
        "--kbd-device",
        default=None,
        help="HID keyboard device path. Defaults to auto-detecting hid.kbd",
    )
    parser.add_argument(
        "--mouse-only",
        action="store_true",
        help="Only test mouse (skip keyboard)",
    )
    parser.add_argument(
        "--kbd-only",
        action="store_true",
        help="Only test keyboard (skip mouse)",
    )
    args = parser.parse_args()

    mouse_device = args.mouse_device or find_mouse_hid()
    kbd_device = args.kbd_device or find_keyboard_hid()

    setup_logging(level="INFO", log_dir="logs/")

    if not hid_transport_ready():
        raise SystemExit("UDC is not configured; run setup_gadget.sh first")

    # --- Mouse ---
    if not args.kbd_only:
        print(f"using mouse device: {mouse_device}")
        mouse = MouseController(mouse_device)
        if not mouse.open():
            raise SystemExit(f"Cannot open mouse device: {mouse_device}")
        try:
            test_mouse(mouse)
        finally:
            mouse.close()

    # --- Keyboard ---
    if not args.mouse_only:
        # Check if keyboard function exists
        if kbd_device == mouse_device and not args.kbd_only:
            print("Keyboard shares device with mouse — skipping keyboard test")
            print("Run with --kbd-only after setting up rockchip-both mode")
        else:
            print(f"using keyboard device: {kbd_device}")
            kbd = KeyboardController(kbd_device)
            if not kbd.open():
                print(f"WARNING: Cannot open keyboard device: {kbd_device}")
                print("Run: sudo bash setup_gadget.sh rockchip-both")
            else:
                try:
                    test_keyboard(kbd)
                finally:
                    kbd.close()


if __name__ == "__main__":
    main()

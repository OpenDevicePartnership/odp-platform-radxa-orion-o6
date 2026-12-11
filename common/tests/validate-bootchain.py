#!/usr/bin/env python3
# SPDX-License-Identifier: MIT

"""Validate staged firmware and optionally pad a packaged SPI image with erased bytes."""

import argparse
import json
from pathlib import Path


def validate(layout_path: Path, firmware_dir: Path) -> None:
    layout = json.loads(layout_path.read_text())
    flash_size = int(layout["flash_size"], 0)
    images = layout["image_header_groups"]
    if layout["image_count"] != len(images):
        raise ValueError("image_count does not match image_header_groups")

    regions = []
    image_types = set()
    for image in images:
        image_type = image["image_type"]
        if image_type in image_types:
            raise ValueError(f"duplicate image_type {image_type}")
        image_types.add(image_type)
        name = image["file"]
        address = int(image["address"], 0)
        size = int(image["size"], 0)
        actual = (firmware_dir / name).stat().st_size
        if not 0 < actual <= size:
            raise ValueError(f"{name}: {actual:#x} bytes do not fit slot {size:#x}")
        regions.append((address, address + size, name))

    for prefix in ("ec", "xip"):
        name = layout[f"{prefix}_file"]
        address = int(layout[f"{prefix}_addr"], 0)
        size = (firmware_dir / name).stat().st_size
        if size == 0:
            raise ValueError(f"{name}: empty firmware")
        regions.append((address, address + size, name))

    regions.sort()
    previous_end = 0
    for start, end, name in regions:
        if start < previous_end:
            raise ValueError(f"{name}: region overlaps preceding firmware")
        if start < 0 or end > flash_size:
            raise ValueError(f"{name}: region exceeds flash size {flash_size:#x}")
        previous_end = end


def pad_image(layout_path: Path, firmware_dir: Path, image_path: Path) -> None:
    layout = json.loads(layout_path.read_text())
    flash_size = int(layout["flash_size"], 0)
    required_size = max(
        int(image["address"], 0) + (firmware_dir / image["file"]).stat().st_size
        for image in layout["image_header_groups"]
    )
    size = image_path.stat().st_size
    if not required_size <= size <= flash_size:
        raise ValueError(f"{image_path.name}: invalid packaged size {size:#x}")
    # CIX stops at the last payload; offline flashing needs the erased flash tail too.
    with image_path.open("ab") as image:
        image.write(b"\xff" * (flash_size - size))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    parser.add_argument("firmware_dir", type=Path)
    parser.add_argument("--image", type=Path, help="pad the packaged image to flash_size")
    args = parser.parse_args()
    try:
        validate(args.layout, args.firmware_dir)
        if args.image is not None:
            pad_image(args.layout, args.firmware_dir, args.image)
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")

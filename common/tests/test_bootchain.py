# SPDX-License-Identifier: MIT

import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
helpers = runpy.run_path(str(ROOT / "common/tests/validate-bootchain.py"))
validate = helpers["validate"]
pad_image = helpers["pad_image"]


class FlashLayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        self.layout = json.loads((ROOT / "common/spi_flash_config_all.json").read_text())
        self.layout_path = self.output / "layout.json"
        for image in self.layout["image_header_groups"]:
            (self.output / image["file"]).write_bytes(b"\xff" * 64)
        (self.output / self.layout["ec_file"]).write_bytes(b"\xff" * 64)

    def check_layout(self):
        self.layout_path.write_text(json.dumps(self.layout))
        validate(self.layout_path, self.output)

    def test_vendor_layout_accepts_staged_firmware(self):
        self.check_layout()

    def test_old_uefi_size_is_rejected(self):
        (self.output / "bootloader3.img").write_bytes(b"\xff" * 0x200000)
        with self.assertRaisesRegex(ValueError, "bootloader3.img.*do not fit"):
            self.check_layout()

    def test_missing_trustzone_configuration_is_rejected(self):
        (self.output / "trustzone_config.bin").unlink()
        with self.assertRaises(FileNotFoundError):
            self.check_layout()

    def test_overlapping_regions_are_rejected(self):
        self.layout["image_header_groups"][6]["address"] = "0x400000"
        with self.assertRaisesRegex(ValueError, "overlaps"):
            self.check_layout()

    def test_padding_preserves_payload_and_erases_only_the_tail(self):
        self.check_layout()
        image_path = self.output / "flash.bin"
        payload = b"\x12" * 0x406040
        image_path.write_bytes(payload)
        pad_image(self.layout_path, self.output, image_path)
        padded = image_path.read_bytes()
        self.assertEqual(len(padded), 0x800000)
        self.assertEqual(padded[:len(payload)], payload)
        self.assertEqual(padded[len(payload):], b"\xff" * (0x800000 - len(payload)))

    def test_invalid_packaged_sizes_are_rejected_without_modification(self):
        self.check_layout()
        image_path = self.output / "flash.bin"
        for size in (0x406000, 0x800001):
            with self.subTest(size=size):
                image_path.write_bytes(b"\x12" * size)
                with self.assertRaisesRegex(ValueError, "invalid packaged size"):
                    pad_image(self.layout_path, self.output, image_path)
                self.assertEqual(image_path.stat().st_size, size)


class PrebuiltFirmwareTests(unittest.TestCase):
    def test_prebuilt_stages_vendor_firmware_and_board_override_for_each_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            source = output / "vendor/Firmwares"
            source.mkdir(parents=True)
            payload = b"vendor combined TF-A and TEE image"
            for name in (
                "bootloader1.img", "bootloader2.img", "se_config.bin",
                "sfh_fw.bin", "trustzone_config.bin",
            ):
                (source / name).write_bytes(payload)
            board = output / "board/Firmwares"
            board.mkdir(parents=True)
            (board / "ec_fw.bin").write_bytes(b"O6 EC")
            power = board.parent / "pm_config"
            power.mkdir()
            (power / "csu_pm_config.bin").write_bytes(b"O6 power configuration")
            (source / "csu_pm_config.bin").write_bytes(b"generic power configuration")
            for profile in ("debug", "release"):
                with self.subTest(profile=profile):
                    subprocess.run(
                        [
                            "make", "-s", "-j2", "-C", str(ROOT / "odp_bootchain"),
                            "pre-built", f"target={profile}",
                            f"ODP_PATH_BUILD_OUTPUT={output / 'build'}",
                            f"ODP_PATH_PACKAGE_TOOL={source.parent}",
                            f"ODP_PATH_O6={board.parent}",
                        ],
                        check=True,
                    )
                    staged = output / "build" / profile / "bootchain"
                    self.assertEqual((staged / "bootloader2.img").read_bytes(), payload)
                    self.assertEqual((staged / "bootloader1.img").read_bytes(), payload)
                    self.assertEqual((staged / "ec_fw.bin").read_bytes(), b"O6 EC")
                    self.assertEqual(
                        (staged / "csu_pm_config.bin").read_bytes(),
                        b"O6 power configuration",
                    )
                    self.assertEqual((staged / "dummy.bin").read_bytes(), b"\xff" * 8192)

    def test_missing_vendor_image_fails_even_with_stale_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            staged = output / "build/debug/bootchain"
            staged.mkdir(parents=True)
            (staged / "bootloader2.img").write_bytes(b"stale")
            source = output / "vendor/Firmwares"
            source.mkdir(parents=True)
            for name in ("bootloader1.img", "se_config.bin", "sfh_fw.bin", "trustzone_config.bin"):
                (source / name).write_bytes(b"vendor firmware")
            result = subprocess.run(
                [
                    "make", "-s", "-C", str(ROOT / "odp_bootchain"), "pre-built",
                    f"ODP_PATH_BUILD_OUTPUT={output / 'build'}",
                    f"ODP_PATH_PACKAGE_TOOL={source.parent}",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("bootloader2.img", result.stderr)


if __name__ == "__main__":
    unittest.main()

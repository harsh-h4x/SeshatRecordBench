"""Regression for platform-independent manifest keys, simulated on any OS."""
import importlib.util
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "generate_dataset", ROOT / "scripts" / "generate_dataset.py"
)
GENERATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GENERATOR)


class PortableManifestTests(unittest.TestCase):
    def test_windows_and_posix_relative_manifest_keys(self):
        win_root = PureWindowsPath("C:/workspace/SeshatRecordBench")
        posix_root = PurePosixPath("/workspace/SeshatRecordBench")
        for relative in (
            "data/dev/cases.jsonl",
            "data/dev/gold.jsonl",
            "data/heldout/cases.jsonl",
            "data/heldout/gold.jsonl",
        ):
            with self.subTest(relative=relative):
                self.assertEqual(
                    GENERATOR.manifest_key(win_root / relative, win_root), relative
                )
                self.assertEqual(
                    GENERATOR.manifest_key(posix_root / relative, posix_root), relative
                )
        # Demonstrate the old implementation's specific Windows-only mistake.
        self.assertIn("\\", str((win_root / "data/dev/cases.jsonl").relative_to(win_root)))

    def test_manifest_version_and_key_format(self):
        manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["dataset_version"], "0.1.0")
        self.assertEqual(GENERATOR.VERSION, "0.1.0")
        self.assertTrue(all("\\" not in key for key in manifest["sha256"]))


if __name__ == "__main__":
    unittest.main()

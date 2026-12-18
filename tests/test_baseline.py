import copy
import hashlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verify_baseline import load_baseline, verify_components


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.inputs = {"KERNEL.EXE": b"synthetic v15 fixture", "LIB.DLL": b"fixture library"}
        self.catalog = {
            "format": "xp386-reference-components-v1",
            "baseline": "v15-classic",
            "files": [
                {"name": name, "output": {"bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}}
                for name, blob in self.inputs.items()
            ],
        }

    def verify(self):
        return verify_components(self.catalog, lambda name: io.BytesIO(self.inputs[name]))

    def test_selected_reference_is_v15(self):
        catalog = load_baseline()
        self.assertEqual(catalog["baseline"], "v15-classic")
        kernel = next(row for row in catalog["files"] if row["name"] == "NTOSKRNL.EXE")
        self.assertEqual(kernel["output"]["sha256"], "0193419687b634126f965c1480252032469781d0a5d542e155c3f46e6d9b8552")

    def test_complete_matching_subset(self):
        result = self.verify()
        self.assertEqual(len(result["components"]), 2)
        self.assertFalse(result["runtime_certified"])
        self.assertFalse(result["public_reconstruction_complete"])

    def test_same_size_different_binary_rejected(self):
        original = self.inputs["KERNEL.EXE"]
        self.inputs["KERNEL.EXE"] = bytes([original[0] ^ 1]) + original[1:]
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            self.verify()

    def test_missing_component_rejected(self):
        del self.inputs["LIB.DLL"]
        with self.assertRaises(KeyError):
            self.verify()

    def test_extra_bytes_rejected(self):
        self.inputs["LIB.DLL"] += b"!"
        with self.assertRaisesRegex(ValueError, "size mismatch"):
            self.verify()

    def test_other_reference_not_silently_admitted(self):
        self.catalog["baseline"] = "rc5"
        with self.assertRaisesRegex(ValueError, "reference"):
            self.verify()

    def test_case_duplicate_and_path_rejected(self):
        for name in ["kernel.exe", "../OUTSIDE.EXE", "C:\\OUTSIDE.EXE"]:
            with self.subTest(name=name):
                row = copy.deepcopy(self.catalog["files"][0])
                row["name"] = name
                catalog = copy.deepcopy(self.catalog)
                catalog["files"].append(row)
                with self.assertRaises(ValueError):
                    verify_components(catalog, lambda item: io.BytesIO(self.inputs[item]))

    def test_empty_catalog_is_not_a_success(self):
        self.catalog["files"] = []
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == "__main__":
    unittest.main()

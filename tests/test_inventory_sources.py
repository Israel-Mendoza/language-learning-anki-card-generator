import json
import tempfile
import unittest
from pathlib import Path

from scripts.inventory_sources import apply_visual_inspection, blocking_questions, build_inventory, collect_paths, image_dimensions, run, write_new_version
from scripts.workflow_state import load_manifest, new_manifest, save_manifest


def write_png_header(path: Path, width: int, height: int, payload: bytes = b"x"):
    header = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + width.to_bytes(4, "big") + height.to_bytes(4, "big")
    path.write_bytes(header + payload)


class SourceInventoryTests(unittest.TestCase):
    def test_inventory_hashes_metadata_flags_duplicate_and_keeps_page_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, duplicate = root / "page-1.png", root / "page-2.png"
            second = root / "page-4.png"
            write_png_header(first, 1200, 800)
            duplicate.write_bytes(first.read_bytes())
            write_png_header(second, 1200, 800, b"different")
            inventory = build_inventory([first, duplicate, second])
            self.assertEqual(inventory["source_count"], 3)
            self.assertEqual(inventory["sources"][0]["dimensions_px"], [1200, 800])
            self.assertIsNone(inventory["sources"][0]["printed_page"])
            self.assertEqual(inventory["sources"][0]["printed_page_status"], "not_inspected")
            self.assertEqual(inventory["sources"][1]["flags"][0]["type"], "exact_duplicate")
            self.assertTrue(any("possible_sequence_gap" == f["type"] for f in inventory["sources"][0]["flags"]))

    def test_explicit_order_mismatch_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1, p2 = root / "page-1.png", root / "page-2.png"
            write_png_header(p1, 10, 10, b"one")
            write_png_header(p2, 10, 10, b"two")
            paths = collect_paths([p2, p1])
            inventory = build_inventory(paths)
            self.assertEqual([Path(item["path"]).name for item in inventory["sources"]], ["page-2.png", "page-1.png"])
            self.assertTrue(all(item["flags"][0]["type"] == "filename_order_mismatch" for item in inventory["sources"]))

    def test_versioned_inventory_does_not_replace_existing_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = write_new_version(root, {"version": 1})
            b = write_new_version(root, {"version": 2})
            self.assertEqual((a.name, b.name), ("source-inventory.v1.json", "source-inventory.v2.json"))
            self.assertEqual(json.loads(a.read_text(encoding="utf-8")), {"version": 1})

    def test_visual_inspection_records_printed_pages_and_out_of_order_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1, p2 = root / "page-2.png", root / "page-1.png"
            write_png_header(p1, 10, 10, b"two")
            write_png_header(p2, 10, 10, b"one")
            inventory = build_inventory([p1, p2])
            observations = [
                {"source_id": inventory["sources"][0]["source_id"], "printed_page": 77, "printed_page_status": "visible", "readability": "readable"},
                {"source_id": inventory["sources"][1]["source_id"], "printed_page": 76, "printed_page_status": "visible", "readability": "readable"},
            ]
            inspected = apply_visual_inspection(inventory, observations)
            self.assertEqual([item["printed_page"] for item in inspected["sources"]], [77, 76])
            self.assertTrue(all(item["inspection_status"] == "inspected" for item in inspected["sources"]))
            self.assertTrue(all(any(flag["type"] == "page_order_mismatch" for flag in item["flags"]) for item in inspected["sources"]))

    def test_visual_inspection_rejects_unknown_source_or_inconsistent_page_claim(self):
        inventory = {"sources": [{"source_id": "src-1", "flags": []}]}
        with self.assertRaisesRegex(ValueError, "unknown source_id"):
            apply_visual_inspection(inventory, [{"source_id": "other", "readability": "readable", "printed_page_status": "not_visible", "printed_page": None}])
        with self.assertRaisesRegex(ValueError, "printed_page must be set only"):
            apply_visual_inspection(inventory, [{"source_id": "src-1", "readability": "readable", "printed_page_status": "visible", "printed_page": None}])

    def test_visual_quality_flags_and_inventory_schema(self):
        from jsonschema import Draft202012Validator

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "page.png"
            write_png_header(image, 10, 10)
            inventory = build_inventory([image])
            inventory = apply_visual_inspection(inventory, [{
                "source_id": inventory["sources"][0]["source_id"], "readability": "uncertain",
                "printed_page": None, "printed_page_status": "uncertain", "image_issues": ["blurred", "cut_off"],
            }])
            schema = json.loads((Path(__file__).resolve().parents[1] / "schemas" / "source-inventory.schema.json").read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(inventory)
            flag_types = {flag["type"] for flag in inventory["sources"][0]["flags"]}
            self.assertTrue({"readability_issue", "blurred", "cut_off"}.issubset(flag_types))

    def test_inventory_questions_only_for_blocking_unreadable_or_sequence_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, fourth = root / "page-1.png", root / "page-4.png"
            write_png_header(first, 10, 10, b"first")
            write_png_header(fourth, 10, 10, b"fourth")
            inventory = build_inventory([first, fourth])
            questions = blocking_questions(inventory)
            self.assertEqual(len(questions), 1)
            self.assertIn("2, 3", questions[0]["question"])

    def test_source_registering_keeps_duplicate_files_as_separate_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original, copy = root / "a.png", root / "b.png"
            write_png_header(original, 10, 10)
            copy.write_bytes(original.read_bytes())
            from scripts.workflow_state import register_source

            manifest = new_manifest("x", "x", "French", "book")
            register_source(manifest, original)
            register_source(manifest, copy)
            self.assertEqual(len(manifest["sources"]), 2)

    def test_inventory_command_copies_visual_inspection_status_into_manifest(self):
        import argparse
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "page-1.png"
            write_png_header(image, 10, 10)
            manifest_path = root / "manifest.json"
            save_manifest(manifest_path, new_manifest("x", "x", "French", "book"))
            inventory = build_inventory([image])
            inspection_path = root / "inspection.json"
            inspection_path.write_text(json.dumps({"observations": [{"source_id": inventory["sources"][0]["source_id"], "printed_page": 3, "printed_page_status": "visible", "readability": "readable", "notes": "clear"}]}), encoding="utf-8")
            args = argparse.Namespace(manifest=str(manifest_path), sources=[str(image)], output_dir=str(root / "inventories"), inspection_json=str(inspection_path))
            with patch("builtins.print"):
                run(args)
            saved = load_manifest(manifest_path)
            self.assertEqual(saved["sources"][0]["inspection_status"], "inspected")
            self.assertEqual(saved["sources"][0]["inspection_notes"], "clear")


if __name__ == "__main__":
    unittest.main()

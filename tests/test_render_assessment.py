import tempfile
import unittest
from pathlib import Path

from scripts.render_assessment import render
from tests.test_validate_assessment import base


class AssessmentRenderTests(unittest.TestCase):
    def test_markdown_reconciles_json_counts_and_entries(self):
        data = base()
        output = render(data)
        self.assertIn("| 0 | 0 | 0 | 1 | 1 |", output)
        self.assertIn("| 1 | décider de — décider de + infinitif | unknown | — | unknown | unknown | unknown | undetermined | review | Pending checks |", output)
        self.assertIn("recommendations remain provisional", output.lower())

    def test_renderer_escapes_table_separators(self):
        data = base()
        data["entries"][0]["expression"] = "a | b"
        self.assertIn("a \\| b", render(data))


if __name__ == "__main__":
    unittest.main()

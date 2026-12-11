import tempfile
import unittest
from pathlib import Path

from scripts.validate_repository import (
    validate_markdown_file,
    validate_repository,
)


class MarkdownValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_valid_local_link_and_image(self):
        self.write("guide.md", "[Details](details.md)\n![Diagram](image.png)\n")
        self.write("details.md", "# Details\n")
        self.write("image.png", "placeholder")

        self.assertEqual(validate_repository(self.root), [])

    def test_missing_local_link_is_reported(self):
        path = self.write("guide.md", "[Missing](missing.md)\n")

        errors = validate_markdown_file(path)

        self.assertEqual(len(errors), 1)
        self.assertIn("missing local link", errors[0])

    def test_unclosed_code_fence_is_reported(self):
        path = self.write("guide.md", "```python\nprint('hello')\n")

        errors = validate_markdown_file(path)

        self.assertEqual(len(errors), 1)
        self.assertIn("unclosed Markdown code fence", errors[0])

    def test_external_links_are_ignored(self):
        path = self.write(
            "guide.md",
            "[Website](https://example.com)\n[Email](mailto:test@example.com)\n",
        )

        self.assertEqual(validate_markdown_file(path), [])


if __name__ == "__main__":
    unittest.main()

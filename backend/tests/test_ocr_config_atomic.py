"""Synthetic-only configuration persistence regression tests."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ocr_config import OCRConfig


class AtomicConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic-config.json"
        with contextlib.redirect_stdout(io.StringIO()):
            self.config = OCRConfig(str(self.path))
            self.config.model_version = "v3"
            self.config.save()
        self.before = self.path.read_bytes()

    def assert_original_preserved(self):
        self.assertEqual(self.path.read_bytes(), self.before)
        with contextlib.redirect_stdout(io.StringIO()):
            loaded = OCRConfig(str(self.path))
        self.assertEqual(loaded.model_version, "v3")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_partial_serialization_failure_preserves_previous_settings(self):
        def fail_after_write(_value, stream, **_kwargs):
            stream.write('{"model_version":')
            raise OSError("synthetic write failure")

        self.config.model_version = "v4"
        with patch("ocr_config.json.dump", side_effect=fail_after_write):
            with contextlib.redirect_stdout(io.StringIO()):
                self.config.save()
        self.assert_original_preserved()

    def test_failed_atomic_replacement_preserves_previous_settings(self):
        self.config.model_version = "v4"
        with patch("ocr_config.os.replace", side_effect=OSError("synthetic replace failure")):
            with contextlib.redirect_stdout(io.StringIO()):
                self.config.save()
        self.assert_original_preserved()

    def test_successful_save_reloads_and_cleans_temporary_file(self):
        self.config.model_version = "v4"
        with contextlib.redirect_stdout(io.StringIO()):
            self.config.save()
            loaded = OCRConfig(str(self.path))
        self.assertEqual(loaded.model_version, "v4")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


if __name__ == "__main__":
    unittest.main()

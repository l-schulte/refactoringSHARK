import argparse
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

if "mongoengine" not in sys.modules:
    sys.modules["mongoengine"] = MagicMock()

if "pycoshark" not in sys.modules:
    sys.modules["pycoshark"] = MagicMock()
    sys.modules["pycoshark.utils"] = MagicMock()
    sys.modules["pycoshark.mongomodels"] = MagicMock()

from refactoringSHARK.config import Config


class ConfigTest(unittest.TestCase):
    def _create_args(self, **kwargs):
        defaults = {
            "path": "/repo",
            "revision": None,
            "url": "https://example.com/repo.git",
            "project_name": "test_project",
            "db_hostname": "localhost",
            "db_port": 27017,
            "db_user": None,
            "db_password": None,
            "db_database": "smartshark",
            "db_authentication": None,
            "ssl": False,
            "log_level": "INFO",
            "parent_index": None,
            "timeout": 600,
            "timeout_per_file": None,
            "skip_timeouts": False,
            "skipped_log": "/tmp/skipped.txt",
            "refactoringminer_home": "/opt/refactoringminer",
            "continue_at": None,
        }
        defaults.update(kwargs)
        return argparse.Namespace(**defaults)

    def test_continue_at_from_args(self):
        args = self._create_args(continue_at="5b6c2f6c5d02bf1400888653ed811fd3dd2b5c15")
        cfg = Config(args)
        self.assertEqual(cfg.continue_at, "5b6c2f6c5d02bf1400888653ed811fd3dd2b5c15")

    def test_continue_at_strips_whitespace(self):
        args = self._create_args(continue_at="  5b6c2f6c  ")
        cfg = Config(args)
        self.assertEqual(cfg.continue_at, "5b6c2f6c")

    def test_continue_at_from_env(self):
        args = self._create_args(continue_at=None)
        with patch.dict(os.environ, {"CONTINUE_AT": "abc1234"}):
            cfg = Config(args)
            self.assertEqual(cfg.continue_at, "abc1234")

    def test_continue_at_empty_is_none(self):
        args = self._create_args(continue_at="   ")
        with patch.dict(os.environ, {"CONTINUE_AT": ""}):
            cfg = Config(args)
            self.assertIsNone(cfg.continue_at)

    def test_timeout_defaults(self):
        args = self._create_args()
        with patch.dict(os.environ, {}, clear=True):
            cfg = Config(args)
            self.assertEqual(cfg.timeout_base, 45)
            self.assertEqual(cfg.timeout_per_file, 10)
            self.assertEqual(cfg.timeout_per_1k_loc, 5)

    def test_timeout_from_args(self):
        args = self._create_args(timeout_base=60, timeout_per_file=15, timeout_per_1k_loc=8)
        cfg = Config(args)
        self.assertEqual(cfg.timeout_base, 60)
        self.assertEqual(cfg.timeout_per_file, 15)
        self.assertEqual(cfg.timeout_per_1k_loc, 8)

    def test_skip_errors_default(self):
        args = self._create_args()
        with patch.dict(os.environ, {}, clear=True):
            cfg = Config(args)
            self.assertFalse(cfg.skip_errors)
            self.assertEqual(cfg.error_log, "/reports/refactoring_errors.log")

    def test_skip_errors_from_args(self):
        args = self._create_args(skip_errors=True, error_log="/custom/errors.log")
        cfg = Config(args)
        self.assertTrue(cfg.skip_errors)
        self.assertEqual(cfg.error_log, "/custom/errors.log")

    def test_timeout_from_env(self):
        args = self._create_args(timeout_base=None, timeout_per_file=None, timeout_per_1k_loc=None)
        env = {
            "TIMEOUT_BASE": "50",
            "TIMEOUT_PER_FILE": "25",
            "TIMEOUT_PER_1K_LOC": "12",
        }
        with patch.dict(os.environ, env):
            cfg = Config(args)
            self.assertEqual(cfg.timeout_base, 50)
            self.assertEqual(cfg.timeout_per_file, 25)
            self.assertEqual(cfg.timeout_per_1k_loc, 12)


class ContinueAtResolutionTest(unittest.TestCase):
    def test_match_exact_and_prefix(self):
        class MockCommit:
            def __init__(self, rev):
                self.revision_hash = rev

        commits = [
            MockCommit("1111111111111111111111111111111111111111"),
            MockCommit("5b6c2f6c5d02bf1400888653ed811fd3dd2b5c15"),
            MockCommit("3333333333333333333333333333333333333333"),
        ]

        # Match exact
        target = "5b6c2f6c5d02bf1400888653ed811fd3dd2b5c15"
        match_idx = next(
            (i for i, c in enumerate(commits) if c.revision_hash.lower() == target or c.revision_hash.lower().startswith(target)),
            None,
        )
        self.assertEqual(match_idx, 1)

        # Match prefix
        target_prefix = "5b6c2f"
        match_idx_prefix = next(
            (i for i, c in enumerate(commits) if c.revision_hash.lower() == target_prefix or c.revision_hash.lower().startswith(target_prefix)),
            None,
        )
        self.assertEqual(match_idx_prefix, 1)

        # Unknown target
        target_unknown = "deadbeef"
        match_unknown = next(
            (i for i, c in enumerate(commits) if c.revision_hash.lower() == target_unknown or c.revision_hash.lower().startswith(target_unknown)),
            None,
        )
        self.assertIsNone(match_unknown)


class RecordSkippedTest(unittest.TestCase):
    def test_record_skipped_creates_txt_and_jsonl(self):
        import json
        import tempfile
        from smartshark_plugin import _record_skipped

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "subdir", "skipped.txt")
            _record_skipped(out_file, "rev12345", reason="timed out after 20s")

            # Check txt file
            self.assertTrue(os.path.exists(out_file))
            with open(out_file, "r") as handle:
                self.assertEqual(handle.read().strip(), "rev12345")

            # Check jsonl file
            jsonl_file = os.path.join(tmpdir, "subdir", "skipped.jsonl")
            self.assertTrue(os.path.exists(jsonl_file))
            with open(jsonl_file, "r") as handle:
                entry = json.loads(handle.read().strip())
                self.assertEqual(entry["revision"], "rev12345")
                self.assertEqual(entry["reason"], "timed out after 20s")
                self.assertIn("timestamp", entry)


if __name__ == "__main__":
    unittest.main()

"""Tests for the git helpers against the persistent test repository."""

import subprocess
import unittest
from pathlib import Path

from refactoringSHARK import utils

REPO = Path(__file__).resolve().parents[2] / "repos" / "refactoringSHARK_test_repo"


@unittest.skipUnless(REPO.exists(), "persistent test repository is missing")
class CommitSizeTest(unittest.TestCase):
    def test_commit_size(self):
        head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()

        size = utils.commit_size(str(REPO), head)

        self.assertIn("file", size)

    def test_count_changed_files(self):
        head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()

        count = utils.count_changed_files(str(REPO), head)

        self.assertGreater(count, 0)


class LocAndSupportedFilesTest(unittest.TestCase):
    def test_loc_and_supported_files(self):
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["git", "init"], cwd=tmpdir, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=tmpdir, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmpdir, check=True)

            ts_file = os.path.join(tmpdir, "service.ts")
            with open(ts_file, "w") as f:
                f.write("\n".join(f"const x_{i} = {i};" for i in range(50)) + "\n")

            md_file = os.path.join(tmpdir, "README.md")
            with open(md_file, "w") as f:
                f.write("# Title\n\nSome docs.\n")

            subprocess.run(["git", "add", "."], cwd=tmpdir, check=True)
            subprocess.run(["git", "commit", "-m", "initial commit"], cwd=tmpdir, check=True)

            rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmpdir, text=True).strip()

            supported_count, loc, total_files = utils.get_commit_loc_and_supported_files(tmpdir, rev)
            self.assertEqual(supported_count, 1)
            self.assertEqual(total_files, 2)
            self.assertEqual(loc, 50)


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

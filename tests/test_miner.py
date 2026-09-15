"""Tests for the RefactoringMiner wrapper against the persistent test repository."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from refactoringSHARK.miner import RefactoringMiner, MinerTimeout

REPO = Path(__file__).resolve().parents[2] / "repos" / "refactoringSHARK_test_repo"
RM_HOME = os.environ.get("REFACTORMINER_HOME")


def _head(repo):
    return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()


@unittest.skipUnless(RM_HOME, "REFACTORMINER_HOME is not set")
@unittest.skipUnless(REPO.exists(), "persistent test repository is missing")
class MinerTest(unittest.TestCase):
    def test_detects_rename_method(self):
        miner = RefactoringMiner(RM_HOME)

        refactorings = miner.detect_at_commit(str(REPO), _head(REPO))

        types = [refactoring["type"] for refactoring in refactorings]
        self.assertIn("Rename Method", types)

        rename = next(refactoring for refactoring in refactorings if refactoring["type"] == "Rename Method")
        self.assertEqual(rename["leftSideLocations"][0]["filePath"], "src/calculator.ts")
        self.assertEqual(rename["rightSideLocations"][0]["filePath"], "src/calculator.ts")


class MinerTimeoutTest(unittest.TestCase):
    def test_timeout_raises(self):
        with tempfile.TemporaryDirectory() as home:
            bindir = os.path.join(home, "bin")
            os.makedirs(bindir)
            executable = os.path.join(bindir, "RefactoringMiner")
            with open(executable, "w") as handle:
                handle.write("#!/bin/sh\nsleep 30\n")
            os.chmod(executable, 0o755)

            miner = RefactoringMiner(home, timeout=1)

            with self.assertRaises(MinerTimeout):
                miner.detect_at_commit("/tmp", "abc123")

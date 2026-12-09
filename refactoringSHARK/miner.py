"""Run RefactoringMiner and return the detected refactorings as parsed JSON."""

import json
import logging
import os
import shutil
import subprocess
import tempfile

log = logging.getLogger("refactoringSHARK.miner")


class MinerError(Exception):
    """Raised when RefactoringMiner cannot be run or produces unexpected output."""


class MinerTimeout(MinerError):
    """Raised when RefactoringMiner does not finish within the configured timeout."""


class RefactoringMiner(object):
    """Thin wrapper around the RefactoringMiner command line interface."""

    def __init__(self, home, timeout=None):
        self.home = home
        self.timeout = timeout
        self.executable = os.path.join(home, "bin", "RefactoringMiner")
        log.debug("using RefactoringMiner executable %s with timeout %s", self.executable, self.timeout)

    def detect_at_commit(self, repo_path, revision, parent_index=None):
        """Detect all refactorings at ``revision`` in the repository at ``repo_path``.

        Returns the list of refactoring dicts reported by RefactoringMiner for the commit.
        """
        workdir = tempfile.mkdtemp(prefix="refactoringSHARK-")
        json_path = os.path.join(workdir, "refactorings.json")

        command = [self.executable, "-c", repo_path, revision]
        if parent_index is not None:
            command += ["--parent-index", str(parent_index)]
        command += ["-json", json_path]

        try:
            log.debug("running command: %s", " ".join(command))
            try:
                result = subprocess.run(command, capture_output=True, text=True, timeout=self.timeout)
            except subprocess.TimeoutExpired:
                raise MinerTimeout(
                    "RefactoringMiner timed out after %ss for commit %s" % (self.timeout, revision)
                )
            log.debug("RefactoringMiner return code: %s", result.returncode)
            if result.stdout:
                log.debug("RefactoringMiner stdout:\n%s", result.stdout)
            if result.stderr:
                log.debug("RefactoringMiner stderr:\n%s", result.stderr)

            if result.returncode != 0:
                raise MinerError(
                    "RefactoringMiner failed for commit %s with return code %s: %s"
                    % (revision, result.returncode, result.stderr.strip())
                )

            try:
                with open(json_path, "r") as handle:
                    output = json.load(handle)
            except Exception as error:
                message = "failed to parse RefactoringMiner JSON output for commit %s: %s" % (revision, error)
                if result.stderr and result.stderr.strip():
                    message += "\nRefactoringMiner stderr:\n%s" % result.stderr.strip()
                raise MinerError(message)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

        for commit in output.get("commits", []):
            if commit.get("sha1", "").lower() == revision.lower():
                refactorings = commit.get("refactorings", [])
                log.debug("RefactoringMiner reported %d refactorings for %s", len(refactorings), revision)
                return refactorings

        message = "commit %s is not part of the RefactoringMiner output" % revision
        if result.stderr and result.stderr.strip():
            message += "\nRefactoringMiner stderr:\n%s" % result.stderr.strip()
        raise MinerError(message)

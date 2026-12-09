"""Small helpers for refactoringSHARK."""

import logging
import subprocess

log = logging.getLogger("refactoringSHARK.utils")


def commit_size(repo_path, revision):
    """Return the shortstat of a commit, e.g. '3 files changed, 8 insertions(+), 2 deletions(-)'."""
    result = subprocess.run(
        ["git", "-C", repo_path, "show", "--shortstat", "--format=", revision],
        capture_output=True,
        text=True,
    )
    size = result.stdout.strip()
    log.debug("commit %s size: %s", revision, size)
    return size


def get_all_revisions(repo_path):
    """Return all commit hashes reachable in the git repository."""
    result = subprocess.run(
        ["git", "-C", repo_path, "rev-list", "--all"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]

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

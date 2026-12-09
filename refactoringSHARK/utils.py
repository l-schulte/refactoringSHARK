"""Small helpers for refactoringSHARK."""

import logging
import subprocess

log = logging.getLogger("refactoringSHARK.utils")


SUPPORTED_EXTENSIONS = (
    ".java",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".mts",
    ".cts",
    ".kt",
    ".kts",
    ".py",
    ".c",
    ".cpp",
    ".cc",
    ".h",
    ".hpp",
)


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


def count_changed_files(repo_path, revision):
    """Return the number of files changed in a commit."""
    result = subprocess.run(
        ["git", "-C", repo_path, "show", "--numstat", "--format=", revision],
        capture_output=True,
        text=True,
    )
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    count = len(lines)
    log.debug("commit %s changed files: %d", revision, count)
    return count


def get_commit_loc_and_supported_files(repo_path, revision):
    """Return (supported_file_count, total_loc, total_file_count) for a commit."""
    result = subprocess.run(
        ["git", "-C", repo_path, "show", "--numstat", "--format=", revision],
        capture_output=True,
        text=True,
    )
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    total_files = len(lines)

    supported_paths = []
    for line in lines:
        parts = line.split("\t")
        if len(parts) >= 3:
            path = parts[2]
            if " => " in path:
                if "}" in path and "{" in path:
                    prefix = path[: path.index("{")]
                    suffix = path[path.index("}") + 1 :]
                    dest = path[path.index(" => ") + 4 : path.index("}")]
                    clean_path = prefix + dest + suffix
                else:
                    clean_path = path.split(" => ")[1]
            else:
                clean_path = path

            if clean_path.endswith(SUPPORTED_EXTENSIONS):
                supported_paths.append(clean_path)

    total_loc = 0
    if supported_paths:
        batch_input = "\n".join(f"{revision}:{p}" for p in supported_paths) + "\n"
        proc = subprocess.Popen(
            ["git", "-C", repo_path, "cat-file", "--batch"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        out, _ = proc.communicate(input=batch_input.encode("utf-8"))
        idx = 0
        while idx < len(out):
            nl = out.find(b"\n", idx)
            if nl == -1:
                break
            header = out[idx:nl].decode("utf-8", errors="ignore")
            parts = header.split()
            if len(parts) == 3 and parts[1] == "blob" and parts[2].isdigit():
                size = int(parts[2])
                content = out[nl + 1 : nl + 1 + size]
                total_loc += content.count(b"\n")
                idx = nl + 1 + size + 1
            else:
                idx = nl + 1

    log.debug(
        "commit %s: %d total file(s), %d supported file(s), %d total LOC in supported files",
        revision,
        total_files,
        len(supported_paths),
        total_loc,
    )
    return len(supported_paths), total_loc, total_files


def get_all_revisions(repo_path):
    """Return all commit hashes reachable in the git repository."""
    result = subprocess.run(
        ["git", "-C", repo_path, "rev-list", "--all"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]



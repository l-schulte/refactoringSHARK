"""Map RefactoringMiner JSON output onto the SmartSHARK refactoring model."""

import logging

from pycoshark.mongomodels import Refactoring

log = logging.getLogger("refactoringSHARK.mapping")

# The name rMineSHARK stored for RefactoringMiner; inducingSHARK and visualSHARK select refactorings by it.
DETECTION_TOOL = "rMiner"
BEFORE = "D"
AFTER = "A"

# Refactoring locations that legitimately have no matching changed file. Entries are
# (RefactoringMiner type, side) tuples with side in {"left", "right"}. Empty until real cases show up.
MISSING_PATH_ALLOWLIST = set()


class MappingError(Exception):
    """Raised when a refactoring cannot be mapped onto the SmartSHARK data."""


def normalize_type(name):
    """Normalize a RefactoringMiner refactoring type, e.g. "Rename Method" -> "rename_method"."""
    normalized = name.strip().lower().replace(" ", "_")
    log.debug("normalized refactoring type '%s' to '%s'", name, normalized)
    return normalized


def _overlaps(location_start, location_end, hunk_start, hunk_lines):
    """Return True if the location contains a changed line of the hunk side, or the point where the other side has lines.

    A side without lines (``hunk_lines`` is 0) starts at the line before that point, as in a unified diff.
    """
    if hunk_lines == 0:
        return location_start <= hunk_start < location_end
    return location_start <= hunk_start + hunk_lines - 1 and hunk_start <= location_end


def _affected_hunks(location, hunks, use_old):
    """Return all hunks touched by ``location``, using the old or the new side of the hunk."""
    affected = []
    for hunk in hunks:
        if use_old:
            start, lines = hunk.old_start, hunk.old_lines
        else:
            start, lines = hunk.new_start, hunk.new_lines
        if _overlaps(location["startLine"], location["endLine"], start, lines):
            affected.append(hunk)
    return affected


def _hunk_entry(location, hunk, mode):
    return {
        "hunk_id": hunk.id,
        "mode": mode,
        "start_line": location["startLine"],
        "end_line": location["endLine"],
        "start_column": location["startColumn"],
        "end_column": location["endColumn"],
    }


def _resolve_hunks(refactoring, containers):
    hunks = []
    seen = set()
    for side, location_key, use_old, mode in (
        ("left", "leftSideLocations", True, BEFORE),
        ("right", "rightSideLocations", False, AFTER),
    ):
        for location in refactoring[location_key]:
            file_hunks = containers[side].get(location["filePath"])
            if file_hunks is None:
                if (refactoring["type"], side) in MISSING_PATH_ALLOWLIST:
                    log.debug("allowed missing container for %s at %s", location["filePath"], side)
                    continue
                raise MappingError(
                    "no changed file '%s' for %s side of '%s' (%s)"
                    % (location["filePath"], side, refactoring["type"], refactoring["description"])
                )
            affected = _affected_hunks(location, file_hunks, use_old)
            if not affected:
                log.warning(
                    "no overlapping hunk in '%s' for %s side of '%s' (lines %s-%s)",
                    location["filePath"],
                    side,
                    refactoring["type"],
                    location["startLine"],
                    location["endLine"],
                )
            for hunk in affected:
                entry = _hunk_entry(location, hunk, mode)
                key = (entry["hunk_id"], entry["mode"], entry["start_line"], entry["end_line"])
                if key not in seen:
                    seen.add(key)
                    hunks.append(entry)
    return hunks


def build_refactoring(commit, refactoring, containers):
    """Build a SmartSHARK ``Refactoring`` document for one detected refactoring."""
    hunks = _resolve_hunks(refactoring, containers)
    log.debug(
        "mapped refactoring '%s' to %d hunks: %s",
        refactoring["type"],
        len(hunks),
        refactoring["description"],
    )

    document = Refactoring()
    document.commit_id = commit.id
    document.type = normalize_type(refactoring["type"])
    document.description = refactoring["description"]
    document.detection_tool = DETECTION_TOOL
    document.hunks = hunks
    return document

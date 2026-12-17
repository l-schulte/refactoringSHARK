"""Tests for the pure mapping helpers."""

import unittest
from types import SimpleNamespace

from refactoringSHARK import mapping


def _hunk(old_start, old_lines, new_start, new_lines, hunk_id="hunk-1"):
    return SimpleNamespace(
        id=hunk_id, old_start=old_start, old_lines=old_lines, new_start=new_start, new_lines=new_lines
    )


def _containers(hunk):
    return {"left": {"src/a.ts": [hunk]}, "right": {"src/a.ts": [hunk]}}


def _location(file_path, start_line, end_line):
    return {
        "filePath": file_path,
        "startLine": start_line,
        "endLine": end_line,
        "startColumn": 1,
        "endColumn": 2,
    }


class MappingTest(unittest.TestCase):
    def test_normalize_type(self):
        self.assertEqual(mapping.normalize_type("Rename Method"), "rename_method")
        self.assertEqual(mapping.normalize_type("Move And Rename Class"), "move_and_rename_class")

    def test_resolve_hunks_matches_both_sides(self):
        containers = _containers(_hunk(10, 5, 10, 5))
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/a.ts", 11, 12)],
            "rightSideLocations": [_location("src/a.ts", 11, 12)],
        }

        hunks = mapping._resolve_hunks(refactoring, containers)

        self.assertEqual(len(hunks), 2)
        self.assertEqual({hunk["mode"] for hunk in hunks}, {mapping.BEFORE, mapping.AFTER})
        self.assertTrue(all(hunk["hunk_id"] == "hunk-1" for hunk in hunks))

    def test_resolve_hunks_ignores_non_overlapping_hunk(self):
        containers = _containers(_hunk(50, 5, 50, 5))
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/a.ts", 11, 12)],
            "rightSideLocations": [_location("src/a.ts", 11, 12)],
        }

        hunks = mapping._resolve_hunks(refactoring, containers)

        self.assertEqual(hunks, [])

    def test_resolve_hunks_ignores_hunk_before_location(self):
        containers = _containers(_hunk(10, 2, 10, 2))
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/a.ts", 500, 540)],
            "rightSideLocations": [_location("src/a.ts", 500, 540)],
        }

        hunks = mapping._resolve_hunks(refactoring, containers)

        self.assertEqual(hunks, [])

    def test_overlaps_at_hunk_boundaries(self):
        # (location_start, location_end, hunk_start, hunk_lines)
        self.assertTrue(mapping._overlaps(11, 20, 10, 2))  # last hunk line is the first location line
        self.assertFalse(mapping._overlaps(12, 20, 10, 2))  # hunk ends directly before the location
        self.assertTrue(mapping._overlaps(5, 10, 10, 2))  # first hunk line is the last location line
        self.assertFalse(mapping._overlaps(5, 9, 10, 2))  # hunk starts directly after the location

    def test_overlaps_hunk_side_without_lines(self):
        # The other side has lines between line 10 and 11.
        self.assertTrue(mapping._overlaps(10, 11, 10, 0))
        self.assertFalse(mapping._overlaps(5, 10, 10, 0))
        self.assertFalse(mapping._overlaps(11, 20, 10, 0))

    def test_resolve_hunks_matches_hunk_ending_inside_location(self):
        containers = _containers(_hunk(5, 10, 5, 10))
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/a.ts", 11, 20)],
            "rightSideLocations": [],
        }

        hunks = mapping._resolve_hunks(refactoring, containers)

        self.assertEqual(len(hunks), 1)

    def test_resolve_hunks_raises_for_unknown_file(self):
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/missing.ts", 11, 12)],
            "rightSideLocations": [],
        }

        with self.assertRaises(mapping.MappingError):
            mapping._resolve_hunks(refactoring, _containers(_hunk(10, 5, 10, 5)))

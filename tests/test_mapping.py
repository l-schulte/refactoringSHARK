"""Tests for the pure mapping helpers."""

import unittest
from types import SimpleNamespace

from refactoringSHARK import mapping


def _hunk(old_start, old_lines, new_start, new_lines, hunk_id="hunk-1"):
    return SimpleNamespace(
        id=hunk_id, old_start=old_start, old_lines=old_lines, new_start=new_start, new_lines=new_lines
    )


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
        containers = {"src/a.ts": {"hunks": [_hunk(10, 5, 10, 5)]}}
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
        containers = {"src/a.ts": {"hunks": [_hunk(50, 5, 50, 5)]}}
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/a.ts", 11, 12)],
            "rightSideLocations": [_location("src/a.ts", 11, 12)],
        }

        hunks = mapping._resolve_hunks(refactoring, containers)

        self.assertEqual(hunks, [])

    def test_resolve_hunks_ignores_hunk_before_location(self):
        containers = {"src/a.ts": {"hunks": [_hunk(10, 2, 10, 2)]}}
        refactoring = {
            "type": "Rename Method",
            "description": "Rename Method a renamed to b",
            "leftSideLocations": [_location("src/a.ts", 500, 540)],
            "rightSideLocations": [_location("src/a.ts", 500, 540)],
        }

        hunks = mapping._resolve_hunks(refactoring, containers)

        self.assertEqual(hunks, [])

    def test_resolve_hunks_matches_hunk_ending_inside_location(self):
        containers = {"src/a.ts": {"hunks": [_hunk(5, 10, 5, 10)]}}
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
            mapping._resolve_hunks(refactoring, {})

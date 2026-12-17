"""Replay recorded commits through process_commit and compare the stored hunk links.

Each case in tests/cached_commits has NAME.json (what vcsSHARK stores and what RefactoringMiner reports for a real
commit) and NAME.expected.json (the links refactoringSHARK must store). Neither git, Java nor MongoDB is needed.

``python -m tests.test_cached_commits NAME`` prints the links the current code produces for a case. Check them against
``git diff -U0 --inter-hunk-context=1 -M PARENT REVISION`` before saving them as NAME.expected.json.
"""

import datetime
import json
import logging
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import mongoengine
import mongomock

from pycoshark.mongomodels import Commit, File, FileAction, Hunk, Project, Refactoring, VCSSystem

import smartshark_plugin

CASES = Path(__file__).resolve().parent / "cached_commits"


def case_names():
    return sorted(p.stem for p in CASES.glob("*.json") if not p.name.endswith(".expected.json"))


def load(name):
    with open(CASES / (name + ".json")) as handle:
        return json.load(handle)


def _file_id(vcs_system, path):
    file = File.objects(vcs_system_ids=vcs_system.id, path=path).first()
    return (file or File(vcs_system_ids=[vcs_system.id], path=path).save()).id


def replay(case):
    """Store the case like vcsSHARK, run process_commit and return the stored links in readable form."""
    mongoengine.connection.disconnect()
    mongoengine.connect("testdb", host="mongodb://localhost", mongo_client_class=mongomock.MongoClient)
    project = Project(name="test").save()
    vcs_system = VCSSystem(
        project_id=project.id, url=case["url"], repository_type="git", collection_date=datetime.datetime.now()
    ).save()
    commit = Commit(vcs_system_ids=[vcs_system.id], revision_hash=case["revision"], parents=case["parents"]).save()

    hunk_names = {}
    for action in case["file_actions"]:
        file_action = FileAction(
            file_id=_file_id(vcs_system, action["path"]),
            old_file_id=_file_id(vcs_system, action["old_path"]) if action["old_path"] else None,
            commit_id=commit.id,
            mode=action["mode"],
            parent_revision_hash=action["parent_revision_hash"],
        ).save()
        for old_start, old_lines, new_start, new_lines in action["hunks"]:
            hunk = Hunk(
                file_action_id=file_action.id,
                old_start=old_start,
                old_lines=old_lines,
                new_start=new_start,
                new_lines=new_lines,
                content="",
            ).save()
            hunk_names[hunk.id] = "%s @@ -%d,%d +%d,%d @@ parent %s" % (
                action["path"], old_start, old_lines, new_start, new_lines, (action["parent_revision_hash"] or "none")[:8]
            )

    cfg = SimpleNamespace(path="unused", refactoringminer_home="unused", timeout=None, max_document_size=16 * 1024 * 1024)
    with mock.patch.object(smartshark_plugin.RefactoringMiner, "detect_at_commit", return_value=case["refactorings"]), \
            mock.patch.object(smartshark_plugin.utils, "commit_size", return_value="unused"):
        smartshark_plugin.process_commit(commit, cfg)

    return [
        {
            "type": refactoring.type,
            "description": refactoring.description,
            "hunks": [
                "%s %d-%d: %s" % (hunk["mode"], hunk["start_line"], hunk["end_line"], hunk_names[hunk["hunk_id"]])
                for hunk in refactoring.hunks
            ],
        }
        for refactoring in Refactoring.objects(commit_id=commit.id).order_by("id")
    ]


class CachedCommitsTest(unittest.TestCase):
    maxDiff = None

    def tearDown(self):
        mongoengine.connection.disconnect()

    def test_cached_commits(self):
        names = case_names()
        self.assertTrue(names, "no cached commits found in %s" % CASES)
        for name in names:
            with self.subTest(commit=name):
                with open(CASES / (name + ".expected.json")) as handle:
                    expected = json.load(handle)
                self.assertEqual(expected, replay(load(name)))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)  # the plugin logs to stdout
    print(json.dumps(replay(load(sys.argv[1])), indent=1))

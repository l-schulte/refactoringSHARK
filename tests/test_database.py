"""Tests for mapping refactorings onto the database models using mongomock."""

import datetime
import unittest

import mongoengine
import mongomock

from pycoshark.mongomodels import Project, VCSSystem, Commit, File, FileAction, Hunk, Refactoring
from refactoringSHARK import database, mapping

REFACTORING = {
    "type": "Rename Method",
    "description": "Rename Method private add(a number, b number) : number renamed to private sum(a number, b number) : number in class calculator.Calculator",
    "leftSideLocations": [
        {
            "filePath": "src/calculator.ts",
            "startLine": 2,
            "endLine": 4,
            "startColumn": 3,
            "endColumn": 0,
        }
    ],
    "rightSideLocations": [
        {
            "filePath": "src/calculator.ts",
            "startLine": 2,
            "endLine": 4,
            "startColumn": 3,
            "endColumn": 0,
        }
    ],
}


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        mongoengine.connection.disconnect()
        mongoengine.connect("testdb", host="mongodb://localhost", mongo_client_class=mongomock.MongoClient)

        self.project = Project(name="test").save()
        self.vcs_system = VCSSystem(
            project_id=self.project.id,
            url="https://github.com/smartshark/refactoringSHARK_test_repo",
            repository_type="git",
            collection_date=datetime.datetime.now(),
        ).save()
        self.commit = Commit(vcs_system_ids=[self.vcs_system.id], revision_hash="abc123").save()
        self.file = File(vcs_system_ids=[self.vcs_system.id], path="src/calculator.ts").save()
        self.file_action = FileAction(file_id=self.file.id, commit_id=self.commit.id, mode="M").save()
        self.hunk = Hunk(
            file_action_id=self.file_action.id,
            new_start=1,
            new_lines=5,
            old_start=1,
            old_lines=5,
            content="",
        ).save()

    def tearDown(self):
        mongoengine.connection.disconnect()

    def test_build_refactoring_resolves_hunks(self):
        containers = database.get_hunk_containers(self.commit)

        refactoring = mapping.build_refactoring(self.commit, REFACTORING, containers)

        self.assertEqual(refactoring.type, "rename_method")
        self.assertEqual(refactoring.detection_tool, "RefactoringMiner")
        self.assertEqual(refactoring.commit_id, self.commit.id)
        self.assertEqual(len(refactoring.hunks), 2)
        self.assertEqual({hunk["mode"] for hunk in refactoring.hunks}, {mapping.BEFORE, mapping.AFTER})
        self.assertTrue(all(hunk["hunk_id"] == self.hunk.id for hunk in refactoring.hunks))

    def test_ensure_refactoring_index_creates_the_delete_index_once(self):
        database.ensure_refactoring_index()
        database.ensure_refactoring_index()

        keys = [info["key"] for info in Refactoring._get_collection().index_information().values()]
        self.assertEqual(1, keys.count([("commit_id", 1), ("detection_tool", 1)]))

    def test_clear_and_store_is_idempotent(self):
        containers = database.get_hunk_containers(self.commit)

        for _ in range(2):
            refactoring = mapping.build_refactoring(self.commit, REFACTORING, containers)
            database.clear_refactorings(self.commit, mapping.DETECTION_TOOL)
            database.store_refactorings([refactoring])

        stored = list(Refactoring.objects(commit_id=self.commit.id))
        self.assertEqual(len(stored), 1)
        self.assertEqual(len(stored[0].hunks), 2)

    def test_document_over_size_limit_raises_before_clearing(self):
        containers = database.get_hunk_containers(self.commit)
        database.store_refactorings([mapping.build_refactoring(self.commit, REFACTORING, containers)])
        refactoring = mapping.build_refactoring(self.commit, REFACTORING, containers)

        with self.assertRaisesRegex(mapping.MappingError, "abc123.*skip_revisions"):
            database.check_document_sizes(self.commit, [refactoring], limit=100)

        database.check_document_sizes(self.commit, [refactoring], limit=16 * 1024 * 1024)
        self.assertEqual(Refactoring.objects(commit_id=self.commit.id).count(), 1)

    def test_location_without_matching_file_raises(self):
        containers = database.get_hunk_containers(self.commit)
        refactoring = dict(REFACTORING)
        refactoring["leftSideLocations"] = [dict(REFACTORING["leftSideLocations"][0], filePath="src/other.ts")]
        refactoring["rightSideLocations"] = [dict(REFACTORING["rightSideLocations"][0], filePath="src/other.ts")]

        with self.assertRaises(mapping.MappingError):
            mapping.build_refactoring(self.commit, refactoring, containers)

    def test_rename_registers_old_path(self):
        old_file = File(vcs_system_ids=[self.vcs_system.id], path="src/old.ts").save()
        new_file = File(vcs_system_ids=[self.vcs_system.id], path="src/new.ts").save()
        rename_action = FileAction(
            file_id=new_file.id, old_file_id=old_file.id, commit_id=self.commit.id, mode="R"
        ).save()
        rename_hunk = Hunk(
            file_action_id=rename_action.id,
            new_start=1,
            new_lines=5,
            old_start=1,
            old_lines=5,
            content="",
        ).save()

        containers = database.get_hunk_containers(self.commit)

        self.assertEqual({"src/calculator.ts", "src/old.ts"}, set(containers["left"]))
        self.assertEqual({"src/calculator.ts", "src/new.ts"}, set(containers["right"]))

        refactoring = dict(REFACTORING)
        refactoring["leftSideLocations"] = [dict(REFACTORING["leftSideLocations"][0], filePath="src/old.ts")]
        refactoring["rightSideLocations"] = [dict(REFACTORING["rightSideLocations"][0], filePath="src/new.ts")]

        document = mapping.build_refactoring(self.commit, refactoring, containers)

        self.assertEqual({hunk["mode"] for hunk in document.hunks}, {mapping.BEFORE, mapping.AFTER})
        self.assertTrue(all(hunk["hunk_id"] == rename_hunk.id for hunk in document.hunks))

    def test_old_path_reused_by_a_new_file(self):
        # x.js is renamed to x.cjs and a new x.js is added, as in matrix-js-sdk 7ef4062f.
        reused = File(vcs_system_ids=[self.vcs_system.id], path="x.js").save()
        renamed = File(vcs_system_ids=[self.vcs_system.id], path="x.cjs").save()
        hunk_ids = {}
        for mode, file, old_file_id in (("R", renamed, reused.id), ("A", reused, None)):
            action = FileAction(file_id=file.id, old_file_id=old_file_id, commit_id=self.commit.id, mode=mode).save()
            hunk = Hunk(file_action_id=action.id, new_start=1, new_lines=1, old_start=1, old_lines=1, content="").save()
            hunk_ids[mode] = [hunk.id]

        containers = database.get_hunk_containers(self.commit)

        self.assertEqual(hunk_ids["R"], [hunk.id for hunk in containers["left"]["x.js"]])
        self.assertEqual(hunk_ids["A"], [hunk.id for hunk in containers["right"]["x.js"]])
        self.assertEqual(hunk_ids["R"], [hunk.id for hunk in containers["right"]["x.cjs"]])

"""Database access for refactoringSHARK."""

import logging

import bson
from bson import ObjectId
from pycoshark.mongomodels import Project, VCSSystem, Commit, FileAction, File, Hunk, Refactoring

from refactoringSHARK.mapping import MappingError

log = logging.getLogger("refactoringSHARK.database")


def get_project(project_name):
    log.debug("looking up project '%s'", project_name)
    return Project.objects.get(name=project_name)


def get_vcs_system(project, url):
    log.debug("looking up vcs system for project %s and url '%s'", project.id, url)
    return VCSSystem.objects.get(project_id=project.id, url=url)


def get_commit(vcs_system, revision):
    log.debug("looking up commit %s in vcs system %s", revision, vcs_system.id)
    return Commit.objects.get(vcs_system_ids=vcs_system.id, revision_hash=revision)


def get_commits(vcs_system):
    log.debug("looking up all commits in vcs system %s", vcs_system.id)
    return list(Commit.objects(vcs_system_ids=vcs_system.id))



def get_hunk_containers(commit):
    """Return the commit's hunks by file path, separately for the files before ("left") and after ("right") the commit.

    This follows RefactoringMiner, whose left locations are lines of a file before the commit and whose right locations
    are lines of a file after it. An old file can have several diffs: if it was split, vcsSHARK stores one rename per
    new file, or a rename and copies. All of them are returned, because RefactoringMiner does not name a diff.
    """
    containers = {"left": {}, "right": {}}
    query = {"commit_id": commit.id}
    if commit.parents:
        # vcsSHARK stores a merge's file actions once per parent; RefactoringMiner compares with the first parent only.
        query["parent_revision_hash"] = commit.parents[0]
    file_actions = list(FileAction.objects(**query))
    log.debug("found %d file actions for commit %s", len(file_actions), commit.revision_hash)

    renamed_file_ids = {file_action.old_file_id for file_action in file_actions if file_action.mode == "R"}
    for file_action in file_actions:
        path = File.objects.get(id=file_action.file_id).path
        hunks = list(Hunk.objects(file_action_id=file_action.id))
        log.debug("file action for '%s' (mode %s) has %d hunks", path, file_action.mode, len(hunks))

        if file_action.mode != "D":
            containers["right"][path] = hunks

        if file_action.mode in ("M", "T", "D"):
            old_path = path
        elif file_action.mode == "R" or (file_action.mode == "C" and file_action.old_file_id in renamed_file_ids):
            old_path = File.objects.get(id=file_action.old_file_id).path
        else:
            # Added files have no old side. Neither have copies of a file that still exists: its changes are in its own
            # file action.
            continue
        containers["left"].setdefault(old_path, []).extend(hunks)

    return containers


def clear_refactorings(commit, detection_tool):
    """Delete all refactorings of the given tool for the commit, so re-runs stay idempotent."""
    deleted = Refactoring.objects(commit_id=commit.id, detection_tool=detection_tool).delete()
    log.debug("deleted %s existing refactorings for commit %s", deleted, commit.revision_hash)


def ensure_refactoring_index():
    """Create the index ``clear_refactorings`` deletes by, if it does not exist yet.

    pycoSHARK's ``Refactoring`` model declares no indexes, so without it every delete scans the whole collection.
    """
    name = Refactoring._get_collection().create_index([("commit_id", 1), ("detection_tool", 1)])
    log.debug("refactoring index '%s' is in place", name)


def max_document_size():
    """Return the largest BSON document the connected server accepts."""
    return Refactoring._get_db().command("hello")["maxBsonObjectSize"]


def check_document_sizes(commit, refactorings, limit):
    """Raise before anything is stored if a refactoring document exceeds the server's size limit.

    Called before the commit's old refactorings are cleared, so a failing commit keeps its earlier results.
    """
    for refactoring in refactorings:
        document = refactoring.to_mongo()
        document.setdefault("_id", ObjectId())
        size = len(bson.encode(document))
        if size > limit:
            raise MappingError(
                "refactoring '%s' at commit %s is %d bytes with %d hunk entries, over the server's document limit of "
                "%d bytes (%s); add the commit to skip_revisions to exclude it explicitly"
                % (refactoring.type, commit.revision_hash, size, len(refactoring.hunks), limit, refactoring.description[:200])
            )


def store_refactorings(refactorings):
    for refactoring in refactorings:
        log.debug("storing refactoring '%s'", refactoring.type)
        refactoring.save()

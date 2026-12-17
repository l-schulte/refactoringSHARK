"""Record a commit for tests/cached_commits (see README, "Cached commits").

Runs vcsSHARK's own parser on the commit, so it needs vcsSHARK and its pygit2 (e.g. the vcsSHARK container):

    python tests/record_commit.py --vcsshark /vcsSHARK --repo REPO --url URL --revision HASH \
        --refactorings RM.json --description "why this commit" --output tests/cached_commits/NAME.json

RM.json is the output of ``RefactoringMiner -c REPO HASH -json RM.json``.
"""

import argparse
import json
import sys

LOCATION_KEYS = ("filePath", "startLine", "endLine", "startColumn", "endColumn")


def record_file_actions(vcsshark, repo_path, revision):
    """Return the commit's parents and the file actions vcsSHARK would store, in the order it stores them."""
    sys.path.insert(0, vcsshark)
    import pygit2
    from pyvcsshark.parser.gitparser import CommitParserProcess

    repository = pygit2.Repository(repo_path)
    commit = repository[revision]
    parser = CommitParserProcess(None, None, repository, None, None)
    if commit.parents:
        files = [f for parent in commit.parents for f in parser.get_changed_files_with_similiarity(parent, commit)]
    else:
        files = parser.get_changed_files_for_initial_commit(commit)

    file_actions = [
        {
            "path": file.path,
            "old_path": file.oldPath,
            "mode": file.mode,
            "parent_revision_hash": file.parent_revision_hash,
            # [old_start, old_lines, new_start, new_lines]
            "hunks": [[h.old_start, h.old_lines, h.new_start, h.new_lines] for h in file.hunks],
        }
        for file in files
    ]
    return [str(parent) for parent in commit.parent_ids], file_actions


def record_refactorings(path, revision):
    """Return RefactoringMiner's refactorings for the commit, reduced to the keys refactoringSHARK reads."""
    with open(path) as handle:
        commits = [c for c in json.load(handle)["commits"] if c["sha1"] == revision]
    if len(commits) != 1:
        raise ValueError("expected commit %s once in %s, found it %d times" % (revision, path, len(commits)))
    return [
        {
            "type": refactoring["type"],
            "description": refactoring["description"],
            **{
                side: [{key: location[key] for key in LOCATION_KEYS} for location in refactoring[side]]
                for side in ("leftSideLocations", "rightSideLocations")
            },
        }
        for refactoring in commits[0]["refactorings"]
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("vcsshark", "repo", "url", "revision", "refactorings", "description", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()

    parents, file_actions = record_file_actions(args.vcsshark, args.repo, args.revision)
    case = {
        "description": args.description,
        "url": args.url,
        "revision": args.revision,
        "parents": parents,
        "file_actions": file_actions,
        "refactorings": record_refactorings(args.refactorings, args.revision),
    }
    with open(args.output, "w") as handle:
        json.dump(case, handle, indent=1)
        handle.write("\n")


if __name__ == "__main__":
    main()

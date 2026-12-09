#!/usr/bin/env python

"""Plugin for execution with serverSHARK: detect refactorings with RefactoringMiner."""

import json
import logging
import os
import sys
import timeit
from datetime import datetime, timezone

from mongoengine import connect
from pycoshark.utils import get_base_argparser, create_mongodb_uri_string

from refactoringSHARK.config import Config
from refactoringSHARK import database, mapping, utils
from refactoringSHARK.miner import RefactoringMiner, MinerTimeout, MinerError

log = logging.getLogger("refactoringSHARK")
log.setLevel(logging.INFO)
i = logging.StreamHandler(sys.stdout)
e = logging.StreamHandler(sys.stderr)

i.setLevel(logging.DEBUG)
e.setLevel(logging.ERROR)

log.addHandler(i)
log.addHandler(e)


def _record_skipped(path, revision, reason=None):
    if not path:
        return
    abs_dir = os.path.dirname(os.path.abspath(path))
    if abs_dir:
        os.makedirs(abs_dir, exist_ok=True)
    with open(path, "a") as handle:
        handle.write(revision + "\n")

    jsonl_path = os.path.splitext(path)[0] + ".jsonl"
    entry = {
        "revision": revision,
        "reason": str(reason) if reason else "timeout",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(jsonl_path, "a") as handle:
        handle.write(json.dumps(entry) + "\n")


def _record_error(path, revision, error=None):
    if not path:
        return
    abs_dir = os.path.dirname(os.path.abspath(path))
    if abs_dir:
        os.makedirs(abs_dir, exist_ok=True)

    timestamp = datetime.now(timezone.utc).isoformat()
    with open(path, "a") as handle:
        handle.write("=" * 80 + "\n")
        handle.write(f"[{timestamp}] Error processing commit: {revision}\n")
        handle.write(f"{error}\n")
        handle.write("=" * 80 + "\n\n")

    jsonl_path = os.path.splitext(path)[0] + ".jsonl"
    entry = {
        "revision": revision,
        "error": str(error),
        "timestamp": timestamp,
    }
    with open(jsonl_path, "a") as handle:
        handle.write(json.dumps(entry) + "\n")

    commits_txt_path = os.path.splitext(path)[0] + "_commits.txt"
    with open(commits_txt_path, "a") as handle:
        handle.write(revision + "\n")


def process_commit(commit, cfg):
    rev = commit.revision_hash
    log.info("commit %s size: %s", rev, utils.commit_size(cfg.path, rev))
    if cfg.timeout_per_file is not None or cfg.timeout_per_1k_loc is not None or cfg.timeout_base is not None:
        supported_files, total_loc, total_files = utils.get_commit_loc_and_supported_files(cfg.path, rev)
        base = cfg.timeout_base if cfg.timeout_base is not None else 45
        per_file = cfg.timeout_per_file if cfg.timeout_per_file is not None else 10
        per_1k_loc = cfg.timeout_per_1k_loc if cfg.timeout_per_1k_loc is not None else 5

        scaled_timeout = base + (supported_files * per_file) + int((total_loc / 1000.0) * per_1k_loc)
        if cfg.timeout is not None:
            timeout = min(cfg.timeout, scaled_timeout)
            log.info(
                "using timeout of %ss (base: %ss, %d supported file(s) [%d total] -> +%ss, %d LOC -> +%ss, capped at %ss max)",
                timeout,
                base,
                supported_files,
                total_files,
                supported_files * per_file,
                total_loc,
                int((total_loc / 1000.0) * per_1k_loc),
                cfg.timeout,
            )
        else:
            timeout = scaled_timeout
            log.info(
                "using timeout of %ss (base: %ss, %d supported file(s) [%d total] -> +%ss, %d LOC -> +%ss)",
                timeout,
                base,
                supported_files,
                total_files,
                supported_files * per_file,
                total_loc,
                int((total_loc / 1000.0) * per_1k_loc),
            )
    else:
        timeout = cfg.timeout
        log.info("using timeout of %ss per commit", timeout)

    miner = RefactoringMiner(cfg.refactoringminer_home, timeout=timeout)
    try:
        detected = miner.detect_at_commit(cfg.path, rev, cfg.parent_index)
        log.info("RefactoringMiner detected %d refactorings at commit %s", len(detected), rev)

        containers = database.get_hunk_containers(commit)
        refactorings = [mapping.build_refactoring(commit, refactoring, containers) for refactoring in detected]

        database.clear_refactorings(commit, mapping.DETECTION_TOOL)
        database.store_refactorings(refactorings)
        log.info("stored %d refactorings for commit %s", len(refactorings), rev)
        return True, len(refactorings)
    except MinerTimeout as error:
        if not cfg.skip_timeouts:
            raise
        log.error("SKIPPED commit %s: %s", rev, error)
        _record_skipped(cfg.skipped_log, rev, reason=error)
        return False, 0
    except (MinerError, Exception) as error:
        if not cfg.skip_errors:
            raise
        log.error("SKIPPED commit %s (error): %s", rev, error)
        _record_error(cfg.error_log, rev, error=error)
        return False, 0


def main(args):
    if args.log_level:
        log.setLevel(args.log_level)

    start = timeit.default_timer()

    cfg = Config(args)
    log.debug("configuration: %s", cfg)

    uri = create_mongodb_uri_string(
        cfg.user, cfg.password, cfg.host, cfg.port, cfg.authentication_db, cfg.ssl_enabled
    )
    connect(cfg.database, host=uri)
    log.debug("connected to database '%s'", cfg.database)

    project = database.get_project(cfg.project_name)
    log.debug("project '%s' has id %s", project.name, project.id)

    vcs_system = database.get_vcs_system(project, cfg.url)
    log.debug("vcs system '%s' has id %s", vcs_system.url, vcs_system.id)

    if cfg.revision:
        if os.path.isfile(cfg.revision):
            with open(cfg.revision, "r") as handle:
                revisions = [line.strip() for line in handle if line.strip()]
            if not revisions:
                raise ValueError(f"No revision hashes found in revision file '{cfg.revision}'")
        else:
            revisions = [cfg.revision.strip()]
        commits = [database.get_commit(vcs_system, rev) for rev in revisions]
    else:
        log.info("no revision specified, querying commits for project '%s'...", cfg.project_name)
        commits_by_hash = {c.revision_hash: c for c in database.get_commits(vcs_system)}
        try:
            git_revs = utils.get_all_revisions(cfg.path)
            commits = [commits_by_hash[rev] for rev in git_revs if rev in commits_by_hash]
            log.info("found %d commits in git repository (%d matched in database)", len(git_revs), len(commits))
        except Exception as ex:
            log.warning("could not read rev-list from git repository (%s), using database commits", ex)
            commits = list(commits_by_hash.values())

    total_commits = len(commits)
    start_idx = 1

    if cfg.continue_at:
        target = cfg.continue_at.lower()
        match_idx = None
        for i, c in enumerate(commits):
            rev = c.revision_hash.lower()
            if rev == target or rev.startswith(target):
                match_idx = i
                break
        if match_idx is None:
            raise ValueError(
                f"Commit '{cfg.continue_at}' not found in commit list for project '{cfg.project_name}'"
            )
        log.info(
            "resuming at commit %s (index %d/%d, skipping %d preceding commit(s))",
            commits[match_idx].revision_hash,
            match_idx + 1,
            total_commits,
            match_idx,
        )
        commits = commits[match_idx:]
        start_idx = match_idx + 1

    log.info("processing %d commit(s) for project '%s'", len(commits), cfg.project_name)

    processed = 0
    skipped = 0
    total_refactorings = 0

    for idx, commit in enumerate(commits, start=start_idx):
        log.info("=== [%d/%d] analyzing %s ===", idx, total_commits, commit.revision_hash)
        success, count = process_commit(commit, cfg)
        if success:
            processed += 1
            total_refactorings += count
        else:
            skipped += 1

    end = timeit.default_timer() - start
    log.info(
        "finished data extraction in %.2fs: %d processed, %d skipped, %d refactorings stored",
        end,
        processed,
        skipped,
        total_refactorings,
    )


if __name__ == "__main__":
    parser = get_base_argparser("Collect refactorings with RefactoringMiner", "0.1.0")
    parser.add_argument("--path", help="Path to the repository.", required=True)
    parser.add_argument(
        "-r",
        "--revision",
        help="Revision hash or path to a file with one revision hash per line (if omitted, all commits are processed).",
        required=False,
        default=None,
    )
    parser.add_argument("-u", "--url", help="URL of the project.", required=True)
    parser.add_argument("-pn", "--project-name", help="Name of the project.", required=True)
    parser.add_argument(
        "--refactoringminer-home",
        help="Path to the extracted RefactoringMiner distribution (overrides REFACTORMINER_HOME).",
        default=None,
    )
    parser.add_argument(
        "--parent-index",
        help="Parent index to analyse for merge commits (defaults to RefactoringMiner's default).",
        type=int,
        default=None,
    )
    parser.add_argument(
        "--timeout",
        help="Maximum timeout in seconds for RefactoringMiner per commit (default 3600).",
        type=int,
        default=3600,
    )
    parser.add_argument(
        "--timeout-base",
        help="Base timeout in seconds for RefactoringMiner per commit (default 45).",
        type=int,
        default=None,
    )
    parser.add_argument(
        "--timeout-per-file",
        help="Timeout in seconds for RefactoringMiner per supported changed file in the commit (default 10).",
        type=int,
        default=None,
    )
    parser.add_argument(
        "--timeout-per-1k-loc",
        help="Timeout in seconds for RefactoringMiner per 1000 lines of code in supported changed files (default 5).",
        type=int,
        default=None,
    )
    parser.add_argument(
        "--continue-at",
        help="Resume analysis at the specified commit hash (skipping all preceding commits in the git rev-list).",
        default=None,
    )
    parser.add_argument(
        "--skip-timeouts",
        help="Log and skip commits where RefactoringMiner times out instead of failing the run.",
        action="store_true",
    )
    parser.add_argument(
        "--skipped-log",
        help="File to append skipped revisions to (used with --skip-timeouts).",
        default="/tmp/refactoringSHARK_skipped.txt",
    )
    parser.add_argument(
        "--skip-errors",
        help="Log and skip commits where RefactoringMiner fails with an error instead of halting the run.",
        action="store_true",
    )
    parser.add_argument(
        "--error-log",
        help="File to append error details to (used with --skip-errors).",
        default="/reports/refactoring_errors.log",
    )
    parser.add_argument(
        "-ll",
        "--log-level",
        help="Log level for stdout (DEBUG, INFO), default INFO",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    )

    main(parser.parse_args())

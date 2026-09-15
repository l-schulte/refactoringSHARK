#!/usr/bin/env python

"""Plugin for execution with serverSHARK: detect refactorings with RefactoringMiner."""

import logging
import sys
import timeit

from mongoengine import connect
from pycoshark.utils import get_base_argparser, create_mongodb_uri_string

from refactoringSHARK.config import Config
from refactoringSHARK import database, mapping, utils
from refactoringSHARK.miner import RefactoringMiner, MinerTimeout

log = logging.getLogger("refactoringSHARK")
log.setLevel(logging.INFO)
i = logging.StreamHandler(sys.stdout)
e = logging.StreamHandler(sys.stderr)

i.setLevel(logging.DEBUG)
e.setLevel(logging.ERROR)

log.addHandler(i)
log.addHandler(e)


def _record_skipped(path, revision):
    with open(path, "a") as handle:
        handle.write(revision + "\n")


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

    commit = database.get_commit(vcs_system, cfg.revision)
    log.debug("commit '%s' has id %s", commit.revision_hash, commit.id)

    log.info("commit %s size: %s", cfg.revision, utils.commit_size(cfg.path, cfg.revision))
    log.info("using timeout of %ss per commit", cfg.timeout)

    miner = RefactoringMiner(cfg.refactoringminer_home, timeout=cfg.timeout)
    try:
        detected = miner.detect_at_commit(cfg.path, cfg.revision, cfg.parent_index)
    except MinerTimeout as error:
        if not cfg.skip_timeouts:
            raise
        log.error("SKIPPED commit %s: %s", cfg.revision, error)
        _record_skipped(cfg.skipped_log, cfg.revision)
        return
    log.info("RefactoringMiner detected %d refactorings at commit %s", len(detected), cfg.revision)

    containers = database.get_hunk_containers(commit)
    refactorings = [mapping.build_refactoring(commit, refactoring, containers) for refactoring in detected]

    database.clear_refactorings(commit, mapping.DETECTION_TOOL)
    database.store_refactorings(refactorings)
    log.info("stored %d refactorings for commit %s", len(refactorings), cfg.revision)

    end = timeit.default_timer() - start
    log.info("finished data extraction in {:.5f}s".format(end))


if __name__ == "__main__":
    parser = get_base_argparser("Collect refactorings with RefactoringMiner", "0.1.0")
    parser.add_argument("--path", help="Path to the repository.", required=True)
    parser.add_argument("-r", "--revision", help="Revision hash that is processed.", required=True)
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
        help="Timeout in seconds for RefactoringMiner per commit (default 3600).",
        type=int,
        default=3600,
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
        "-ll",
        "--log-level",
        help="Log level for stdout (DEBUG, INFO), default INFO",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    )

    main(parser.parse_args())

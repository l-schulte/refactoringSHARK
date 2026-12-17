"""Plugin for execution with serverSHARK: detect refactorings with RefactoringMiner."""

import logging
import os
import sys
import timeit

from mongoengine import connect
from pycoshark.utils import get_base_argparser, create_mongodb_uri_string

from refactoringshark import __version__, database, mapping, utils
from refactoringshark.config import Config
from refactoringshark.miner import RefactoringMiner

log = logging.getLogger("refactoringSHARK")
log.setLevel(logging.INFO)
i = logging.StreamHandler(sys.stdout)
e = logging.StreamHandler(sys.stderr)

i.setLevel(logging.DEBUG)
e.setLevel(logging.ERROR)

log.addHandler(i)
log.addHandler(e)


def process_commit(commit, cfg):
    rev = commit.revision_hash
    log.info("commit %s size: %s", rev, utils.commit_size(cfg.path, rev))

    miner = RefactoringMiner(cfg.refactoringminer_home, timeout=cfg.timeout)
    detected = miner.detect_at_commit(cfg.path, rev)
    log.info("RefactoringMiner detected %d refactorings at commit %s", len(detected), rev)

    containers = database.get_hunk_containers(commit)
    refactorings = [mapping.build_refactoring(commit, refactoring, containers) for refactoring in detected]
    database.check_document_sizes(commit, refactorings, cfg.max_document_size)

    database.clear_refactorings(commit, mapping.DETECTION_TOOL)
    database.store_refactorings(refactorings)
    log.info("stored %d refactorings for commit %s", len(refactorings), rev)
    return len(refactorings)


def run(args):
    if args.log_level:
        log.setLevel(args.log_level)

    start = timeit.default_timer()

    cfg = Config(args)
    if not cfg.refactoringminer_home:
        raise ValueError("REFACTORMINER_HOME or --refactoringminer-home must be set")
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

    database.ensure_refactoring_index()

    cfg.max_document_size = database.max_document_size()
    log.debug("server accepts documents up to %d bytes", cfg.max_document_size)

    # Fails for a hash that is not a commit of this repository, so a typo cannot silently skip nothing.
    for rev in sorted(cfg.skip_revisions):
        database.get_commit(vcs_system, rev)
    if cfg.skip_revisions:
        log.info("skipping %d listed commit(s) if they are in this run", len(cfg.skip_revisions))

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
        git_revs = utils.get_all_revisions(cfg.path)
        commits = [commits_by_hash[rev] for rev in git_revs if rev in commits_by_hash]
        log.info("found %d commits in git repository (%d matched in database)", len(git_revs), len(commits))

    total_commits = len(commits)
    log.info("processing %d commit(s) for project '%s'", total_commits, cfg.project_name)

    total_refactorings = 0
    skipped = 0
    for idx, commit in enumerate(commits, start=1):
        if commit.revision_hash in cfg.skip_revisions:
            log.warning("=== [%d/%d] skipping %s (listed in --skip-revisions) ===", idx, total_commits, commit.revision_hash)
            # Results of an earlier run would otherwise stay mixed in with this run's.
            database.clear_refactorings(commit, mapping.DETECTION_TOOL)
            skipped += 1
            continue
        log.info("=== [%d/%d] analyzing %s ===", idx, total_commits, commit.revision_hash)
        total_refactorings += process_commit(commit, cfg)

    end = timeit.default_timer() - start
    log.info(
        "finished data extraction in %.2fs: %d processed, %d skipped, %d refactorings stored",
        end,
        total_commits - skipped,
        skipped,
        total_refactorings,
    )


def main():
    parser = get_base_argparser("Collect refactorings with RefactoringMiner", __version__)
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
        "--timeout",
        help="Optional timeout in seconds for RefactoringMiner per commit (default: no timeout).",
        type=int,
        default=None,
    )
    parser.add_argument(
        "--skip-revisions",
        help="Comma-separated full commit hashes to skip, e.g. commits whose refactorings exceed MongoDB's document "
        "size limit. Earlier results of a skipped commit are deleted.",
        default=None,
    )
    parser.add_argument(
        "-ll",
        "--log-level",
        help="Log level for stdout (DEBUG, INFO), default INFO",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    )

    run(parser.parse_args())


if __name__ == "__main__":
    main()

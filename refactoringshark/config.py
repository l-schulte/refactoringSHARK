"""Handle configuration settings."""

import os
import re

FULL_HASH = re.compile(r"^[0-9a-f]{40}$")


def parse_skip_revisions(value):
    """Parse a comma-separated list of full commit hashes; raise on anything that is not one."""
    if not value:
        return set()
    revisions = set()
    for entry in value.split(","):
        entry = entry.strip()
        if not FULL_HASH.match(entry):
            raise ValueError("--skip-revisions takes comma-separated full 40-character commit hashes, got '%s'" % entry)
        revisions.add(entry)
    return revisions


class Config(object):
    """Holds all configuration parameters for one execution."""

    def __init__(self, args):
        self.path = args.path
        self.revision = getattr(args, "revision", None)
        self.url = args.url
        self.project_name = args.project_name

        self.host = args.db_hostname
        self.port = args.db_port
        self.user = args.db_user
        self.password = args.db_password
        self.database = args.db_database
        self.authentication_db = args.db_authentication
        self.ssl_enabled = args.ssl

        self.debug = args.log_level
        self.timeout = getattr(args, "timeout", None)
        self.skip_revisions = parse_skip_revisions(getattr(args, "skip_revisions", None))
        self.refactoringminer_home = args.refactoringminer_home or os.environ.get("REFACTORMINER_HOME")

    def __str__(self):
        return (
            "Config: path: %s, revision: %s, url: %s, project_name: %s, host: %s, port: %s, user: %s, database: %s, "
            "authentication_db: %s, refactoringminer_home: %s, timeout: %s, skip_revisions: %s"
            % (
                self.path,
                self.revision,
                self.url,
                self.project_name,
                self.host,
                self.port,
                self.user,
                self.database,
                self.authentication_db,
                self.refactoringminer_home,
                self.timeout,
                sorted(self.skip_revisions),
            )
        )

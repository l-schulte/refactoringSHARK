"""Handle configuration settings."""

import os


class Config(object):
    """Holds all configuration parameters for one execution."""

    def __init__(self, args):
        self.path = args.path
        self.revision = args.revision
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
        self.parent_index = args.parent_index
        self.timeout = args.timeout
        self.skip_timeouts = args.skip_timeouts
        self.skipped_log = args.skipped_log
        self.refactoringminer_home = args.refactoringminer_home or os.environ.get("REFACTORMINER_HOME")

    def __str__(self):
        return (
            "Config: path: %s, revision: %s, url: %s, project_name: %s, host: %s, port: %s, user: %s, database: %s, "
            "authentication_db: %s, refactoringminer_home: %s, parent_index: %s, timeout: %s, skip_timeouts: %s"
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
                self.parent_index,
                self.timeout,
                self.skip_timeouts,
            )
        )

"""Handle configuration settings."""

import os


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
        self.refactoringminer_home = args.refactoringminer_home or os.environ.get("REFACTORMINER_HOME")

    def __str__(self):
        return (
            "Config: path: %s, revision: %s, url: %s, project_name: %s, host: %s, port: %s, user: %s, database: %s, "
            "authentication_db: %s, refactoringminer_home: %s, timeout: %s"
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
            )
        )

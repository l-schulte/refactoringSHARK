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
        self.parent_index = args.parent_index
        self.timeout = args.timeout

        timeout_base_env = os.environ.get("TIMEOUT_BASE")
        self.timeout_base = getattr(args, "timeout_base", None)
        if self.timeout_base is None and timeout_base_env:
            self.timeout_base = int(timeout_base_env)
        elif self.timeout_base is None:
            self.timeout_base = 45

        timeout_env = os.environ.get("TIMEOUT_PER_FILE")
        self.timeout_per_file = getattr(args, "timeout_per_file", None)
        if self.timeout_per_file is None and timeout_env:
            self.timeout_per_file = int(timeout_env)
        elif self.timeout_per_file is None:
            self.timeout_per_file = 10

        timeout_1k_env = os.environ.get("TIMEOUT_PER_1K_LOC")
        self.timeout_per_1k_loc = getattr(args, "timeout_per_1k_loc", None)
        if self.timeout_per_1k_loc is None and timeout_1k_env:
            self.timeout_per_1k_loc = int(timeout_1k_env)
        elif self.timeout_per_1k_loc is None:
            self.timeout_per_1k_loc = 5

        self.skip_timeouts = getattr(args, "skip_timeouts", False)
        self.skipped_log = getattr(args, "skipped_log", None)
        self.skip_errors = getattr(args, "skip_errors", False) or bool(os.environ.get("SKIP_ERRORS"))
        self.error_log = getattr(args, "error_log", None) or os.environ.get("ERROR_LOG", "/reports/refactoring_errors.log")
        continue_at_env = os.environ.get("CONTINUE_AT")
        self.continue_at = getattr(args, "continue_at", None) or (continue_at_env.strip() if continue_at_env else None)
        if self.continue_at:
            self.continue_at = self.continue_at.strip()
            if not self.continue_at:
                self.continue_at = None
        self.refactoringminer_home = args.refactoringminer_home or os.environ.get("REFACTORMINER_HOME")

    def __str__(self):
        return (
            "Config: path: %s, revision: %s, url: %s, project_name: %s, host: %s, port: %s, user: %s, database: %s, "
            "authentication_db: %s, refactoringminer_home: %s, parent_index: %s, timeout: %s, timeout_base: %s, timeout_per_file: %s, timeout_per_1k_loc: %s, skip_timeouts: %s, skip_errors: %s, error_log: %s, continue_at: %s"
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
                self.timeout_base,
                self.timeout_per_file,
                self.timeout_per_1k_loc,
                self.skip_timeouts,
                self.skip_errors,
                self.error_log,
                self.continue_at,
            )
        )

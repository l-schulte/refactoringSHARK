import argparse
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

if "mongoengine" not in sys.modules:
    sys.modules["mongoengine"] = MagicMock()

if "pycoshark" not in sys.modules:
    sys.modules["pycoshark"] = MagicMock()
    sys.modules["pycoshark.utils"] = MagicMock()
    sys.modules["pycoshark.mongomodels"] = MagicMock()

from refactoringSHARK.config import Config


class ConfigTest(unittest.TestCase):
    def _create_args(self, **kwargs):
        defaults = {
            "path": "/repo",
            "revision": None,
            "url": "https://example.com/repo.git",
            "project_name": "test_project",
            "db_hostname": "localhost",
            "db_port": 27017,
            "db_user": None,
            "db_password": None,
            "db_database": "smartshark",
            "db_authentication": None,
            "ssl": False,
            "log_level": "INFO",
            "timeout": None,
            "refactoringminer_home": None,
        }
        defaults.update(kwargs)
        return argparse.Namespace(**defaults)

    def test_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = Config(self._create_args())
            self.assertIsNone(cfg.timeout)
            self.assertIsNone(cfg.refactoringminer_home)

    def test_refactoringminer_home_from_env(self):
        with patch.dict(os.environ, {"REFACTORMINER_HOME": "/opt/refactoringminer"}):
            cfg = Config(self._create_args())
            self.assertEqual(cfg.refactoringminer_home, "/opt/refactoringminer")

    def test_refactoringminer_home_arg_overrides_env(self):
        with patch.dict(os.environ, {"REFACTORMINER_HOME": "/opt/env"}):
            cfg = Config(self._create_args(refactoringminer_home="/opt/arg"))
            self.assertEqual(cfg.refactoringminer_home, "/opt/arg")

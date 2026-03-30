import re
from unittest.mock import patch, MagicMock

import frappe
from frappe.tests import IntegrationTestCase

from nextstar_apps_store.nextstar_apps_store.bench_manager import (
    validate_github_url,
    get_bench_command,
    install_app,
    uninstall_app,
    get_frappe_version,
    is_app_installed,
    BenchCommandError,
    InvalidURLError,
)


class TestBenchManager(IntegrationTestCase):
    def test_validate_github_url_valid(self):
        self.assertTrue(validate_github_url("https://github.com/frappe/hrms"))
        self.assertTrue(validate_github_url("https://github.com/user/my-app"))
        self.assertTrue(validate_github_url("https://github.com/user/my_app.git"))

    def test_validate_github_url_invalid(self):
        with self.assertRaises(InvalidURLError):
            validate_github_url("not-a-url")
        with self.assertRaises(InvalidURLError):
            validate_github_url("https://evil.com/malware")
        with self.assertRaises(InvalidURLError):
            validate_github_url("https://github.com/user/app; rm -rf /")

    def test_get_bench_command_returns_path(self):
        cmd = get_bench_command()
        self.assertIn("bench", cmd)

    def test_get_frappe_version(self):
        version = get_frappe_version()
        self.assertRegex(version, r"^\d+\.\d+")

    def test_is_app_installed(self):
        self.assertTrue(is_app_installed("frappe"))
        self.assertFalse(is_app_installed("nonexistent_app_xyz"))

    @patch("subprocess.run")
    def test_install_app_calls_correct_commands(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
        install_app(
            app_url="https://github.com/frappe/wiki",
            site="test.local",
            branch="version-16",
        )
        calls = mock_run.call_args_list
        # First call: bench get-app
        self.assertIn("get-app", str(calls[0]))
        # Second call: bench install-app
        self.assertIn("install-app", str(calls[1]))

    @patch("subprocess.run")
    def test_install_app_raises_on_failure(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="Error: app not found"
        )
        with self.assertRaises(BenchCommandError):
            install_app(
                app_url="https://github.com/frappe/nonexistent",
                site="test.local",
            )

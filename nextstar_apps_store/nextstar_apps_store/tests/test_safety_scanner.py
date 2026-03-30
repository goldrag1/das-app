import os
import tempfile
from unittest.mock import patch, MagicMock

from frappe.tests import IntegrationTestCase

from nextstar_apps_store.nextstar_apps_store.safety_scanner import (
    static_lint,
    ai_review,
    scan_app,
    ScanResult,
    ScanFinding,
)


class TestStaticLint(IntegrationTestCase):
    def _write_temp_file(self, content, filename="test_module.py"):
        """Helper to write a temp Python file and return its directory."""
        tmpdir = tempfile.mkdtemp()
        filepath = os.path.join(tmpdir, filename)
        with open(filepath, "w") as f:
            f.write(content)
        return tmpdir

    def test_clean_code_no_findings(self):
        app_path = self._write_temp_file("x = 1 + 2\n")
        result = static_lint(app_path)
        self.assertEqual(len(result.findings), 0)

    def test_detects_os_system(self):
        app_path = self._write_temp_file('import os\nos.system("ls")\n')
        result = static_lint(app_path)
        self.assertGreater(len(result.findings), 0)
        self.assertTrue(any("os.system" in f.detail for f in result.findings))

    def test_detects_eval(self):
        app_path = self._write_temp_file('result = eval("1+1")\n')
        result = static_lint(app_path)
        self.assertTrue(any("eval" in f.detail for f in result.findings))

    def test_detects_exec(self):
        app_path = self._write_temp_file('exec("print(1)")\n')
        result = static_lint(app_path)
        self.assertTrue(any("exec" in f.detail for f in result.findings))

    def test_detects_raw_sql_formatting(self):
        app_path = self._write_temp_file(
            'import frappe\nfrappe.db.sql(f"SELECT * FROM {table}")\n'
        )
        result = static_lint(app_path)
        self.assertTrue(any("sql" in f.detail.lower() for f in result.findings))

    def test_detects_subprocess_shell_true(self):
        app_path = self._write_temp_file(
            'import subprocess\nsubprocess.run("ls", shell=True)\n'
        )
        result = static_lint(app_path)
        self.assertTrue(any("shell=True" in f.detail for f in result.findings))

    def test_detects_external_http(self):
        app_path = self._write_temp_file(
            'import requests\nrequests.get("https://external.com")\n'
        )
        result = static_lint(app_path)
        self.assertTrue(any("external" in f.detail.lower() or "http" in f.detail.lower() for f in result.findings))


class TestAIReview(IntegrationTestCase):
    @patch("nextstar_apps_store.nextstar_apps_store.safety_scanner._call_anthropic")
    def test_ai_review_returns_findings(self, mock_call):
        mock_call.return_value = "FINDING: The app sends user emails to an external API."
        result = ai_review("/tmp/test_app", api_key="test-key")
        self.assertIsInstance(result, ScanResult)

    def test_ai_review_no_api_key_returns_empty(self):
        result = ai_review("/tmp/test_app", api_key=None)
        self.assertEqual(len(result.findings), 0)
        self.assertIn("skipped", result.summary.lower())


class TestScanApp(IntegrationTestCase):
    def test_scan_app_combines_lint_and_ai(self):
        tmpdir = tempfile.mkdtemp()
        with open(os.path.join(tmpdir, "module.py"), "w") as f:
            f.write('import os\nos.system("rm -rf /")\n')
        result = scan_app(tmpdir, ai_api_key=None)
        self.assertGreater(len(result.findings), 0)

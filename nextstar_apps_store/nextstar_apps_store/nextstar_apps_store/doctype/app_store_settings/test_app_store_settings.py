import frappe
from frappe.tests import IntegrationTestCase


class TestAppStoreSettings(IntegrationTestCase):
    def test_settings_exist(self):
        settings = frappe.get_single("App Store Settings")
        self.assertIsNotNone(settings)

    def test_bench_path_auto_detected(self):
        settings = frappe.get_single("App Store Settings")
        settings.bench_path = ""
        settings.save(ignore_permissions=True)
        settings.reload()
        self.assertTrue(settings.bench_path)

    def test_default_values(self):
        settings = frappe.get_single("App Store Settings")
        self.assertEqual(settings.auto_check_updates, 1)
        self.assertEqual(settings.enable_ai_scan, 1)

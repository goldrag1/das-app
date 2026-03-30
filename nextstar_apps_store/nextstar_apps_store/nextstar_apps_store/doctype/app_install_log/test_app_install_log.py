import frappe
from frappe.tests import IntegrationTestCase


class TestAppInstallLog(IntegrationTestCase):
    def test_create_log_entry(self):
        log = frappe.get_doc({
            "doctype": "App Install Log",
            "app_name": "test_log_app",
            "site": "test.local",
            "operation": "Install",
            "status": "Queued",
            "source_url": "https://github.com/test/app",
            "to_version": "1.0.0",
        })
        log.insert(ignore_permissions=True)
        self.assertEqual(log.app_name, "test_log_app")
        self.assertEqual(log.operation, "Install")
        self.assertEqual(log.status, "Queued")

    def tearDown(self):
        frappe.db.rollback()

import frappe
from frappe.tests import IntegrationTestCase


class TestInstalledAppRecord(IntegrationTestCase):
    def test_create_record(self):
        record = frappe.get_doc({
            "doctype": "Installed App Record",
            "app_name": "test_installed_rec",
            "site": "test.local",
            "installed_version": "1.0.0",
            "source": "GitHub URL",
            "source_url": "https://github.com/test/app",
        })
        record.insert(ignore_permissions=True)
        self.assertEqual(record.app_name, "test_installed_rec")

    def test_update_available_computed(self):
        record = frappe.get_doc({
            "doctype": "Installed App Record",
            "app_name": "test_update_rec",
            "site": "test.local",
            "installed_version": "1.0.0",
            "source": "Registry",
            "latest_available": "1.1.0",
        })
        record.insert(ignore_permissions=True)
        self.assertEqual(record.update_available, 1)

    def tearDown(self):
        frappe.db.rollback()

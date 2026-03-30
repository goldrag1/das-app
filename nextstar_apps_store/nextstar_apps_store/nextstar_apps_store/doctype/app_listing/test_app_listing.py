import frappe
from frappe.tests import IntegrationTestCase


class TestAppListing(IntegrationTestCase):
    def test_create_listing(self):
        listing = frappe.get_doc({
            "doctype": "App Listing",
            "app_name": "test_app_listing",
            "title": "Test App",
            "description": "A test application",
            "trust_tier": "Community",
            "github_url": "https://github.com/test/test-app",
        })
        listing.insert(ignore_permissions=True)
        self.assertEqual(listing.app_name, "test_app_listing")
        self.assertEqual(listing.trust_tier, "Community")

    def test_app_name_is_unique(self):
        frappe.get_doc({
            "doctype": "App Listing",
            "app_name": "unique_test_listing",
            "title": "Unique Test",
            "trust_tier": "Community",
            "github_url": "https://github.com/test/unique",
        }).insert(ignore_permissions=True)
        with self.assertRaises(frappe.DuplicateEntryError):
            frappe.get_doc({
                "doctype": "App Listing",
                "app_name": "unique_test_listing",
                "title": "Duplicate",
                "trust_tier": "Community",
                "github_url": "https://github.com/test/dup",
            }).insert(ignore_permissions=True)

    def tearDown(self):
        frappe.db.rollback()

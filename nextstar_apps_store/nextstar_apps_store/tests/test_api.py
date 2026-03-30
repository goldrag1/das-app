from unittest.mock import patch, MagicMock

import frappe
from frappe.tests import IntegrationTestCase

from nextstar_apps_store.nextstar_apps_store.api import (
    get_catalog,
    get_app_detail,
    check_install_status,
)


class TestGetCatalog(IntegrationTestCase):
    def setUp(self):
        # Sync registry so App Listing DocTypes exist
        from nextstar_apps_store.nextstar_apps_store.registry_client import sync_registry_to_doctypes
        sync_registry_to_doctypes()

    def test_get_catalog_returns_apps(self):
        result = get_catalog()
        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0)

    def test_get_catalog_filter_by_trust(self):
        result = get_catalog(trust_tier="Verified")
        for app in result:
            self.assertEqual(app["trust_tier"], "Verified")

    def test_get_catalog_search(self):
        result = get_catalog(search="wiki")
        self.assertGreater(len(result), 0)

    def tearDown(self):
        frappe.db.rollback()


class TestGetAppDetail(IntegrationTestCase):
    def setUp(self):
        from nextstar_apps_store.nextstar_apps_store.registry_client import sync_registry_to_doctypes
        sync_registry_to_doctypes()

    def test_get_existing_app(self):
        result = get_app_detail(app_name="hrms")
        self.assertIsNotNone(result)
        self.assertEqual(result["app_name"], "hrms")

    def test_get_nonexistent_app(self):
        with self.assertRaises(frappe.DoesNotExistError):
            get_app_detail(app_name="nonexistent_xyz")

    def tearDown(self):
        frappe.db.rollback()


class TestCheckInstallStatus(IntegrationTestCase):
    def test_check_installed_app(self):
        result = check_install_status(app_name="frappe")
        self.assertEqual(result["status"], "installed")

    def test_check_not_installed_app(self):
        result = check_install_status(app_name="nonexistent_xyz")
        self.assertEqual(result["status"], "not_installed")

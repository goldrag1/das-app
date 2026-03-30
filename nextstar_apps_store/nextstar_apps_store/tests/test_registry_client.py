from unittest.mock import patch, MagicMock

import frappe
from frappe.tests import IntegrationTestCase

from nextstar_apps_store.nextstar_apps_store.registry_client import (
    _fetch_from_api,
    get_listings,
    get_listing,
    get_categories,
    sync_registry_to_doctypes,
)


class TestRegistryClient(IntegrationTestCase):
    """Tests for static JSON fallback mode (original behavior)."""

    def test_get_listings_returns_list(self):
        listings = get_listings()
        self.assertIsInstance(listings, list)
        self.assertGreater(len(listings), 0)

    def test_get_listing_by_name(self):
        listing = get_listing("hrms")
        self.assertIsNotNone(listing)
        self.assertEqual(listing["app_name"], "hrms")

    def test_get_listing_not_found(self):
        listing = get_listing("nonexistent_app")
        self.assertIsNone(listing)

    def test_filter_by_trust_tier(self):
        verified = get_listings(trust_tier="Verified")
        for app in verified:
            self.assertEqual(app["trust_tier"], "Verified")

    def test_filter_by_category(self):
        hr_apps = get_listings(category="HR & Payroll")
        for app in hr_apps:
            self.assertEqual(app["category"], "HR & Payroll")

    def test_search(self):
        results = get_listings(search="payroll")
        self.assertGreater(len(results), 0)

    def test_get_categories(self):
        categories = get_categories()
        self.assertIsInstance(categories, list)
        self.assertIn("HR & Payroll", categories)

    def test_sync_creates_app_listing_doctypes(self):
        sync_registry_to_doctypes()
        count = frappe.db.count("App Listing")
        self.assertGreater(count, 0)

    def tearDown(self):
        frappe.db.rollback()


class TestRegistryClientAPIMode(IntegrationTestCase):
    """Tests for API fetch mode (when registry_url is configured)."""

    REGISTRY_URL = "http://registry.nextstar.local:8000"

    def _mock_response(self, json_data, status_code=200):
        """Build a mock requests.Response."""
        mock_resp = MagicMock()
        mock_resp.status_code = status_code
        mock_resp.json.return_value = json_data
        mock_resp.raise_for_status.return_value = None
        return mock_resp

    def test_fetch_from_api_success(self):
        """_fetch_from_api returns the 'message' field from API response."""
        payload = {"message": [{"app_name": "hrms", "title": "HRMS"}]}
        with patch("nextstar_apps_store.nextstar_apps_store.registry_client.requests.get") as mock_get:
            mock_get.return_value = self._mock_response(payload)
            result = _fetch_from_api(self.REGISTRY_URL, "get_catalog")
            self.assertEqual(result, [{"app_name": "hrms", "title": "HRMS"}])
            mock_get.assert_called_once_with(
                f"{self.REGISTRY_URL}/api/method/nextstar_registry.nextstar_registry.api.get_catalog",
                params=None,
                timeout=10,
            )

    def test_fetch_from_api_connection_error(self):
        """_fetch_from_api returns empty list on connection error."""
        with patch("nextstar_apps_store.nextstar_apps_store.registry_client.requests.get") as mock_get:
            mock_get.side_effect = ConnectionError("Connection refused")
            result = _fetch_from_api(self.REGISTRY_URL, "get_catalog")
            self.assertEqual(result, [])

    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._get_registry_url")
    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._fetch_from_api")
    def test_get_listings_api_mode(self, mock_fetch, mock_url):
        """get_listings uses API when registry_url is configured."""
        mock_url.return_value = self.REGISTRY_URL
        mock_fetch.return_value = [
            {"app_name": "hrms", "title": "HRMS", "trust_tier": "Verified"},
        ]
        listings = get_listings(trust_tier="Verified")
        self.assertEqual(len(listings), 1)
        self.assertEqual(listings[0]["app_name"], "hrms")
        mock_fetch.assert_called_once_with(
            self.REGISTRY_URL,
            "get_catalog",
            {"trust_tier": "Verified", "page_size": 100},
        )

    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._get_registry_url")
    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._fetch_from_api")
    def test_get_listing_api_mode(self, mock_fetch, mock_url):
        """get_listing uses API when registry_url is configured."""
        mock_url.return_value = self.REGISTRY_URL
        mock_fetch.return_value = {"app_name": "hrms", "title": "HRMS"}
        result = get_listing("hrms")
        self.assertEqual(result["app_name"], "hrms")
        mock_fetch.assert_called_once_with(
            self.REGISTRY_URL, "get_app_detail", {"app_name": "hrms"}
        )

    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._get_registry_url")
    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._fetch_from_api")
    def test_get_listing_api_mode_not_found(self, mock_fetch, mock_url):
        """get_listing returns None when API returns empty."""
        mock_url.return_value = self.REGISTRY_URL
        mock_fetch.return_value = []
        result = get_listing("nonexistent_app")
        self.assertIsNone(result)

    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._get_registry_url")
    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._fetch_from_api")
    def test_get_categories_api_mode(self, mock_fetch, mock_url):
        """get_categories uses API when registry_url is configured."""
        mock_url.return_value = self.REGISTRY_URL
        mock_fetch.return_value = ["Accounting", "HR & Payroll"]
        categories = get_categories()
        self.assertEqual(categories, ["Accounting", "HR & Payroll"])

    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._get_registry_url")
    @patch("nextstar_apps_store.nextstar_apps_store.registry_client._fetch_from_api")
    def test_sync_api_mode(self, mock_fetch, mock_url):
        """sync_registry_to_doctypes uses API when registry_url is configured."""
        mock_url.return_value = self.REGISTRY_URL
        mock_fetch.return_value = [
            {
                "app_name": "test_api_app",
                "title": "Test API App",
                "description": "From API",
                "category": "Testing",
                "trust_tier": "Community",
                "github_url": "https://github.com/test/test_api_app",
            }
        ]
        sync_registry_to_doctypes()
        self.assertTrue(frappe.db.exists("App Listing", "test_api_app"))
        doc = frappe.get_doc("App Listing", "test_api_app")
        self.assertEqual(doc.title, "Test API App")
        self.assertEqual(doc.description, "From API")

    def tearDown(self):
        frappe.db.rollback()

import json
import os

import frappe

import requests


def _get_registry_url():
    """Return the registry URL from App Store Settings, or None if not configured."""
    try:
        url = frappe.db.get_single_value("App Store Settings", "registry_url")
        return url.rstrip("/") if url else None
    except Exception:
        return None


def _get_auth_headers():
    """Return authorization headers using the registry API key, if configured."""
    try:
        settings = frappe.get_single("App Store Settings")
        api_key = settings.get_password("registry_api_key") if settings.registry_api_key else None
        if api_key:
            return {"Authorization": f"Bearer {api_key}"}
    except Exception:
        pass
    return {}


def _fetch_from_api(registry_url, endpoint, params=None):
    """Fetch data from the registry API.

    Args:
        registry_url: Base URL of the registry site (e.g. "http://registry.nextstar.local:8000")
        endpoint: API endpoint name (e.g. "get_catalog")
        params: Optional dict of query parameters
    Returns:
        The ``message`` field from the Frappe API JSON response, or an empty list on error.
    """
    url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.{endpoint}"
    headers = _get_auth_headers()
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", [])
    except Exception as e:
        frappe.log_error(
            title="Registry API Error",
            message=f"Failed to fetch {endpoint} from {registry_url}: {e}",
        )
        return []


def _load_static_registry():
    """Load the bundled static registry JSON file."""
    registry_path = os.path.join(
        os.path.dirname(__file__), "data", "registry.json"
    )
    with open(registry_path) as f:
        return json.load(f)


def get_app_compatibility(app_name):
    """Get app compatibility info from registry."""
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_app_compatibility", {"app_name": app_name}) or {}
    return {}


def get_bundles():
    """Get available app bundles from the registry."""
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_bundles") or []
    return []  # No static fallback for bundles


def get_listings(trust_tier=None, category=None, search=None):
    """Get app listings from the registry, with optional filters.

    If ``App Store Settings.registry_url`` is configured, fetches from the
    remote registry API. Otherwise falls back to the bundled static JSON.

    Args:
        trust_tier: Filter by "Verified" or "Community"
        category: Filter by category name
        search: Search in app_name, title, description
    Returns:
        List of app listing dicts
    """
    registry_url = _get_registry_url()
    if registry_url:
        params = {}
        if trust_tier:
            params["trust_tier"] = trust_tier
        if category:
            params["category"] = category
        if search:
            params["search"] = search
        params["page_size"] = 100
        return _fetch_from_api(registry_url, "get_catalog", params) or []

    # Static JSON fallback
    listings = _load_static_registry()
    for item in listings:
        item["source"] = "static_fallback"

    if trust_tier:
        listings = [a for a in listings if a.get("trust_tier") == trust_tier]

    if category:
        listings = [a for a in listings if a.get("category") == category]

    if search:
        search_lower = search.lower()
        listings = [
            a for a in listings
            if search_lower in a.get("app_name", "").lower()
            or search_lower in a.get("title", "").lower()
            or search_lower in a.get("description", "").lower()
        ]

    return listings


def get_listing(app_name):
    """Get a single app listing by app_name. Returns None if not found."""
    registry_url = _get_registry_url()
    if registry_url:
        result = _fetch_from_api(registry_url, "get_app_detail", {"app_name": app_name})
        return result if result else None

    for listing in _load_static_registry():
        if listing.get("app_name") == app_name:
            listing["source"] = "static_fallback"
            return listing
    return None


def get_categories():
    """Get unique categories from the registry."""
    registry_url = _get_registry_url()
    if registry_url:
        result = _fetch_from_api(registry_url, "get_categories")
        return result if result else []

    listings = _load_static_registry()
    return sorted({a.get("category") for a in listings if a.get("category")})


def report_health(instance_uuid, app_name, error_count, scheduler_success_rate, frappe_version):
    """Report health data to registry."""
    registry_url = _get_registry_url()
    if not registry_url:
        return
    url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.report_health"
    headers = _get_auth_headers()
    try:
        resp = requests.post(url, json={
            "instance_uuid": instance_uuid,
            "app_name": app_name,
            "error_count": error_count,
            "scheduler_success_rate": scheduler_success_rate,
            "frappe_version": frappe_version,
        }, headers=headers, timeout=10)
        return resp.json().get("message", {})
    except Exception as e:
        frappe.log_error(title="Health Report Error", message=str(e))
        return {}


def get_reviews(app_name):
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_reviews", {"app_name": app_name}) or {}
    return {}


def get_versions(app_name):
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_app_versions", {"app_name": app_name}) or []
    return []


def get_screenshots(app_name):
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_screenshots", {"app_name": app_name}) or []
    return []


def get_recommendations(installed_apps):
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_recommendations", {"installed_apps": json.dumps(installed_apps)}) or []
    return []


def get_featured():
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_featured") or []
    return []


def get_recent_updates():
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_recent_updates") or []
    return []


def validate_license(license_key, instance_uuid):
    """Validate a license key against the registry."""
    registry_url = _get_registry_url()
    if not registry_url:
        return {"valid": False, "reason": "Registry not configured"}
    url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.validate_license"
    headers = _get_auth_headers()
    try:
        resp = requests.post(url, json={"license_key": license_key, "instance_uuid": instance_uuid},
                           headers=headers, timeout=10)
        if resp.status_code == 200:
            return resp.json().get("message", {})
        return {"valid": False, "reason": f"Registry error: {resp.status_code}"}
    except Exception as e:
        return {"valid": False, "reason": f"Connection error: {str(e)[:100]}"}


def create_checkout(app_name, buyer_email, success_url, cancel_url):
    """Get Stripe Checkout URL from registry."""
    registry_url = _get_registry_url()
    if not registry_url:
        frappe.throw("Registry not configured")
    url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.create_checkout"
    headers = _get_auth_headers()
    try:
        resp = requests.post(url, json={
            "app_name": app_name, "buyer_email": buyer_email,
            "success_url": success_url, "cancel_url": cancel_url,
        }, headers=headers, timeout=10)
        if resp.status_code == 200:
            return resp.json().get("message", {})
        frappe.throw(f"Failed to create checkout: {resp.text[:200]}")
    except requests.exceptions.RequestException as e:
        frappe.throw(f"Registry connection error: {str(e)[:200]}")


def get_featured_listings():
    """Get active featured listings from registry."""
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_featured_listings") or []
    return []


def get_developer_spotlight():
    """Get current developer spotlight from registry."""
    registry_url = _get_registry_url()
    if registry_url:
        return _fetch_from_api(registry_url, "get_developer_spotlight") or None
    return None


def sync_registry_to_doctypes():
    """Sync registry data into App Listing DocTypes for local caching.

    Uses the API if ``registry_url`` is configured, otherwise the static JSON.
    Does NOT call frappe.db.commit() -- callers are responsible for committing.
    """
    registry_url = _get_registry_url()
    if registry_url:
        listings = _fetch_from_api(registry_url, "get_catalog", {"page_size": 100})
    else:
        listings = _load_static_registry()

    for data in listings:
        app_name = data.get("app_name")
        if not app_name:
            continue
        if frappe.db.exists("App Listing", app_name):
            doc = frappe.get_doc("App Listing", app_name)
        else:
            doc = frappe.new_doc("App Listing")
            doc.app_name = app_name

        doc.title = data.get("title", app_name)
        doc.description = data.get("description", "")
        doc.category = data.get("category", "")
        doc.developer_name = data.get("developer_name", "")
        doc.developer_url = data.get("developer_url", "")
        doc.trust_tier = data.get("trust_tier", "Community")
        doc.latest_version = data.get("latest_version", "")
        doc.github_url = data.get("github_url", "")
        doc.license = data.get("license", "")
        doc.frappe_compat = json.dumps(data.get("frappe_compat", []))
        doc.rating = data.get("rating", 0)
        doc.install_count = data.get("install_count", 0)
        doc.safety_labels = json.dumps(data.get("safety_labels", {}))
        doc.save(ignore_permissions=True)


def download_app_archive(app_name, license_key):
    """Download a paid app archive from the registry.

    Args:
        app_name: The app to download
        license_key: A valid license key for this app

    Returns:
        dict with filename, content, hash — or None on failure
    """
    registry_url = _get_registry_url()
    if not registry_url:
        return None
    url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.download_app_archive"
    headers = _get_auth_headers()
    try:
        resp = requests.post(
            url,
            json={"app_name": app_name, "license_key": license_key},
            headers=headers,
            timeout=60,
        )
        if resp.status_code == 200:
            return resp.json().get("message", {})
    except Exception:
        pass
    return None

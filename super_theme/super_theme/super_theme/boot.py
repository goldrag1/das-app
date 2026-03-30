"""Super Theme boot session hook -- injects theme CSS into bootinfo.

The CSS is injected via bootinfo instead of app_include_css because
/files/ URLs have no cache-busting mechanism in Frappe. Since bootinfo
is fetched fresh on every page load (not HTTP-cached), the theme CSS
is always up-to-date after a theme switch.

The client-side theme_applicator.js reads bootinfo.super_theme_css
and injects it as a <style> tag in <head>.

Per-company override: if company_theme_overrides is configured and the
current user's default company matches an entry, that company's preset
is used instead of the global active_preset.
"""

import json
import frappe


def boot_session(bootinfo):
    """Inject Super Theme CSS into bootinfo for client-side application.

    Also injects company_theme_overrides map so client-side JS can
    swap themes when the user switches company context.
    """
    preset_key = _resolve_preset_for_user()
    if not preset_key:
        return

    css = _get_cached_css(preset_key)
    if css:
        bootinfo["super_theme_css"] = css
        bootinfo["super_theme_preset"] = preset_key

    # Send the overrides map to client so theme_applicator.js can handle
    # company switches without a full page reload.
    overrides = _get_company_overrides()
    if overrides:
        bootinfo["super_theme_company_overrides"] = overrides


def _resolve_preset_for_user():
    """Determine which preset to use for the current user.

    1. Check company_theme_overrides for user's default company
    2. Fall back to global active_preset
    """
    try:
        if not frappe.db.exists("DocType", "Super Theme Settings"):
            return None

        active_preset = frappe.db.get_single_value(
            "Super Theme Settings", "active_preset"
        )

        # Check per-company override
        overrides = _get_company_overrides()
        if overrides:
            user_company = frappe.defaults.get_user_default("Company")
            if user_company and user_company in overrides:
                override_preset = overrides[user_company]
                # Verify the preset exists
                if frappe.db.exists("Super Theme Preset", override_preset):
                    return override_preset

        return active_preset
    except Exception:
        return None


def _get_company_overrides():
    """Parse company_theme_overrides JSON from settings. Returns dict or None."""
    try:
        raw = frappe.db.get_single_value(
            "Super Theme Settings", "company_theme_overrides"
        )
        if not raw:
            return None
        overrides = json.loads(raw)
        if isinstance(overrides, dict) and overrides:
            return overrides
        return None
    except (json.JSONDecodeError, Exception):
        return None


def _get_cached_css(preset_key):
    """Get theme CSS from Redis cache, regenerating if needed.

    Cache key includes the preset_key so different presets are cached separately.
    """
    cache_key = f"super_theme_css:{preset_key}"
    css = frappe.cache.get_value(cache_key)

    if css is None:
        css = _regenerate_css(preset_key)
        if css:
            frappe.cache.set_value(cache_key, css)

    return css


def _regenerate_css(preset_key):
    """Regenerate CSS for a specific preset."""
    try:
        if not preset_key:
            return None

        if not frappe.db.exists("Super Theme Preset", preset_key):
            return None

        from super_theme.super_theme.theme_utils import generate_theme_css

        preset_doc = frappe.get_doc("Super Theme Preset", preset_key)
        settings_doc = frappe.get_single("Super Theme Settings")
        return generate_theme_css(preset_doc, settings_doc)
    except Exception:
        return None


@frappe.whitelist()
def get_theme_css_for_company(company):
    """Return theme CSS for a specific company (called client-side on company switch).

    This is a whitelisted API so theme_applicator.js can fetch CSS for a
    different company without a full page reload.
    """
    if not company:
        frappe.throw("Company is required")

    overrides = _get_company_overrides()
    preset_key = None

    if overrides and company in overrides:
        preset_key = overrides[company]
    else:
        # Fall back to global preset
        preset_key = frappe.db.get_single_value(
            "Super Theme Settings", "active_preset"
        )

    if not preset_key:
        return {"css": "", "preset_key": ""}

    css = _get_cached_css(preset_key)
    return {"css": css or "", "preset_key": preset_key}

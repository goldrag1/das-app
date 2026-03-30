"""Super Theme install/migrate hooks -- seed presets and generate CSS."""

import frappe


def after_install():
    """Run on first install -- seed presets and activate default."""
    seed_presets()
    activate_default_preset()
    generate_active_theme_css()


def after_migrate():
    """Run on every bench migrate -- upsert presets and regenerate CSS."""
    seed_presets()
    if not frappe.db.get_single_value("Super Theme Settings", "active_preset"):
        activate_default_preset()
    generate_active_theme_css()


def seed_presets():
    """Upsert all preset definitions from presets.py."""
    from super_theme.super_theme.presets import PRESETS

    for preset_data in PRESETS:
        key = preset_data["preset_key"]
        try:
            if frappe.db.exists("Super Theme Preset", key):
                doc = frappe.get_doc("Super Theme Preset", key)
                doc.update(preset_data)
                doc.save(ignore_permissions=True)
            else:
                doc = frappe.get_doc({"doctype": "Super Theme Preset", **preset_data})
                doc.insert(ignore_permissions=True)
        except Exception as e:
            frappe.log_error(f"Super Theme: Failed to seed preset {key}: {e}")

    frappe.db.commit()


def activate_default_preset():
    """Set 'default' as the active preset if none is set."""
    if frappe.db.exists("Super Theme Preset", "default"):
        settings = frappe.get_single("Super Theme Settings")
        settings.active_preset = "default"
        settings.save(ignore_permissions=True)
        frappe.db.commit()


def generate_active_theme_css():
    """Generate CSS file from the active preset."""
    try:
        settings = frappe.get_single("Super Theme Settings")
        if settings.active_preset:
            from super_theme.super_theme.theme_utils import generate_and_write_css

            generate_and_write_css(settings)
    except Exception as e:
        frappe.log_error(f"Super Theme: Failed to generate CSS on migrate: {e}")

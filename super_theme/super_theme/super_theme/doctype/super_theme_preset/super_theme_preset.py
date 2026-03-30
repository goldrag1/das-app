"""Super Theme Preset controller -- protects system and active presets."""

import frappe
from frappe.model.document import Document


class SuperThemePreset(Document):
    def before_delete(self):
        if self.is_system:
            frappe.throw("System presets cannot be deleted")

        active = frappe.db.get_single_value("Super Theme Settings", "active_preset")
        if self.name == active:
            frappe.throw(
                "Cannot delete the active preset. Switch to another preset first."
            )

    def on_update(self):
        """Regenerate CSS if this is the active preset."""
        active = frappe.db.get_single_value("Super Theme Settings", "active_preset")
        if self.name == active:
            from super_theme.super_theme.theme_utils import generate_and_write_css

            settings = frappe.get_single("Super Theme Settings")
            generate_and_write_css(settings)
            # Invalidate Redis CSS cache so boot_session serves fresh CSS
            frappe.cache.delete_value("super_theme_css")
            frappe.clear_cache()

import frappe
from nextstar_apps_store.nextstar_apps_store.registry_client import sync_registry_to_doctypes


def after_install():
    """Run after app installation — seed the registry and set defaults."""
    settings = frappe.get_single("App Store Settings")
    settings.bench_path = frappe.utils.get_bench_path()
    settings.save(ignore_permissions=True)
    sync_registry_to_doctypes()
    frappe.db.commit()


def after_uninstall():
    """Clean up on uninstall."""
    pass

import uuid

import frappe


def run_health_checks():
    """Hourly: check health for all installed apps."""
    from nextstar_apps_store.nextstar_apps_store.health_monitor import update_health_status

    installed = frappe.get_installed_apps()
    for app_name in installed:
        if app_name in ("frappe",):  # Skip core
            continue
        try:
            update_health_status(app_name)
        except Exception:
            frappe.log_error(title=f"Health check failed for {app_name}")


def report_health_to_registry():
    """Daily: report health data to registry (opt-in via enable_telemetry)."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import report_health, _get_registry_url

    settings = frappe.get_single("App Store Settings")
    if not getattr(settings, "enable_telemetry", 0):
        return

    registry_url = _get_registry_url()
    if not registry_url:
        return

    # Get or create instance UUID (only generated when telemetry is first enabled)
    instance_uuid = getattr(settings, "instance_uuid", None)
    if not instance_uuid:
        instance_uuid = str(uuid.uuid4())
        frappe.db.set_single_value("App Store Settings", "instance_uuid", instance_uuid)
        frappe.db.commit()

    frappe_version = frappe.utils.change_log.get_versions().get("frappe", {}).get("version", "unknown")

    health_statuses = frappe.get_all(
        "App Health Status",
        fields=["app_name", "error_count_24h", "scheduler_success_rate"],
    )

    for status in health_statuses:
        try:
            report_health(
                instance_uuid=instance_uuid,
                app_name=status["app_name"],
                error_count=status["error_count_24h"],
                scheduler_success_rate=status["scheduler_success_rate"],
                frappe_version=frappe_version,
            )
        except Exception:
            frappe.log_error(title=f"Health report failed for {status['app_name']}")

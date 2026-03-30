import frappe


def notify_install_complete(app_name, site, status="success", error=None):
    """Notify admin when an app install completes."""
    if status == "success":
        subject = f"App Installed: {app_name}"
        message = f"<p>{app_name} has been successfully installed on {site}.</p>"
    else:
        subject = f"App Install Failed: {app_name}"
        message = f"<p>Installation of {app_name} on {site} failed.</p><p>Error: {error}</p>"

    try:
        frappe.sendmail(
            recipients=[frappe.db.get_value("User", "Administrator", "email")],
            subject=subject,
            message=message,
            now=True,
        )
    except Exception:
        pass  # Email may not be configured

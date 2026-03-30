import frappe
from frappe.utils import now_datetime, add_days


def check_app_health(app_name):
    """Check error logs and scheduler health for an app in the last 24 hours."""
    yesterday = add_days(now_datetime(), -1)

    # Count errors from Error Log
    error_count = frappe.db.count("Error Log", {
        "creation": (">=", yesterday),
        "method": ("like", f"%{app_name}%"),
    })

    # Check scheduler job success rate
    total_jobs = frappe.db.count("Scheduled Job Log", {
        "creation": (">=", yesterday),
        "scheduled_job_type": ("like", f"%{app_name}%"),
    })
    failed_jobs = frappe.db.count("Scheduled Job Log", {
        "creation": (">=", yesterday),
        "scheduled_job_type": ("like", f"%{app_name}%"),
        "status": "Failed",
    })

    success_rate = 100.0
    if total_jobs > 0:
        success_rate = round(((total_jobs - failed_jobs) / total_jobs) * 100, 1)

    return error_count, success_rate


def classify_health(error_count, success_rate):
    """Classify health status based on thresholds."""
    if error_count > 50 or success_rate < 80:
        return "Red"
    elif error_count > 5 or success_rate < 95:
        return "Yellow"
    return "Green"


def update_health_status(app_name):
    """Update health status for an app. Send alert on status transition."""
    error_count, success_rate = check_app_health(app_name)
    new_status = classify_health(error_count, success_rate)

    if not frappe.db.exists("App Health Status", app_name):
        doc = frappe.get_doc({
            "doctype": "App Health Status",
            "app_name": app_name,
            "status": new_status,
            "error_count_24h": error_count,
            "scheduler_success_rate": success_rate,
            "last_checked": now_datetime(),
        })
        doc.insert(ignore_permissions=True)
    else:
        doc = frappe.get_doc("App Health Status", app_name)
        old_status = doc.status
        doc.status = new_status
        doc.error_count_24h = error_count
        doc.scheduler_success_rate = success_rate
        doc.last_checked = now_datetime()

        # Alert on status transition to worse
        if old_status == "Green" and new_status in ("Yellow", "Red"):
            _send_health_alert(app_name, new_status, error_count, success_rate)
            doc.alert_sent = 1
        elif new_status == "Red" and old_status != "Red":
            _send_health_alert(app_name, new_status, error_count, success_rate)
            doc.alert_sent = 1
        elif new_status == "Green":
            doc.alert_sent = 0

        doc.save(ignore_permissions=True)

    frappe.db.commit()


def _send_health_alert(app_name, status, error_count, success_rate):
    """Send persistent alert when app health degrades."""
    message = f"App '{app_name}' health is {status}: {error_count} errors, {success_rate}% scheduler success"

    # Persistent notification (shows in bell icon)
    frappe.get_doc({
        "doctype": "Notification Log",
        "for_user": "Administrator",
        "type": "Alert",
        "document_type": "App Health Status",
        "document_name": app_name,
        "subject": f"App Health Alert: {app_name} is {status}",
        "email_content": message,
    }).insert(ignore_permissions=True)

    # Also realtime for immediate visibility
    frappe.publish_realtime(
        "app_health_alert",
        {
            "app_name": app_name,
            "status": status,
            "error_count": error_count,
            "scheduler_success_rate": success_rate,
            "message": message,
        },
        user="Administrator",
    )

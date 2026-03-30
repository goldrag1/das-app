import frappe
import importlib


def run_postflight_checks(app_name):
    """Run post-install health checks to verify the app works."""
    checks = []

    # 1. Import test
    checks.append(check_import(app_name))

    # 2. DocType test
    checks.append(check_doctypes(app_name))

    # 3. Module test
    checks.append(check_modules(app_name))

    checks = [c for c in checks if c is not None]
    all_passed = all(c["status"] == "pass" for c in checks)

    return {
        "passed": all_passed,
        "checks": checks,
        "summary": "All health checks passed." if all_passed else "Some issues detected — see details.",
    }


def check_import(app_name):
    """Verify the app module can be imported."""
    try:
        importlib.import_module(app_name)
        return {
            "name": "App Import",
            "status": "pass",
            "message": "App module imports successfully",
            "fix": None,
        }
    except Exception as e:
        return {
            "name": "App Import",
            "status": "fail",
            "message": f"Import error: {str(e)[:200]}",
            "fix": "Run 'bench setup requirements --dev' then 'bench migrate'",
        }


def check_doctypes(app_name):
    """Verify app's DocTypes have database tables."""
    try:
        # Get app's DocTypes from modules
        app_modules = frappe.get_module_list(app_name)
        if not app_modules:
            return {
                "name": "DocTypes",
                "status": "pass",
                "message": "No modules to check",
                "fix": None,
            }

        # Check up to 5 DocTypes
        checked = 0
        failed = []
        for module in app_modules[:3]:
            doctypes = frappe.get_list("DocType", filters={"module": module}, pluck="name", limit=5)
            for dt in doctypes[:3]:
                checked += 1
                try:
                    frappe.get_meta(dt)
                except Exception:
                    failed.append(dt)

        if failed:
            return {
                "name": "DocTypes",
                "status": "fail",
                "message": f"{len(failed)} DocType(s) have issues: {', '.join(failed[:3])}",
                "fix": "Run 'bench --site {site} migrate' to create missing tables",
            }

        return {
            "name": "DocTypes",
            "status": "pass",
            "message": f"Checked {checked} DocTypes — all OK",
            "fix": None,
        }
    except Exception as e:
        return {
            "name": "DocTypes",
            "status": "fail",
            "message": f"Error checking DocTypes: {str(e)[:200]}",
            "fix": "Run 'bench --site {site} migrate'",
        }


def check_modules(app_name):
    """Verify app's modules are registered."""
    try:
        modules = frappe.get_module_list(app_name)
        if modules:
            return {
                "name": "Modules",
                "status": "pass",
                "message": f"{len(modules)} module(s) registered",
                "fix": None,
            }
        return {
            "name": "Modules",
            "status": "warn",
            "message": "No modules found for this app",
            "fix": "This may be normal for utility apps. Check if the app works.",
        }
    except Exception as e:
        return {
            "name": "Modules",
            "status": "fail",
            "message": f"Error: {str(e)[:200]}",
            "fix": "Run 'bench --site {site} migrate'",
        }

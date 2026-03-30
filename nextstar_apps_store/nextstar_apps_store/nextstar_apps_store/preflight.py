import frappe
import os


def run_preflight_checks(app_name=None, app_url=None):
    """Run pre-flight checks using registry compatibility data."""
    checks = []

    # Get compatibility data from registry
    compat = _get_registry_compat(app_name)

    # 1. Frappe version compatibility (REAL check using registry data)
    checks.append(check_frappe_version(compat))

    # 2. Required app dependencies (from registry, not hardcoded)
    checks.append(check_required_apps(app_name, compat))

    # 3. Disk space
    checks.append(check_disk_space())

    # 4. Already installed
    if app_name:
        check = check_not_already_installed(app_name)
        if check:
            checks.append(check)

    checks = [c for c in checks if c is not None]

    critical_failures = [c for c in checks if c["status"] == "fail" and c["severity"] == "critical"]
    warnings = [c for c in checks if c["status"] == "warn"]
    passed = len(critical_failures) == 0

    total = len(checks)
    passed_count = sum(1 for c in checks if c["status"] == "pass")

    if passed:
        summary = (
            f"All {passed_count} checks passed. Ready to install."
            if not warnings
            else f"Passed with {len(warnings)} warning(s). Safe to install."
        )
    else:
        summary = f"{len(critical_failures)} critical issue(s) found. Installation blocked."

    return {
        "passed": passed,
        "checks": checks,
        "summary": summary,
        "critical_count": len(critical_failures),
        "warning_count": len(warnings),
        "passed_count": passed_count,
        "total_count": total,
    }


def _get_registry_compat(app_name):
    """Fetch compatibility data from registry."""
    if not app_name:
        return {}
    try:
        from nextstar_apps_store.nextstar_apps_store.registry_client import _get_registry_url, _fetch_from_api

        registry_url = _get_registry_url()
        if registry_url:
            result = _fetch_from_api(registry_url, "get_app_compatibility", {"app_name": app_name})
            return result if isinstance(result, dict) else {}
    except Exception:
        pass
    return {}


def check_frappe_version(compat):
    """Check Frappe version against registry compatibility range."""
    try:
        current = frappe.__version__
        current_parts = [int(x) for x in current.split(".")[:2]]

        min_ver = compat.get("min_frappe_version")
        max_ver = compat.get("max_frappe_version")

        if not min_ver and not max_ver:
            return {
                "name": "Frappe Version",
                "status": "pass",
                "severity": "critical",
                "message": f"Frappe v{current} (no version requirements specified)",
                "detail": "Registry has no version constraints for this app.",
            }

        # Parse and compare
        if min_ver:
            min_parts = [int(x) for x in min_ver.split(".")[:2]]
            if current_parts < min_parts:
                return {
                    "name": "Frappe Version",
                    "status": "fail",
                    "severity": "critical",
                    "message": f"Frappe v{current} is too old — requires v{min_ver}+",
                    "detail": f"This app requires Frappe {min_ver} or newer. Upgrade your Frappe installation.",
                }

        if max_ver:
            max_parts = [int(x) for x in max_ver.split(".")[:2]]
            if current_parts > max_parts:
                return {
                    "name": "Frappe Version",
                    "status": "fail",
                    "severity": "critical",
                    "message": f"Frappe v{current} is too new — max supported is v{max_ver}",
                    "detail": f"This app supports up to Frappe {max_ver}. Check for an updated version of the app.",
                }

        return {
            "name": "Frappe Version",
            "status": "pass",
            "severity": "critical",
            "message": f"Frappe v{current} — compatible (requires {min_ver or '?'} to {max_ver or '?'})",
            "detail": "",
        }
    except Exception as e:
        return {
            "name": "Frappe Version",
            "status": "warn",
            "severity": "warning",
            "message": f"Could not verify version: {str(e)[:100]}",
            "detail": "",
        }


def check_required_apps(app_name, compat):
    """Check required app dependencies from registry data."""
    try:
        installed = frappe.get_installed_apps()
        required = compat.get("required_apps") or []

        if isinstance(required, str):
            import json

            try:
                required = json.loads(required)
            except Exception:
                required = []

        if not required:
            # Fallback: check hooks.py on the bench
            required = _get_local_dependencies(app_name)

        if required:
            missing = [dep for dep in required if dep not in installed]
            if missing:
                return {
                    "name": "Required Apps",
                    "status": "fail",
                    "severity": "critical",
                    "message": f"Missing: {', '.join(missing)}",
                    "detail": f"Install {', '.join(missing)} first from the App Store.",
                }

        return {
            "name": "Required Apps",
            "status": "pass",
            "severity": "critical",
            "message": "All dependencies satisfied" + (f" ({', '.join(required)})" if required else ""),
            "detail": "",
        }
    except Exception as e:
        return {
            "name": "Required Apps",
            "status": "warn",
            "severity": "warning",
            "message": f"Could not check: {str(e)[:100]}",
            "detail": "",
        }


def _get_local_dependencies(app_name):
    """Fallback: read required_apps from hooks.py if app is on the bench."""
    if not app_name:
        return []
    try:
        bench_path = frappe.utils.get_bench_path()
        hooks_path = os.path.join(bench_path, "apps", app_name, app_name, "hooks.py")
        if os.path.exists(hooks_path):
            import ast

            with open(hooks_path) as f:
                content = f.read()
            # Look for required_apps = [...]
            for line in content.split("\n"):
                if line.strip().startswith("required_apps"):
                    # Parse the value
                    _, _, value = line.partition("=")
                    value = value.strip()
                    try:
                        return ast.literal_eval(value)
                    except Exception:
                        pass
    except Exception:
        pass
    return []


def check_disk_space():
    """Check available disk space."""
    try:
        import shutil

        bench_path = frappe.utils.get_bench_path()
        usage = shutil.disk_usage(bench_path)
        free_gb = usage.free / (1024**3)
        used_pct = (usage.used / usage.total) * 100

        if free_gb < 0.5:
            return {
                "name": "Disk Space",
                "status": "fail",
                "severity": "critical",
                "message": f"Only {free_gb:.1f} GB free — need at least 500 MB",
                "detail": "Free up disk space before installing.",
            }
        elif free_gb < 2:
            return {
                "name": "Disk Space",
                "status": "warn",
                "severity": "warning",
                "message": f"{free_gb:.1f} GB free — low but sufficient",
                "detail": f"Used: {used_pct:.0f}%. Consider freeing space.",
            }
        return {
            "name": "Disk Space",
            "status": "pass",
            "severity": "info",
            "message": f"{free_gb:.1f} GB free",
            "detail": "",
        }
    except Exception as e:
        return {
            "name": "Disk Space",
            "status": "warn",
            "severity": "warning",
            "message": f"Could not check: {str(e)[:100]}",
            "detail": "",
        }


def check_not_already_installed(app_name):
    """Check if app is already installed."""
    if app_name in frappe.get_installed_apps():
        return {
            "name": "Already Installed",
            "status": "warn",
            "severity": "warning",
            "message": f"{app_name} is already installed",
            "detail": "Use 'bench migrate' to update instead of reinstalling.",
        }
    return {
        "name": "Not Installed",
        "status": "pass",
        "severity": "info",
        "message": "Ready for fresh install",
        "detail": "",
    }

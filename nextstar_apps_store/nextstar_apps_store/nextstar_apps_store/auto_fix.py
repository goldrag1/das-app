"""Auto-fix common Frappe app installation errors.

Detects known error patterns and applies fixes automatically or via one-click.
"""

import frappe
import subprocess
import os


# Known error patterns and their fixes
ERROR_PATTERNS = [
    {
        "pattern": "not in apps.txt",
        "name": "App not registered",
        "description": "The app was downloaded but not added to the bench's app registry.",
        "fix_fn": "fix_apps_txt",
        "auto": True,
    },
    {
        "pattern": "No module named",
        "name": "Missing Python module",
        "description": "A required Python package is not installed.",
        "fix_fn": "fix_pip_requirements",
        "auto": True,
    },
    {
        "pattern": "Table.*doesn't exist",
        "name": "Missing database tables",
        "description": "Database tables for this app haven't been created yet.",
        "fix_fn": "fix_migrate",
        "auto": True,
    },
    {
        "pattern": "Could not find app",
        "name": "Missing dependency app",
        "description": "This app requires another app that isn't installed on the bench.",
        "fix_fn": "fix_get_dependency",
        "auto": False,
    },
]


def detect_and_fix(app_name, error_text, terminal_output=""):
    """Detect known error patterns and attempt auto-fix.

    Returns:
        {
            "detected": str — name of the detected error pattern,
            "description": str,
            "fix_applied": bool,
            "fix_result": str — what happened,
            "needs_retry": bool — should the install be retried,
        }
    """
    combined_text = f"{error_text}\n{terminal_output}"

    for pattern in ERROR_PATTERNS:
        if pattern["pattern"].lower() in combined_text.lower():
            fix_fn = globals().get(pattern["fix_fn"])
            if fix_fn and pattern["auto"]:
                try:
                    result = fix_fn(app_name, combined_text)
                    return {
                        "detected": pattern["name"],
                        "description": pattern["description"],
                        "fix_applied": True,
                        "fix_result": result,
                        "needs_retry": True,
                    }
                except Exception as e:
                    return {
                        "detected": pattern["name"],
                        "description": pattern["description"],
                        "fix_applied": False,
                        "fix_result": f"Auto-fix failed: {str(e)[:200]}",
                        "needs_retry": False,
                    }
            else:
                return {
                    "detected": pattern["name"],
                    "description": pattern["description"],
                    "fix_applied": False,
                    "fix_result": "Manual fix required.",
                    "needs_retry": False,
                }

    return {
        "detected": None,
        "description": "",
        "fix_applied": False,
        "fix_result": "",
        "needs_retry": False,
    }


def fix_apps_txt(app_name, error_text):
    """Fix: add app to apps.txt if missing."""
    bench_path = frappe.utils.get_bench_path()
    apps_txt = os.path.join(bench_path, "sites", "apps.txt")

    with open(apps_txt) as f:
        apps = [line.strip() for line in f.readlines() if line.strip()]

    if app_name not in apps:
        apps.append(app_name)
        with open(apps_txt, "w") as f:
            f.write("\n".join(apps) + "\n")
        return f"Added '{app_name}' to apps.txt"

    return f"'{app_name}' already in apps.txt — error may have another cause"


def fix_pip_requirements(app_name, error_text):
    """Fix: install pip requirements for the app."""
    bench_path = frappe.utils.get_bench_path()
    app_path = os.path.join(bench_path, "apps", app_name)

    if not os.path.exists(app_path):
        return f"App directory not found at {app_path}"

    # Install the app's Python requirements
    env_pip = os.path.join(bench_path, "env", "bin", "pip")
    result = subprocess.run(
        [env_pip, "install", "-e", app_path],
        capture_output=True, text=True, timeout=120,
        cwd=bench_path,
    )

    if result.returncode == 0:
        return "Python dependencies installed successfully"
    else:
        return f"pip install failed: {result.stderr[:300]}"


def fix_migrate(app_name, error_text):
    """Fix: run bench migrate to create missing tables."""
    bench_path = frappe.utils.get_bench_path()
    site = frappe.local.site
    bench_cmd = os.path.join(bench_path, "env", "bin", "bench")

    result = subprocess.run(
        [bench_cmd, "--site", site, "migrate"],
        capture_output=True, text=True, timeout=300,
        cwd=bench_path,
    )

    if result.returncode == 0:
        return "Database migration completed successfully"
    else:
        return f"Migration failed: {result.stderr[:300]}"


def fix_get_dependency(app_name, error_text):
    """Fix: identify and suggest the missing dependency app."""
    # Extract the missing app name from the error
    import re
    match = re.search(r"Could not find app ['\"]?(\w+)['\"]?", error_text)
    if match:
        missing_app = match.group(1)
        return f"Missing app: '{missing_app}'. Install it first from the App Store or via 'bench get-app {missing_app}'"
    return "Could not identify the missing dependency."

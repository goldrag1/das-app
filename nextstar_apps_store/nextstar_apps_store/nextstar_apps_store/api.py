import json
import os

import frappe


def _get_app_version(app_name):
    """Get installed app version safely."""
    try:
        return frappe.get_attr(f"{app_name}.__version__")
    except Exception:
        return "unknown"


def _has_active_workers():
    """Check if background workers are running by inspecting Redis."""
    try:
        import redis as redis_lib
        redis_url = frappe.conf.get("redis_queue") or "redis://localhost:11003"
        r = redis_lib.from_url(redis_url)
        # Check for any registered workers
        bench_name = frappe.utils.get_bench_path().replace("/", "-").strip("-")
        worker_keys = r.keys(f"rq:workers:{bench_name}:*") or r.keys(f"rq:workers:*")
        if not worker_keys:
            return False
        # Check if at least one worker has a heartbeat in the last 60 seconds
        import time
        for key in worker_keys:
            last_heartbeat = r.hget(key, "last_heartbeat")
            if last_heartbeat:
                try:
                    hb_time = float(last_heartbeat)
                    if time.time() - hb_time < 60:
                        return True
                except (ValueError, TypeError):
                    pass
        return False
    except Exception:
        return False

from nextstar_apps_store.nextstar_apps_store.bench_manager import (
    validate_github_url,
    install_app as bench_install,
    uninstall_app as bench_uninstall,
    is_app_installed,
    get_frappe_version,
    BenchCommandError,
    InvalidURLError,
    _run_bench_streaming,
)
from nextstar_apps_store.nextstar_apps_store.registry_client import (
    get_bundles as fetch_bundles,
    get_listings,
    get_listing,
    get_categories,
)
from nextstar_apps_store.nextstar_apps_store.safety_scanner import scan_app  # noqa: F401 — kept for local fallback


@frappe.whitelist()
def run_preflight(app_name=None, app_url=None):
    """Run pre-flight checks before installing an app."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.preflight import run_preflight_checks
    return run_preflight_checks(app_name=app_name, app_url=app_url)


@frappe.whitelist()
def run_postflight(app_name):
    """Run post-install health checks."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.postflight import run_postflight_checks
    return run_postflight_checks(app_name)


@frappe.whitelist()
def get_catalog(trust_tier=None, category=None, search=None):
    """Get the app catalog for the App Store UI."""
    listings = get_listings(trust_tier=trust_tier, category=category, search=search)

    # Mark which apps are already installed
    installed_apps = frappe.get_installed_apps()
    catalog_app_names = {app["app_name"] for app in listings}
    for app in listings:
        app["is_installed"] = app["app_name"] in installed_apps

    # Discover all apps on the bench (in the apps directory)
    bench_path = frappe.utils.get_bench_path()
    bench_app_dirs = set()
    apps_dir = os.path.join(bench_path, "apps")
    if os.path.isdir(apps_dir):
        for entry in os.listdir(apps_dir):
            if os.path.isdir(os.path.join(apps_dir, entry)) and not entry.startswith("."):
                bench_app_dirs.add(entry)

    # Add local apps (installed or bench-only) that aren't in the catalog
    local_app_names = bench_app_dirs | set(installed_apps)
    for app_name in local_app_names:
        if app_name in catalog_app_names or app_name in ("frappe",):
            continue

        app_title = app_name.replace("_", " ").title()
        publisher = ""
        app_email = ""
        app_desc = ""
        app_license = ""

        # Read real publisher/description from hooks
        try:
            app_hooks = frappe.get_hooks(app_name=app_name)
            app_title = (app_hooks.get("app_title") or [app_title])[0]
            app_desc = (app_hooks.get("app_description") or [""])[0]
            publisher = (app_hooks.get("app_publisher") or [""])[0]
            app_email = (app_hooks.get("app_email") or [""])[0]
            app_license = (app_hooks.get("app_license") or [""])[0]
        except Exception:
            pass

        is_installed = app_name in installed_apps
        on_bench = app_name in bench_app_dirs

        listings.append({
            "app_name": app_name,
            "title": app_title,
            "description": app_desc,
            "category": "Local",
            "developer_name": publisher or app_name.replace("_", " ").title(),
            "developer_email": app_email,
            "trust_tier": "Local",
            "latest_version": _get_app_version(app_name) if is_installed else "",
            "github_url": "",
            "license": app_license,
            "frappe_compat": [],
            "rating": 0,
            "install_count": 0,
            "safety_labels": {},
            "is_installed": is_installed,
            "on_bench": on_bench,
            "pricing_type": "Free",
            "price": 0,
            "source": "local",
        })

    return listings


@frappe.whitelist()
def get_app_detail(app_name):
    """Get detailed info for a single app."""
    listing = get_listing(app_name)
    if not listing:
        frappe.throw(f"App '{app_name}' not found", frappe.DoesNotExistError)

    listing["is_installed"] = is_app_installed(app_name)
    listing["frappe_version"] = get_frappe_version()

    return listing


@frappe.whitelist()
def get_app_categories():
    """Get available categories."""
    return get_categories()


@frappe.whitelist()
def get_bundles():
    """Get available app bundles from the registry."""
    bundles = fetch_bundles()

    # Mark which apps in each bundle are already installed
    installed_apps = frappe.get_installed_apps()
    for bundle in bundles:
        for app in bundle.get("apps", []):
            app["is_installed"] = app.get("app", "") in installed_apps
        bundle["all_installed"] = all(a.get("is_installed") for a in bundle.get("apps", []))
        bundle["installed_count"] = sum(1 for a in bundle.get("apps", []) if a.get("is_installed"))

    return bundles


@frappe.whitelist()
def get_bundle_install_plan(bundle_name):
    """Get which apps from a bundle still need to be installed."""
    frappe.only_for("System Manager")

    bundles = fetch_bundles()
    bundle = next((b for b in bundles if b.get("bundle_name") == bundle_name), None)
    if not bundle:
        frappe.throw(f"Bundle '{bundle_name}' not found")

    installed_apps = frappe.get_installed_apps()
    apps = sorted(bundle.get("apps", []), key=lambda a: a.get("install_order", 0))

    result = []
    for app_info in apps:
        result.append({
            "app": app_info.get("app"),
            "title": app_info.get("title", app_info.get("app")),
            "github_url": app_info.get("github_url", ""),
            "is_installed": app_info.get("app", "") in installed_apps,
            "required": app_info.get("required", 1),
        })

    return result


@frappe.whitelist()
def check_install_status(app_name):
    """Check if an app is installed. Used for polling after install."""
    if is_app_installed(app_name):
        # Get terminal output from the most recent install log
        log = frappe.get_all(
            "App Install Log",
            filters={"app_name": app_name, "operation": "Install"},
            fields=["name", "terminal_output"],
            order_by="creation desc",
            limit=1,
        )
        terminal = log[0].get("terminal_output", "") if log else ""
        return {"status": "installed", "app_name": app_name, "terminal_output": terminal,
                "log_name": log[0]["name"] if log else ""}

    # Check App Install Log for in-progress or failed installs
    log = frappe.get_all(
        "App Install Log",
        filters={"app_name": app_name, "operation": "Install"},
        fields=["name", "status", "error_message", "terminal_output"],
        order_by="creation desc",
        limit=1,
    )
    if log:
        return {
            "status": log[0]["status"].lower(),
            "app_name": app_name,
            "error": log[0].get("error_message", ""),
            "terminal_output": log[0].get("terminal_output", ""),
            "log_name": log[0]["name"],
        }

    return {"status": "not_installed", "app_name": app_name}


@frappe.whitelist()
def auto_fix_install(app_name, log_name=None):
    """Detect and auto-fix common installation errors."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.auto_fix import detect_and_fix

    error_text = ""
    terminal_output = ""
    if log_name and frappe.db.exists("App Install Log", log_name):
        log = frappe.get_doc("App Install Log", log_name)
        error_text = log.error_message or ""
        terminal_output = getattr(log, "terminal_output", "") or ""

    result = detect_and_fix(app_name, error_text, terminal_output)

    # If fix was applied and needs retry, re-run the install
    if result.get("fix_applied") and result.get("needs_retry"):
        try:
            # Clear old terminal output and add fix summary before retry
            if log_name and frappe.db.exists("App Install Log", log_name):
                log = frappe.get_doc("App Install Log", log_name)
                log.terminal_output = (
                    f"--- Auto-Fix Applied: {result.get('detected', 'unknown')} ---\n"
                    f"{result.get('fix_result', '')}\n"
                    f"--- Retrying installation ---\n"
                )
                log.status = "Queued"
                log.error_message = ""
                log.save(ignore_permissions=True)
                frappe.db.commit()

            site = frappe.local.site
            _execute_install("", app_name, site, None, log_name)
            result["retry_status"] = "success"
        except Exception as e:
            result["retry_status"] = f"Retry failed: {str(e)[:200]}"

    return result


@frappe.whitelist()
def report_install_error(app_name, log_name=None):
    """Report an install error to the app developer via registry."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.registry_client import _get_registry_url

    # Get error details from install log
    error_message = ""
    terminal_output = ""
    if log_name and frappe.db.exists("App Install Log", log_name):
        log = frappe.get_doc("App Install Log", log_name)
        error_message = log.error_message or ""
        terminal_output = getattr(log, "terminal_output", "") or ""

    registry_url = _get_registry_url()
    if not registry_url:
        frappe.throw("Registry not configured — cannot report error")

    import requests
    try:
        resp = requests.post(
            f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.report_install_error",
            json={
                "app_name": app_name,
                "error_message": error_message[:2000],
                "terminal_output": terminal_output[-5000:] if terminal_output else "",
                "frappe_version": frappe.__version__,
            },
            timeout=15,
        )
        if resp.status_code == 200:
            result = resp.json().get("message", {})
            return {"status": "reported", "developer_notified": result.get("developer_notified", False)}
        frappe.throw(f"Registry returned error: {resp.text[:200]}")
    except requests.RequestException as e:
        frappe.throw(f"Could not send error report: {str(e)[:200]}")


@frappe.whitelist()
def scan_community_app(app_url):
    """Scanning happens at publish time on the registry, not at install time."""
    frappe.only_for("System Manager")
    validate_github_url(app_url)
    return {
        "scan_type": "not_applicable",
        "findings": [],
        "summary": "Apps are scanned when developers publish them. Install to proceed.",
        "has_critical": False,
        "finding_count": 0,
    }


@frappe.whitelist()
def install_from_url(app_url, branch=None):
    """Install an app from a GitHub URL via background job.

    Creates an App Install Log entry and enqueues the install job.
    """
    frappe.only_for("System Manager")
    validate_github_url(app_url)

    app_name = app_url.rstrip("/").removesuffix(".git").split("/")[-1].replace("-", "_")
    site = frappe.local.site

    if is_app_installed(app_name):
        frappe.throw(f"App '{app_name}' is already installed on {site}")

    # Create install log
    log = frappe.get_doc({
        "doctype": "App Install Log",
        "app_name": app_name,
        "site": site,
        "operation": "Install",
        "status": "Queued",
        "source_url": app_url,
        "started_at": frappe.utils.now_datetime(),
    })
    log.insert(ignore_permissions=True)
    frappe.db.commit()

    # Try background job first; fall back to synchronous if no workers
    if _has_active_workers():
        frappe.enqueue(
            _execute_install,
            queue="long",
            timeout=1200,
            app_url=app_url,
            app_name=app_name,
            site=site,
            branch=branch,
            log_name=log.name,
        )
        return {"status": "queued", "app_name": app_name, "log": log.name}
    else:
        # No workers — run synchronously
        _execute_install(app_url, app_name, site, branch, log.name)
        return {"status": "complete", "app_name": app_name, "log": log.name}


def _execute_install(app_url, app_name, site, branch, log_name):
    """Background job: execute the actual install process with terminal output streaming."""
    log = frappe.get_doc("App Install Log", log_name)
    terminal_lines = []

    def append_output(line):
        """Append a line to terminal output, save to log, and broadcast via realtime."""
        terminal_lines.append(line)
        try:
            log.reload()
            # Keep last 500 lines to avoid unbounded growth
            log.terminal_output = "\n".join(terminal_lines[-500:])
            log.save(ignore_permissions=True)
            frappe.db.commit()
        except Exception:
            pass
        frappe.publish_realtime(
            "install_terminal_output",
            {"app_name": app_name, "line": line, "log_name": log_name},
            user=frappe.session.user,
        )

    try:
        # Step 1: Downloading — skip if app already exists on the bench
        import os
        bench_path = frappe.utils.get_bench_path()
        app_exists_on_bench = os.path.exists(os.path.join(bench_path, "apps", app_name))

        if app_exists_on_bench:
            append_output(f"App '{app_name}' already exists on bench — skipping download.")
            append_output("Proceeding directly to install...")
        else:
            get_args = ["get-app", app_url]
            if branch:
                get_args.extend(["--branch", branch])
            append_output(f"$ bench {' '.join(get_args)}")

            log.status = "Downloading"
            log.save(ignore_permissions=True)
            frappe.db.commit()
            frappe.publish_realtime(
                "app_install_progress",
                {"app_name": app_name, "status": "downloading", "progress": 20},
                user=frappe.session.user,
            )

            _run_bench_streaming(get_args, on_output=append_output, timeout=300)

        # Step 2: Installing
        install_args = ["--site", site, "install-app", app_name]
        append_output(f"\n$ bench {' '.join(install_args)}")

        log.reload()
        log.status = "Installing"
        log.save(ignore_permissions=True)
        frappe.db.commit()
        frappe.publish_realtime(
            "app_install_progress",
            {"app_name": app_name, "status": "installing", "progress": 50},
            user=frappe.session.user,
        )

        try:
            _run_bench_streaming(install_args, on_output=append_output, timeout=300)
        except Exception as install_err:
            error_str = str(install_err)
            combined_output = "\n".join(terminal_lines)

            # Auto-fix: "not in apps.txt"
            if "not in apps.txt" in combined_output or "not in apps.txt" in error_str:
                append_output("\n--- Auto-fixing: adding app to apps.txt ---")
                import os as _os
                bench_path = frappe.utils.get_bench_path()
                apps_txt = _os.path.join(bench_path, "sites", "apps.txt")
                with open(apps_txt) as f:
                    apps_list = [l.strip() for l in f.readlines() if l.strip()]
                if app_name not in apps_list:
                    apps_list.append(app_name)
                    with open(apps_txt, "w") as f:
                        f.write("\n".join(apps_list) + "\n")
                    append_output(f"Added '{app_name}' to apps.txt")

                # Clear Frappe error messages from the failed attempt
                frappe.message_log = []
                frappe.local.message_log = []

                # Retry install
                append_output(f"\n--- Retrying: bench {' '.join(install_args)} ---")
                _run_bench_streaming(install_args, on_output=append_output, timeout=300)

            # Auto-fix: "No module named" — install pip requirements
            elif "No module named" in combined_output or "No module named" in error_str:
                append_output("\n--- Auto-fixing: installing Python requirements ---")
                import os as _os
                bench_path = frappe.utils.get_bench_path()
                app_path = _os.path.join(bench_path, "apps", app_name)
                env_pip = _os.path.join(bench_path, "env", "bin", "pip")
                if _os.path.exists(app_path):
                    import subprocess
                    subprocess.run([env_pip, "install", "-e", app_path],
                                   capture_output=True, timeout=120, cwd=bench_path)
                    append_output("Python dependencies installed")

                # Clear Frappe error messages from the failed attempt
                frappe.message_log = []
                frappe.local.message_log = []

                # Retry install
                append_output(f"\n--- Retrying: bench {' '.join(install_args)} ---")
                _run_bench_streaming(install_args, on_output=append_output, timeout=300)
            else:
                raise  # Re-raise if we can't auto-fix

        # Step 3: Complete
        append_output("\n--- Installation complete ---")

        log.reload()
        log.status = "Complete"
        log.completed_at = frappe.utils.now_datetime()
        log.terminal_output = "\n".join(terminal_lines[-500:])
        log.save(ignore_permissions=True)
        frappe.db.commit()

        frappe.publish_realtime(
            "app_install_progress",
            {"app_name": app_name, "status": "complete", "progress": 100},
            user=frappe.session.user,
        )

        # Get real installed version
        installed_version = _get_app_version(app_name)

        # Create Installed App Record
        if not frappe.db.exists("Installed App Record", {"app_name": app_name, "site": site}):
            frappe.get_doc({
                "doctype": "Installed App Record",
                "app_name": app_name,
                "site": site,
                "installed_version": installed_version,
                "source": "GitHub URL",
                "source_url": app_url,
            }).insert(ignore_permissions=True)
            frappe.db.commit()

        # Report install to registry
        try:
            import requests

            from nextstar_apps_store.nextstar_apps_store.registry_client import _get_registry_url
            registry_url = _get_registry_url()
            if registry_url:
                requests.post(
                    f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.report_install",
                    json={"app_name": app_name},
                    timeout=5,
                )
        except Exception:
            pass  # Non-critical — don't fail the install

        # Notify admin
        from nextstar_apps_store.nextstar_apps_store.notifications import notify_install_complete
        notify_install_complete(app_name, site, status="success")

    except Exception as e:
        error_text = str(e)[:2000]
        append_output(f"\n--- ERROR: {error_text[:500]} ---")

        log.reload()
        log.status = "Failed"
        log.error_message = error_text
        log.terminal_output = "\n".join(terminal_lines[-500:])
        log.completed_at = frappe.utils.now_datetime()
        log.save(ignore_permissions=True)
        frappe.db.commit()

        frappe.publish_realtime(
            "app_install_progress",
            {"app_name": app_name, "status": "failed", "error": str(e)[:500]},
            user=frappe.session.user,
        )
        frappe.logger().error(f"App install failed for {app_name}: {e}")

        # Auto-report error to developer if enabled
        try:
            settings = frappe.get_single("App Store Settings")
            if getattr(settings, "auto_report_errors", 0):
                import requests

                from nextstar_apps_store.nextstar_apps_store.registry_client import _get_registry_url
                registry_url = _get_registry_url()
                if registry_url:
                    requests.post(
                        f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.report_install_error",
                        json={
                            "app_name": app_name,
                            "error_message": error_text,
                            "terminal_output": "\n".join(terminal_lines[-100:]),
                            "frappe_version": frappe.__version__,
                        },
                        timeout=10,
                    )
        except Exception:
            pass  # Non-critical

        # Notify admin of failure
        try:
            from nextstar_apps_store.nextstar_apps_store.notifications import notify_install_complete
            notify_install_complete(app_name, site, status="failed", error=str(e)[:500])
        except Exception:
            pass


@frappe.whitelist()
def get_health_statuses():
    """Get health status for all installed apps."""
    return frappe.get_all("App Health Status",
        fields=["app_name", "status", "error_count_24h", "scheduler_success_rate", "last_checked"])


@frappe.whitelist()
def submit_review(app_name, rating, title, body=None):
    """Submit a review to the registry with nonce-based verification."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.registry_client import _get_registry_url, _get_auth_headers

    registry_url = _get_registry_url()
    if not registry_url:
        frappe.throw("Registry not configured")

    headers = _get_auth_headers()

    import requests

    # Step 1: Get a nonce from the registry
    settings = frappe.get_single("App Store Settings")
    instance_uuid = getattr(settings, "instance_uuid", "") or frappe.local.site
    nonce_url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.get_review_nonce"
    nonce_resp = requests.post(nonce_url, json={
        "app_name": app_name, "instance_uuid": instance_uuid,
    }, headers=headers, timeout=10)
    if nonce_resp.status_code != 200:
        frappe.throw(f"Failed to get review nonce: {nonce_resp.text[:200]}")
    nonce = nonce_resp.json().get("message", {}).get("nonce")

    # Step 2: Submit the review with the nonce
    url = f"{registry_url}/api/method/nextstar_registry.nextstar_registry.api.submit_review"
    resp = requests.post(url, json={
        "app_name": app_name, "rating": int(rating), "title": title,
        "body": body or "", "nonce": nonce,
    }, headers=headers, timeout=10)
    if resp.status_code == 200:
        return resp.json().get("message", {})
    frappe.throw(f"Failed to submit review: {resp.text[:200]}")


@frappe.whitelist()
def get_app_reviews(app_name):
    """Get reviews for an app from the registry."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_reviews
    return get_reviews(app_name)


@frappe.whitelist()
def get_app_updates():
    """Check for available updates by comparing installed versions against registry."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_versions

    installed_apps = frappe.get_installed_apps()
    updates = []

    for app_name in installed_apps:
        if app_name in ("frappe", "nextstar_apps_store"):
            continue

        # Get actual installed version
        current_version = _get_app_version(app_name)
        if current_version == "unknown":
            continue

        # Get latest version from registry
        versions = get_versions(app_name)
        if versions and isinstance(versions, list) and len(versions) > 0:
            latest = versions[0]
            latest_version = latest.get("version", "")
            if latest_version and latest_version != current_version:
                updates.append({
                    "app_name": app_name,
                    "current_version": current_version,
                    "new_version": latest_version,
                    "release_notes": latest.get("release_notes", ""),
                    "release_date": latest.get("release_date", ""),
                })

    return updates


@frappe.whitelist()
def get_app_recommendations():
    """Get recommendations based on installed apps."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_recommendations
    installed = frappe.get_installed_apps()
    return get_recommendations(installed)


@frappe.whitelist()
def get_featured_apps():
    """Get featured apps from registry."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_featured
    return get_featured()


@frappe.whitelist()
def get_changelog_feed():
    """Get recent version updates from registry."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_recent_updates
    return get_recent_updates()


@frappe.whitelist()
def buy_app(app_name):
    """Get Stripe Checkout URL for purchasing an app."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.registry_client import create_checkout

    site_url = frappe.utils.get_url()
    success_url = f"{site_url}/app/app-store?purchased={app_name}"
    cancel_url = f"{site_url}/app/app-store"
    buyer_email = frappe.session.user

    result = create_checkout(app_name, buyer_email, success_url, cancel_url)
    return result


@frappe.whitelist()
def activate_license(app_name, license_key):
    """Activate a license key for an app."""
    frappe.only_for("System Manager")
    from nextstar_apps_store.nextstar_apps_store.registry_client import validate_license

    # Get or create instance UUID
    settings = frappe.get_single("App Store Settings")
    instance_uuid = getattr(settings, "instance_uuid", None) or ""
    if not instance_uuid:
        import uuid
        instance_uuid = str(uuid.uuid4())
        frappe.db.set_single_value("App Store Settings", "instance_uuid", instance_uuid)

    result = validate_license(license_key, instance_uuid)

    if result.get("valid"):
        # Store locally
        if frappe.db.exists("App License Local", app_name):
            doc = frappe.get_doc("App License Local", app_name)
        else:
            doc = frappe.new_doc("App License Local")
            doc.app_name = app_name
        doc.license_key = license_key
        doc.cached_status = "Active"
        doc.last_validated = frappe.utils.now_datetime()
        doc.grace_expires = frappe.utils.add_days(frappe.utils.now_datetime(), 7)
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        return {"status": "activated", "app": app_name}
    else:
        frappe.throw(f"License validation failed: {result.get('reason', 'Unknown error')}")


@frappe.whitelist()
def check_license(app_name):
    """Check cached license status. Re-validates if stale (>24h)."""
    if not frappe.db.exists("App License Local", app_name):
        return {"status": "no_license", "app": app_name}

    doc = frappe.get_doc("App License Local", app_name)

    # Check if cache is stale (>24 hours)
    if doc.last_validated:
        hours_since = frappe.utils.time_diff_in_hours(frappe.utils.now_datetime(), doc.last_validated)
        if hours_since > 24:
            # Re-validate
            from nextstar_apps_store.nextstar_apps_store.registry_client import validate_license
            settings = frappe.get_single("App Store Settings")
            instance_uuid = getattr(settings, "instance_uuid", None) or ""
            result = validate_license(doc.license_key, instance_uuid)

            if result.get("valid"):
                doc.cached_status = "Active"
                doc.last_validated = frappe.utils.now_datetime()
                doc.grace_expires = frappe.utils.add_days(frappe.utils.now_datetime(), 7)
            else:
                # Check grace period
                if doc.grace_expires and frappe.utils.now_datetime() < frappe.utils.get_datetime(doc.grace_expires):
                    doc.cached_status = "Active"  # Grace period
                else:
                    doc.cached_status = "Expired"
            doc.save(ignore_permissions=True)
            frappe.db.commit()

    return {"status": doc.cached_status, "app": app_name, "last_validated": str(doc.last_validated or "")}


@frappe.whitelist()
def get_pricing():
    """Get pricing info for all apps from catalog."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_listings
    catalog = get_listings()

    result = []
    for app in catalog:
        result.append({
            "app_name": app.get("app_name"),
            "title": app.get("title"),
            "pricing_type": app.get("pricing_type", "Free"),
            "price": app.get("price", 0),
            "currency": app.get("currency", "USD"),
        })
    return result


@frappe.whitelist()
def get_featured_listings():
    """Get featured listings from registry."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_featured_listings as _get_featured_listings
    return _get_featured_listings()


@frappe.whitelist()
def get_developer_spotlight():
    """Get current developer spotlight from registry."""
    from nextstar_apps_store.nextstar_apps_store.registry_client import get_developer_spotlight as _get_spotlight
    return _get_spotlight()


@frappe.whitelist()
def uninstall(app_name):
    """Uninstall an app via background job."""
    frappe.only_for("System Manager")
    site = frappe.local.site

    if not is_app_installed(app_name):
        frappe.throw(f"App '{app_name}' is not installed on {site}")

    if app_name in ("frappe", "nextstar_apps_store"):
        frappe.throw(f"Cannot uninstall core app '{app_name}'")

    log = frappe.get_doc({
        "doctype": "App Install Log",
        "app_name": app_name,
        "site": site,
        "operation": "Uninstall",
        "status": "Queued",
        "started_at": frappe.utils.now_datetime(),
    })
    log.insert(ignore_permissions=True)
    frappe.db.commit()

    if _has_active_workers():
        frappe.enqueue(
            _execute_uninstall,
            queue="long",
            timeout=600,
            app_name=app_name,
            site=site,
            log_name=log.name,
        )
        return {"status": "queued", "app_name": app_name}
    else:
        _execute_uninstall(app_name, site, log.name)
        return {"status": "complete", "app_name": app_name}


def _execute_uninstall(app_name, site, log_name):
    """Background job: execute the uninstall."""
    log = frappe.get_doc("App Install Log", log_name)

    try:
        frappe.publish_realtime(
            "app_install_progress",
            {"app_name": app_name, "status": "uninstalling", "progress": 50},
            user=frappe.session.user,
        )

        bench_uninstall(app_name=app_name, site=site)

        log.status = "Complete"
        log.completed_at = frappe.utils.now_datetime()
        log.save(ignore_permissions=True)
        frappe.db.commit()

        # Remove Installed App Record
        records = frappe.get_all(
            "Installed App Record",
            filters={"app_name": app_name, "site": site},
        )
        for r in records:
            frappe.delete_doc("Installed App Record", r.name, ignore_permissions=True)
        frappe.db.commit()

        frappe.publish_realtime(
            "app_install_progress",
            {"app_name": app_name, "status": "uninstalled", "progress": 100},
            user=frappe.session.user,
        )

    except Exception as e:
        log.reload()
        log.status = "Failed"
        log.error_message = str(e)[:2000]
        log.completed_at = frappe.utils.now_datetime()
        log.save(ignore_permissions=True)
        frappe.db.commit()

        frappe.publish_realtime(
            "app_install_progress",
            {"app_name": app_name, "status": "failed", "error": str(e)[:500]},
            user=frappe.session.user,
        )

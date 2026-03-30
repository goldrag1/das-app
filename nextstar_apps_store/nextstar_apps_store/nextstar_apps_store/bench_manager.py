import os
import re
import subprocess

import frappe

GITHUB_URL_PATTERN = re.compile(
    r"^https://github\.com/[\w.\-]+/[\w.\-]+(\.git)?$"
)


class BenchCommandError(Exception):
    """Raised when a bench CLI command fails."""
    pass


class InvalidURLError(Exception):
    """Raised when a GitHub URL fails validation."""
    pass


def validate_github_url(url):
    """Validate that the URL is a legitimate GitHub repository URL.

    Raises InvalidURLError if the URL is malformed or suspicious.
    Returns True if valid.
    """
    if not url or not isinstance(url, str):
        raise InvalidURLError("URL is required")

    url = url.strip()
    if not GITHUB_URL_PATTERN.match(url):
        raise InvalidURLError(
            f"Invalid GitHub URL: {url}. "
            "Expected format: https://github.com/owner/repo"
        )
    return True


def get_bench_command():
    """Get the full path to the bench command."""
    bench_path = frappe.utils.get_bench_path()
    bench_cmd = os.path.join(bench_path, "env", "bin", "bench")
    if not os.path.isfile(bench_cmd):
        # Fallback: try the bench in PATH
        bench_cmd = "bench"
    return bench_cmd


def get_frappe_version():
    """Get the installed Frappe version as a string."""
    return frappe.__version__


def is_app_installed(app_name, site=None):
    """Check if an app is installed on the given site."""
    if site is None:
        site = frappe.local.site
    installed = frappe.get_installed_apps()
    return app_name in installed


def _run_bench(args, timeout=600):
    """Run a bench command and return the result.

    Args:
        args: List of arguments (after 'bench')
        timeout: Command timeout in seconds

    Returns:
        subprocess.CompletedProcess

    Raises:
        BenchCommandError: If the command fails
    """
    bench_cmd = get_bench_command()
    full_cmd = [bench_cmd] + args

    frappe.logger().info(f"Running bench command: {' '.join(full_cmd)}")

    result = subprocess.run(
        full_cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=frappe.utils.get_bench_path(),
    )

    if result.returncode != 0:
        error_msg = result.stderr or result.stdout or "Unknown error"
        frappe.logger().error(
            f"Bench command failed: {' '.join(full_cmd)}\n{error_msg}"
        )
        raise BenchCommandError(error_msg)

    return result


def _run_bench_streaming(args, on_output=None, timeout=600):
    """Run a bench command with line-by-line output streaming.

    Args:
        args: List of arguments (after 'bench')
        on_output: Callback(line: str) called for each output line
        timeout: Command timeout in seconds

    Returns:
        Full output as a string

    Raises:
        BenchCommandError: If the command fails
    """
    bench_cmd = get_bench_command()
    full_cmd = [bench_cmd] + args

    frappe.logger().info(f"Running bench command (streaming): {' '.join(full_cmd)}")

    process = subprocess.Popen(
        full_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        cwd=frappe.utils.get_bench_path(),
    )

    lines = []
    import time
    start = time.monotonic()
    try:
        for line in iter(process.stdout.readline, ""):
            if time.monotonic() - start > timeout:
                process.kill()
                raise BenchCommandError(f"Command timed out after {timeout}s")
            line = line.rstrip()
            if line:
                lines.append(line)
                if on_output:
                    try:
                        on_output(line)
                    except Exception:
                        pass  # Don't let callback errors kill the install
        process.wait()
    except Exception:
        process.kill()
        raise

    output = "\n".join(lines)
    if process.returncode != 0:
        frappe.logger().error(
            f"Bench command failed: {' '.join(full_cmd)}\n{output}"
        )
        raise BenchCommandError(output or f"Command exited with code {process.returncode}")

    return output


def install_app(app_url, site=None, branch=None):
    """Download and install a Frappe app from a GitHub URL.

    Args:
        app_url: GitHub repository URL
        site: Target site (defaults to current site)
        branch: Git branch to install from

    Raises:
        InvalidURLError: If URL is invalid
        BenchCommandError: If bench command fails
    """
    validate_github_url(app_url)

    if site is None:
        site = frappe.local.site

    # Extract app name from URL
    app_name = app_url.rstrip("/").rstrip(".git").split("/")[-1]
    app_name = app_name.replace("-", "_")

    # Step 1: bench get-app
    get_args = ["get-app", app_url]
    if branch:
        get_args.extend(["--branch", branch])
    _run_bench(get_args, timeout=300)

    # Step 2: bench install-app
    _run_bench(["--site", site, "install-app", app_name], timeout=300)

    return app_name


def uninstall_app(app_name, site=None):
    """Uninstall an app from the site and remove it from the bench.

    Args:
        app_name: The app to uninstall
        site: Target site (defaults to current site)

    Raises:
        BenchCommandError: If bench command fails
    """
    if site is None:
        site = frappe.local.site

    _run_bench(["--site", site, "uninstall-app", app_name, "--yes"], timeout=300)
    _run_bench(["remove-app", app_name, "--yes"], timeout=120)

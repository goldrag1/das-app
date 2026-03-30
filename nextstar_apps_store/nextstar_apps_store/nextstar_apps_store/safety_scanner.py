import os
import re
from dataclasses import dataclass, field

import frappe

# Import canonical lint patterns from nextstar-cli (single source of truth)
from nextstar_cli.lint import SECURITY_PATTERNS, PRIVACY_PATTERNS


@dataclass
class ScanFinding:
    severity: str  # "critical", "warning", "info"
    category: str  # "security", "privacy", "quality"
    detail: str
    file: str = ""
    line: int = 0


@dataclass
class ScanResult:
    findings: list = field(default_factory=list)
    summary: str = ""
    scan_type: str = ""  # "lint", "ai", "combined"

    @property
    def has_critical(self):
        return any(f.severity == "critical" for f in self.findings)

    def to_dict(self):
        return {
            "findings": [
                {
                    "severity": f.severity,
                    "category": f.category,
                    "detail": f.detail,
                    "file": f.file,
                    "line": f.line,
                }
                for f in self.findings
            ],
            "summary": self.summary,
            "scan_type": self.scan_type,
            "has_critical": self.has_critical,
            "finding_count": len(self.findings),
        }


def static_lint(app_path):
    """Run static security analysis on an app's Python files.

    Args:
        app_path: Path to the app's root directory

    Returns:
        ScanResult with findings
    """
    findings = []

    for root, _dirs, files in os.walk(app_path):
        # Skip common non-source directories
        if any(skip in root for skip in [".git", "__pycache__", "node_modules", ".bak"]):
            continue

        for filename in files:
            if not filename.endswith(".py"):
                continue

            filepath = os.path.join(root, filename)
            relative_path = os.path.relpath(filepath, app_path)

            try:
                with open(filepath) as f:
                    lines = f.readlines()
            except (OSError, UnicodeDecodeError):
                continue

            all_patterns = SECURITY_PATTERNS + PRIVACY_PATTERNS
            for line_num, line in enumerate(lines, 1):
                for pattern, severity, category, detail in all_patterns:
                    if re.search(pattern, line):
                        findings.append(ScanFinding(
                            severity=severity,
                            category=category,
                            detail=detail,
                            file=relative_path,
                            line=line_num,
                        ))

    critical_count = sum(1 for f in findings if f.severity == "critical")
    warning_count = sum(1 for f in findings if f.severity == "warning")
    info_count = sum(1 for f in findings if f.severity == "info")

    summary = f"Static lint: {len(findings)} findings ({critical_count} critical, {warning_count} warnings, {info_count} info)"

    return ScanResult(findings=findings, summary=summary, scan_type="lint")


def _call_anthropic(prompt, api_key):
    """Call the Anthropic API for AI code review.

    Returns the response text.
    """
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def ai_review(app_path, api_key=None):
    """Run AI-powered security review on an app's key files.

    Args:
        app_path: Path to the app's root directory
        api_key: Anthropic API key. If None, returns empty result.

    Returns:
        ScanResult with AI findings
    """
    if not api_key:
        return ScanResult(
            findings=[],
            summary="AI review skipped — no API key configured",
            scan_type="ai",
        )

    # Collect key files for review
    key_files = ["hooks.py", "install.py", "api.py"]
    code_content = []

    for root, _dirs, files in os.walk(app_path):
        if ".git" in root or "__pycache__" in root:
            continue
        for filename in files:
            if filename in key_files or (
                filename.endswith(".py") and "api" in filename.lower()
            ):
                filepath = os.path.join(root, filename)
                relative_path = os.path.relpath(filepath, app_path)
                try:
                    with open(filepath) as f:
                        content = f.read()
                    if len(content) > 500:  # Only review substantial files
                        code_content.append(f"=== {relative_path} ===\n{content}")
                except (OSError, UnicodeDecodeError):
                    continue

    if not code_content:
        return ScanResult(
            findings=[],
            summary="AI review: no key files found to review",
            scan_type="ai",
        )

    combined_code = "\n\n".join(code_content[:5])  # Limit to 5 files
    if len(combined_code) > 30000:
        combined_code = combined_code[:30000] + "\n... (truncated)"

    prompt = (
        "You are a security reviewer for Frappe framework apps. "
        "Review this code for security and privacy concerns. "
        "Focus on: data exfiltration, unauthorized access, command injection, "
        "SQL injection, credential exposure, and suspicious external API calls.\n\n"
        "For each finding, output exactly one line in this format:\n"
        "FINDING|severity|category|detail|file\n"
        "Where severity is critical/warning/info, category is security/privacy/quality.\n"
        "If the code is clean, output: CLEAN|No security concerns found.\n\n"
        f"Code to review:\n{combined_code}"
    )

    try:
        response = _call_anthropic(prompt, api_key)
    except Exception as e:
        frappe.logger().warning(f"AI review failed: {e}")
        return ScanResult(
            findings=[],
            summary=f"AI review failed: {str(e)[:100]}",
            scan_type="ai",
        )

    # Parse AI response
    findings = []
    for line in response.strip().split("\n"):
        if line.startswith("FINDING|"):
            parts = line.split("|", 4)
            if len(parts) >= 4:
                findings.append(ScanFinding(
                    severity=parts[1].strip(),
                    category=parts[2].strip(),
                    detail=parts[3].strip(),
                    file=parts[4].strip() if len(parts) > 4 else "",
                ))

    summary = f"AI review: {len(findings)} findings"
    return ScanResult(findings=findings, summary=summary, scan_type="ai")


def scan_app(app_path, ai_api_key=None):
    """Run complete safety scan: static lint + AI review.

    Args:
        app_path: Path to the app's root directory
        ai_api_key: Optional Anthropic API key

    Returns:
        Combined ScanResult
    """
    lint_result = static_lint(app_path)
    ai_result = ai_review(app_path, api_key=ai_api_key)

    combined_findings = lint_result.findings + ai_result.findings
    summary = f"{lint_result.summary}. {ai_result.summary}"

    return ScanResult(
        findings=combined_findings,
        summary=summary,
        scan_type="combined",
    )

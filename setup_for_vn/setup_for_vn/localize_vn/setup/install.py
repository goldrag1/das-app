import frappe


def run_setup():
    """
    Main entry point for setup_for_vn app.
    Executed via after_install hook.
    """
    print("Localize VN: Starting Setup for Vietnam...")

    _ensure_currency_exists()
    _disable_setup_wizard()
    _setup_system_settings()
    _setup_financial_settings()

    try:
        _create_default_company()
    except Exception as e:
        frappe.log_error(f"Localize VN: Company setup error: {e}", "Setup For VN")
        print(f"Localize VN: Warning - Company/CoA setup failed: {e}")
        print("Localize VN: You may need to manually create a Vietnam company.")

    print("Localize VN: Setup completed.")


def _ensure_currency_exists():
    """Ensure VND currency exists before we reference it."""
    if not frappe.db.exists("Currency", "VND"):
        frappe.get_doc({
            "doctype": "Currency",
            "currency_name": "VND",
            "name": "VND",
            "symbol": "₫",
            "fraction": "",
            "fraction_units": 0,
            "smallest_currency_fraction_value": 0,
            "number_format": "#.###",
            "enabled": 1,
        }).insert(ignore_permissions=True)
        print("Localize VN: Created VND currency.")


def _disable_setup_wizard():
    """Mark setup wizard as completed to bypass it."""
    frappe.db.set_value("System Settings", None, "setup_complete", 1)
    frappe.db.commit()
    print("Localize VN: Setup Wizard disabled.")


def _setup_system_settings():
    """Configure System Settings for Vietnam."""
    sys_settings = frappe.get_single("System Settings")
    sys_settings.language = "vi"
    sys_settings.time_zone = "Asia/Ho_Chi_Minh"
    sys_settings.country = "Vietnam"
    sys_settings.date_format = "dd-mm-yyyy"
    sys_settings.save(ignore_permissions=True)
    frappe.db.commit()
    print("Localize VN: System Settings configured.")


def _setup_financial_settings():
    """Configure default currency and precision for VND."""
    global_defaults = frappe.get_single("Global Defaults")
    global_defaults.default_currency = "VND"
    global_defaults.disable_rounded_total = 1
    global_defaults.save(ignore_permissions=True)
    frappe.db.commit()

    # VND has no decimal fraction
    if frappe.db.exists("Currency", "VND"):
        frappe.db.set_value("Currency", "VND", "smallest_currency_fraction_value", 0)
        frappe.db.set_value("Currency", "VND", "fraction", "")
        frappe.db.commit()

    print("Localize VN: Financial settings configured.")


def _create_default_company():
    """
    Create default Vietnam Company.
    The after_company_insert doc_event hook (company_setup.py) automatically:
    - Replaces the standard chart with TT99/2025 Vietnamese chart
    - Creates VAT tax templates
    - Sets company default accounts
    """
    company_name = "Duc An Steel"
    if frappe.db.exists("Company", company_name):
        print(f"Localize VN: Company '{company_name}' already exists, skipping.")
        return

    company = frappe.get_doc({
        "doctype": "Company",
        "company_name": company_name,
        "country": "Vietnam",
        "default_currency": "VND",
        "chart_of_accounts": "Standard",
    })
    company.insert(ignore_permissions=True)
    frappe.db.commit()
    print(f"Localize VN: Created Company '{company_name}' with TT99/2025 Chart of Accounts.")

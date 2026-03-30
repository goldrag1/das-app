import frappe
import json
from erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts import create_charts
from setup_for_vn.localize_vn.setup.tax_templates import setup_vat_tax_templates
from setup_for_vn.localize_vn.setup.company_defaults import setup_company_defaults


def before_company_insert(doc, method):
    """Notify user about custom CoA application."""
    if doc.country == "Vietnam":
        frappe.msgprint("Vietnam Company detected. Applying Circular 99/2025 Chart of Accounts...")


def after_company_insert(doc, method):
    """
    Triggered after a new Company is inserted.
    If the Country is Vietnam, replace the default chart with TT99/2025.
    """
    if doc.country != "Vietnam":
        return

    try:
        # Delete standard accounts that ERPNext auto-created during company insert
        _delete_all_accounts(doc.name)

        # Load and inject Vietnam CoA (TT99/2025)
        coa_path = frappe.get_app_path("setup_for_vn", "localize_vn", "data", "chart_of_accounts.json")
        with open(coa_path, "r", encoding="utf-8") as f:
            coa_data = json.load(f)

        create_charts(doc.name, custom_chart=coa_data.get("tree"))
        print(f"Localize VN: Chart of Accounts (TT99/2025) created for {doc.name}")

        # Setup Templates and Defaults
        setup_vat_tax_templates(doc.name)
        setup_company_defaults(doc.name)
        print(f"Localize VN: Vietnam Localization applied for {doc.name}")

    except Exception as e:
        frappe.log_error(f"Setup for VN failed for {doc.name}: {str(e)}", "Setup For VN Error")
        frappe.msgprint(f"Warning: Localization setup failed for {doc.name}. Check Error Log.")


def _delete_all_accounts(company_name):
    """
    Delete all accounts for a company so we can replace with custom chart.
    Uses bottom-up deletion to respect parent-child hierarchy.
    """
    # First clear parent_account references to avoid FK issues, then delete all
    frappe.db.sql("""
        UPDATE `tabAccount` SET parent_account = NULL
        WHERE company = %s
    """, company_name)
    frappe.db.sql("""
        DELETE FROM `tabAccount`
        WHERE company = %s
    """, company_name)

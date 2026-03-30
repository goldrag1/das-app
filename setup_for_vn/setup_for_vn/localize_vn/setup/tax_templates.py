import frappe

def setup_vat_tax_templates(company_name="Vietnam Company"):
    """
    Create standard VAT Item Tax Templates for Vietnam (0%, 5%, 8%, 10%).
    Links to standard CoA accounts:
    - Output VAT: 33311 - Thuế GTGT đầu ra
    - Input VAT: 1331 - Thuế GTGT được khấu trừ của hàng hóa, dịch vụ
    """
    
    # Define standard accounts based on TT99/2025 CoA
    # Note: Ensure these account names match exactly what was created by the CoA importer
    output_vat_account_name = "33311 - Thuế GTGT đầu ra"
    input_vat_account_name = "1331 - Thuế GTGT được khấu trừ của hàng hóa, dịch vụ"
    
    # Check if company exists
    if not frappe.db.exists("Company", company_name):
        frappe.msgprint(f"Company {company_name} not found. Skipping Tax Template setup.")
        return

    # Verify Accounts Exist for this Company
    # (Account names are unique per company in ERPNext usually by appending ' - Abbr')
    # However, create_charts typically uses the name provided unless duplicates exist.
    # We will try to find the exact account matching the name and company.
    
    output_account = frappe.db.get_value("Account", {"account_name": output_vat_account_name, "company": company_name}, "name")
    input_account = frappe.db.get_value("Account", {"account_name": input_vat_account_name, "company": company_name}, "name")

    # If distinct account name usage (e.g. Account Name - ABBR), try searching by name or just use what we expect
    if not output_account:
        output_account = _find_account(output_vat_account_name, company_name)
    if not input_account:
        input_account = _find_account(input_vat_account_name, company_name)
        
    if not output_account or not input_account:
        print(f"[{company_name}] Localization Warning: VAT Accounts not found. Skipping Template creation.")
        return

    # Define Templates
    # Format: (Template Name, Account, Rate)
    templates = [
        (f"VAT 0% (Output) - {company_name}", output_account, 0),
        (f"VAT 5% (Output) - {company_name}", output_account, 5),
        (f"VAT 8% (Output) - {company_name}", output_account, 8),
        (f"VAT 10% (Output) - {company_name}", output_account, 10),
        
        (f"VAT 0% (Input) - {company_name}", input_account, 0),
        (f"VAT 5% (Input) - {company_name}", input_account, 5),
        (f"VAT 8% (Input) - {company_name}", input_account, 8),
        (f"VAT 10% (Input) - {company_name}", input_account, 10),
    ]

    for title, account, rate in templates:
        if not frappe.db.exists("Item Tax Template", title):
            doc = frappe.get_doc({
                "doctype": "Item Tax Template",
                "title": title,
                "company": company_name,
                "taxes": [
                    {
                        "tax_type": account,
                        "tax_rate": rate
                    }
                ]
            })
            doc.insert(ignore_permissions=True)
            print(f"Created Tax Template: {title}")
        else:
            print(f"Tax Template exists: {title}")


def _find_account(account_name_start, company):
    """
    Helper to find account if it has suffix
    """
    return frappe.db.get_value("Account", 
                               {"account_name": ["like", f"{account_name_start}%"], "company": company}, 
                               "name")

import frappe

def setup_company_defaults(company_name="Vietnam Company"):
    """
    Set default accounts for the Company based on Vietnam Circular 99/2025 CoA.
    """
    if not frappe.db.exists("Company", company_name):
        return

    company = frappe.get_doc("Company", company_name)
    
    # Define mapping: Field -> Account Name Partial or Code
    # We use _find_account to locate the actual created account name
    defaults = {
        "default_cash_account": "111 - Tiền mặt",
        "default_bank_account": "112 - Tiền gửi ngân hàng",
        "default_receivable_account": "131 - Phải thu của khách hàng",
        "default_payable_account": "331 - Phải trả cho người bán",
        "default_income_account": "511 - Doanh thu bán hàng và cung cấp dịch vụ",
        "default_expense_account": "632 - Giá vốn hàng bán", # Often used as default expense if no better option, or 642
        # "default_inventory_account": "156 - Hàng hóa", # Optional, usually set on Item Group
    }

    # Update Company Doc
    permissions_ignore = True
    
    for field, account_search in defaults.items():
        account_name = _find_account(account_search, company_name)
        if account_name:
            company.set(field, account_name)
            print(f"Set {field} to {account_name}")
        else:
            print(f"Warning: Account matching '{account_search}' not found for {field}")

    # Set Default Currency if not set (already done in main setup but determining logic here is good)
    if not company.default_currency:
        company.default_currency = "VND"

    company.save(ignore_permissions=permissions_ignore)
    print(f"Company Defaults configured for {company_name}")

def _find_account(account_name_start, company):
    """
    Helper to find account if it has suffix
    """
    return frappe.db.get_value("Account", 
                               {"account_name": ["like", f"{account_name_start}%"], "company": company}, 
                               "name")

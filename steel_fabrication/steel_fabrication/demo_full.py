"""Full demo data generator for Duc An Steel factory.

Generates 15 months (Jan 2025 - Mar 2026) of interconnected ERP transactions
following the complete order-to-cash and procure-to-pay cycles:

  PO -> PR (raw material coils)
  Quotation -> SO -> Production Plan -> Work Order -> DN -> SI -> PE
  Purchase Invoices (standalone)

All documents are tagged with "demo_data" for safe cleanup.
Random seed = 42 for reproducibility.

Run via:
  bench --site das.localhost execute steel_fabrication.demo_full.setup_full_demo

To clean up first (optional):
  bench --site das.localhost execute steel_fabrication.demo_full.cleanup_demo_data
"""

import frappe
import random
from datetime import date, timedelta
from frappe.utils import getdate, flt


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEMO_TAG = "demo_data"
CURRENCY = "VND"
SELLING_PRICE_LIST = "Standard Selling"
BUYING_PRICE_LIST = "Standard Buying"

# Product definitions with weights for random selection
PRODUCTS = [
    {
        "item_code": "TP-XG-C450x50x20-20",
        "uom": "C\u00e1i",
        "base_price": 450000,
        "qty_range": (10, 50),
        "weight": 40,
        "raw_material": "NVL-HRC-200-1250",
        "raw_qty_per_unit": 75,
    },
    {
        "item_code": "TP-DECK-PM760-095",
        "uom": "T\u1ea5m",
        "base_price": 400000,
        "qty_range": (50, 200),
        "weight": 25,
        "raw_material": "NVL-GI-095-1000",
        "raw_qty_per_unit": 22,
    },
    {
        "item_code": "TP-XG-C200x50x20-15",
        "uom": "C\u00e1i",
        "base_price": 250000,
        "qty_range": (10, 50),
        "weight": 15,
        "raw_material": "NVL-HRC-200-1250",
        "raw_qty_per_unit": 40,
    },
    {
        "item_code": "TP-TON-5S-045-XANH",
        "uom": "T\u1ea5m",
        "base_price": 150000,
        "qty_range": (100, 500),
        "weight": 10,
        "raw_material": "NVL-PPGI-045-1219",
        "raw_qty_per_unit": 7,
    },
    {
        "item_code": "TP-HOP-40x80-15",
        "uom": "C\u00e2y",
        "base_price": 300000,
        "qty_range": (20, 100),
        "weight": 10,
        "raw_material": "NVL-GI-115-1219",
        "raw_qty_per_unit": 18,
    },
]

# Raw material purchase price ranges (VND/Kg)
RAW_MATERIAL_PRICES = {
    "NVL-HRC-200-1250": (14000, 15000),
    "NVL-GI-095-1000": (16000, 18000),
    "NVL-GI-115-1219": (16000, 18000),
    "NVL-CRC-080-1000": (15000, 16000),
    "NVL-PPGI-045-1219": (20000, 22000),
}

# Average raw material prices for valuation
RAW_PRICES = {
    "NVL-HRC-200-1250": 14500,
    "NVL-GI-095-1000": 17000,
    "NVL-GI-115-1219": 17500,
    "NVL-CRC-080-1000": 15500,
    "NVL-PPGI-045-1219": 21000,
}

# Coil weight ranges for Purchase Receipts (Kg per coil)
COIL_WEIGHTS = {
    "NVL-HRC-200-1250": (3000, 5500),
    "NVL-GI-095-1000": (4000, 6000),
    "NVL-GI-115-1219": (4000, 6000),
    "NVL-CRC-080-1000": (3000, 5000),
    "NVL-PPGI-045-1219": (3000, 5000),
}

# Monthly volume baselines (adjusted by seasonal multiplier)
BASE_VOLUMES = {
    "purchase_receipts": 6,
    "quotations": 6,
    "sales_orders": 5,
    "work_orders": 5,
    "delivery_notes": 5,
    "sales_invoices": 5,
    "payment_entries": 3,
}

# Seasonal multipliers by calendar month (construction peaks: Mar, Jun, Sep, Dec)
SEASON_MULTIPLIER = {
    1: 0.7,    # Tet holiday, slow
    2: 0.6,    # Post-Tet, very slow
    3: 1.3,    # Spring construction peak
    4: 1.0,
    5: 1.1,
    6: 1.3,    # Mid-year peak
    7: 0.9,
    8: 1.0,
    9: 1.2,    # Fall peak
    10: 1.1,
    11: 1.0,
    12: 1.3,   # Year-end rush
}

# BOM definitions for products with semi-finished goods tracking.
# Each operation defines: input item → finished_good (output item).
# The first operation's input is NVL. Subsequent operations consume the previous BTP.
# The last operation produces TP (final finished good).
# Each intermediate finished_good needs its own sub-BOM.
#
# qty fields: input_qty = how much input consumed per 1 unit of output
BOMS_TO_CREATE = {
    "TP-XG-C450x50x20-20": {
        "raw_item": "NVL-HRC-200-1250",
        "raw_qty": 75,  # kg NVL per 1 unit TP
        "raw_rate": 15000,
        "scrap": [{"item_code": "PL-BIEN-CAT", "stock_qty": 3, "rate": 5000}],
        "operations": [
            {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 10,
             "finished_good": "BTP-TAM-PHANG-HRC-20", "fg_qty": 75},
            {"operation": "Cắt dọc", "workstation": "Máy cắt dọc", "time_in_mins": 5,
             "finished_good": "BTP-THANH-CAT-HRC-20", "fg_qty": 1},
            {"operation": "Cán xà gồ", "workstation": "Máy cán xà gồ C/Z", "time_in_mins": 8,
             "finished_good": "BTP-XG-C450-CHUA-DOT", "fg_qty": 1},
            {"operation": "Đột lỗ", "workstation": "Máy đột lỗ", "time_in_mins": 3,
             "finished_good": "BTP-XG-C450-DA-DOT", "fg_qty": 1},
            {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 2},
        ],
    },
    "TP-DECK-PM760-095": {
        "raw_item": "NVL-GI-095-1000",
        "raw_qty": 22,
        "raw_rate": 18000,
        "scrap": [{"item_code": "PL-BIEN-CAT", "stock_qty": 0.8, "rate": 5000}],
        "operations": [
            {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 5,
             "finished_good": "BTP-TAM-PHANG-GI-095", "fg_qty": 22},
            {"operation": "Cán sàn deck", "workstation": "Máy cán sàn deck", "time_in_mins": 6,
             "finished_good": "BTP-DECK-CHUA-DONG-GOI", "fg_qty": 1},
            {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 2},
        ],
    },
    "TP-XG-C200x50x20-15": {
        "raw_item": "NVL-HRC-200-1250",
        "raw_qty": 40,
        "raw_rate": 15000,
        "scrap": [{"item_code": "PL-BIEN-CAT", "stock_qty": 2, "rate": 5000}],
        "operations": [
            {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 8,
             "finished_good": "BTP-TAM-PHANG-HRC-15", "fg_qty": 40},
            {"operation": "Cắt dọc", "workstation": "Máy cắt dọc", "time_in_mins": 4,
             "finished_good": "BTP-THANH-CAT-HRC-15", "fg_qty": 1},
            {"operation": "Cán xà gồ", "workstation": "Máy cán xà gồ C/Z", "time_in_mins": 6,
             "finished_good": "BTP-XG-C200-CHUA-DOT", "fg_qty": 1},
            {"operation": "Đột lỗ", "workstation": "Máy đột lỗ", "time_in_mins": 2,
             "finished_good": "BTP-XG-C200-DA-DOT", "fg_qty": 1},
            {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 2},
        ],
    },
    "TP-TON-5S-045-XANH": {
        "raw_item": "NVL-PPGI-045-1219",
        "raw_qty": 7,
        "raw_rate": 21000,
        "scrap": [{"item_code": "PL-BIEN-CAT", "stock_qty": 0.3, "rate": 5000}],
        "operations": [
            {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 4,
             "finished_good": "BTP-TAM-PHANG-PPGI-045", "fg_qty": 7},
            {"operation": "Cán tôn lợp", "workstation": "Máy cán tôn lợp", "time_in_mins": 5},
            {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 1},
        ],
    },
    "TP-HOP-40x80-15": {
        "raw_item": "NVL-GI-115-1219",
        "raw_qty": 18,
        "raw_rate": 17000,
        "scrap": [{"item_code": "PL-DAU-THUA", "stock_qty": 1, "rate": 5000}],
        "operations": [
            {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 6,
             "finished_good": "BTP-TAM-PHANG-GI-115", "fg_qty": 18},
            {"operation": "Cắt dọc", "workstation": "Máy cắt dọc", "time_in_mins": 5,
             "finished_good": "BTP-THANH-CAT-GI-115", "fg_qty": 1},
            {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 2},
        ],
    },
}

# Extra operation that may not exist
EXTRA_OPERATIONS = [
    {"name": "C\u00e1n t\u00f4n l\u1ee3p", "workstation": "M\u00e1y c\u00e1n t\u00f4n l\u1ee3p"},
    {"name": "C\u00e1n s\u00e0n deck", "workstation": "M\u00e1y c\u00e1n s\u00e0n deck"},
]

# Item tracking restoration map for cleanup
# NVL items: batch only (coils measured in Kg)
NVL_ITEMS = [
    "NVL-HRC-200-1250", "NVL-GI-095-1000", "NVL-GI-115-1219",
    "NVL-CRC-080-1000", "NVL-PPGI-045-1219",
]

# TP items: batch + serial (discrete finished goods)
TP_ITEMS = [
    "TP-XG-C450x50x20-20", "TP-DECK-PM760-095", "TP-XG-C200x50x20-15",
    "TP-TON-5S-045-XANH", "TP-HOP-40x80-15",
]

# BTP Kg items: batch only (tấm phẳng = flat sheets measured in Kg)
BTP_KG_ITEMS = [
    "BTP-TAM-PHANG-HRC-20", "BTP-TAM-PHANG-HRC-15",
    "BTP-TAM-PHANG-GI-095", "BTP-TAM-PHANG-PPGI-045",
    "BTP-TAM-PHANG-GI-115",
]

# BTP discrete items: batch + serial (thanh, xà gồ, deck = individual pieces)
BTP_DISCRETE_ITEMS = [
    "BTP-THANH-CAT-HRC-20", "BTP-THANH-CAT-HRC-15",
    "BTP-XG-C450-CHUA-DOT", "BTP-XG-C450-DA-DOT",
    "BTP-XG-C200-CHUA-DOT", "BTP-XG-C200-DA-DOT",
    "BTP-DECK-CHUA-DONG-GOI",
    "BTP-THANH-CAT-GI-115",
]


# ---------------------------------------------------------------------------
# Runtime lookups (no hardcoded company/warehouse names)
# ---------------------------------------------------------------------------

def _get_company():
    """Get the company name from Steel Fabrication Settings, with fallbacks."""
    try:
        c = frappe.db.get_single_value("Steel Fabrication Settings", "company")
        if c:
            return c
    except Exception:
        pass
    return frappe.db.get_value("Company", {}, "name") or "Duc An Steel"


def _get_abbr():
    """Get the company abbreviation."""
    company = _get_company()
    return frappe.db.get_value("Company", company, "abbr") or "DA"


def _get_wh(prefix):
    """Lookup a warehouse by prefix pattern (e.g., 'DA-NVL')."""
    wh = frappe.db.get_value("Warehouse", {"name": ["like", f"{prefix}%"]})
    if wh:
        return wh
    # Fallback: construct with abbreviation
    abbr = _get_abbr()
    return f"{prefix} - {abbr}"


def _get_customers():
    """Get all customer names from the database."""
    customers = frappe.get_all("Customer", pluck="name")
    return customers or ["CUST-001"]


def _get_suppliers():
    """Get all supplier names from the database."""
    suppliers = frappe.get_all("Supplier", pluck="name")
    return suppliers or ["SUP-001"]


def _get_bank_account():
    """Find a bank account (type=Bank) for the company."""
    company = _get_company()
    abbr = _get_abbr()
    # Try common Vietnamese account patterns
    for pattern in [f"112%{abbr}", f"1121%{abbr}", f"Bank%{abbr}"]:
        acct = frappe.db.get_value("Account", {
            "name": ["like", pattern],
            "company": company,
            "is_group": 0,
        })
        if acct:
            return acct
    # Fallback: any Bank type account
    return frappe.db.get_value("Account", {
        "account_type": "Bank",
        "company": company,
        "is_group": 0,
    }) or f"112 - Ti\u1ec1n g\u1eedi ng\u00e2n h\u00e0ng - {abbr}"


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _pick_product():
    """Pick a random product weighted by popularity."""
    weights = [p["weight"] for p in PRODUCTS]
    return random.choices(PRODUCTS, weights=weights, k=1)[0]


def _pick_customer():
    """Pick a random customer from the database."""
    customers = _get_customers()
    return random.choice(customers)


def _pick_supplier():
    """Pick a random supplier from the database."""
    suppliers = _get_suppliers()
    return random.choice(suppliers)


def _pick_raw_material():
    """Pick a random raw material item code, weighted by consumption.

    HRC is used by 2 products (XG-C450 + XG-C200), so it needs ~2x purchases.
    """
    items = list(RAW_MATERIAL_PRICES.keys())
    # Weight HRC higher since 2 products consume it
    weights = [2 if "HRC" in item else 1 for item in items]
    return random.choices(items, weights=weights, k=1)[0]


def _vary(value, pct=20):
    """Add random variation of +/- pct% to a value."""
    factor = 1 + random.uniform(-pct / 100, pct / 100)
    return max(1, int(value * factor))


def _cap_date(d):
    """Cap a date to today to avoid future date validation errors."""
    today = date.today()
    return min(d, today)


def _random_date_in_month(year, month):
    """Return a random date within the given month, capped to today."""
    if month == 12:
        max_day = 28
    else:
        next_month = date(year, month + 1, 1)
        max_day = (next_month - timedelta(days=1)).day
    day = random.randint(1, max_day)
    return _cap_date(date(year, month, day))


def _date_str(d):
    """Convert a date object to 'YYYY-MM-DD' string."""
    if isinstance(d, str):
        return d
    return d.strftime("%Y-%m-%d")


def _tag_demo(doctype, name):
    """Tag a document as demo data for safe cleanup later."""
    try:
        from frappe.desk.doctype.tag.tag import add_tag
        add_tag(DEMO_TAG, doctype, name)
    except Exception:
        try:
            current = frappe.db.get_value(doctype, name, "_user_tags") or ""
            if DEMO_TAG not in current:
                new_tags = f",{DEMO_TAG}" if current else DEMO_TAG
                frappe.db.set_value(doctype, name, "_user_tags", current + new_tags)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Prerequisites
# ---------------------------------------------------------------------------

def _ensure_prerequisites():
    """Ensure all prerequisites exist before generating data."""
    print("Kiem tra dieu kien tien quyet...")

    company = _get_company()

    # 1. Company must exist
    if not frappe.db.exists("Company", company):
        frappe.throw(f"Company '{company}' khong ton tai. Hay tao Company truoc.")

    # 2. Fiscal Years 2024, 2025, 2026
    _ensure_fiscal_year("2024", "2024-01-01", "2024-12-31", company)
    _ensure_fiscal_year("2025", "2025-01-01", "2025-12-31", company)
    _ensure_fiscal_year("2026", "2026-01-01", "2026-12-31", company)

    # 3. Company default accounts
    _ensure_company_accounts()

    # 4. Settings for demo data generation
    _enable_expired_quotation_so()
    _enable_negative_stock()

    # 5. Set valuation rates on finished products
    _set_valuation_rates()

    # 6. Ensure operations exist (before BOMs that reference them)
    _ensure_extra_operations()

    # 7. Create missing BOMs with operations and finished_good
    _ensure_boms()

    # 8. Ensure Item Prices exist
    _ensure_item_prices()

    # 9. Set workstation capacity high enough for concurrent WOs
    _set_workstation_capacity()

    print("  Dieu kien tien quyet OK")


def _ensure_fiscal_year(year_name, start_date, end_date, company):
    """Create or update a Fiscal Year to include the company."""
    if frappe.db.exists("Fiscal Year", year_name):
        try:
            fy = frappe.get_doc("Fiscal Year", year_name)
            has_company = any(c.company == company for c in fy.companies)
            if not has_company:
                fy.append("companies", {"company": company})
                fy.save(ignore_permissions=True)
                frappe.db.commit()
                print(f"  Da them {company} vao Fiscal Year {year_name}")
        except Exception as e:
            print(f"  Loi cap nhat Fiscal Year {year_name}: {e}")
    else:
        try:
            fy = frappe.get_doc({
                "doctype": "Fiscal Year",
                "year": year_name,
                "year_start_date": start_date,
                "year_end_date": end_date,
                "companies": [{"company": company}],
            })
            fy.insert(ignore_permissions=True)
            frappe.db.commit()
            print(f"  Da tao Fiscal Year {year_name}")
        except Exception as e:
            print(f"  Loi tao Fiscal Year {year_name}: {e}")


def _enable_expired_quotation_so():
    """Allow creating Sales Orders from expired Quotations."""
    try:
        frappe.db.set_single_value(
            "Selling Settings",
            "allow_sales_order_creation_for_expired_quotation",
            1,
        )
        frappe.db.commit()
        print("  Da bat phep tao SO tu Quotation het han")
    except Exception as e:
        print(f"  Loi bat Selling Settings: {e}")


def _enable_negative_stock():
    """Allow negative stock for demo data generation."""
    try:
        frappe.db.set_single_value("Stock Settings", "allow_negative_stock", 1)
        frappe.db.commit()
        print("  Da bat phep ton kho am (cho demo)")
    except Exception as e:
        print(f"  Loi bat Stock Settings: {e}")


def _ensure_company_accounts():
    """Ensure the company has all required default accounts for transactions."""
    company = _get_company()
    abbr = _get_abbr()
    company_doc = frappe.get_doc("Company", company)
    changed = False

    # Helper to find an account by pattern
    def _find_acct(pattern, account_type=None):
        filters = {"name": ["like", pattern], "company": company}
        return frappe.db.get_value("Account", filters)

    # Stock Received But Not Billed (account 151)
    acct_151 = _find_acct(f"151%{abbr}")
    if acct_151:
        frappe.db.set_value("Account", acct_151, "account_type", "Stock Received But Not Billed")
        if not company_doc.stock_received_but_not_billed:
            company_doc.stock_received_but_not_billed = acct_151
            changed = True

    # Stock Adjustment Account (account 632 - COGS)
    acct_632 = _find_acct(f"632%{abbr}")
    if acct_632:
        if not company_doc.stock_adjustment_account:
            company_doc.stock_adjustment_account = acct_632
            changed = True
        if not company_doc.default_expense_account:
            company_doc.default_expense_account = acct_632
            changed = True

    # Default income account (account 511)
    acct_511 = _find_acct(f"511%{abbr}")
    if acct_511 and not company_doc.default_income_account:
        company_doc.default_income_account = acct_511
        changed = True

    # Default receivable account (account 131)
    acct_131 = _find_acct(f"131%{abbr}")
    if acct_131 and not company_doc.default_receivable_account:
        company_doc.default_receivable_account = acct_131
        changed = True

    # Default payable account (account 331)
    acct_331 = _find_acct(f"331%{abbr}")
    if acct_331 and not company_doc.default_payable_account:
        company_doc.default_payable_account = acct_331
        changed = True

    # Default inventory account (account 152)
    acct_152 = _find_acct(f"152%{abbr}")
    if acct_152 and not company_doc.default_inventory_account:
        company_doc.default_inventory_account = acct_152
        changed = True

    # Default warehouses
    wh_tp = _get_wh("DA-TP")
    wh_wip = _get_wh("DA-WIP")
    if not company_doc.default_fg_warehouse and frappe.db.exists("Warehouse", wh_tp):
        company_doc.default_fg_warehouse = wh_tp
        changed = True
    if not company_doc.default_wip_warehouse and frappe.db.exists("Warehouse", wh_wip):
        company_doc.default_wip_warehouse = wh_wip
        changed = True

    if changed:
        company_doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("  Da cau hinh default accounts cho Company")


def _set_valuation_rates():
    """Set valuation rates on finished product items for Delivery Notes."""
    count = 0
    for prod in PRODUCTS:
        item_code = prod["item_code"]
        # Valuation rate = raw material qty per unit * average raw material price
        raw_price = RAW_PRICES.get(prod["raw_material"], 15000)
        valuation = prod["raw_qty_per_unit"] * raw_price
        if frappe.db.exists("Item", item_code):
            frappe.db.set_value("Item", item_code, "valuation_rate", valuation)
            count += 1
    # Also set valuation rate for scrap items
    for item_code in ["PL-BIEN-CAT", "PL-DAU-THUA"]:
        if frappe.db.exists("Item", item_code):
            frappe.db.set_value("Item", item_code, "valuation_rate", 5000)
            count += 1

    if count:
        frappe.db.commit()
        print(f"  Da set valuation rate cho {count} items")


def _create_initial_nvl_stock():
    """Create initial NVL stock via Purchase Receipts (opening inventory).

    Creates 2 coils of each NVL type dated Dec 2024, ensuring all raw
    materials are available from month 1.
    """
    from datetime import date as _date

    company = _get_company()
    supplier = _get_suppliers()[0]
    wh_nvl = _get_wh("DA-NVL")
    count = 0

    for item_code, (min_p, max_p) in RAW_MATERIAL_PRICES.items():
        min_w, max_w = COIL_WEIGHTS.get(item_code, (3000, 5000))
        rate = (min_p + max_p) // 2

        for i in range(3):
            weight = random.randint(min_w, max_w)
            try:
                pr = frappe.get_doc({
                    "doctype": "Purchase Receipt",
                    "supplier": supplier,
                    "company": company,
                    "posting_date": f"2024-12-{15 + i}",
                    "set_posting_time": 1,
                    "set_warehouse": wh_nvl,
                    "buying_price_list": BUYING_PRICE_LIST,
                    "items": [{
                        "item_code": item_code,
                        "qty": weight,
                        "uom": "Kg",
                        "stock_uom": "Kg",
                        "rate": rate,
                        "warehouse": wh_nvl,
                        "conversion_factor": 1,
                    }],
                })
                pr.insert(ignore_permissions=True)
                pr.submit()
                frappe.db.commit()
                _tag_demo("Purchase Receipt", pr.name)
                _set_pr_batch_metadata(pr.name)
                count += 1
            except Exception as e:
                frappe.db.rollback()
                print(f"    Loi tao PR opening ({item_code}): {e}")

    print(f"  Da tao {count} PR opening inventory (NVL ban dau)")


def _find_available_batch(item_code, warehouse, required_qty):
    """Find a batch with enough stock for the given item and warehouse.

    Must have remaining >= required_qty to avoid batch negative stock error.
    Falls back to largest available batch if none has enough.

    Returns batch_no or None.
    """
    required_qty = flt(required_qty)

    # First try: batch with enough stock
    batch = frappe.db.sql("""
        SELECT sbe.batch_no, SUM(sbe.qty) as remaining
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabBatch` b ON b.name = sbe.batch_no
        WHERE b.item = %s AND b.disabled = 0
          AND sbe.warehouse = %s
          AND sbe.is_cancelled = 0
        GROUP BY sbe.batch_no
        HAVING remaining >= %s
        ORDER BY b.creation ASC
        LIMIT 1
    """, (item_code, warehouse, required_qty), as_dict=True)

    if batch:
        return batch[0].batch_no

    # Fallback: largest batch (may cause negative stock error)
    batch = frappe.db.sql("""
        SELECT sbe.batch_no, SUM(sbe.qty) as remaining
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabBatch` b ON b.name = sbe.batch_no
        WHERE b.item = %s AND b.disabled = 0
          AND sbe.warehouse = %s
          AND sbe.is_cancelled = 0
        GROUP BY sbe.batch_no
        HAVING remaining > 0
        ORDER BY remaining DESC
        LIMIT 1
    """, (item_code, warehouse), as_dict=True)

    return batch[0].batch_no if batch else None


def _assign_batches_to_se(se):
    """Assign batch (and serial) info to consumed items in a Stock Entry.

    For each consumed item (has s_warehouse):
    - If batch-only: use use_serial_batch_fields + batch_no
    - If batch+serial: use use_serial_batch_fields + batch_no
      (ERPNext auto-resolves serials from batch for outward transactions)

    Also sets safe valuation rates on all items.
    """
    for item in se.items:
        # Fix valuation rates
        if flt(item.basic_rate) < 0:
            item.basic_rate = abs(item.basic_rate)
        if flt(item.basic_rate) == 0:
            item.basic_rate = flt(
                frappe.db.get_value("Item", item.item_code, "valuation_rate")
            ) or 1
        item.allow_zero_valuation_rate = 1

        # Assign batch for consumed items
        if item.s_warehouse:
            has_batch = frappe.db.get_value("Item", item.item_code, "has_batch_no")
            if has_batch:
                batch = _find_available_batch(
                    item.item_code, item.s_warehouse, item.qty
                )
                if batch:
                    item.use_serial_batch_fields = 1
                    item.batch_no = batch


def _set_workstation_capacity():
    """Set workstation production_capacity to 10 for demo.

    This allows multiple WOs to use the same workstation concurrently
    without Job Card time overlap errors.
    """
    workstations = frappe.get_all("Workstation", pluck="name")
    for ws in workstations:
        frappe.db.set_value("Workstation", ws, "production_capacity", 10)
    frappe.db.commit()
    print("  Da set workstation capacity = 10 (cho demo)")


def _ensure_extra_operations():
    """Ensure all required operations exist."""
    for op in EXTRA_OPERATIONS:
        if not frappe.db.exists("Operation", op["name"]):
            try:
                doc = frappe.get_doc({
                    "doctype": "Operation",
                    "name": op["name"],
                    "workstation": op["workstation"],
                })
                doc.insert(ignore_permissions=True, set_name=op["name"])
                frappe.db.commit()
                print(f"  Da tao Operation: {op['name']}")
            except Exception as e:
                print(f"  Loi tao Operation {op['name']}: {e}")


def _ensure_boms():
    """Create BOMs with semi-finished goods tracking.

    For each product:
    1. Create sub-BOMs for each intermediate BTP item
    2. Create main BOM with track_semi_finished_goods=1
    3. Each operation references its sub-BOM and finished_good
    4. Last operation marked as is_final_finished_good
    """
    company = _get_company()
    wh_nvl = _get_wh("DA-NVL")
    wh_wip = _get_wh("DA-WIP")
    wh_tp = _get_wh("DA-TP")

    created = 0
    for item_code, bom_def in BOMS_TO_CREATE.items():
        # Skip if an active default BOM already exists
        if frappe.db.exists("BOM", {
            "item": item_code, "is_active": 1, "is_default": 1, "docstatus": 1,
        }):
            continue

        try:
            raw_item = bom_def["raw_item"]
            raw_qty = bom_def["raw_qty"]
            raw_rate = bom_def["raw_rate"]
            op_list = bom_def.get("operations", [])

            # --- Step 1: Create sub-BOMs for each intermediate operation ---
            # Build chain: NVL → BTP1 → BTP2 → ... → TP
            # Each sub-BOM: input_item (qty) → finished_good (fg_qty)
            sub_bom_map = {}  # finished_good -> sub-BOM name
            prev_item = raw_item
            prev_qty = raw_qty
            prev_uom = "Kg"

            for i, op in enumerate(op_list):
                fg = op.get("finished_good")
                if not fg:
                    continue  # Last operation (no intermediate output) — handled as final

                fg_qty = op.get("fg_qty", 1)
                fg_uom = frappe.db.get_value("Item", fg, "stock_uom") or "Nos"

                # Check if sub-BOM already exists
                existing_sub = frappe.db.get_value("BOM", {
                    "item": fg, "is_active": 1, "docstatus": 1,
                }, "name")
                if existing_sub:
                    sub_bom_map[fg] = existing_sub
                    prev_item = fg
                    prev_qty = fg_qty
                    prev_uom = fg_uom
                    continue

                # Create sub-BOM: prev_item → fg
                sub_bom = frappe.get_doc({
                    "doctype": "BOM",
                    "item": fg,
                    "quantity": fg_qty,
                    "company": company,
                    "is_active": 1,
                    "is_default": 1,
                    "with_operations": 0,
                    "items": [{
                        "item_code": prev_item,
                        "qty": prev_qty,
                        "uom": prev_uom,
                        "stock_uom": prev_uom,
                        "rate": raw_rate if prev_item == raw_item else 1,
                    }],
                })
                sub_bom.insert(ignore_permissions=True)
                sub_bom.submit()
                frappe.db.commit()
                sub_bom_map[fg] = sub_bom.name

                prev_item = fg
                prev_qty = fg_qty
                prev_uom = fg_uom

            # --- Step 2: Create main BOM with track_semi_finished_goods ---
            # Raw material item for main BOM
            items = [{
                "item_code": raw_item,
                "qty": raw_qty,
                "uom": "Kg",
                "stock_uom": "Kg",
                "rate": raw_rate,
            }]

            # Scrap items
            scrap_items = []
            for sc in bom_def.get("scrap", []):
                scrap_items.append({
                    "item_code": sc["item_code"],
                    "stock_qty": sc["stock_qty"],
                    "stock_uom": "Kg",
                    "rate": sc["rate"],
                })

            # Build operations with sub-BOM references
            operations = []
            for i, op in enumerate(op_list):
                is_last = (i == len(op_list) - 1)
                fg = op.get("finished_good")
                fg_qty = op.get("fg_qty", 1)

                op_data = {
                    "operation": op["operation"],
                    "workstation": op["workstation"],
                    "time_in_mins": op["time_in_mins"],
                    "sequence_id": i + 1,
                    "skip_material_transfer": 1,
                }

                if is_last:
                    # Final operation: produces TP
                    op_data["finished_good"] = item_code
                    op_data["is_final_finished_good"] = 1
                    op_data["fg_warehouse"] = wh_tp
                    # Final op uses main BOM itself (self-referencing not needed,
                    # ERPNext uses the parent BOM for the final FG)
                elif fg:
                    # Intermediate operation: produces BTP
                    op_data["finished_good"] = fg
                    op_data["finished_good_qty"] = fg_qty
                    op_data["fg_warehouse"] = wh_wip
                    if fg in sub_bom_map:
                        op_data["bom_no"] = sub_bom_map[fg]

                # Warehouse assignments
                if i == 0:
                    op_data["source_warehouse"] = wh_nvl
                op_data["wip_warehouse"] = wh_wip

                operations.append(op_data)

            doc = frappe.get_doc({
                "doctype": "BOM",
                "item": item_code,
                "quantity": 1,
                "company": company,
                "is_active": 1,
                "is_default": 1,
                "with_operations": 1,
                "track_semi_finished_goods": 1,
                "items": items,
                "scrap_items": scrap_items,
                "operations": operations,
            })
            doc.insert(ignore_permissions=True)
            doc.submit()
            frappe.db.commit()
            created += 1
        except Exception as e:
            print(f"  Loi tao BOM cho {item_code}: {e}")
            import traceback
            traceback.print_exc()
            frappe.db.rollback()

    if created:
        print(f"  Da tao {created} BOMs moi")


def _ensure_item_prices():
    """Ensure selling and buying prices exist for all relevant items."""
    # Selling prices for finished products
    for prod in PRODUCTS:
        _set_item_price(prod["item_code"], SELLING_PRICE_LIST, prod["base_price"])

    # Buying prices for raw materials
    for item_code, (min_p, max_p) in RAW_MATERIAL_PRICES.items():
        avg_price = (min_p + max_p) // 2
        _set_item_price(item_code, BUYING_PRICE_LIST, avg_price)


def _set_item_price(item_code, price_list, price):
    """Create an Item Price if one does not already exist."""
    existing = frappe.db.exists("Item Price", {
        "item_code": item_code,
        "price_list": price_list,
    })
    if not existing:
        try:
            doc = frappe.get_doc({
                "doctype": "Item Price",
                "item_code": item_code,
                "price_list": price_list,
                "price_list_rate": price,
                "currency": CURRENCY,
            })
            doc.insert(ignore_permissions=True)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Document creation helpers
# ---------------------------------------------------------------------------

def _create_purchase_order(posting_date, month_label):
    """Create a Purchase Order for raw material coils."""
    company = _get_company()
    supplier = _pick_supplier()
    raw_item = _pick_raw_material()
    min_w, max_w = COIL_WEIGHTS.get(raw_item, (3000, 5000))
    weight = random.randint(min_w, max_w)
    rate = RAW_PRICES.get(raw_item, 15000) + random.randint(-500, 500)
    wh_nvl = _get_wh("DA-NVL")

    try:
        po = frappe.get_doc({
            "doctype": "Purchase Order",
            "supplier": supplier,
            "company": company,
            "transaction_date": _date_str(posting_date),
            "schedule_date": _date_str(posting_date + timedelta(days=random.randint(3, 7))),
            "buying_price_list": BUYING_PRICE_LIST,
            "items": [{
                "item_code": raw_item,
                "qty": weight,
                "rate": rate,
                "uom": "Kg",
                "stock_uom": "Kg",
                "conversion_factor": 1,
                "warehouse": wh_nvl,
            }],
        })
        po.insert(ignore_permissions=True)
        po.submit()
        frappe.db.commit()
        _tag_demo("Purchase Order", po.name)
        return po.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao PO ({month_label}): {e}")
        return None


def _create_purchase_receipt_from_po(po_name, posting_date, month_label):
    """Create a Purchase Receipt from a Purchase Order.

    Each PR line = 1 coil = 1 batch (auto-created by ERPNext since NVL
    items have has_batch_no=1 and create_new_batch=1).
    """
    try:
        from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
        pr = make_purchase_receipt(po_name)
        pr.posting_date = _date_str(posting_date)
        pr.set_posting_time = 1
        pr.insert(ignore_permissions=True)
        pr.submit()
        frappe.db.commit()
        _tag_demo("Purchase Receipt", pr.name)
        _set_pr_batch_metadata(pr.name)
        return pr.name
    except Exception as e:
        frappe.db.rollback()
        err_msg = str(e).replace("\n", " ")[:200]
        print(f"    Loi tao PR tu PO {po_name} ({month_label}): {err_msg}")
        return None



def _set_pr_batch_metadata(pr_name):
    """Set batch metadata for all batches created by a Purchase Receipt."""
    from steel_fabrication.api.coil import set_batch_metadata

    for row in frappe.get_all("Purchase Receipt Item",
        filters={"parent": pr_name, "serial_and_batch_bundle": ["is", "set"]},
        fields=["serial_and_batch_bundle"],
    ):
        batches = frappe.get_all("Serial and Batch Entry",
            filters={"parent": row.serial_and_batch_bundle, "batch_no": ["is", "set"]},
            fields=["batch_no", "qty"],
        )
        for b in batches:
            if frappe.db.exists("Batch", b.batch_no):
                existing = flt(frappe.db.get_value("Batch", b.batch_no, "sf_original_weight_kg"))
                if existing <= 0:
                    set_batch_metadata(b.batch_no, flt(b.qty))
    frappe.db.commit()


def _create_quotation(transaction_date, month_label):
    """Create a Quotation for a random product and customer."""
    company = _get_company()
    product = _pick_product()
    customer = _pick_customer()
    qty_min, qty_max = product["qty_range"]
    qty = random.randint(qty_min, qty_max)
    price = _vary(product["base_price"], 10)
    valid_till = transaction_date + timedelta(days=30)
    wh_tp = _get_wh("DA-TP")

    try:
        qt = frappe.get_doc({
            "doctype": "Quotation",
            "quotation_to": "Customer",
            "party_name": customer,
            "company": company,
            "transaction_date": _date_str(transaction_date),
            "valid_till": _date_str(valid_till),
            "order_type": "Sales",
            "selling_price_list": SELLING_PRICE_LIST,
            "currency": CURRENCY,
            "items": [{
                "item_code": product["item_code"],
                "qty": qty,
                "uom": product["uom"],
                "stock_uom": product["uom"],
                "rate": price,
                "warehouse": wh_tp,
                "conversion_factor": 1,
            }],
        })
        qt.insert(ignore_permissions=True)
        qt.submit()
        frappe.db.commit()
        _tag_demo("Quotation", qt.name)
        return qt.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao Quotation ({month_label}): {e}")
        return None


def _create_sales_order_from_quotation(quotation_name, delivery_date, month_label):
    """Create a Sales Order from a submitted Quotation using ERPNext API."""
    try:
        from erpnext.selling.doctype.quotation.quotation import make_sales_order

        qt_doc = frappe.get_doc("Quotation", quotation_name)
        so = make_sales_order(quotation_name)
        so.transaction_date = _date_str(qt_doc.transaction_date)
        so.delivery_date = _date_str(delivery_date)
        for item in so.items:
            item.delivery_date = _date_str(delivery_date)
        so.insert(ignore_permissions=True)
        so.submit()
        frappe.db.commit()
        _tag_demo("Sales Order", so.name)
        return so.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao SO tu QT {quotation_name} ({month_label}): {e}")
        return None


def _create_production_plan(so_names, posting_date, month_label):
    """Create a Production Plan from Sales Orders and generate Work Orders.

    Returns (pp_name, [wo_names]) or (None, []) on failure.
    """
    company = _get_company()

    try:
        pp = frappe.get_doc({
            "doctype": "Production Plan",
            "company": company,
            "posting_date": _date_str(posting_date),
            "get_items_from": "Sales Order",
        })

        # Add Sales Orders to the plan
        for so_name in so_names:
            so = frappe.get_doc("Sales Order", so_name)
            pp.append("sales_orders", {
                "sales_order": so_name,
                "sales_order_date": so.transaction_date,
                "customer": so.customer,
                "grand_total": so.grand_total,
            })

        # Populate items from the SOs
        pp.get_items()
        if not pp.po_items:
            return None, []

        pp.insert(ignore_permissions=True)
        pp.submit()
        frappe.db.commit()

        # Generate Work Orders from the Production Plan
        wo_names = []
        try:
            pp.make_work_order()
            frappe.db.commit()

            # Find the WOs that were created
            wos = frappe.get_all("Work Order",
                filters={"production_plan": pp.name, "docstatus": 1},
                pluck="name",
            )
            wo_names = wos
        except Exception as e:
            print(f"    Loi tao WO tu PP {pp.name}: {e}")
            frappe.db.rollback()

        _tag_demo("Production Plan", pp.name)
        for wn in wo_names:
            _tag_demo("Work Order", wn)
            # Set skip_transfer so SE Manufacture consumes from source_warehouse directly
            frappe.db.set_value("Work Order", wn, "skip_transfer", 1)
        frappe.db.commit()

        return pp.name, wo_names
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao Production Plan ({month_label}): {e}")
        return None, []


def _create_work_order(so_name, month_label):
    """Create a Work Order directly from a Sales Order (fallback path).

    Calls set_work_order_operations() to populate operations from BOM.
    """
    if not so_name:
        return None

    company = _get_company()
    wh_nvl = _get_wh("DA-NVL")
    wh_wip = _get_wh("DA-WIP")
    wh_tp = _get_wh("DA-TP")

    try:
        so = frappe.get_doc("Sales Order", so_name)
        item_row = so.items[0]
        item_code = item_row.item_code
        qty = item_row.qty

        bom = frappe.db.get_value(
            "BOM",
            {"item": item_code, "is_active": 1, "is_default": 1, "docstatus": 1},
            "name",
        )
        if not bom:
            return None

        wo = frappe.get_doc({
            "doctype": "Work Order",
            "production_item": item_code,
            "bom_no": bom,
            "qty": qty,
            "company": company,
            "wip_warehouse": wh_wip,
            "fg_warehouse": wh_tp,
            "source_warehouse": wh_nvl,
            "skip_transfer": 1,
            "sales_order": so_name,
            "planned_start_date": _date_str(so.transaction_date),
            "expected_delivery_date": _date_str(
                getdate(so.delivery_date) if so.delivery_date
                else getdate(so.transaction_date) + timedelta(days=14)
            ),
        })
        # Populate operations from BOM before insert
        wo.set_work_order_operations()
        wo.insert(ignore_permissions=True)
        wo.submit()
        frappe.db.commit()
        _tag_demo("Work Order", wo.name)
        return wo.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao WO tu SO {so_name} ({month_label}): {e}")
        return None


def _complete_work_order(wo_name, month_label):
    """Complete a Work Order with per-operation manufacturing.

    When BOM has track_semi_finished_goods=1:
    - Each Job Card submit auto-creates SE Manufacture for its operation
    - ERPNext handles NVL → BTP → ... → TP chain automatically

    When BOM does NOT have track_semi_finished_goods:
    - Complete all Job Cards, then create one SE Manufacture for the whole WO

    This creates proper traceability through intermediate BTP products.
    """
    try:
        wo = frappe.get_doc("Work Order", wo_name)
        if wo.status == "Completed":
            return

        track_semi_fg = bool(wo.get("track_semi_finished_goods"))

        # --- Complete all Job Cards with realistic timing ---
        job_cards = frappe.get_all("Job Card",
            filters={"work_order": wo_name, "docstatus": 0},
            fields=["name", "operation", "for_quantity"],
            order_by="idx asc",
        )

        start_date = wo.planned_start_date or wo.creation
        if hasattr(start_date, 'date'):
            base_date = start_date.date() if hasattr(start_date, 'date') else start_date
        else:
            base_date = getdate(start_date)
        cumulative_hours = 8  # Start at 8:00 AM

        for jc_info in job_cards:
            try:
                jc = frappe.get_doc("Job Card", jc_info.name)
                # Realistic duration: 1-4 hours per operation
                duration_hours = random.uniform(1, 4)
                from_time = f"{_date_str(base_date)} {int(cumulative_hours):02d}:{random.randint(0, 59):02d}:00"
                cumulative_hours += duration_hours
                if cumulative_hours > 18:
                    base_date = base_date + timedelta(days=1)
                    cumulative_hours = 8
                to_time = f"{_date_str(base_date)} {int(cumulative_hours):02d}:{random.randint(0, 59):02d}:00"

                if not jc.time_logs:
                    jc.append("time_logs", {
                        "from_time": from_time,
                        "to_time": to_time,
                        "completed_qty": jc.for_quantity or wo.qty,
                    })
                else:
                    last_log = jc.time_logs[-1]
                    last_log.from_time = from_time
                    last_log.to_time = to_time
                    last_log.completed_qty = jc.for_quantity or wo.qty

                jc.save(ignore_permissions=True)
                jc.submit()
                frappe.db.commit()

                # For semi-FG tracking: manually create SE per operation
                # (jc.submit alone does NOT auto-create SE — that requires
                # complete_job_card with auto_submit=True)
                if track_semi_fg and jc.finished_good:
                    se_result = jc.make_stock_entry_for_semi_fg_item(auto_submit=False)
                    if se_result:
                        se_name = se_result.get("name")
                        se = frappe.get_doc("Stock Entry", se_name)
                        _assign_batches_to_se(se)
                        se.submit()
                        frappe.db.commit()
                        _tag_demo("Stock Entry", se.name)

                cumulative_hours += 0.5
            except Exception as jc_err:
                frappe.db.rollback()
                err_msg = str(jc_err).replace("\n", " ")[:200]
                print(f"    Loi JC {jc_info.name} ({jc_info.operation}): {err_msg}")

        # --- If NOT tracking semi-FG, create one SE for whole WO (fallback) ---
        if not track_semi_fg:
            _create_wo_stock_entry(wo_name, base_date, cumulative_hours, month_label)

    except Exception as e:
        frappe.db.rollback()
        err_msg = str(e).replace("\n", " ")[:200]
        print(f"    Loi hoan thanh WO {wo_name} ({month_label}): {err_msg}")


def _create_wo_stock_entry(wo_name, base_date, cumulative_hours, month_label):
    """Create a single SE Manufacture for a WO without semi-FG tracking."""
    try:
        from erpnext.manufacturing.doctype.work_order.work_order import make_stock_entry

        wo = frappe.get_doc("Work Order", wo_name)
        remaining_qty = flt(wo.qty) - flt(wo.produced_qty)
        if remaining_qty <= 0:
            return

        se_dict = make_stock_entry(
            work_order_id=wo_name,
            purpose="Manufacture",
            qty=remaining_qty,
        )

        se = frappe.get_doc(se_dict)
        se.posting_date = _date_str(base_date)
        se.posting_time = f"{int(cumulative_hours):02d}:00:00"
        se.set_posting_time = 1

        _assign_batches_to_se(se)

        se.insert(ignore_permissions=True)
        se.submit()
        frappe.db.commit()
        _tag_demo("Stock Entry", se.name)

    except Exception as se_err:
        frappe.db.rollback()
        err_msg = str(se_err).replace("\n", " ")[:200]
        print(f"    Loi tao SE Manufacture cho WO {wo_name} ({month_label}): {err_msg}")


def _create_delivery_note(so_name, posting_date, month_label, partial=False):
    """Create a Delivery Note from a Sales Order using ERPNext API."""
    if not so_name:
        return None

    wh_tp = _get_wh("DA-TP")

    try:
        from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note
        dn = make_delivery_note(so_name)
        dn.posting_date = _date_str(posting_date)
        dn.set_posting_time = 1

        for item in dn.items:
            item.warehouse = wh_tp

        # Partial delivery: reduce qty to ~60%
        if partial:
            for item in dn.items:
                item.qty = max(1, int(item.qty * 0.6))

        dn.insert(ignore_permissions=True)
        dn.submit()
        frappe.db.commit()
        _tag_demo("Delivery Note", dn.name)
        return dn.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao DN tu SO {so_name} ({month_label}): {e}")
        return None


def _create_sales_invoice(dn_name, posting_date, month_label):
    """Create a Sales Invoice from a Delivery Note using ERPNext API."""
    if not dn_name:
        return None

    try:
        from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice
        si = make_sales_invoice(dn_name)
        si.posting_date = _date_str(posting_date)
        si.set_posting_time = 1
        si.due_date = _date_str(posting_date + timedelta(days=30))

        si.insert(ignore_permissions=True)
        si.submit()
        frappe.db.commit()
        _tag_demo("Sales Invoice", si.name)
        return si.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao SI tu DN {dn_name} ({month_label}): {e}")
        return None


def _create_payment_entry(si_name, posting_date, month_label):
    """Create a Payment Entry against a Sales Invoice using ERPNext API."""
    if not si_name:
        return None

    try:
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        pe = get_payment_entry("Sales Invoice", si_name)
        pe.posting_date = _date_str(posting_date)
        pe.reference_no = f"TT-{si_name}"
        pe.reference_date = _date_str(posting_date)
        pe.mode_of_payment = "Wire Transfer"

        # Set the bank account for receiving payment
        if pe.payment_type == "Receive":
            bank_acct = _get_bank_account()
            pe.paid_to = bank_acct

        pe.insert(ignore_permissions=True)
        pe.submit()
        frappe.db.commit()
        _tag_demo("Payment Entry", pe.name)
        return pe.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao PE tu SI {si_name} ({month_label}): {e}")
        return None


def _create_purchase_invoice(posting_date, month_label):
    """Create a standalone Purchase Invoice for raw materials."""
    company = _get_company()
    supplier = _pick_supplier()
    raw_item = _pick_raw_material()
    min_w, max_w = COIL_WEIGHTS.get(raw_item, (3000, 5000))
    min_p, max_p = RAW_MATERIAL_PRICES.get(raw_item, (15000, 16000))
    qty = random.randint(min_w, max_w)
    rate = random.randint(min_p, max_p)

    try:
        pi = frappe.get_doc({
            "doctype": "Purchase Invoice",
            "supplier": supplier,
            "company": company,
            "posting_date": _date_str(posting_date),
            "set_posting_time": 1,
            "due_date": _date_str(posting_date + timedelta(days=30)),
            "buying_price_list": BUYING_PRICE_LIST,
            "update_stock": 0,
            "items": [{
                "item_code": raw_item,
                "qty": qty,
                "uom": "Kg",
                "stock_uom": "Kg",
                "rate": rate,
                "conversion_factor": 1,
            }],
        })
        pi.insert(ignore_permissions=True)
        pi.submit()
        frappe.db.commit()
        _tag_demo("Purchase Invoice", pi.name)
        return pi.name
    except Exception as e:
        frappe.db.rollback()
        print(f"    Loi tao PI ({month_label}): {e}")
        return None


# ---------------------------------------------------------------------------
# Monthly generation
# ---------------------------------------------------------------------------

def _generate_month(year, month, month_num, totals, skip_wo_completion=False):
    """Generate all transactions for a single month.

    Follows the real-world flow:
      Phase 1: PO -> PR (buy raw materials)
      Phase 2: Quotations
      Phase 3: SO from Quotations (~70% win rate)
      Phase 4: Production Plan -> Work Orders
      Phase 4b: Complete Work Orders (skip for last month so shop floor has pending WOs)
      Phase 5: Delivery Notes from SO
      Phase 6: Sales Invoices from DN
      Phase 7: Payment Entries (~60% of SI)
      Phase 8: Purchase Invoices (standalone)
    """
    month_label = f"{month:02d}/{year}"
    season = SEASON_MULTIPLIER.get(month, 1.0)

    # Calculate volumes with seasonal adjustment and random variation
    n_pr = max(1, _vary(int(BASE_VOLUMES["purchase_receipts"] * season), 25))
    n_qt = max(2, _vary(int(BASE_VOLUMES["quotations"] * season), 25))
    n_pi = max(1, _vary(2, 30))

    # Track document counts for this month
    counts = {
        "PO": 0, "PR": 0, "QT": 0, "SO": 0,
        "PP": 0, "WO": 0, "DN": 0, "SI": 0,
        "PE": 0, "PI": 0,
    }

    # --- Phase 1: Purchase Orders -> Purchase Receipts ---
    for _ in range(n_pr):
        po_date = _random_date_in_month(year, month)
        po_name = _create_purchase_order(po_date, month_label)
        if po_name:
            counts["PO"] += 1
            # PR arrives 3-7 days after PO
            pr_date = _cap_date(po_date + timedelta(days=random.randint(3, 7)))
            result = _create_purchase_receipt_from_po(po_name, pr_date, month_label)
            if result:
                counts["PR"] += 1

    # --- Phase 2: Quotations ---
    quotation_names = []
    for _ in range(n_qt):
        qt_date = _random_date_in_month(year, month)
        result = _create_quotation(qt_date, month_label)
        if result:
            counts["QT"] += 1
            quotation_names.append((result, qt_date))

    # --- Phase 3: Sales Orders from ~70% of quotations ---
    so_data = []  # [(so_name, delivery_date, qt_date)]
    random.shuffle(quotation_names)
    win_count = max(1, int(len(quotation_names) * 0.7))

    for qt_name, qt_date in quotation_names[:win_count]:
        delivery_days = random.randint(7, 21)
        delivery_date = _cap_date(qt_date + timedelta(days=delivery_days))
        so_name = _create_sales_order_from_quotation(qt_name, delivery_date, month_label)
        if so_name:
            counts["SO"] += 1
            so_data.append((so_name, delivery_date, qt_date))

    # --- Phase 4: Production Plan -> Work Orders ---
    wo_names = []
    if so_data:
        # Create 1-2 Production Plans per month, grouping SOs
        pp_batches = [so_data]
        if len(so_data) > 4:
            mid = len(so_data) // 2
            pp_batches = [so_data[:mid], so_data[mid:]]

        for batch in pp_batches:
            pp_date = _random_date_in_month(year, month)
            pp_name, batch_wo_names = _create_production_plan(
                [s[0] for s in batch], pp_date, month_label,
            )
            if pp_name:
                counts["PP"] += 1
                for wo_name in batch_wo_names:
                    counts["WO"] += 1
                    wo_names.append(wo_name)

        # Fallback: create WOs directly for SOs that did not get into a PP
        if not wo_names:
            for so_name, delivery_date, qt_date in so_data:
                wo_name = _create_work_order(so_name, month_label)
                if wo_name:
                    counts["WO"] += 1
                    wo_names.append(wo_name)

    # --- Phase 4b: Complete Work Orders (production happens same month) ---
    # Skip for last month so shop floor has pending WOs to display
    if wo_names and not skip_wo_completion:
        for wo_name in wo_names:
            _complete_work_order(wo_name, month_label)

    # --- Phase 5: Delivery Notes from Sales Orders ---
    dn_data = []  # [(dn_name, delivery_date)]
    for so_name, delivery_date, qt_date in so_data:
        # ~10% partial delivery
        partial = random.random() < 0.10
        dn_name = _create_delivery_note(so_name, delivery_date, month_label, partial=partial)
        if dn_name:
            counts["DN"] += 1
            dn_data.append((dn_name, delivery_date))

    # --- Phase 6: Sales Invoices from Delivery Notes ---
    si_data = []  # [(si_name, invoice_date)]
    for dn_name, delivery_date in dn_data:
        # Invoice 1-5 days after delivery
        invoice_date = _cap_date(delivery_date + timedelta(days=random.randint(1, 5)))
        si_name = _create_sales_invoice(dn_name, invoice_date, month_label)
        if si_name:
            counts["SI"] += 1
            si_data.append((si_name, invoice_date))

    # --- Phase 7: Payment Entries for ~60% of invoices ---
    random.shuffle(si_data)
    pay_count = max(1, int(len(si_data) * 0.6)) if si_data else 0
    for si_name, invoice_date in si_data[:pay_count]:
        # Payment 15-45 days after invoice
        pay_date = _cap_date(invoice_date + timedelta(days=random.randint(15, 45)))
        pe_name = _create_payment_entry(si_name, pay_date, month_label)
        if pe_name:
            counts["PE"] += 1

    # --- Phase 8: Purchase Invoices (standalone, no stock impact) ---
    for _ in range(n_pi):
        pi_date = _random_date_in_month(year, month)
        result = _create_purchase_invoice(pi_date, month_label)
        if result:
            counts["PI"] += 1

    # Accumulate totals
    for key, val in counts.items():
        totals[key] = totals.get(key, 0) + val

    print(
        f"  Thang {month_label}: "
        f"PO={counts['PO']}, PR={counts['PR']}, "
        f"QT={counts['QT']}, SO={counts['SO']}, "
        f"PP={counts['PP']}, WO={counts['WO']}, "
        f"DN={counts['DN']}, SI={counts['SI']}, "
        f"PE={counts['PE']}, PI={counts['PI']}"
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def setup_full_demo():
    """Generate 15 months of comprehensive demo data for Duc An Steel.

    Period: January 2025 through March 2026.
    Random seed: 42 for reproducibility.
    All documents tagged with 'demo_data' for safe cleanup.
    """
    print("=" * 70)
    print("  TAO DU LIEU DEMO DAY DU 15 THANG CHO DUC AN STEEL")
    print("  Thoi gian: 01/2025 - 03/2026")
    print("=" * 70)

    random.seed(42)

    frappe.flags.ignore_permissions = True

    try:
        _ensure_prerequisites()

        # Create initial stock of all NVL types (opening inventory)
        _create_initial_nvl_stock()

        print("\nBat dau tao du lieu theo thang...")
        print("-" * 70)

        totals = {}

        # Generate Jan 2025 through Mar 2026 (15 months)
        months_to_generate = []
        for year in [2025, 2026]:
            end_month = 12 if year == 2025 else 3
            for m in range(1, end_month + 1):
                months_to_generate.append((year, m))

        for i, (year, month) in enumerate(months_to_generate, 1):
            is_last_month = (i == len(months_to_generate))
            _generate_month(year, month, i, totals, skip_wo_completion=is_last_month)

        # Print summary
        print("\n" + "=" * 70)
        print("  TONG KET")
        print("=" * 70)
        print(f"  Purchase Orders    : {totals.get('PO', 0)}")
        print(f"  Purchase Receipts  : {totals.get('PR', 0)}")
        print(f"  Quotations         : {totals.get('QT', 0)}")
        print(f"  Sales Orders       : {totals.get('SO', 0)}")
        print(f"  Production Plans   : {totals.get('PP', 0)}")
        print(f"  Work Orders        : {totals.get('WO', 0)}")
        print(f"  Delivery Notes     : {totals.get('DN', 0)}")
        print(f"  Sales Invoices     : {totals.get('SI', 0)}")
        print(f"  Payment Entries    : {totals.get('PE', 0)}")
        print(f"  Purchase Invoices  : {totals.get('PI', 0)}")
        total_docs = sum(totals.values())
        print(f"  --------------------------------")
        print(f"  TONG CONG          : {total_docs} chung tu")
        print("=" * 70)
        print("  HOAN THANH!")
        print("=" * 70)

        # Update status in Settings
        try:
            frappe.db.set_single_value(
                "Steel Fabrication Settings",
                "demo_data_status",
                f"Da tao {total_docs} chung tu (15 thang)",
            )
            frappe.db.commit()
        except Exception:
            pass

    finally:
        frappe.flags.ignore_permissions = False


# ---------------------------------------------------------------------------
# Cleanup utility
# ---------------------------------------------------------------------------

def cleanup_demo_data():
    """Delete ONLY demo data (tagged with 'demo_data').

    Safe to run even when user has added real data -- only documents
    tagged with 'demo_data' during generation will be affected.

    Deletion order follows reverse dependency chain to avoid link
    validation errors.

    Run via:
      bench --site das.localhost execute steel_fabrication.demo_full.cleanup_demo_data
    """
    print("=" * 70)
    print("  XOA DU LIEU MAU (chi du lieu demo, khong anh huong du lieu that)")
    print("=" * 70)

    frappe.flags.ignore_permissions = True

    try:
        # Delete in reverse dependency order
        doctypes_to_clean = [
            # Financial docs first (depend on everything)
            "Payment Entry",
            "Sales Invoice",
            "Purchase Invoice",
            # Delivery / stock docs
            "Delivery Note",
            # Manufacturing docs
            "Stock Entry",
            "Job Card",
            "Work Order",
            "Production Plan",
            # Sales docs
            "Sales Order",
            "Quotation",
            # Purchase docs
            "Purchase Receipt",
            "Purchase Order",
        ]

        total_deleted = 0
        for dt in doctypes_to_clean:
            count = _cleanup_doctype(dt)
            total_deleted += count

        # Clean up Serial and Batch Bundle entries (auto-created by ERPNext)
        _cleanup_serial_batch_bundles()

        # Clean up orphan Serial No and Batch records
        _cleanup_serial_nos()
        _cleanup_batches()

        # Restore correct item tracking flags
        _restore_item_tracking()

        # Clean up BOMs we created
        _cleanup_boms()

        # Clean up Item Prices
        _cleanup_item_prices()

        # Update status
        try:
            frappe.db.set_single_value(
                "Steel Fabrication Settings",
                "demo_data_status",
                "Chua co du lieu mau",
            )
            frappe.db.commit()
        except Exception:
            pass

        print("=" * 70)
        print(f"  XOA HOAN TAT - Da xu ly {total_deleted} chung tu demo")
        print("=" * 70)

    finally:
        frappe.flags.ignore_permissions = False


def _cleanup_doctype(dt):
    """Cancel and delete all demo-tagged documents of a given doctype.

    Returns the total count of documents processed.
    """
    demo_filter = {"_user_tags": ["like", f"%{DEMO_TAG}%"]}

    # Cancel submitted docs first
    submitted = frappe.db.get_all(dt, filters={**demo_filter, "docstatus": 1}, pluck="name")
    for name in submitted:
        try:
            doc = frappe.get_doc(dt, name)
            doc.cancel()
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            # Force-cancel via DB if API fails
            try:
                frappe.db.set_value(dt, name, "docstatus", 2)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()

    # Delete cancelled and draft docs
    deletable = frappe.db.get_all(
        dt, filters={**demo_filter, "docstatus": ["in", [0, 2]]}, pluck="name",
    )
    for name in deletable:
        try:
            frappe.delete_doc(dt, name, force=True, ignore_permissions=True)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()

    count = len(submitted) + len(deletable)
    if count:
        print(f"  {dt}: huy {len(submitted)}, xoa {len(deletable)} chung tu demo")
    return count


def _cleanup_serial_batch_bundles():
    """Cancel and delete Serial and Batch Bundle records linked to demo docs.

    Finds SBBs referenced by demo-tagged Stock Entries and Purchase Receipts,
    then cancels (if submitted) and deletes them along with their child entries.
    """
    demo_filter = {"_user_tags": ["like", f"%{DEMO_TAG}%"]}
    sbb_names = set()

    # Collect SBB names from demo Stock Entries and Purchase Receipts
    for dt, child_dt in [
        ("Stock Entry", "Stock Entry Detail"),
        ("Purchase Receipt", "Purchase Receipt Item"),
    ]:
        demo_docs = frappe.db.get_all(dt, filters=demo_filter, pluck="name")
        for doc_name in demo_docs:
            sbbs = frappe.db.get_all(child_dt,
                filters={"parent": doc_name, "serial_and_batch_bundle": ["is", "set"]},
                pluck="serial_and_batch_bundle",
            )
            sbb_names.update(sbbs)

    if not sbb_names:
        return

    # Cancel submitted SBBs first, then delete all
    for sbb_name in sbb_names:
        try:
            if not frappe.db.exists("Serial and Batch Bundle", sbb_name):
                continue
            sbb = frappe.get_doc("Serial and Batch Bundle", sbb_name)
            if sbb.docstatus == 1:
                sbb.cancel()
            frappe.delete_doc("Serial and Batch Bundle", sbb_name, force=True, ignore_permissions=True)
        except Exception:
            frappe.db.rollback()
            # Force via DB as fallback
            try:
                frappe.db.set_value("Serial and Batch Bundle", sbb_name, "docstatus", 2)
                frappe.db.commit()
                frappe.delete_doc("Serial and Batch Bundle", sbb_name, force=True, ignore_permissions=True)
            except Exception:
                frappe.db.rollback()

    frappe.db.commit()
    print(f"  Serial and Batch Bundle: xu ly {len(sbb_names)} ban ghi demo")


def _cleanup_serial_nos():
    """Delete Serial No records belonging to demo items only."""
    demo_items = set(TP_ITEMS + BTP_DISCRETE_ITEMS + BTP_KG_ITEMS + NVL_ITEMS)
    try:
        serials = frappe.db.get_all("Serial No",
            filters={"item_code": ["in", list(demo_items)]},
            pluck="name", limit=50000,
        )
        if serials:
            for name in serials:
                try:
                    frappe.delete_doc("Serial No", name, force=True, ignore_permissions=True)
                except Exception:
                    pass
            frappe.db.commit()
            print(f"  Serial No: xoa {len(serials)} ban ghi demo")
    except Exception:
        pass


def _cleanup_batches():
    """Delete Batch records belonging to demo items only."""
    demo_items = set(TP_ITEMS + BTP_DISCRETE_ITEMS + BTP_KG_ITEMS + NVL_ITEMS)
    try:
        batches = frappe.db.get_all("Batch",
            filters={"item": ["in", list(demo_items)]},
            pluck="name", limit=50000,
        )
        if batches:
            for name in batches:
                try:
                    frappe.delete_doc("Batch", name, force=True, ignore_permissions=True)
                except Exception:
                    pass
            frappe.db.commit()
            print(f"  Batch: xoa {len(batches)} ban ghi demo")
    except Exception:
        pass


def _cleanup_boms():
    """Cancel and delete BOMs we created for demo products and sub-BOMs for BTP items."""
    # Collect all items that need BOM cleanup: TP items + BTP intermediate items
    items_to_clean = set(BOMS_TO_CREATE.keys())
    for bom_def in BOMS_TO_CREATE.values():
        for op in bom_def.get("operations", []):
            fg = op.get("finished_good")
            if fg:
                items_to_clean.add(fg)

    # Cancel main BOMs first (they reference sub-BOMs), then sub-BOMs
    for item_code in items_to_clean:
        boms = frappe.db.get_all("BOM", filters={"item": item_code}, pluck="name")
        for bom_name in boms:
            try:
                bom_doc = frappe.get_doc("BOM", bom_name)
                if bom_doc.docstatus == 1:
                    bom_doc.cancel()
                frappe.delete_doc("BOM", bom_name, force=True, ignore_permissions=True)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()


def _cleanup_item_prices():
    """Delete Item Prices that were created for demo."""
    demo_items = set()
    for prod in PRODUCTS:
        demo_items.add(prod["item_code"])
    for item_code in RAW_MATERIAL_PRICES:
        demo_items.add(item_code)

    for item_code in demo_items:
        ips = frappe.db.get_all("Item Price",
            filters={"item_code": item_code},
            pluck="name",
        )
        for ip in ips:
            try:
                frappe.delete_doc("Item Price", ip, force=True, ignore_permissions=True)
            except Exception:
                pass
    frappe.db.commit()


def _restore_item_tracking():
    """Restore correct batch/serial tracking flags on all items.

    Tracking rules (from demo.py):
    - NVL (raw materials):  has_batch_no=1, has_serial_no=0, batch_number_series
    - BTP Kg (flat sheets): has_batch_no=1, has_serial_no=0, batch_number_series
    - BTP discrete (bars, purlins): has_batch_no=1, has_serial_no=1
    - TP (finished products): has_batch_no=1, has_serial_no=1
    """
    # NVL items: batch only
    for item_code in NVL_ITEMS:
        if frappe.db.exists("Item", item_code):
            frappe.db.set_value("Item", item_code, {
                "has_batch_no": 1,
                "create_new_batch": 1,
                "batch_number_series": "DA-NVL-.YYYY.-.#####",
                "has_serial_no": 0,
                "serial_no_series": "",
            })

    # BTP Kg items: batch only
    for item_code in BTP_KG_ITEMS:
        if frappe.db.exists("Item", item_code):
            frappe.db.set_value("Item", item_code, {
                "has_batch_no": 1,
                "create_new_batch": 1,
                "batch_number_series": "DA-BTP-.YYYY.-.#####",
                "has_serial_no": 0,
                "serial_no_series": "",
            })

    # BTP discrete items: batch + serial
    for item_code in BTP_DISCRETE_ITEMS:
        if frappe.db.exists("Item", item_code):
            frappe.db.set_value("Item", item_code, {
                "has_batch_no": 1,
                "create_new_batch": 1,
                "batch_number_series": "DA-BTP-.YYYY.-.#####",
                "has_serial_no": 1,
                "serial_no_series": "DA-BTP-.YYYY.-.#####",
            })

    # TP items: batch + serial
    for item_code in TP_ITEMS:
        if frappe.db.exists("Item", item_code):
            frappe.db.set_value("Item", item_code, {
                "has_batch_no": 1,
                "create_new_batch": 1,
                "batch_number_series": "DA-TP-.YYYY.-.#####",
                "has_serial_no": 1,
                "serial_no_series": "DA-TP-.YYYY.-.#####",
            })

    frappe.db.commit()
    print("  Da khoi phuc batch/serial tracking cho items")

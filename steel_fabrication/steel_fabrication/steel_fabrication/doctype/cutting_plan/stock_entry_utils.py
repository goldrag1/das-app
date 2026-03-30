"""Stock Entry and Journal Entry creation for Cutting Plan completion.

Creates:
1. Material Issue — consume input batch (qty → 0)
2. Material Receipt — for each output line (except Hao hụt)
3. Journal Entry — for Hao hụt (debit loss account, credit stock account)
"""

import frappe
from frappe import _
from frappe.utils import flt

from .batch_utils import create_output_batch


def create_cutting_plan_stock_entries(cutting_plan):
    """Create all stock entries for a completed Cutting Plan.

    Args:
        cutting_plan: Cutting Plan document (status about to become Completed)
    """
    doc = cutting_plan

    # Get input valuation rate
    input_rate = _get_batch_valuation_rate(
        doc.input_item, doc.input_batch, doc.input_warehouse, doc.company
    )

    # 1. Material Issue — consume input
    _create_material_issue(doc, input_rate)

    # 2. Material Receipt — for each output (except Hao hụt)
    for row in doc.items:
        if row.output_type == "Hao hụt":
            continue
        _create_material_receipt(doc, row, input_rate)

    # 3. Journal Entry — for Hao hụt
    waste_rows = [r for r in doc.items if r.output_type == "Hao hụt"]
    if waste_rows:
        _create_waste_journal_entry(doc, waste_rows, input_rate)


def _get_batch_valuation_rate(item_code, batch_no, warehouse, company):
    """Get the valuation rate for a batch in a warehouse.

    Uses the average incoming rate from Stock Ledger Entry.
    Falls back to item valuation rate.
    """
    rate = frappe.db.sql(
        """
        SELECT valuation_rate
        FROM `tabStock Ledger Entry`
        WHERE item_code = %s AND batch_no = %s AND warehouse = %s
            AND is_cancelled = 0
        ORDER BY posting_date DESC, posting_time DESC, creation DESC
        LIMIT 1
        """,
        (item_code, batch_no, warehouse),
        as_dict=True,
    )
    if rate and flt(rate[0].valuation_rate) > 0:
        return flt(rate[0].valuation_rate)

    # Fallback: item valuation rate
    return flt(frappe.db.get_value("Item", item_code, "valuation_rate"))


def _create_material_issue(doc, rate):
    """Create Material Issue Stock Entry to consume input batch entirely."""
    weight_kg = flt(doc.input_weight_kg)
    if weight_kg <= 0:
        frappe.throw(_("Trọng lượng input phải > 0"))

    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = "Material Issue"
    se.company = doc.company
    se.posting_date = doc.posting_date
    se.set_posting_time = 1
    se.posting_time = frappe.utils.nowtime()

    se.append("items", {
        "item_code": doc.input_item,
        "s_warehouse": doc.input_warehouse,
        "qty": weight_kg,
        "basic_rate": rate,
        "batch_no": doc.input_batch,
        "use_serial_batch_fields": 1,
    })

    se.cutting_plan = doc.name  # custom link field (added via fixture if needed)
    se.flags.ignore_permissions = True
    se.insert()

    # ERPNext v16: insert may create SBB from batch_no. Clear batch_no
    # before submit to avoid "SBB already created" validation error.
    for row in se.items:
        if row.serial_and_batch_bundle and row.batch_no:
            row.batch_no = None

    se.submit()

    return se.name


def _create_material_receipt(doc, row, input_rate):
    """Create Material Receipt for one output line."""
    weight = flt(row.actual_weight_kg) or flt(row.weight_kg)
    if weight <= 0:
        return

    # Create output batch with metadata inheritance
    batch_name = create_output_batch(doc, row)
    if not batch_name:
        return

    if not row.target_warehouse:
        frappe.throw(
            _("Dòng {0}: Kho đích là bắt buộc cho {1}").format(
                row.idx, row.output_type
            )
        )

    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = "Material Receipt"
    se.company = doc.company
    se.posting_date = doc.posting_date
    se.set_posting_time = 1
    se.posting_time = frappe.utils.nowtime()

    se.append("items", {
        "item_code": row.item_code,
        "t_warehouse": row.target_warehouse,
        "qty": weight,
        "basic_rate": input_rate,
        "batch_no": batch_name,
        "use_serial_batch_fields": 1,
    })

    se.flags.ignore_permissions = True
    se.insert()

    # ERPNext v16: insert may create SBB from batch_no. Clear batch_no
    # before submit to avoid "SBB already created" validation error.
    for item in se.items:
        if item.serial_and_batch_bundle and item.batch_no:
            item.batch_no = None

    se.submit()

    return se.name


def _create_waste_journal_entry(doc, waste_rows, input_rate):
    """Create Journal Entry for hao hụt — debit loss account, credit stock account.

    Hao hụt doesn't go to stock. It's an expense:
    Dr TK 632 (Giá vốn / loss account)
    Cr TK 152 (Kho NVL / stock account of input warehouse)
    """
    total_waste_kg = sum(
        flt(r.actual_weight_kg) or flt(r.weight_kg) for r in waste_rows
    )
    if total_waste_kg <= 0:
        return

    waste_value = flt(total_waste_kg * input_rate, 2)
    if waste_value <= 0:
        return

    settings = frappe.get_cached_doc("Steel Fabrication Settings")
    loss_account = settings.get("cp_loss_account")
    if not loss_account:
        frappe.throw(
            _("Cài đặt 'Tài khoản hao hụt Lệnh Xả' trong Steel Fabrication Settings")
        )

    # Get stock account for input warehouse
    stock_account = frappe.db.get_value(
        "Warehouse", doc.input_warehouse, "account"
    )
    if not stock_account:
        # Fallback: get default stock account
        stock_account = frappe.db.get_value(
            "Company", doc.company, "default_inventory_account"
        )

    if not stock_account:
        frappe.throw(_("Không tìm thấy tài khoản kho cho {0}").format(doc.input_warehouse))

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Journal Entry"
    je.company = doc.company
    je.posting_date = doc.posting_date
    je.user_remark = _("Hao hụt Lệnh Xả {0}: {1} kg").format(doc.name, total_waste_kg)

    # Debit loss account
    je.append("accounts", {
        "account": loss_account,
        "debit_in_account_currency": waste_value,
        "cost_center": frappe.db.get_value("Company", doc.company, "cost_center"),
    })

    # Credit stock account
    je.append("accounts", {
        "account": stock_account,
        "credit_in_account_currency": waste_value,
        "cost_center": frappe.db.get_value("Company", doc.company, "cost_center"),
    })

    je.flags.ignore_permissions = True
    je.insert()
    je.submit()

    return je.name

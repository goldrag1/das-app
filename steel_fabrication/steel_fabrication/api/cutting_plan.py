"""Cutting Plan API — whitelisted endpoints for Shop Floor and Desk.

Thin wrappers around the Cutting Plan document methods.
"""

import frappe
from frappe import _
from frappe.utils import flt


@frappe.whitelist()
def get_cutting_plans(status=None, limit=20):
    """Get list of Cutting Plans for shop floor display.

    Args:
        status: Filter by status (optional)
        limit: Max results (default 20)

    Returns:
        list of dicts with CP summary data
    """
    filters = {"docstatus": ["!=", 2]}
    if status:
        filters["status"] = status

    plans = frappe.get_all(
        "Cutting Plan",
        filters=filters,
        fields=[
            "name", "status", "input_batch", "input_item",
            "steel_type", "thickness_mm", "input_width_mm",
            "input_length_m", "input_weight_kg",
            "total_output_weight_kg", "waste_pct",
            "posting_date", "owner",
        ],
        order_by="creation desc",
        limit_page_length=int(limit),
    )

    # Add output summary for each CP
    for cp in plans:
        cp["output_count"] = frappe.db.count(
            "Cutting Plan Item",
            {"parent": cp["name"], "output_type": ["!=", "Hao hụt"]},
        )

    return plans


@frappe.whitelist()
def get_cutting_plan_detail(name):
    """Get full Cutting Plan with items for detail view.

    Args:
        name: Cutting Plan name

    Returns:
        dict with full CP data + items
    """
    doc = frappe.get_doc("Cutting Plan", name)
    doc.check_permission("read")
    return doc.as_dict()


@frappe.whitelist()
def start_cutting_plan(name):
    """Transition CP from Submitted → In Progress.

    Args:
        name: Cutting Plan name
    """
    doc = frappe.get_doc("Cutting Plan", name)
    doc.check_permission("write")
    doc.start_cutting()
    return {"status": doc.status}


@frappe.whitelist()
def complete_cutting_plan(name, items=None):
    """Complete CP: create stock entries, batches, accounting.

    Args:
        name: Cutting Plan name
        items: Optional JSON list of updated output items
               (if worker adjusted quantities)
    """
    doc = frappe.get_doc("Cutting Plan", name)
    doc.check_permission("write")

    # Update items if provided (worker adjustments)
    if items:
        import json

        if isinstance(items, str):
            items = json.loads(items)
        _update_items(doc, items)
        doc.save()

    doc.complete_cutting()
    return {
        "status": doc.status,
        "output_batches": [
            {"idx": r.idx, "output_type": r.output_type, "output_batch": r.output_batch}
            for r in doc.items
            if r.output_batch
        ],
    }


@frappe.whitelist()
def create_next_cutting_plan(parent_cp, output_batch):
    """Create a new Draft CP linked to a completed CP's output batch.

    Used for chain operations (slit → cut).

    Args:
        parent_cp: Parent Cutting Plan name
        output_batch: Batch from parent CP's output to use as input

    Returns:
        dict with name of the new Draft CP
    """
    parent = frappe.get_doc("Cutting Plan", parent_cp)
    parent.check_permission("read")

    batch = frappe.get_doc("Batch", output_batch)

    new_cp = frappe.new_doc("Cutting Plan")
    new_cp.input_batch = output_batch
    new_cp.input_warehouse = _find_batch_warehouse(output_batch)
    new_cp.parent_cutting_plan = parent_cp
    new_cp.chain_id = parent.chain_id or parent.name
    new_cp.company = parent.company
    new_cp.flags.ignore_permissions = True
    new_cp.insert()

    return {"name": new_cp.name}


def _update_items(doc, items_data):
    """Update CP items from worker adjustments."""
    for item_data in items_data:
        idx = item_data.get("idx")
        if not idx:
            continue
        for row in doc.items:
            if row.idx == int(idx):
                for field in ("qty", "actual_weight_kg", "width_mm", "length_m"):
                    if field in item_data:
                        row.set(field, item_data[field])
                break


@frappe.whitelist()
def create_cutting_plan(input_batch, input_warehouse, company, items, parent_cutting_plan=None):
    """Create a new Cutting Plan from Shop Floor.

    Args:
        input_batch: Batch name (input coil/sheet)
        input_warehouse: Source warehouse
        company: Company name
        items: JSON list of output items [{output_type, item_code, width_mm, length_m, qty, target_warehouse}]
        parent_cutting_plan: Optional parent CP for chain

    Returns:
        dict with name, status of the new CP
    """
    import json

    if isinstance(items, str):
        items = json.loads(items)

    doc = frappe.new_doc("Cutting Plan")
    doc.input_batch = input_batch
    doc.input_warehouse = input_warehouse
    doc.company = company
    if parent_cutting_plan:
        doc.parent_cutting_plan = parent_cutting_plan

    for row in items:
        doc.append("items", {
            "output_type": row.get("output_type"),
            "item_code": row.get("item_code"),
            "width_mm": flt(row.get("width_mm")),
            "length_m": flt(row.get("length_m")),
            "qty": row.get("qty") or 1,
            "actual_weight_kg": flt(row.get("actual_weight_kg")),
            "target_warehouse": row.get("target_warehouse") or input_warehouse,
        })

    doc.flags.ignore_permissions = True
    doc.insert()
    doc.submit()

    return {"name": doc.name, "status": doc.status}


@frappe.whitelist()
def search_batch_for_cp(query="", limit=10):
    """Search batches with steel dimensions for Cutting Plan input.

    Returns batches that have sf_steel_type set and remaining stock > 0.
    """
    query_like = f"%{query}%"
    limit = int(limit)

    results = frappe.db.sql(
        """
        SELECT
            b.name as batch_no, b.item as item_code,
            IFNULL(i.item_name, b.item) as item_name,
            b.sf_steel_type as steel_type,
            b.sf_thickness_mm as thickness_mm,
            b.sf_width_mm as width_mm,
            b.sf_original_length_m as length_m,
            b.sf_original_weight_kg as weight_kg
        FROM `tabBatch` b
        INNER JOIN `tabItem` i ON i.name = b.item
        WHERE (b.name LIKE %s OR b.item LIKE %s OR IFNULL(i.item_name, '') LIKE %s)
            AND IFNULL(b.disabled, 0) = 0
        ORDER BY b.creation DESC
        LIMIT %s
        """,
        (query_like, query_like, query_like, limit),
        as_dict=True,
    )

    # Filter to batches with remaining stock
    final = []
    for b in results:
        remaining = _get_batch_remaining(b.batch_no)
        if remaining > 0:
            b["remaining_kg"] = remaining
            b["warehouse"] = _find_batch_warehouse(b.batch_no)
            final.append(b)

    return final


def _get_batch_remaining(batch_no):
    """Get remaining qty for a batch across all warehouses."""
    result = frappe.db.sql(
        """
        SELECT SUM(sbe.qty) as qty
        FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.batch_no = %s AND sbe.is_cancelled = 0
        """,
        (batch_no,),
    )
    return flt(result[0][0]) if result and result[0][0] else 0


def _find_batch_warehouse(batch_no):
    """Find the warehouse where a batch currently has stock."""
    result = frappe.db.sql(
        """
        SELECT sbe.warehouse, SUM(sbe.qty) as qty
        FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.batch_no = %s AND sbe.is_cancelled = 0
        GROUP BY sbe.warehouse
        HAVING qty > 0
        ORDER BY qty DESC
        LIMIT 1
        """,
        (batch_no,),
        as_dict=True,
    )
    return result[0].warehouse if result else None

"""NVL (raw material) estimate for Sales Order items.

Calculates how much raw steel coil is needed to fulfill an SO,
based on Item dimensions (sf_unfolded_width_mm, sf_thickness_mm, sf_steel_type)
and Steel Barem density. Checks current inventory and reports shortages.
"""

import frappe
from frappe import _
from frappe.utils import flt


@frappe.whitelist()
def get_nvl_estimate(sales_order):
    """Calculate NVL requirements for a Sales Order.

    For each SO item with steel dimensions, calculates:
    - Weight per unit = product_length × (unfolded_width/1000) × thickness × density
    - Total NVL = weight_per_unit × qty × (1 + loss_pct/100)
    - Available stock matching steel_type + thickness + min_width

    Args:
        sales_order: Sales Order name

    Returns:
        dict with items (per-item estimates) and summary (totals + shortages)
    """
    so = frappe.get_doc("Sales Order", sales_order)
    settings = frappe.get_cached_doc("Steel Fabrication Settings")
    loss_pct = flt(settings.get("so_estimate_loss_pct")) or 3.0

    estimates = []
    for row in so.items:
        item = frappe.get_cached_doc("Item", row.item_code)
        width = flt(item.get("sf_unfolded_width_mm"))
        thickness = flt(item.get("sf_thickness_mm"))
        steel_type = item.get("sf_steel_type")

        if not (width and thickness and steel_type):
            continue

        density = flt(frappe.db.get_value("Steel Barem", steel_type, "density"))
        if not density:
            continue

        product_length = flt(item.get("sf_product_length_m")) or flt(row.get("sf_length_m"))
        if not product_length:
            continue

        weight_per_unit = product_length * (width / 1000) * thickness * density
        total_nvl = weight_per_unit * flt(row.qty)
        total_with_loss = total_nvl * (1 + loss_pct / 100)

        # Check available stock
        available = _get_matching_stock(steel_type, thickness, width)

        estimates.append({
            "item_code": row.item_code,
            "item_name": row.item_name,
            "qty": row.qty,
            "weight_per_unit": flt(weight_per_unit, 2),
            "total_nvl_kg": flt(total_nvl, 1),
            "total_with_loss_kg": flt(total_with_loss, 1),
            "steel_type": steel_type,
            "thickness_mm": thickness,
            "min_width_mm": width,
            "available_kg": flt(available, 1),
            "shortage_kg": max(0, flt(total_with_loss - available, 1)),
            "sufficient": available >= total_with_loss,
        })

    return {
        "items": estimates,
        "loss_pct": loss_pct,
        "total_nvl_kg": sum(e["total_with_loss_kg"] for e in estimates),
        "has_shortage": any(not e["sufficient"] for e in estimates),
    }


def _get_matching_stock(steel_type, thickness_mm, min_width_mm):
    """Get total available stock matching steel criteria."""
    result = frappe.db.sql(
        """
        SELECT SUM(sbe.qty) as qty
        FROM `tabBatch` b
        INNER JOIN `tabSerial and Batch Entry` sbe
            ON sbe.batch_no = b.name AND sbe.is_cancelled = 0
        WHERE b.sf_steel_type = %s
            AND b.sf_thickness_mm = %s
            AND b.sf_width_mm >= %s
            AND b.disabled = 0
        HAVING qty > 0
        """,
        (steel_type, flt(thickness_mm), flt(min_width_mm)),
    )
    return flt(result[0][0]) if result and result[0][0] else 0

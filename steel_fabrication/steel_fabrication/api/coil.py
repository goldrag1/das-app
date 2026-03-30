"""Batch-based coil metadata and smart coil suggestion.

Coil tracking uses ERPNext native Batch qty as remaining weight.
Static metadata (original weight, length, weight per meter) is stored
on Batch custom fields, set once when Purchase Receipt is submitted.

ERPNext v16 stores batch qty in Serial and Batch Entry (not SLE.batch_no),
so all queries go through tabSerial and Batch Entry.

This module provides:
- set_batch_metadata(): set static fields on a batch (called from PR hook)
- get_batch_remaining_weight(): read current batch qty from Serial and Batch Entry
- suggest_coils(): find available coil batches for a Work Order (FIFO)
"""

import frappe
from frappe import _


@frappe.whitelist()
def set_batch_metadata(batch_no, weight_kg=None, length_m=None,
                       width_mm=None, thickness_mm=None, steel_type=None,
                       generation=0):
    """Set dimensional metadata on a Batch.

    Called from Purchase Receipt hook (generation=0) and
    Cutting Plan completion (generation=N).

    Args:
        batch_no: Batch name
        weight_kg: Original weight in kg (optional)
        length_m: Original length in meters (optional)
        width_mm: Coil width in mm (optional)
        thickness_mm: Steel thickness in mm (optional)
        steel_type: Steel Barem link (optional)
        generation: 0 = purchased, 1+ = output of Cutting Plan
    """
    if not frappe.db.exists("Batch", batch_no):
        return

    updates = {}

    weight_kg = frappe.utils.flt(weight_kg)
    if weight_kg > 0:
        updates["sf_original_weight_kg"] = weight_kg

    length_m = frappe.utils.flt(length_m)
    if length_m > 0:
        updates["sf_original_length_m"] = length_m

    if weight_kg > 0 and length_m > 0:
        updates["sf_weight_per_meter"] = weight_kg / length_m

    if width_mm is not None:
        updates["sf_width_mm"] = frappe.utils.flt(width_mm)
    if thickness_mm is not None:
        updates["sf_thickness_mm"] = frappe.utils.flt(thickness_mm)
    if steel_type is not None:
        updates["sf_steel_type"] = steel_type
    updates["sf_generation"] = frappe.utils.cint(generation)

    if updates:
        frappe.db.set_value("Batch", batch_no, updates, update_modified=False)


def get_batch_remaining_weight(batch_no, warehouse=None):
    """Get remaining weight (= batch qty) for a coil batch.

    Uses Serial and Batch Entry (ERPNext v16 model) to compute
    current batch balance. SBE.qty is positive for inward, negative
    for outward transactions.

    Args:
        batch_no: Batch name
        warehouse: Optional warehouse filter

    Returns:
        Remaining weight in kg (float)
    """
    result = frappe.db.sql(
        """
        SELECT SUM(sbe.qty) AS qty
        FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.batch_no = %s
            AND sbe.is_cancelled = 0
        {warehouse_filter}
        """.format(
            warehouse_filter="AND sbe.warehouse = %s" if warehouse else ""
        ),
        (batch_no, warehouse) if warehouse else (batch_no,),
        as_dict=True,
    )

    return frappe.utils.flt(result[0].qty) if result else 0


@frappe.whitelist()
def suggest_coils(item_code, warehouse, required_weight=0):
    """Suggest coil batches for a Work Order, ordered FIFO by creation date.

    Returns batches with remaining qty above scrap threshold.

    Args:
        item_code: Raw material item code (coil item)
        warehouse: Source warehouse
        required_weight: Target weight needed (informational)

    Returns:
        list of dicts with batch_no, remaining_weight, original_weight, item_code
    """
    required_weight = frappe.utils.flt(required_weight)
    settings = frappe.get_cached_doc("Steel Fabrication Settings")
    scrap_threshold = frappe.utils.flt(settings.default_scrap_threshold_kg) or 5.0

    coils = frappe.db.sql(
        """
        SELECT
            b.name AS batch_no,
            b.item AS item_code,
            b.sf_original_weight_kg AS original_weight,
            b.sf_weight_per_meter,
            b.creation,
            SUM(sbe.qty) AS remaining_weight
        FROM `tabBatch` b
        INNER JOIN `tabSerial and Batch Entry` sbe
            ON sbe.batch_no = b.name
            AND sbe.is_cancelled = 0
            AND sbe.warehouse = %s
        WHERE b.item = %s
            AND b.disabled = 0
        GROUP BY b.name
        HAVING remaining_weight > %s
        ORDER BY b.creation ASC
        """,
        (warehouse, item_code, scrap_threshold),
        as_dict=True,
    )

    return coils

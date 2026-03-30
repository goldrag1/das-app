"""Purchase Receipt doc_events hooks for batch metadata setup.

When a Purchase Receipt is submitted, this sets static metadata
(original weight, length, weight per meter) on each auto-created batch.
Uses ERPNext v16 Serial and Batch Bundle model.
"""

import frappe
from frappe import _


def on_submit(doc, method):
    """Hook: Purchase Receipt on_submit.

    For each item row with batch tracking:
    - Find auto-created batches from Serial and Batch Bundle
    - Set sf_original_weight_kg, sf_original_length_m, sf_weight_per_meter
    """
    for row in doc.items:
        if not row.serial_and_batch_bundle:
            continue

        has_batch = frappe.db.get_value("Item", row.item_code, "has_batch_no")
        if not has_batch:
            continue

        batches = _get_batches_from_bundle(row.serial_and_batch_bundle)
        if not batches:
            continue

        total_length = _get_total_length(row)

        for batch_info in batches:
            weight_kg = frappe.utils.flt(batch_info.qty)
            length_m = None
            if total_length and len(batches) == 1:
                length_m = total_length
            elif total_length and weight_kg > 0:
                total_weight = sum(frappe.utils.flt(b.qty) for b in batches)
                if total_weight > 0:
                    length_m = total_length * (weight_kg / total_weight)

            _set_metadata(batch_info.batch_no, weight_kg, length_m, row)


def _get_batches_from_bundle(bundle_name):
    """Extract batch entries from a Serial and Batch Bundle."""
    return frappe.db.get_all(
        "Serial and Batch Entry",
        filters={"parent": bundle_name, "batch_no": ["is", "set"]},
        fields=["batch_no", "qty"],
    )


def _get_total_length(row):
    """Get total length from the Purchase Receipt Item row."""
    if row.get("sf_total_length_m"):
        return frappe.utils.flt(row.sf_total_length_m)

    uom = (row.uom or "").strip().lower()
    length_uoms = {"m", "meter", "meters", "metre", "metres"}
    if uom in length_uoms:
        return frappe.utils.flt(row.qty)

    return None


def _set_metadata(batch_no, weight_kg, length_m=None, item_row=None):
    """Set initial metadata on a batch via coil API."""
    from steel_fabrication.api.coil import set_batch_metadata

    width_mm = frappe.utils.flt(item_row.get("sf_width_mm")) if item_row else None
    thickness_mm = frappe.utils.flt(item_row.get("sf_thickness_mm")) if item_row else None
    steel_type = item_row.get("sf_steel_type") if item_row else None

    set_batch_metadata(
        batch_no=batch_no,
        weight_kg=weight_kg,
        length_m=length_m,
        width_mm=width_mm,
        thickness_mm=thickness_mm,
        steel_type=steel_type,
        generation=0,
    )

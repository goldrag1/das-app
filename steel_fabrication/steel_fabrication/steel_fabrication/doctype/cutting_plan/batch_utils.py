"""Batch creation and metadata inheritance for Cutting Plan outputs.

When a Cutting Plan completes, each output line (except Hao hụt) creates
a new Batch with metadata inherited from the input batch + dimensions
from the output line.
"""

import frappe
from frappe.utils import flt


def create_output_batch(cutting_plan, row):
    """Create a new Batch for a Cutting Plan output line.

    Args:
        cutting_plan: The parent Cutting Plan document
        row: A Cutting Plan Item row

    Returns:
        Batch name (str)
    """
    if row.output_type == "Hao hụt":
        return None

    if not row.item_code:
        frappe.throw(
            frappe._("Dòng {0}: Item là bắt buộc cho output loại {1}").format(
                row.idx, row.output_type
            )
        )

    batch = frappe.new_doc("Batch")
    batch.item = row.item_code
    batch.batch_qty = 0  # Will be set by Stock Entry
    batch.flags.ignore_permissions = True
    batch.insert()

    # Set metadata on the new batch
    weight = flt(row.actual_weight_kg) or flt(row.weight_kg)
    qty = max(row.qty or 1, 1)
    per_unit_weight = flt(weight / qty, 2) if qty > 1 else weight

    updates = {
        "sf_steel_type": cutting_plan.steel_type,
        "sf_thickness_mm": flt(cutting_plan.thickness_mm),
        "sf_width_mm": flt(row.width_mm),
        "sf_source_cutting_plan": cutting_plan.name,
        "sf_generation": _get_next_generation(cutting_plan.input_batch),
    }

    # Set weight/length for coil-like outputs (NVL dư, BTP with length)
    if flt(row.length_m) > 0 and qty == 1:
        updates["sf_original_length_m"] = flt(row.length_m)
        updates["sf_original_weight_kg"] = weight
        if flt(row.length_m) > 0:
            updates["sf_weight_per_meter"] = flt(weight / row.length_m, 4)

    frappe.db.set_value("Batch", batch.name, updates, update_modified=False)

    # Update the row with the new batch name
    row.db_set("output_batch", batch.name)

    return batch.name


def _get_next_generation(input_batch):
    """Get generation number for output batch = input generation + 1."""
    gen = frappe.db.get_value("Batch", input_batch, "sf_generation") or 0
    return int(gen) + 1

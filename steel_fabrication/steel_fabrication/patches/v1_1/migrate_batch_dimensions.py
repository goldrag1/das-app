"""Backfill sf_width_mm, sf_thickness_mm, sf_steel_type, sf_generation on existing Batches.

3-step hybrid migration:
1. Auto-backfill thickness + steel_type from Item master
2. Auto-backfill width for original coils (generation=0) from Item
3. Batches with no Item match or cuon du: left blank for manual entry
"""
import frappe
from frappe.utils import flt, cint


def execute():
    # Check if the new columns exist yet (they come from fixtures, synced during same migrate)
    batch_columns = {
        row[0]
        for row in frappe.db.sql("SHOW COLUMNS FROM `tabBatch`")
    }
    if "sf_width_mm" not in batch_columns:
        # Columns not yet created — fixtures haven't synced yet.
        # This patch will be retried on next migrate after fixtures create the columns.
        print("Batch migration: deferred — sf_width_mm column not yet created")
        return

    item_columns = {
        row[0]
        for row in frappe.db.sql("SHOW COLUMNS FROM `tabItem`")
    }
    if "sf_thickness_mm" not in item_columns:
        print("Batch migration: deferred — Item sf_ columns not yet created")
        return

    # Get all batches that have sf_original_weight_kg set (steel batches)
    batches = frappe.db.sql("""
        SELECT b.name, b.item, b.sf_width_mm, b.sf_thickness_mm,
               b.sf_steel_type, b.sf_source_cutting_plan, b.sf_generation
        FROM `tabBatch` b
        WHERE b.sf_original_weight_kg > 0
    """, as_dict=True)

    updated = 0
    skipped = 0

    for b in batches:
        # Skip if already has width (already migrated)
        if flt(b.sf_width_mm) > 0 and b.sf_thickness_mm and b.sf_steel_type:
            skipped += 1
            continue

        # Get Item master data
        item_data = frappe.db.get_value("Item", b.item, [
            "sf_thickness_mm", "sf_steel_type", "sf_unfolded_width_mm"
        ], as_dict=True)

        if not item_data:
            skipped += 1
            continue

        updates = {}

        # Step 1: Always backfill thickness + steel_type from Item
        if not b.sf_thickness_mm and item_data.sf_thickness_mm:
            updates["sf_thickness_mm"] = flt(item_data.sf_thickness_mm)
        if not b.sf_steel_type and item_data.sf_steel_type:
            updates["sf_steel_type"] = item_data.sf_steel_type

        # Step 2: Backfill width for original coils (no source CP)
        if not flt(b.sf_width_mm) and not b.sf_source_cutting_plan:
            if item_data.sf_unfolded_width_mm:
                updates["sf_width_mm"] = flt(item_data.sf_unfolded_width_mm)

        # Step 3: Set generation = 0 for all existing batches
        if not cint(b.sf_generation):
            updates["sf_generation"] = 0

        if updates:
            frappe.db.set_value("Batch", b.name, updates, update_modified=False)
            updated += 1
        else:
            skipped += 1

    frappe.db.commit()
    print(f"Batch migration: {updated} updated, {skipped} skipped")

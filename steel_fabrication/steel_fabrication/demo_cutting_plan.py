"""Demo data for Cutting Plan (Lệnh Xả) model.

Creates demo data to showcase the Cutting Plan workflow:
  - Item dimension metadata (sf_ fields)
  - New BTP items for slit strips
  - Batch metadata on existing batches
  - Purchase Receipts with coils
  - Cutting Plans (simple slit, cut-to-length, chained)
  - Steel Fabrication Settings for CP

Run via:
  bench --site das.localhost execute steel_fabrication.demo_cutting_plan.setup_cutting_plan_demo

Cleanup:
  bench --site das.localhost execute steel_fabrication.demo_cutting_plan.cleanup_cutting_plan_demo
"""

import frappe
from frappe.utils import flt, today, nowdate
from datetime import date


DEMO_TAG = "cp_demo"

# Item dimension definitions
ITEM_DIMENSIONS = {
    "NVL-HRC-200-1250":      {"sf_thickness_mm": 2.0,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 1250},
    "NVL-GI-095-1000":       {"sf_thickness_mm": 0.95, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 1000},
    "NVL-GI-115-1219":       {"sf_thickness_mm": 1.15, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 1219},
    "NVL-CRC-080-1000":      {"sf_thickness_mm": 0.8,  "sf_steel_type": "CRC-Hoa Phat",  "sf_unfolded_width_mm": 1000},
    "NVL-PPGI-045-1219":     {"sf_thickness_mm": 0.45, "sf_steel_type": "PPGI-Hoa Phat", "sf_unfolded_width_mm": 1219},
    "BTP-TAM-PHANG-HRC-20":  {"sf_thickness_mm": 2.0,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 1250},
    "BTP-TAM-PHANG-HRC-15":  {"sf_thickness_mm": 1.5,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 1250},
    "BTP-TAM-PHANG-GI-095":  {"sf_thickness_mm": 0.95, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 1000},
    "BTP-TAM-PHANG-PPGI-045":{"sf_thickness_mm": 0.45, "sf_steel_type": "PPGI-Hoa Phat", "sf_unfolded_width_mm": 1219},
    "BTP-TAM-PHANG-GI-115":  {"sf_thickness_mm": 1.15, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 1219},
    "TP-XG-C450x50x20-20":   {"sf_thickness_mm": 2.0,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 1120, "sf_product_length_m": 12},
    "TP-XG-C200x50x20-15":   {"sf_thickness_mm": 1.5,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 540,  "sf_product_length_m": 8},
    "TP-DECK-PM760-095":     {"sf_thickness_mm": 0.95, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 1000, "sf_product_length_m": 6},
    "TP-TON-5S-045-XANH":   {"sf_thickness_mm": 0.45, "sf_steel_type": "PPGI-Hoa Phat", "sf_unfolded_width_mm": 1219, "sf_product_length_m": 4},
    "TP-HOP-40x80-15":      {"sf_thickness_mm": 1.15, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 240,  "sf_product_length_m": 6},
}

# New BTP items for the Cutting Plan model
NEW_BTP_ITEMS = [
    {"item_code": "BTP-HRC-20-1120",  "item_name": "Tấm HRC 2.0mm × 1120mm",  "sf_thickness_mm": 2.0,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 1120},
    {"item_code": "BTP-HRC-20-540",   "item_name": "Tấm HRC 2.0mm × 540mm",   "sf_thickness_mm": 2.0,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 540},
    {"item_code": "BTP-HRC-15-540",   "item_name": "Tấm HRC 1.5mm × 540mm",   "sf_thickness_mm": 1.5,  "sf_steel_type": "HRC-Hoa Phat",  "sf_unfolded_width_mm": 540},
    {"item_code": "BTP-GI-095-1000",  "item_name": "Tấm GI 0.95mm × 1000mm",  "sf_thickness_mm": 0.95, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 1000},
    {"item_code": "BTP-GI-115-240",   "item_name": "Tấm GI 1.15mm × 240mm",   "sf_thickness_mm": 1.15, "sf_steel_type": "GI-Hoa Phat",   "sf_unfolded_width_mm": 240},
    {"item_code": "BTP-PPGI-045-1219","item_name": "Tấm PPGI 0.45mm × 1219mm","sf_thickness_mm": 0.45, "sf_steel_type": "PPGI-Hoa Phat", "sf_unfolded_width_mm": 1219},
    {"item_code": "PL-PHE-TAM",       "item_name": "Phế tấm (có kích thước)",  "sf_thickness_mm": None, "sf_steel_type": None,             "sf_unfolded_width_mm": None},
    {"item_code": "PL-PHE-VUN",       "item_name": "Phế vụn (không kích thước)","sf_thickness_mm": None,"sf_steel_type": None,             "sf_unfolded_width_mm": None},
]

# Purchase Receipt coil definitions
# Length is calculated from weight: L = W / (width_m * thickness_mm * density)
# HRC: 5000 / (1.250 * 2.0 * 7.85) = 254.78m
# GI:  4500 / (1.000 * 0.95 * 7.85) = 603.5m
# PPGI: 3000 / (1.219 * 0.45 * 7.85) = 696.4m
PR_COILS = [
    {"item_code": "NVL-HRC-200-1250",  "weight_kg": 5000, "length_m": 255, "width_mm": 1250, "rate": 14500},
    {"item_code": "NVL-GI-095-1000",   "weight_kg": 4500, "length_m": 603, "width_mm": 1000, "rate": 17000},
    {"item_code": "NVL-PPGI-045-1219", "weight_kg": 3000, "length_m": 696, "width_mm": 1219, "rate": 21000},
]


# ---------------------------------------------------------------------------
# Helpers (mirrors demo_full.py patterns)
# ---------------------------------------------------------------------------

def _get_company():
    try:
        c = frappe.db.get_single_value("Steel Fabrication Settings", "company")
        if c:
            return c
    except Exception:
        pass
    return frappe.db.get_value("Company", {}, "name") or "Duc An Steel"


def _get_abbr():
    company = _get_company()
    return frappe.db.get_value("Company", company, "abbr") or "DA"


def _get_wh(prefix):
    wh = frappe.db.get_value("Warehouse", {"name": ["like", f"{prefix}%"]})
    if wh:
        return wh
    abbr = _get_abbr()
    return f"{prefix} - {abbr}"


def _get_supplier():
    suppliers = frappe.get_all("Supplier", pluck="name")
    return suppliers[0] if suppliers else "SUP-001"


def _tag_demo(doctype, name):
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


def _find_item_group():
    """Find an appropriate item group for new items."""
    for name in ["Products", "Sub Assemblies", "Semi Finished Goods", "All Item Groups"]:
        if frappe.db.exists("Item Group", name):
            return name
    return frappe.db.get_value("Item Group", {"is_group": 0}, "name") or "All Item Groups"


def _find_scrap_item_group():
    """Find item group for scrap/waste items."""
    for name in ["Consumable", "Raw Material", "Products", "All Item Groups"]:
        if frappe.db.exists("Item Group", name):
            return name
    return _find_item_group()


# ---------------------------------------------------------------------------
# Phase 1: Set Item dimensions
# ---------------------------------------------------------------------------

def _phase1_set_item_dimensions():
    print("\n--- Phase 1: Set Item dimensions (sf_ fields) ---")
    updated = 0
    for item_code, dims in ITEM_DIMENSIONS.items():
        if not frappe.db.exists("Item", item_code):
            print(f"  SKIP: Item {item_code} not found")
            continue
        updates = {}
        for field, value in dims.items():
            if value is not None:
                updates[field] = value
        if updates:
            frappe.db.set_value("Item", item_code, updates, update_modified=False)
            updated += 1
    frappe.db.commit()
    print(f"  Updated dimensions on {updated} items")


# ---------------------------------------------------------------------------
# Phase 2: Create BTP items
# ---------------------------------------------------------------------------

def _phase2_create_btp_items():
    print("\n--- Phase 2: Create BTP items for Cutting Plan model ---")
    item_group = _find_item_group()
    scrap_group = _find_scrap_item_group()
    created = 0

    for defn in NEW_BTP_ITEMS:
        item_code = defn["item_code"]
        if frappe.db.exists("Item", item_code):
            print(f"  EXISTS: {item_code}")
            # Still update dimensions
            updates = {}
            for field in ("sf_thickness_mm", "sf_steel_type", "sf_unfolded_width_mm"):
                val = defn.get(field)
                if val is not None:
                    updates[field] = val
            if updates:
                frappe.db.set_value("Item", item_code, updates, update_modified=False)
            continue

        is_scrap = item_code.startswith("PL-")
        item = frappe.new_doc("Item")
        item.item_code = item_code
        item.item_name = defn["item_name"]
        item.item_group = scrap_group if is_scrap else item_group
        item.stock_uom = "Kg"
        item.has_batch_no = 1
        item.create_new_batch = 1
        item.has_serial_no = 0
        item.is_stock_item = 1
        item.valuation_rate = 10000  # default valuation
        item.flags.ignore_permissions = True
        item.insert()
        _tag_demo("Item", item.name)

        # Set custom sf_ fields after insert
        updates = {}
        for field in ("sf_thickness_mm", "sf_steel_type", "sf_unfolded_width_mm"):
            val = defn.get(field)
            if val is not None:
                updates[field] = val
        if updates:
            frappe.db.set_value("Item", item_code, updates, update_modified=False)

        created += 1
        print(f"  CREATED: {item_code} - {defn['item_name']}")

    frappe.db.commit()
    print(f"  Created {created} new BTP items")


# ---------------------------------------------------------------------------
# Phase 3: Update Batch metadata on existing batches
# ---------------------------------------------------------------------------

def _phase3_update_batch_metadata():
    print("\n--- Phase 3: Update Batch metadata on existing batches ---")

    batches = frappe.get_all(
        "Batch",
        filters={"sf_original_weight_kg": [">", 0]},
        fields=["name", "item"],
    )

    updated = 0
    for b in batches:
        item_code = b.item
        if not item_code:
            continue
        dims = ITEM_DIMENSIONS.get(item_code)
        if not dims:
            # Try reading from the Item directly
            item_doc = frappe.db.get_value(
                "Item", item_code,
                ["sf_steel_type", "sf_thickness_mm", "sf_unfolded_width_mm"],
                as_dict=True,
            )
            if not item_doc:
                continue
            dims = {
                "sf_steel_type": item_doc.get("sf_steel_type"),
                "sf_thickness_mm": item_doc.get("sf_thickness_mm"),
                "sf_unfolded_width_mm": item_doc.get("sf_unfolded_width_mm"),
            }

        updates = {"sf_generation": 0}
        if dims.get("sf_steel_type"):
            updates["sf_steel_type"] = dims["sf_steel_type"]
        if dims.get("sf_thickness_mm"):
            updates["sf_thickness_mm"] = flt(dims["sf_thickness_mm"])
        if dims.get("sf_unfolded_width_mm"):
            updates["sf_width_mm"] = flt(dims["sf_unfolded_width_mm"])

        frappe.db.set_value("Batch", b.name, updates, update_modified=False)
        updated += 1

    frappe.db.commit()
    print(f"  Updated metadata on {updated} batches")


# ---------------------------------------------------------------------------
# Phase 4: Create Purchase Receipts
# ---------------------------------------------------------------------------

def _phase4_create_purchase_receipts():
    """Create Purchase Receipts directly (no PO needed) for CP demo coils."""
    print("\n--- Phase 4: Create Purchase Receipts with coils ---")

    company = _get_company()
    supplier = _get_supplier()
    wh_nvl = _get_wh("DA-NVL")
    posting_date = today()

    pr_batches = []  # collect (pr_name, batch_no, coil_def) for later use

    for i, coil in enumerate(PR_COILS):
        item_code = coil["item_code"]
        weight_kg = coil["weight_kg"]
        rate = coil["rate"]

        print(f"  PR-{i+1}: {item_code}, {weight_kg} Kg ...")

        try:
            pr = frappe.new_doc("Purchase Receipt")
            pr.supplier = supplier
            pr.company = company
            pr.posting_date = posting_date
            pr.set_posting_time = 1
            pr.buying_price_list = "Standard Buying"

            pr.append("items", {
                "item_code": item_code,
                "qty": weight_kg,
                "rate": rate,
                "uom": "Kg",
                "stock_uom": "Kg",
                "conversion_factor": 1,
                "warehouse": wh_nvl,
                # sf_ custom fields on PR Item (fetched from Item or set manually)
                "sf_width_mm": coil["width_mm"],
                "sf_thickness_mm": ITEM_DIMENSIONS[item_code]["sf_thickness_mm"],
                "sf_steel_type": ITEM_DIMENSIONS[item_code]["sf_steel_type"],
                "sf_length_m": coil["length_m"],
            })

            pr.flags.ignore_permissions = True
            pr.insert()
            pr.submit()
            frappe.db.commit()

            _tag_demo("Purchase Receipt", pr.name)

            # Find the auto-created batch from Serial and Batch Bundle
            batch_no = _get_pr_batch(pr.name)
            if batch_no:
                # The PR on_submit hook sets metadata from sf_ fields on PR Item,
                # but it only sets length if UOM is meters or sf_total_length_m is set.
                # We need to manually set length_m on the batch.
                from steel_fabrication.api.coil import set_batch_metadata
                set_batch_metadata(
                    batch_no=batch_no,
                    weight_kg=weight_kg,
                    length_m=coil["length_m"],
                    width_mm=coil["width_mm"],
                    thickness_mm=ITEM_DIMENSIONS[item_code]["sf_thickness_mm"],
                    steel_type=ITEM_DIMENSIONS[item_code]["sf_steel_type"],
                    generation=0,
                )
                frappe.db.commit()
                pr_batches.append((pr.name, batch_no, coil))
                print(f"    -> PR={pr.name}, Batch={batch_no}")
            else:
                print(f"    -> PR={pr.name}, WARNING: No batch found!")
                pr_batches.append((pr.name, None, coil))

        except Exception as e:
            frappe.db.rollback()
            print(f"    ERROR creating PR-{i+1}: {e}")
            pr_batches.append((None, None, coil))

    return pr_batches


def _get_pr_batch(pr_name):
    """Get the first batch created by a Purchase Receipt."""
    bundles = frappe.get_all(
        "Purchase Receipt Item",
        filters={"parent": pr_name, "serial_and_batch_bundle": ["is", "set"]},
        fields=["serial_and_batch_bundle"],
    )
    for row in bundles:
        entries = frappe.get_all(
            "Serial and Batch Entry",
            filters={"parent": row.serial_and_batch_bundle, "batch_no": ["is", "set"]},
            fields=["batch_no"],
            limit=1,
        )
        if entries:
            return entries[0].batch_no
    return None


# ---------------------------------------------------------------------------
# Phase 5: Create Cutting Plans
# ---------------------------------------------------------------------------

def _phase5_create_cutting_plans(pr_batches):
    """Create and complete Cutting Plans.

    pr_batches: list of (pr_name, batch_no, coil_def) from Phase 4.
    """
    print("\n--- Phase 5: Create Cutting Plans ---")

    company = _get_company()
    wh_nvl = _get_wh("DA-NVL")
    wh_wip = _get_wh("DA-WIP")
    wh_tp = _get_wh("DA-TP")
    wh_pl = _get_wh("DA-PL")
    posting_date = today()

    cp_results = {}

    # --- CP-1: Simple slit (HRC coil → 2 strips + scrap) ---
    # Input: 1250mm wide, 255m long, 2.0mm thick, 5000 kg
    # Output: 2 strips of 540mm + 1 trim of 170mm = 1250mm total width
    # Use 254m to keep output < input (theoretical: 254 * 1.250 * 2.0 * 7.85 = 4984.7)
    # Hao hut = 5000 - 4984.7 = 15.3 kg (reasonable ~0.3%)
    hrc_batch = pr_batches[0][1] if pr_batches[0][1] else None
    if hrc_batch:
        print("\n  CP-1: Simple slit (HRC 2.0mm x 1250mm -> 2x540mm + trim)")
        cp1 = _create_and_complete_cutting_plan(
            company=company,
            input_batch=hrc_batch,
            input_warehouse=wh_nvl,
            posting_date=posting_date,
            items=[
                {
                    "output_type": "BTP",
                    "item_code": "BTP-HRC-20-540",
                    "width_mm": 540,
                    "length_m": 254,
                    "qty": 1,
                    "target_warehouse": wh_wip,
                },
                {
                    "output_type": "BTP",
                    "item_code": "BTP-HRC-20-540",
                    "width_mm": 540,
                    "length_m": 254,
                    "qty": 1,
                    "target_warehouse": wh_wip,
                },
                {
                    "output_type": "Phế tấm",
                    "item_code": "PL-PHE-TAM",
                    "width_mm": 170,
                    "length_m": 254,
                    "qty": 1,
                    "target_warehouse": wh_pl,
                },
                {
                    "output_type": "Hao hụt",
                    "item_code": None,
                    "width_mm": 0,
                    "length_m": 0,
                    "qty": 1,
                    "weight_kg": None,  # will be auto-calculated as balance
                },
            ],
            label="CP-1",
        )
        cp_results["cp1"] = cp1
    else:
        print("  SKIP CP-1: No HRC batch available")

    # --- CP-2: Cut-to-length (GI coil → 78 sheets + remnant) ---
    gi_batch = pr_batches[1][1] if len(pr_batches) > 1 and pr_batches[1][1] else None
    if gi_batch:
        print("\n  CP-2: Cut-to-length (GI 0.95mm x 1000mm -> 78 sheets + remnant)")
        # Input: 1000mm wide, 603m long, 0.95mm thick, 4500 kg
        # 78 sheets of 6m = 468m consumed → 135m remnant
        # Sheet weight: 1.0 * 6 * 0.95 * 7.85 = 44.745 kg each → 78 * 44.745 = 3490.11
        # Remnant: 1.0 * 135 * 0.95 * 7.85 = 1006.16 kg
        # Subtotal: 4496.27 + 3 = 4499.27 → hao hut = 0.73 kg
        cp2 = _create_and_complete_cutting_plan(
            company=company,
            input_batch=gi_batch,
            input_warehouse=wh_nvl,
            posting_date=posting_date,
            items=[
                {
                    "output_type": "BTP",
                    "item_code": "BTP-GI-095-1000",
                    "width_mm": 1000,
                    "length_m": 6,
                    "qty": 78,
                    "target_warehouse": wh_wip,
                },
                {
                    "output_type": "NVL dư",
                    "item_code": "NVL-GI-095-1000",
                    "width_mm": 1000,
                    "length_m": 135,
                    "qty": 1,
                    "target_warehouse": wh_nvl,
                },
                {
                    "output_type": "Phế vụn",
                    "item_code": "PL-PHE-VUN",
                    "width_mm": 0,
                    "length_m": 0,
                    "qty": 1,
                    "weight_kg": 3,
                    "target_warehouse": wh_pl,
                },
                {
                    "output_type": "Hao hụt",
                    "item_code": None,
                    "width_mm": 0,
                    "length_m": 0,
                    "qty": 1,
                    "weight_kg": None,  # auto-balance
                },
            ],
            label="CP-2",
        )
        cp_results["cp2"] = cp2
    else:
        print("  SKIP CP-2: No GI batch available")

    # --- CP-3: Chain — uses output from CP-1 ---
    cp1_data = cp_results.get("cp1")
    if cp1_data and cp1_data.get("output_batches"):
        # Find first BTP-HRC-20-540 batch from CP-1 outputs
        btp_batch = None
        for ob in cp1_data["output_batches"]:
            if ob.get("item_code") == "BTP-HRC-20-540":
                btp_batch = ob.get("batch_no")
                break

        if btp_batch:
            print(f"\n  CP-3: Chain LX (BTP-HRC-20-540 batch {btp_batch} -> cut-to-length)")
            # Input: 540mm x 254m strip, 2.0mm, ~2153.67 kg (from CP-1)
            # Cut into 31 sheets of 8m = 248m + 6m remnant
            # 31 sheets: 31 * 0.540 * 8 * 2.0 * 7.85 = 2104.63 kg
            # Remnant: 0.540 * 6 * 2.0 * 7.85 = 50.87 kg
            # Total: 2155.50 → hao hut balances
            cp3 = _create_and_complete_cutting_plan(
                company=company,
                input_batch=btp_batch,
                input_warehouse=wh_wip,
                posting_date=posting_date,
                parent_cutting_plan=cp1_data.get("name"),
                items=[
                    {
                        "output_type": "BTP",
                        "item_code": "BTP-HRC-20-540",
                        "width_mm": 540,
                        "length_m": 8,
                        "qty": 31,
                        "target_warehouse": wh_wip,
                    },
                    {
                        "output_type": "NVL dư",
                        "item_code": "BTP-HRC-20-540",
                        "width_mm": 540,
                        "length_m": 6,
                        "qty": 1,
                        "target_warehouse": wh_wip,
                    },
                    {
                        "output_type": "Hao hụt",
                        "item_code": None,
                        "width_mm": 0,
                        "length_m": 0,
                        "qty": 1,
                        "weight_kg": None,
                    },
                ],
                label="CP-3",
            )
            cp_results["cp3"] = cp3
        else:
            print("  SKIP CP-3: No BTP output batch from CP-1")
    else:
        print("  SKIP CP-3: CP-1 did not complete")

    return cp_results


def _create_and_complete_cutting_plan(company, input_batch, input_warehouse,
                                       posting_date, items, label,
                                       parent_cutting_plan=None):
    """Create a Cutting Plan, submit, start, and complete it.

    Returns dict with name, status, output_batches.
    """
    result = {"name": None, "status": None, "output_batches": []}

    try:
        cp = frappe.new_doc("Cutting Plan")
        cp.company = company
        cp.posting_date = posting_date
        cp.input_batch = input_batch
        cp.input_warehouse = input_warehouse
        if parent_cutting_plan:
            cp.parent_cutting_plan = parent_cutting_plan

        for item_def in items:
            row_data = {
                "output_type": item_def["output_type"],
                "width_mm": flt(item_def.get("width_mm")),
                "length_m": flt(item_def.get("length_m")),
                "qty": item_def.get("qty", 1),
                "target_warehouse": item_def.get("target_warehouse"),
            }
            if item_def.get("item_code"):
                row_data["item_code"] = item_def["item_code"]
            if item_def.get("weight_kg") is not None:
                row_data["weight_kg"] = flt(item_def["weight_kg"])
                row_data["actual_weight_kg"] = flt(item_def["weight_kg"])

            cp.append("items", row_data)

        cp.flags.ignore_permissions = True
        cp.insert()
        _tag_demo("Cutting Plan", cp.name)
        print(f"    Created {label}: {cp.name}")

        # validate auto-calculates weights; adjust hao hut to balance
        _balance_hao_hut(cp)

        # Submit
        cp.submit()
        frappe.db.commit()
        print(f"    Submitted: {cp.name}")

        # Start
        cp.start_cutting()
        frappe.db.commit()
        print(f"    Started: {cp.name}")

        # Complete (creates Stock Entries + JE)
        cp.reload()
        cp.complete_cutting()
        frappe.db.commit()
        print(f"    Completed: {cp.name}")

        # Collect output batches
        cp.reload()
        result["name"] = cp.name
        result["status"] = cp.status
        for row in cp.items:
            if row.output_batch:
                result["output_batches"].append({
                    "batch_no": row.output_batch,
                    "item_code": row.item_code,
                    "output_type": row.output_type,
                    "weight_kg": flt(row.actual_weight_kg) or flt(row.weight_kg),
                })

        # Tag related Stock Entries and Journal Entries
        _tag_related_entries(cp.name)

        print(f"    {label} OK: {len(result['output_batches'])} output batches")

    except Exception as e:
        frappe.db.rollback()
        print(f"    ERROR {label}: {e}")
        import traceback
        traceback.print_exc()

    return result


def _balance_hao_hut(cp):
    """Set hao hut weight so that input = sum(output) + hao_hut.

    This ensures the weight_balance_kg is 0 (or within threshold).
    """
    cp.reload()

    input_wt = flt(cp.input_weight_kg)
    if input_wt <= 0:
        return

    total_non_hao = 0
    hao_hut_row = None
    for row in cp.items:
        if row.output_type == "Hao hụt":
            hao_hut_row = row
        else:
            w = flt(row.actual_weight_kg) or flt(row.weight_kg)
            total_non_hao += w

    if hao_hut_row:
        balance = flt(input_wt - total_non_hao, 2)
        if balance > 0:
            hao_hut_row.weight_kg = balance
            hao_hut_row.actual_weight_kg = balance
            hao_hut_row.db_set("weight_kg", balance)
            hao_hut_row.db_set("actual_weight_kg", balance)
            print(f"    Hao hut adjusted to {balance} kg")
        else:
            # No waste — remove hao hut or set to 0
            hao_hut_row.weight_kg = 0
            hao_hut_row.actual_weight_kg = 0
            hao_hut_row.db_set("weight_kg", 0)
            hao_hut_row.db_set("actual_weight_kg", 0)

    # Recalculate totals
    cp.reload()
    cp._calculate_totals()
    cp.db_set("total_output_weight_kg", cp.total_output_weight_kg)
    cp.db_set("waste_weight_kg", cp.waste_weight_kg)
    cp.db_set("waste_pct", cp.waste_pct)
    cp.db_set("weight_balance_kg", cp.weight_balance_kg)


def _tag_related_entries(cp_name):
    """Tag Stock Entries and Journal Entries created by a Cutting Plan."""
    # Stock Entries: look for entries where the batch came from this CP
    # or entries linked to this CP
    output_batches = frappe.get_all(
        "Cutting Plan Item",
        filters={"parent": cp_name, "output_batch": ["is", "set"]},
        pluck="output_batch",
    )

    # Find Material Receipt SEs that created these batches
    for batch_no in output_batches:
        ses = frappe.get_all(
            "Stock Entry Detail",
            filters={"batch_no": batch_no},
            fields=["parent"],
            distinct=True,
        )
        for se in ses:
            _tag_demo("Stock Entry", se.parent)

    # Find Material Issue SEs for the input batch
    input_batch = frappe.db.get_value("Cutting Plan", cp_name, "input_batch")
    if input_batch:
        ses = frappe.get_all(
            "Stock Entry Detail",
            filters={"batch_no": input_batch},
            fields=["parent"],
            distinct=True,
        )
        for se in ses:
            # Only tag if it's a demo SE (posted same day)
            se_date = frappe.db.get_value("Stock Entry", se.parent, "posting_date")
            if str(se_date) == str(today()):
                _tag_demo("Stock Entry", se.parent)

    # Journal Entries with remark containing CP name
    jes = frappe.get_all(
        "Journal Entry",
        filters={"user_remark": ["like", f"%{cp_name}%"]},
        pluck="name",
    )
    for je in jes:
        _tag_demo("Journal Entry", je)


# ---------------------------------------------------------------------------
# Phase 6: Settings
# ---------------------------------------------------------------------------

def _phase6_setup_settings():
    print("\n--- Phase 6: Setup Steel Fabrication Settings ---")

    company = _get_company()
    abbr = _get_abbr()

    # Find a suitable loss account (TK 632 or 811)
    loss_account = None
    for pattern in [f"632%{abbr}", f"6321%{abbr}", f"811%{abbr}"]:
        loss_account = frappe.db.get_value("Account", {
            "name": ["like", pattern],
            "company": company,
            "is_group": 0,
        })
        if loss_account:
            break

    if not loss_account:
        # Try COGS account
        loss_account = frappe.db.get_value("Account", {
            "account_type": "Cost of Goods Sold",
            "company": company,
            "is_group": 0,
        })

    if not loss_account:
        # Last resort: any expense account
        loss_account = frappe.db.get_value("Account", {
            "root_type": "Expense",
            "company": company,
            "is_group": 0,
        })

    if loss_account:
        frappe.db.set_single_value("Steel Fabrication Settings", "cp_loss_account", loss_account)
        print(f"  cp_loss_account = {loss_account}")
    else:
        print("  WARNING: Could not find a loss account for cp_loss_account")

    frappe.db.set_single_value("Steel Fabrication Settings", "cp_balance_threshold_kg", 1.0)
    print("  cp_balance_threshold_kg = 1.0")

    frappe.db.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def setup_cutting_plan_demo():
    """Create all demo data for the Cutting Plan model.

    Run via:
      bench --site das.localhost execute steel_fabrication.demo_cutting_plan.setup_cutting_plan_demo
    """
    print("=" * 70)
    print("  CUTTING PLAN DEMO DATA SETUP")
    print("=" * 70)

    frappe.flags.ignore_permissions = True

    try:
        # Phase 6 first — settings needed for CP completion
        _phase6_setup_settings()

        # Phase 1: Item dimensions
        _phase1_set_item_dimensions()

        # Phase 2: New BTP items
        _phase2_create_btp_items()

        # Phase 3: Batch metadata
        _phase3_update_batch_metadata()

        # Phase 4: Purchase Receipts
        pr_batches = _phase4_create_purchase_receipts()

        # Phase 5: Cutting Plans
        cp_results = _phase5_create_cutting_plans(pr_batches)

        print("\n" + "=" * 70)
        print("  CUTTING PLAN DEMO COMPLETE")
        print("=" * 70)

        if cp_results:
            for key, data in cp_results.items():
                if data.get("name"):
                    print(f"  {key}: {data['name']} -> {data['status']}, "
                          f"{len(data.get('output_batches', []))} output batches")

    finally:
        frappe.flags.ignore_permissions = False


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

def cleanup_cutting_plan_demo():
    """Remove only the CP demo data (tagged with 'cp_demo').

    Run via:
      bench --site das.localhost execute steel_fabrication.demo_cutting_plan.cleanup_cutting_plan_demo
    """
    print("=" * 70)
    print("  CLEANUP CUTTING PLAN DEMO DATA")
    print("=" * 70)

    frappe.flags.ignore_permissions = True

    try:
        demo_filter = {"_user_tags": ["like", f"%{DEMO_TAG}%"]}

        # 1. Cancel + delete Journal Entries
        _cleanup_dt("Journal Entry", demo_filter)

        # 2. Cancel + delete Stock Entries
        _cleanup_dt("Stock Entry", demo_filter)

        # 3. Cancel + delete Cutting Plans
        _cleanup_dt("Cutting Plan", demo_filter)

        # 4. Cancel + delete Purchase Receipts
        _cleanup_dt("Purchase Receipt", demo_filter)

        # 5. Clean up Serial and Batch Bundles orphaned by above
        _cleanup_orphan_bundles()

        # 6. Delete demo-tagged Items (BTP/PL items we created)
        _cleanup_demo_items(demo_filter)

        # 7. Clean up batches created by demo
        _cleanup_demo_batches()

        frappe.db.commit()

        print("\n" + "=" * 70)
        print("  CLEANUP COMPLETE")
        print("=" * 70)

    finally:
        frappe.flags.ignore_permissions = False


def _cleanup_dt(dt, demo_filter):
    """Cancel and delete all demo-tagged documents of a given doctype."""
    # Cancel submitted docs
    submitted = frappe.db.get_all(dt, filters={**demo_filter, "docstatus": 1}, pluck="name")
    for name in submitted:
        try:
            doc = frappe.get_doc(dt, name)
            doc.flags.ignore_permissions = True
            doc.cancel()
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            try:
                frappe.db.set_value(dt, name, "docstatus", 2)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()

    # Delete all (draft, cancelled, amended)
    all_docs = frappe.db.get_all(dt, filters=demo_filter, pluck="name")
    count = len(all_docs)
    for name in all_docs:
        try:
            frappe.delete_doc(dt, name, force=True, ignore_permissions=True)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            try:
                frappe.db.sql(f"DELETE FROM `tab{dt}` WHERE name = %s", name)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()

    if count:
        print(f"  Deleted {count} {dt}")


def _cleanup_orphan_bundles():
    """Delete Serial and Batch Bundles whose voucher no longer exists."""
    # This is a lightweight cleanup — only for bundles from today
    bundles = frappe.get_all(
        "Serial and Batch Bundle",
        filters={"creation": [">=", today()]},
        fields=["name", "voucher_type", "voucher_no"],
    )
    deleted = 0
    for b in bundles:
        if b.voucher_type and b.voucher_no:
            if not frappe.db.exists(b.voucher_type, b.voucher_no):
                try:
                    frappe.db.set_value("Serial and Batch Bundle", b.name, "docstatus", 0)
                    frappe.delete_doc("Serial and Batch Bundle", b.name, force=True, ignore_permissions=True)
                    deleted += 1
                except Exception:
                    frappe.db.rollback()
    if deleted:
        print(f"  Deleted {deleted} orphan Serial and Batch Bundles")
    frappe.db.commit()


def _cleanup_demo_items(demo_filter):
    """Delete Items created by CP demo."""
    items = frappe.db.get_all("Item", filters=demo_filter, pluck="name")
    count = len(items)
    for name in items:
        try:
            frappe.delete_doc("Item", name, force=True, ignore_permissions=True)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
    if count:
        print(f"  Deleted {count} demo Items")


def _cleanup_demo_batches():
    """Delete batches that were created by demo Cutting Plans."""
    # Find batches whose sf_source_cutting_plan is a demo CP
    demo_cps = frappe.db.get_all(
        "Cutting Plan",
        filters={"_user_tags": ["like", f"%{DEMO_TAG}%"]},
        pluck="name",
    )
    if not demo_cps:
        return

    deleted = 0
    for cp_name in demo_cps:
        batches = frappe.get_all(
            "Batch",
            filters={"sf_source_cutting_plan": cp_name},
            pluck="name",
        )
        for b in batches:
            try:
                frappe.delete_doc("Batch", b, force=True, ignore_permissions=True)
                deleted += 1
            except Exception:
                frappe.db.rollback()

    if deleted:
        print(f"  Deleted {deleted} demo Batches")
    frappe.db.commit()

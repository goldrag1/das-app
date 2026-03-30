"""BOM utilities — BTP auto-suggestion and BOM conversion helpers.

Supports:
- Finding matching BTP Item for given dimensions
- Auto-creating BTP Item when none exists
- Converting old-model BOMs (NVL input + cut operation) to new model (BTP input)
"""

import frappe
from frappe import _
from frappe.utils import flt


@frappe.whitelist()
def find_btp_item(steel_type, thickness_mm, width_mm):
    """Find a BTP Item matching the given dimensions.

    Args:
        steel_type: Steel Barem name (e.g. "HRC-HoaPhat")
        thickness_mm: Thickness in mm
        width_mm: Unfolded width in mm

    Returns:
        Item name or None
    """
    items = frappe.get_all(
        "Item",
        filters={
            "sf_steel_type": steel_type,
            "sf_thickness_mm": flt(thickness_mm),
            "sf_unfolded_width_mm": flt(width_mm),
            "disabled": 0,
        },
        fields=["name", "item_name"],
        limit_page_length=1,
    )
    return items[0] if items else None


@frappe.whitelist()
def create_btp_item(steel_type, thickness_mm, width_mm):
    """Create a new BTP Item for the given dimensions.

    Naming: BTP-{steel_type_short}-{thickness*10}-{width}
    Example: BTP-HRC-15-458

    Args:
        steel_type: Steel Barem name
        thickness_mm: Thickness in mm
        width_mm: Width in mm

    Returns:
        dict with item_code and item_name
    """
    thickness_mm = flt(thickness_mm)
    width_mm = flt(width_mm)

    # Extract short steel type (e.g. "HRC" from "HRC-HoaPhat")
    steel_short = (steel_type or "").split("-")[0]
    thickness_code = str(int(thickness_mm * 10))  # 1.5 → 15
    width_code = str(int(width_mm))

    item_code = f"BTP-{steel_short}-{thickness_code}-{width_code}"
    item_name = f"Tấm {steel_short} {thickness_mm}mm × {width_mm}mm"

    # Check if already exists
    if frappe.db.exists("Item", item_code):
        return {"item_code": item_code, "item_name": item_name}

    item = frappe.new_doc("Item")
    item.item_code = item_code
    item.item_name = item_name
    item.item_group = "BTP"  # Assumed item group exists
    item.stock_uom = "Kg"
    item.has_batch_no = 1
    item.has_serial_no = 0
    item.sf_unfolded_width_mm = width_mm
    item.sf_thickness_mm = thickness_mm
    item.sf_steel_type = steel_type
    item.flags.ignore_permissions = True
    item.insert()

    return {"item_code": item.name, "item_name": item.item_name}


@frappe.whitelist()
def suggest_btp_for_tp(tp_item_code):
    """Given a TP (finished product) Item, suggest the matching BTP input.

    Reads sf_unfolded_width_mm from TP -> finds/suggests BTP with same dimensions.

    Args:
        tp_item_code: Finished product Item code

    Returns:
        dict with btp_item_code, btp_item_name, or None if no match
    """
    tp = frappe.get_cached_doc("Item", tp_item_code)
    width = flt(tp.get("sf_unfolded_width_mm"))
    thickness = flt(tp.get("sf_thickness_mm"))
    steel_type = tp.get("sf_steel_type")

    if not (width and thickness and steel_type):
        return None

    match = find_btp_item(steel_type, thickness, width)
    if match:
        return {"btp_item_code": match.name, "btp_item_name": match.item_name}

    # No match — suggest creating one
    steel_short = (steel_type or "").split("-")[0]
    suggested_code = f"BTP-{steel_short}-{int(thickness * 10)}-{int(width)}"
    return {
        "btp_item_code": None,
        "btp_item_name": None,
        "suggestion": f"Chưa có Item BTP cho {steel_short} {thickness}mm × {width}mm. "
                       f"Mã đề xuất: {suggested_code}",
    }


@frappe.whitelist()
def convert_bom_to_new_model(bom_name):
    """Convert an old-model BOM (NVL input + cut operation) to new model (BTP input).

    Creates a new Draft BOM with:
    - Input changed from NVL to matching BTP Item
    - Cut/slit operations removed
    - Other operations preserved

    Args:
        bom_name: Existing BOM name

    Returns:
        dict with new_bom name
    """
    old_bom = frappe.get_doc("BOM", bom_name)

    # Find the TP output to determine BTP needed
    tp = frappe.get_cached_doc("Item", old_bom.item)
    width = flt(tp.get("sf_unfolded_width_mm"))
    thickness = flt(tp.get("sf_thickness_mm"))
    steel_type = tp.get("sf_steel_type")

    if not (width and thickness and steel_type):
        frappe.throw(
            _("Item {0} thiếu thông tin kích thước (sf_unfolded_width_mm, sf_thickness_mm, sf_steel_type)").format(
                old_bom.item
            )
        )

    # Find or create BTP Item
    btp = find_btp_item(steel_type, thickness, width)
    if not btp:
        result = create_btp_item(steel_type, thickness, width)
        btp_code = result["item_code"]
    else:
        btp_code = btp.name

    # Create new BOM
    new_bom = frappe.copy_doc(old_bom)
    new_bom.docstatus = 0
    new_bom.is_active = 0  # Draft — not active yet

    # Replace input items — remove NVL, add BTP
    new_bom.items = []
    new_bom.append("items", {
        "item_code": btp_code,
        "qty": 1,  # 1 BTP per 1 TP
        "uom": "Kg",
        "stock_uom": "Kg",
    })

    # Remove cut/slit operations, keep others
    cut_operations = {"cắt", "slit", "xẻ", "cut", "slit dọc", "cắt ngang"}
    new_bom.operations = [
        op for op in new_bom.operations
        if (op.operation or "").strip().lower() not in cut_operations
    ]

    new_bom.flags.ignore_permissions = True
    new_bom.insert()

    return {"new_bom": new_bom.name, "btp_item": btp_code}

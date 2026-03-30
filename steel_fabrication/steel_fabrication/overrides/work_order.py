"""Work Order doc_events hooks — coil suggestion + BTP stock check.

On Work Order submit:
1. Log suggested coil batches as a comment (existing behavior)
2. Check if sufficient BTP material exists in warehouse (SP4)
"""

import frappe
from frappe import _
from frappe.utils import flt


def on_submit(doc, method):
    """Hook: Work Order on_submit.

    Log coil batch suggestions and check BTP stock availability.
    """
    if not doc.bom_no:
        return

    _log_coil_suggestions(doc)
    _check_btp_stock(doc)


def _log_coil_suggestions(doc):
    """Find and log suggested coil batches for the Work Order's raw materials."""
    from steel_fabrication.api.coil import suggest_coils

    bom = frappe.get_cached_doc("BOM", doc.bom_no)
    suggestions = []

    for bom_item in bom.items:
        has_batch = frappe.db.get_value("Item", bom_item.item_code, "has_batch_no")
        if not has_batch:
            continue

        required_weight = flt(bom_item.qty) * flt(doc.qty)

        coils = suggest_coils(
            item_code=bom_item.item_code,
            warehouse=doc.source_warehouse or doc.wip_warehouse,
            required_weight=required_weight,
        )

        if coils:
            coil_lines = []
            for c in coils[:5]:
                coil_lines.append(
                    "{0}: còn {1} kg".format(c["batch_no"], c["remaining_weight"])
                )
            suggestions.append(
                "<b>{0}</b> (cần {1} kg):<br>{2}".format(
                    bom_item.item_code,
                    required_weight,
                    "<br>".join(coil_lines),
                )
            )
        else:
            suggestions.append(
                "<b>{0}</b>: Không tìm thấy cuộn nào phù hợp".format(
                    bom_item.item_code
                )
            )

    if suggestions:
        doc.add_comment(
            "Comment",
            _("Gợi ý cuộn thép:<br>{0}").format("<br><br>".join(suggestions)),
        )


def _check_btp_stock(wo):
    """Check BTP availability for the Work Order's BOM.

    Shows warning if insufficient BTP — does NOT block submission.
    """
    bom_items = frappe.get_all(
        "BOM Item",
        filters={"parent": wo.bom_no},
        fields=["item_code", "qty"],
    )

    bom_qty = flt(frappe.db.get_value("BOM", wo.bom_no, "quantity")) or 1

    for bi in bom_items:
        item = frappe.get_cached_doc("Item", bi.item_code)
        if not item.get("sf_unfolded_width_mm"):
            continue  # Not a steel item, skip

        required_qty = flt(bi.qty) * flt(wo.qty) / bom_qty

        # Find matching batches in stock
        available = _get_available_btp(
            item_code=bi.item_code,
            warehouse=wo.source_warehouse or wo.wip_warehouse,
        )

        if available < required_qty:
            shortage = required_qty - available
            frappe.msgprint(
                _("⚠️ Thiếu {0} kg {1} (có {2} kg, cần {3} kg). "
                  "Có thể cần tạo Lệnh Xả.").format(
                    flt(shortage, 1),
                    bi.item_code,
                    flt(available, 1),
                    flt(required_qty, 1),
                ),
                title=_("Thiếu BTP"),
                indicator="orange",
            )


def _get_available_btp(item_code, warehouse):
    """Get total available qty for an item in a warehouse."""
    if not warehouse:
        return 0

    result = frappe.db.sql(
        """
        SELECT SUM(sbe.qty) as qty
        FROM `tabSerial and Batch Entry` sbe
        INNER JOIN `tabBatch` b ON b.name = sbe.batch_no
        WHERE b.item = %s
            AND sbe.warehouse = %s
            AND sbe.is_cancelled = 0
            AND b.disabled = 0
        """,
        (item_code, warehouse),
    )
    return flt(result[0][0]) if result and result[0][0] else 0

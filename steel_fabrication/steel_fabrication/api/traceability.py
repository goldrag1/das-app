"""Forward and reverse traceability queries (batch-based).

Forward: Coil batch -> products made from it -> deliveries
Reverse: Product serial/batch or Delivery Note -> source coil batches

Uses ERPNext Serial and Batch Bundle tables for linking.
Implements cycle detection with visited sets and max_depth guard.
"""

import frappe
from frappe import _


@frappe.whitelist()
def forward_trace(batch_no, max_depth=50):
    """Forward traceability: Coil batch -> products -> deliveries.

    Args:
        batch_no: Source coil batch name
        max_depth: Maximum traversal depth (safety limit)

    Returns:
        dict with coil info, products list, and scrap info
    """
    max_depth = frappe.utils.cint(max_depth) or 50

    batch_data = frappe.db.get_value(
        "Batch",
        batch_no,
        ["name", "item", "sf_original_weight_kg", "sf_weight_per_meter"],
        as_dict=True,
    )

    if not batch_data:
        frappe.throw(
            _("Không tìm thấy lô {0}").format(batch_no),
            title=_("Lỗi Truy Vết"),
        )

    from steel_fabrication.api.coil import get_batch_remaining_weight

    result = {
        "batch_no": batch_data.name,
        "item_code": batch_data.item,
        "original_weight": frappe.utils.flt(batch_data.sf_original_weight_kg),
        "remaining_weight": get_batch_remaining_weight(batch_no),
        "weight_per_meter": frappe.utils.flt(batch_data.sf_weight_per_meter),
        "products": [],
        "scrap": [],
    }

    manufacture_entries = _find_consumption_entries_by_batch(batch_no)

    visited = {batch_no}

    for entry in manufacture_entries:
        if len(visited) > max_depth:
            result["truncated"] = True
            break

        outputs = _find_output_items(entry["stock_entry"])

        for output in outputs:
            output_id = output.get("batch_no") or output.get("serial_no")
            if not output_id or output_id in visited:
                continue
            visited.add(output_id)

            product = {
                "batch_no": output.get("batch_no"),
                "serial_no": output.get("serial_no"),
                "item_code": output["item_code"],
                "qty": frappe.utils.flt(output["qty"]),
                "work_order": entry.get("work_order"),
                "stock_entry": entry["stock_entry"],
                "delivery": _find_delivery(output),
            }
            result["products"].append(product)

    result["scrap"] = _find_scrap_entries_by_batch(batch_no)

    return result


@frappe.whitelist()
def reverse_trace(identifier, max_depth=50):
    """Reverse traceability: Product serial/batch or DN -> source coil batches.

    Args:
        identifier: Serial No name, Batch name, or Delivery Note name
        max_depth: Maximum traversal depth

    Returns:
        dict with product info and source coils list
    """
    max_depth = frappe.utils.cint(max_depth) or 50

    if frappe.db.exists("Delivery Note", identifier):
        return _reverse_trace_delivery_note(identifier, max_depth)
    elif frappe.db.exists("Serial No", identifier):
        return _reverse_trace_serial(identifier, max_depth)
    elif frappe.db.exists("Batch", identifier):
        return _reverse_trace_batch(identifier, max_depth)
    else:
        frappe.throw(
            _("Không tìm thấy {0} (không phải Serial No, Batch, hay Delivery Note)").format(
                identifier
            ),
            title=_("Lỗi Truy Vết Ngược"),
        )


def _reverse_trace_delivery_note(delivery_note, max_depth):
    """Trace all items in a Delivery Note back to source coil batches."""
    dn = frappe.get_doc("Delivery Note", delivery_note)

    result = {
        "delivery_note": delivery_note,
        "customer": dn.customer,
        "posting_date": str(dn.posting_date),
        "items": [],
    }

    for row in dn.items:
        items_from_row = _get_batches_and_serials_from_bundle(
            row.serial_and_batch_bundle
        )
        for item_ref in items_from_row:
            if item_ref.get("serial_no"):
                trace = _reverse_trace_serial(item_ref["serial_no"], max_depth)
            elif item_ref.get("batch_no"):
                trace = _reverse_trace_batch(item_ref["batch_no"], max_depth)
            else:
                continue
            trace["delivery_item"] = row.item_code
            result["items"].append(trace)

    return result


def _reverse_trace_serial(serial_no, max_depth):
    """Trace a product serial back to source coil batches."""
    serial_data = frappe.db.get_value(
        "Serial No", serial_no,
        ["name", "item_code", "status", "warehouse", "batch_no"],
        as_dict=True,
    )

    if not serial_data:
        return {"serial_no": serial_no, "error": "Không tìm thấy"}

    result = {
        "serial_no": serial_data.name,
        "item_code": serial_data.item_code,
        "status": serial_data.status,
        "source_coils": [],
    }

    visited = {serial_no}

    production_entries = _find_production_entries_by_serial(serial_no)

    for entry in production_entries:
        if len(visited) > max_depth:
            break
        _collect_source_coils(entry["stock_entry"], visited, result["source_coils"])

    return result


def _reverse_trace_batch(batch_no, max_depth):
    """Trace a product batch back to source coil batches."""
    batch_data = frappe.db.get_value(
        "Batch", batch_no, ["name", "item"], as_dict=True
    )

    if not batch_data:
        return {"batch_no": batch_no, "error": "Không tìm thấy"}

    result = {
        "batch_no": batch_data.name,
        "item_code": batch_data.item,
        "source_coils": [],
    }

    visited = {batch_no}

    production_entries = _find_production_entries_by_batch(batch_no)

    for entry in production_entries:
        if len(visited) > max_depth:
            break
        _collect_source_coils(entry["stock_entry"], visited, result["source_coils"])

    return result


def _collect_source_coils(stock_entry, visited, source_coils):
    """Find consumed NVL batches in a Manufacture Stock Entry and append to source_coils."""
    input_batches = _find_input_batches(stock_entry)

    for inp in input_batches:
        batch_id = inp["batch_no"]
        if batch_id in visited:
            continue
        visited.add(batch_id)

        batch_meta = frappe.db.get_value(
            "Batch", batch_id,
            ["sf_original_weight_kg", "sf_weight_per_meter"],
            as_dict=True,
        )

        from steel_fabrication.api.coil import get_batch_remaining_weight

        coil_info = {
            "batch_no": batch_id,
            "item_code": inp["item_code"],
            "consumed_qty": frappe.utils.flt(inp["qty"]),
            "stock_entry": stock_entry,
        }

        if batch_meta:
            coil_info["original_weight"] = frappe.utils.flt(
                batch_meta.sf_original_weight_kg
            )
            coil_info["remaining_weight"] = get_batch_remaining_weight(batch_id)

        source_coils.append(coil_info)


# ---- Query helpers ----


def _find_consumption_entries_by_batch(batch_no):
    """Find Manufacture Stock Entries that consumed a given batch."""
    return frappe.db.sql(
        """
        SELECT DISTINCT se.name AS stock_entry, se.work_order
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabStock Entry Detail` sed ON sed.serial_and_batch_bundle = sbe.parent
        JOIN `tabStock Entry` se ON se.name = sed.parent
        WHERE sbe.batch_no = %s
            AND se.docstatus = 1
            AND (se.stock_entry_type = 'Manufacture' OR se.purpose = 'Manufacture')
            AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
        ORDER BY se.posting_date ASC, se.creation ASC
        """,
        batch_no,
        as_dict=True,
    )


def _find_production_entries_by_serial(serial_no):
    """Find Manufacture Stock Entries that produced a given serial (output side)."""
    return frappe.db.sql(
        """
        SELECT DISTINCT se.name AS stock_entry, se.work_order
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabStock Entry Detail` sed ON sed.serial_and_batch_bundle = sbe.parent
        JOIN `tabStock Entry` se ON se.name = sed.parent
        WHERE sbe.serial_no = %s
            AND se.docstatus = 1
            AND (se.stock_entry_type = 'Manufacture' OR se.purpose = 'Manufacture')
            AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
            AND (sed.s_warehouse IS NULL OR sed.s_warehouse = '')
        ORDER BY se.posting_date ASC
        """,
        serial_no,
        as_dict=True,
    )


def _find_production_entries_by_batch(batch_no):
    """Find Manufacture Stock Entries that produced a given batch (output side)."""
    return frappe.db.sql(
        """
        SELECT DISTINCT se.name AS stock_entry, se.work_order
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabStock Entry Detail` sed ON sed.serial_and_batch_bundle = sbe.parent
        JOIN `tabStock Entry` se ON se.name = sed.parent
        WHERE sbe.batch_no = %s
            AND se.docstatus = 1
            AND (se.stock_entry_type = 'Manufacture' OR se.purpose = 'Manufacture')
            AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
            AND (sed.s_warehouse IS NULL OR sed.s_warehouse = '')
        ORDER BY se.posting_date ASC
        """,
        batch_no,
        as_dict=True,
    )


def _find_output_items(stock_entry):
    """Find all output batches/serials from a Manufacture Stock Entry."""
    return frappe.db.sql(
        """
        SELECT DISTINCT
            sbe.batch_no,
            sbe.serial_no,
            sed.item_code,
            sbe.qty
        FROM `tabStock Entry Detail` sed
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sed.serial_and_batch_bundle
        WHERE sed.parent = %s
            AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
            AND (sed.s_warehouse IS NULL OR sed.s_warehouse = '')
        """,
        stock_entry,
        as_dict=True,
    )


def _find_input_batches(stock_entry):
    """Find consumed NVL batches in a Manufacture Stock Entry."""
    return frappe.db.sql(
        """
        SELECT DISTINCT
            sbe.batch_no,
            sed.item_code,
            ABS(sbe.qty) AS qty
        FROM `tabStock Entry Detail` sed
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sed.serial_and_batch_bundle
        WHERE sed.parent = %s
            AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
            AND sbe.batch_no IS NOT NULL AND sbe.batch_no != ''
        """,
        stock_entry,
        as_dict=True,
    )


def _find_scrap_entries_by_batch(batch_no):
    """Find scrap-related Stock Entries for a coil batch.

    Looks for Material Transfer entries to a scrap warehouse.

    Returns:
        list of dicts: [{stock_entry, warehouse, posting_date}]
    """
    settings = frappe.get_cached_doc("Steel Fabrication Settings")
    scrap_warehouse = settings.default_scrap_warehouse

    if not scrap_warehouse:
        return []

    return frappe.db.sql(
        """
        SELECT DISTINCT
            se.name AS stock_entry,
            sed.t_warehouse AS warehouse,
            se.posting_date
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabStock Entry Detail` sed ON sed.serial_and_batch_bundle = sbe.parent
        JOIN `tabStock Entry` se ON se.name = sed.parent
        WHERE sbe.batch_no = %s
            AND se.docstatus = 1
            AND se.purpose = 'Material Transfer'
            AND sed.t_warehouse = %s
        ORDER BY se.posting_date ASC
        """,
        (batch_no, scrap_warehouse),
        as_dict=True,
    )


def _find_delivery(output):
    """Find the Delivery Note that shipped an output batch or serial."""
    if output.get("serial_no"):
        return _find_delivery_by_serial(output["serial_no"])
    elif output.get("batch_no"):
        return _find_delivery_by_batch(output["batch_no"])
    return None


def _find_delivery_by_serial(serial_no):
    """Find Delivery Note that shipped a product serial."""
    delivery = frappe.db.sql(
        """
        SELECT DISTINCT dn.name, dn.customer, dn.posting_date
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabDelivery Note Item` dni ON dni.serial_and_batch_bundle = sbe.parent
        JOIN `tabDelivery Note` dn ON dn.name = dni.parent
        WHERE sbe.serial_no = %s AND dn.docstatus = 1
        ORDER BY dn.posting_date DESC
        LIMIT 1
        """,
        serial_no,
        as_dict=True,
    )
    return delivery[0] if delivery else None


def _find_delivery_by_batch(batch_no):
    """Find Delivery Note that shipped a product batch."""
    delivery = frappe.db.sql(
        """
        SELECT DISTINCT dn.name, dn.customer, dn.posting_date
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabDelivery Note Item` dni ON dni.serial_and_batch_bundle = sbe.parent
        JOIN `tabDelivery Note` dn ON dn.name = dni.parent
        WHERE sbe.batch_no = %s AND dn.docstatus = 1
        ORDER BY dn.posting_date DESC
        LIMIT 1
        """,
        batch_no,
        as_dict=True,
    )
    return delivery[0] if delivery else None


def _get_batches_and_serials_from_bundle(bundle_name):
    """Extract batch and serial entries from a Serial and Batch Bundle."""
    if not bundle_name:
        return []

    return frappe.db.get_all(
        "Serial and Batch Entry",
        filters={"parent": bundle_name},
        fields=["batch_no", "serial_no", "qty"],
    )

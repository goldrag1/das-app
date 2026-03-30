"""Audit and fix serial/batch config on all items.
Run: bench --site das.localhost execute steel_fabrication.audit_items.run

Tracking model:
- NVL (cuộn tôn, Kg items): batch only
- PL (phế liệu, Kg): batch only
- BTP tấm phẳng (Kg): batch only
- BTP discrete (thanh, xà gồ, deck, Cái): batch + serial
- TP (thành phẩm, Cái): batch + serial
"""
import frappe


# Items measured in Kg use batch-only; discrete items (Cái) use batch + serial
KG_UOMS = {"kg", "kilogram", "kilograms", "kgs"}


def run():
    items = frappe.db.sql("""
        SELECT name, item_name, item_group, stock_uom, has_serial_no, has_batch_no,
               serial_no_series, create_new_batch, batch_number_series
        FROM tabItem WHERE disabled=0 ORDER BY item_group, name
    """, as_dict=True)

    print(f"\n{'Mã SP':<28} {'Nhóm':<28} {'UOM':<6} {'SN?':>4} {'Batch?':>6} {'Action'}")
    print("=" * 120)

    fixes = []
    for i in items:
        group = (i.item_group or "").upper()
        uom = (i.stock_uom or "").strip().lower()

        need_batch = True  # All items need batch
        batch_series = None
        need_serial = False
        serial_series = None

        if "NVL" in group or "CUỘN" in group or "CÁN" in group or "MẠ" in group:
            batch_series = "DA-NVL-.YYYY.-.#####"
        elif "PHẾ" in group or "PL" in group:
            batch_series = "DA-PL-.YYYY.-.#####"
        elif "BTP" in group or "BÁN" in group:
            batch_series = "DA-BTP-.YYYY.-.#####"
            if uom not in KG_UOMS:
                need_serial = True
                serial_series = "DA-BTP-.YYYY.-.#####"
        else:
            # TP (thành phẩm)
            batch_series = "DA-TP-.YYYY.-.#####"
            need_serial = True
            serial_series = "DA-TP-.YYYY.-.#####"

        update = {}
        if not i.has_batch_no:
            update["has_batch_no"] = 1
        if not i.create_new_batch:
            update["create_new_batch"] = 1
        if batch_series and not i.batch_number_series:
            update["batch_number_series"] = batch_series
        if need_serial and not i.has_serial_no:
            update["has_serial_no"] = 1
        if need_serial and serial_series and not i.serial_no_series:
            update["serial_no_series"] = serial_series
        if not need_serial and i.has_serial_no:
            update["has_serial_no"] = 0

        action = str(update) if update else "OK"
        status = "OK" if not update else "FIX"
        print(f"{'  ' if not update else '>>'} {i.name:<25} {(i.item_group or ''):<28} {(i.stock_uom or ''):<6} {i.has_serial_no:>4} {i.has_batch_no:>6} {action}")

        if update:
            fixes.append((i.name, update))

    print(f"\n{'=' * 120}")

    if fixes:
        print(f"\nSửa {len(fixes)} items:")
        for item_name, update in fixes:
            print(f"  {item_name}: {update}")
            frappe.db.set_value("Item", item_name, update)
        frappe.db.commit()
        print(f"\nĐã sửa {len(fixes)} items")
    else:
        print("\nTất cả items đã có tracking config đúng")

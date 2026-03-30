"""Fix Work Order → Job Card relationships.
Run: bench --site das.localhost execute steel_fabrication.fix_jc.run
"""
import frappe
from frappe.utils import now_datetime, get_datetime
from datetime import timedelta


def run():
    frappe.flags.ignore_permissions = True
    print("🔧 Sửa chữa WO → Job Card...")

    # 1. Delete orphaned JCs
    orphaned = frappe.db.sql("""
        SELECT jc.name, jc.docstatus FROM `tabJob Card` jc
        LEFT JOIN `tabWork Order` wo ON wo.name = jc.work_order
        WHERE wo.name IS NULL OR jc.work_order IS NULL OR jc.work_order = ''
    """, as_dict=True)
    for jc in orphaned:
        try:
            if jc.docstatus == 1:
                frappe.db.set_value("Job Card", jc.name, "docstatus", 2)
            frappe.delete_doc("Job Card", jc.name, force=True)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
    print(f"  ✅ Xóa {len(orphaned)} orphaned JCs")

    # 2. Process each submitted WO
    wos = frappe.db.sql("""
        SELECT name, bom_no, qty, company, wip_warehouse, status,
               planned_start_date, expected_delivery_date
        FROM `tabWork Order` WHERE docstatus = 1 AND bom_no IS NOT NULL AND bom_no != ''
    """, as_dict=True)

    created = 0
    skipped = 0
    for wo in wos:
        # Skip if already has JCs
        if frappe.db.count("Job Card", {"work_order": wo.name}) > 0:
            skipped += 1
            continue

        # Get BOM operations
        bom_ops = frappe.get_all("BOM Operation",
            filters={"parent": wo.bom_no},
            fields=["operation", "workstation", "time_in_mins"],
            order_by="idx asc"
        )
        if not bom_ops:
            continue

        # Add WO operations if missing
        if frappe.db.count("Work Order Operation", {"parent": wo.name}) == 0:
            for idx, op in enumerate(bom_ops, 1):
                frappe.get_doc({
                    "doctype": "Work Order Operation",
                    "parent": wo.name,
                    "parenttype": "Work Order",
                    "parentfield": "operations",
                    "idx": idx,
                    "operation": op.operation,
                    "workstation": op.workstation,
                    "time_in_mins": op.time_in_mins,
                    "status": "Complete" if wo.status == "Completed" else "Pending",
                }).db_insert()
            frappe.db.commit()

        # Create JCs
        is_completed = wo.status == "Completed"
        for i, op in enumerate(bom_ops):
            try:
                jc = frappe.get_doc({
                    "doctype": "Job Card",
                    "work_order": wo.name,
                    "bom_no": wo.bom_no,
                    "operation": op.operation,
                    "workstation": op.workstation,
                    "company": wo.company,
                    "for_quantity": wo.qty,
                    "wip_warehouse": wo.wip_warehouse or "DA-WIP - VC",
                    "sequence_id": i + 1,
                })

                if is_completed:
                    start = get_datetime(wo.planned_start_date or wo.expected_delivery_date or now_datetime())
                    jc.append("time_logs", {
                        "from_time": start,
                        "to_time": start + timedelta(hours=1),
                        "completed_qty": wo.qty,
                    })

                jc.insert(ignore_permissions=True)

                if is_completed:
                    jc.submit()

                frappe.db.commit()
                created += 1
            except Exception as e:
                frappe.db.rollback()

    print(f"  ✅ Tạo {created} Job Cards ({skipped} WOs đã có JC)")

    # Summary
    total = frappe.db.count("Job Card")
    stats = frappe.db.sql("""
        SELECT status, docstatus, COUNT(*) cnt FROM `tabJob Card`
        GROUP BY status, docstatus ORDER BY docstatus, status
    """, as_dict=True)
    print(f"\n  📊 Tổng: {total} Job Cards")
    for s in stats:
        print(f"    {s.status} (docstatus={s.docstatus}): {s.cnt}")

    frappe.flags.ignore_permissions = False

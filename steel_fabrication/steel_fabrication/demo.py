"""Demo data setup for Duc An Steel factory.

Run via: bench --site das.localhost execute steel_fabrication.demo.setup_demo_data
"""

import frappe
from frappe.utils import nowdate, add_days


def setup_demo_data():
    """Set up realistic demo data for Duc An Steel factory."""
    print("🏭 Thiết lập dữ liệu demo cho Công Ty Thép Đức An...")

    try:
        company = _get_or_create_company()
        _create_warehouses(company)
        frappe.db.commit()

        _create_item_groups()
        frappe.db.commit()

        _create_uoms()
        frappe.db.commit()

        _create_items()
        frappe.db.commit()

        _create_suppliers()
        _create_customers()
        frappe.db.commit()

        _create_workstations()
        _create_operations()
        frappe.db.commit()

        _create_boms(company)
        frappe.db.commit()

        _create_sample_transactions(company)
        frappe.db.commit()

        _configure_settings(company)
        frappe.db.commit()

        print("✅ Demo data setup complete!")

    except Exception as e:
        frappe.db.rollback()
        print(f"❌ Lỗi thiết lập demo: {e}")
        frappe.log_error(message=frappe.get_traceback(), title="Demo Data Setup Error")
        raise


# ---------------------------------------------------------------------------
# Company
# ---------------------------------------------------------------------------

def _get_or_create_company():
    """Get the Duc An company or fall back to default company."""
    target = "Công Ty CP Thép Đức An"
    if frappe.db.exists("Company", target):
        print(f"✅ Company: {target}")
        return target

    default = frappe.defaults.get_defaults().get("company")
    if default:
        print(f"⚠️  Company '{target}' không tồn tại, dùng company mặc định: {default}")
        return default

    # last resort: first company
    first = frappe.db.get_value("Company", {}, "name")
    if first:
        print(f"⚠️  Dùng company đầu tiên: {first}")
        return first

    frappe.throw("Không tìm thấy Company nào. Hãy tạo Company trước.")


# ---------------------------------------------------------------------------
# Warehouses
# ---------------------------------------------------------------------------

WAREHOUSES = [
    ("DA-NVL", "Kho Nguyên Vật Liệu"),
    ("DA-BTP", "Kho Bán Thành Phẩm"),
    ("DA-TP", "Kho Thành Phẩm"),
    ("DA-PL", "Kho Phế Liệu"),
    ("DA-WIP", "Khu vực sản xuất"),
]


def _create_warehouses(company):
    """Create warehouses under the company's default warehouse group."""
    abbr = frappe.db.get_value("Company", company, "abbr") or "DA"

    # Ensure parent "All Warehouses" group exists
    parent_wh = f"All Warehouses - {abbr}"
    if not frappe.db.exists("Warehouse", parent_wh):
        frappe.get_doc({
            "doctype": "Warehouse",
            "warehouse_name": "All Warehouses",
            "is_group": 1,
            "company": company,
        }).insert(ignore_permissions=True)
        frappe.db.commit()

    created = 0
    for code, name in WAREHOUSES:
        # Check if warehouse already exists (with any suffix)
        existing = frappe.db.get_value("Warehouse", {"name": ["like", f"{code}%"]})
        if existing:
            continue
        wh_name = f"{code} - {abbr}"
        frappe.get_doc({
            "doctype": "Warehouse",
            "warehouse_name": code,
            "company": company,
            "parent_warehouse": parent_wh,
        }).insert(ignore_permissions=True)
        created += 1
    print(f"✅ Đã tạo {created} Kho (tổng {len(WAREHOUSES)})")


# ---------------------------------------------------------------------------
# Item Groups
# ---------------------------------------------------------------------------

ITEM_GROUPS = {
    "Nguyên Vật Liệu (NVL)": [
        "Cuộn tôn mạ kẽm (GI)",
        "Cuộn thép cán nóng (HRC)",
        "Cuộn thép cán nguội (CRC)",
        "Cuộn tôn mạ màu (PPGI)",
    ],
    "Thành Phẩm (TP)": [
        "Sàn Deck",
        "Xà Gồ C",
        "Xà Gồ Z",
        "Tôn Lợp",
        "Thép Hộp",
    ],
    "Bán Thành Phẩm (BTP)": [],
    "Phế Liệu (PL)": [],
}


def _create_item_groups():
    """Create item group hierarchy."""
    # Ensure root item group exists
    root_name = "All Item Groups"
    if not frappe.db.exists("Item Group", root_name):
        frappe.get_doc({
            "doctype": "Item Group",
            "item_group_name": root_name,
            "is_group": 1,
        }).insert(ignore_permissions=True)
        frappe.db.commit()

    created = 0
    for parent_name, children in ITEM_GROUPS.items():
        if not frappe.db.exists("Item Group", parent_name):
            frappe.get_doc({
                "doctype": "Item Group",
                "item_group_name": parent_name,
                "parent_item_group": root_name,
                "is_group": 1 if children else 0,
            }).insert(ignore_permissions=True)
            created += 1

        for child_name in children:
            if not frappe.db.exists("Item Group", child_name):
                frappe.get_doc({
                    "doctype": "Item Group",
                    "item_group_name": child_name,
                    "parent_item_group": parent_name,
                    "is_group": 0,
                }).insert(ignore_permissions=True)
                created += 1
    frappe.db.commit()
    print(f"✅ Đã tạo {created} Nhóm hàng")


# ---------------------------------------------------------------------------
# UOMs
# ---------------------------------------------------------------------------

UOMS = ["Cái", "Tấm", "Cây"]


def _create_uoms():
    """Create UOMs if they don't exist."""
    created = 0
    for uom_name in UOMS:
        if not frappe.db.exists("UOM", uom_name):
            frappe.get_doc({
                "doctype": "UOM",
                "uom_name": uom_name,
            }).insert(ignore_permissions=True)
            created += 1
    print(f"✅ Created {created} UOMs (checked {len(UOMS)})")


# ---------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------

RAW_MATERIALS = [
    {
        "item_code": "NVL-HRC-200-1250",
        "item_name": "Cuộn thép cán nóng HRC 2.0mm x 1250mm",
        "stock_uom": "Kg",
        "item_group": "Cuộn thép cán nóng (HRC)",
        "thickness_mm": 2.0, "width_mm": 1250,
    },
    {
        "item_code": "NVL-GI-095-1000",
        "item_name": "Cuộn tôn mạ kẽm GI 0.95mm x 1000mm",
        "stock_uom": "Kg",
        "item_group": "Cuộn tôn mạ kẽm (GI)",
        "thickness_mm": 0.95, "width_mm": 1000,
    },
    {
        "item_code": "NVL-GI-115-1219",
        "item_name": "Cuộn tôn mạ kẽm GI 1.15mm x 1219mm",
        "stock_uom": "Kg",
        "item_group": "Cuộn tôn mạ kẽm (GI)",
        "thickness_mm": 1.15, "width_mm": 1219,
    },
    {
        "item_code": "NVL-CRC-080-1000",
        "item_name": "Cuộn thép cán nguội CRC 0.8mm x 1000mm",
        "stock_uom": "Kg",
        "item_group": "Cuộn thép cán nguội (CRC)",
        "thickness_mm": 0.8, "width_mm": 1000,
    },
    {
        "item_code": "NVL-PPGI-045-1219",
        "item_name": "Cuộn tôn mạ màu PPGI 0.45mm x 1219mm",
        "stock_uom": "Kg",
        "item_group": "Cuộn tôn mạ màu (PPGI)",
        "thickness_mm": 0.45, "width_mm": 1219,
    },
]

FINISHED_PRODUCTS = [
    {
        "item_code": "TP-XG-C450x50x20-20",
        "item_name": "Xà Gồ C450×50×20 - 2.0mm",
        "stock_uom": "Cái",
        "item_group": "Xà Gồ C",
    },
    {
        "item_code": "TP-XG-C200x50x20-15",
        "item_name": "Xà Gồ C200×50×20 - 1.5mm",
        "stock_uom": "Cái",
        "item_group": "Xà Gồ C",
    },
    {
        "item_code": "TP-DECK-PM760-095",
        "item_name": "Sàn Deck PM760 - 0.95mm",
        "stock_uom": "Tấm",
        "item_group": "Sàn Deck",
    },
    {
        "item_code": "TP-TON-5S-045-XANH",
        "item_name": "Tôn lợp 5 sóng 0.45mm Xanh dương",
        "stock_uom": "Tấm",
        "item_group": "Tôn Lợp",
    },
    {
        "item_code": "TP-HOP-40x80-15",
        "item_name": "Thép hộp mạ kẽm 40×80 - 1.5mm",
        "stock_uom": "Cây",
        "item_group": "Thép Hộp",
    },
]

SEMI_FINISHED_PRODUCTS = [
    # Xà Gồ C450 production line
    {
        "item_code": "BTP-TAM-PHANG-HRC-20",
        "item_name": "Tấm thép phẳng HRC 2.0mm (đã xả cuộn)",
        "stock_uom": "Kg",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-THANH-CAT-HRC-20",
        "item_name": "Thanh thép HRC 2.0mm (đã cắt dọc)",
        "stock_uom": "Cái",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-XG-C450-CHUA-DOT",
        "item_name": "Xà gồ C450 chưa đột lỗ",
        "stock_uom": "Cái",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-XG-C450-DA-DOT",
        "item_name": "Xà gồ C450 đã đột lỗ (chờ đóng gói)",
        "stock_uom": "Cái",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    # Xà Gồ C200 production line
    {
        "item_code": "BTP-TAM-PHANG-HRC-15",
        "item_name": "Tấm thép phẳng HRC 1.5mm (đã xả cuộn)",
        "stock_uom": "Kg",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-THANH-CAT-HRC-15",
        "item_name": "Thanh thép HRC 1.5mm (đã cắt dọc)",
        "stock_uom": "Cái",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-XG-C200-CHUA-DOT",
        "item_name": "Xà gồ C200 chưa đột lỗ",
        "stock_uom": "Cái",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-XG-C200-DA-DOT",
        "item_name": "Xà gồ C200 đã đột lỗ (chờ đóng gói)",
        "stock_uom": "Cái",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    # Sàn Deck production line
    {
        "item_code": "BTP-TAM-PHANG-GI-095",
        "item_name": "Tấm thép phẳng GI 0.95mm (đã xả cuộn)",
        "stock_uom": "Kg",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-DECK-CHUA-DONG-GOI",
        "item_name": "Sàn deck PM760 chưa đóng gói",
        "stock_uom": "Tấm",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    # Tôn lợp production line
    {
        "item_code": "BTP-TAM-PHANG-PPGI-045",
        "item_name": "Tấm tôn màu PPGI 0.45mm (đã xả cuộn)",
        "stock_uom": "Kg",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    # Thép hộp production line
    {
        "item_code": "BTP-TAM-PHANG-GI-115",
        "item_name": "Tấm thép phẳng GI 1.15mm (đã xả cuộn)",
        "stock_uom": "Kg",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
    {
        "item_code": "BTP-THANH-CAT-GI-115",
        "item_name": "Thanh thép GI 1.15mm (đã cắt dọc)",
        "stock_uom": "Cây",
        "item_group": "Bán Thành Phẩm (BTP)",
    },
]

SCRAP_ITEMS = [
    {
        "item_code": "PL-BIEN-CAT",
        "item_name": "Phế liệu biên cắt",
        "stock_uom": "Kg",
        "item_group": "Phế Liệu (PL)",
    },
    {
        "item_code": "PL-DAU-THUA",
        "item_name": "Phế liệu đầu thừa",
        "stock_uom": "Kg",
        "item_group": "Phế Liệu (PL)",
    },
]


def _create_items():
    """Create all items with correct batch/serial tracking.

    Tracking rules:
    - Kg items (NVL, BTP tấm phẳng, PL): batch only (batch qty = weight)
    - Discrete items (BTP thanh/xà gồ, TP): batch + serial (lot + individual piece)
    """
    created = 0

    # Raw materials - batch tracked (1 batch = 1 coil, qty = weight in Kg)
    for item_data in RAW_MATERIALS:
        if frappe.db.exists("Item", item_data["item_code"]):
            continue
        doc = frappe.get_doc({
            "doctype": "Item",
            "item_code": item_data["item_code"],
            "item_name": item_data["item_name"],
            "item_group": item_data["item_group"],
            "stock_uom": "Kg",
            "is_stock_item": 1,
            "has_batch_no": 1,
            "create_new_batch": 1,
            "batch_number_series": "DA-NVL-.YYYY.-.#####",
            "description": item_data["item_name"],
        })
        doc.insert(ignore_permissions=True)
        created += 1

    # Finished products - batch + serial (lot traceability + individual tracking)
    for item_data in FINISHED_PRODUCTS:
        if frappe.db.exists("Item", item_data["item_code"]):
            continue
        doc = frappe.get_doc({
            "doctype": "Item",
            "item_code": item_data["item_code"],
            "item_name": item_data["item_name"],
            "item_group": item_data["item_group"],
            "stock_uom": item_data["stock_uom"],
            "is_stock_item": 1,
            "has_serial_no": 1,
            "serial_no_series": "DA-TP-.YYYY.-.#####",
            "has_batch_no": 1,
            "create_new_batch": 1,
            "batch_number_series": "DA-TP-.YYYY.-.#####",
            "description": item_data["item_name"],
        })
        doc.insert(ignore_permissions=True)
        created += 1

    # Semi-finished products - tracking depends on UOM
    for item_data in SEMI_FINISHED_PRODUCTS:
        if frappe.db.exists("Item", item_data["item_code"]):
            continue
        is_kg_item = item_data["stock_uom"] == "Kg"
        doc_data = {
            "doctype": "Item",
            "item_code": item_data["item_code"],
            "item_name": item_data["item_name"],
            "item_group": item_data["item_group"],
            "stock_uom": item_data["stock_uom"],
            "is_stock_item": 1,
            "has_batch_no": 1,
            "create_new_batch": 1,
            "batch_number_series": "DA-BTP-.YYYY.-.#####",
            "description": item_data["item_name"],
        }
        if not is_kg_item:
            # Discrete items: also have serial tracking
            doc_data["has_serial_no"] = 1
            doc_data["serial_no_series"] = "DA-BTP-.YYYY.-.#####"
        doc = frappe.get_doc(doc_data)
        doc.insert(ignore_permissions=True)
        created += 1

    # Scrap items - batch tracked
    for item_data in SCRAP_ITEMS:
        if frappe.db.exists("Item", item_data["item_code"]):
            continue
        doc = frappe.get_doc({
            "doctype": "Item",
            "item_code": item_data["item_code"],
            "item_name": item_data["item_name"],
            "item_group": item_data["item_group"],
            "stock_uom": item_data["stock_uom"],
            "is_stock_item": 1,
            "has_batch_no": 1,
            "create_new_batch": 1,
            "description": item_data["item_name"],
        })
        doc.insert(ignore_permissions=True)
        created += 1

    print(f"✅ Created {created} Items (NVL: {len(RAW_MATERIALS)}, TP: {len(FINISHED_PRODUCTS)}, BTP: {len(SEMI_FINISHED_PRODUCTS)}, PL: {len(SCRAP_ITEMS)})")


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------

SUPPLIERS = [
    {
        "supplier_name": "Công Ty CP Tập Đoàn Hòa Phát",
        "supplier_group": "Raw Material",
        "naming_series": "NCC-",
    },
    {
        "supplier_name": "Công Ty TNHH Gang Thép Formosa Hà Tĩnh",
        "supplier_group": "Raw Material",
        "naming_series": "NCC-",
    },
    {
        "supplier_name": "Cơ Sở Thu Mua Phế Liệu Minh Phát",
        "supplier_group": "Local",
        "naming_series": "NCC-",
    },
]


def _create_suppliers():
    """Create suppliers."""
    created = 0
    for sup in SUPPLIERS:
        if frappe.db.exists("Supplier", {"supplier_name": sup["supplier_name"]}):
            continue
        doc = frappe.get_doc({
            "doctype": "Supplier",
            "supplier_name": sup["supplier_name"],
            "supplier_group": sup["supplier_group"],
            "supplier_type": "Company",
            "country": "Vietnam",
        })
        doc.insert(ignore_permissions=True)
        created += 1
    print(f"✅ Created {created} Suppliers")


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

CUSTOMERS = [
    {"customer_name": "Công Ty TNHH Xây Dựng Thành Đạt", "customer_group": "Commercial", "territory": "Vietnam"},
    {"customer_name": "Công Ty CP Sản Phương Long", "customer_group": "Commercial", "territory": "Vietnam"},
    {"customer_name": "Công Ty TNHH Kết Cấu Thép Hà Nội", "customer_group": "Commercial", "territory": "Vietnam"},
    {"customer_name": "Công Ty CP Xây Dựng Bình Dương", "customer_group": "Commercial", "territory": "Vietnam"},
]


def _create_customers():
    """Create customers."""
    created = 0
    for cust in CUSTOMERS:
        if frappe.db.exists("Customer", {"customer_name": cust["customer_name"]}):
            continue

        # Ensure territory exists
        territory = cust.get("territory", "Vietnam")
        if not frappe.db.exists("Territory", territory):
            frappe.get_doc({
                "doctype": "Territory",
                "territory_name": territory,
                "parent_territory": "All Territories",
            }).insert(ignore_permissions=True)

        # Ensure customer_group exists
        cg = cust.get("customer_group", "Commercial")
        if not frappe.db.exists("Customer Group", cg):
            frappe.get_doc({
                "doctype": "Customer Group",
                "customer_group_name": cg,
                "parent_customer_group": "All Customer Groups",
            }).insert(ignore_permissions=True)

        doc = frappe.get_doc({
            "doctype": "Customer",
            "customer_name": cust["customer_name"],
            "customer_group": cg,
            "territory": territory,
            "customer_type": "Company",
        })
        doc.insert(ignore_permissions=True)
        created += 1
    print(f"✅ Created {created} Customers")


# ---------------------------------------------------------------------------
# Workstations
# ---------------------------------------------------------------------------

WORKSTATIONS = [
    {"workstation_name": "Máy xả cuộn", "hour_rate": 150000},
    {"workstation_name": "Máy cắt dọc", "hour_rate": 200000},
    {"workstation_name": "Máy cán xà gồ C/Z", "hour_rate": 250000},
    {"workstation_name": "Máy cán sàn deck", "hour_rate": 250000},
    {"workstation_name": "Máy cán tôn lợp", "hour_rate": 200000},
    {"workstation_name": "Máy đột lỗ", "hour_rate": 180000},
    {"workstation_name": "Trạm đóng gói", "hour_rate": 100000},
]


def _create_workstations():
    """Create workstations."""
    created = 0
    for ws in WORKSTATIONS:
        if frappe.db.exists("Workstation", ws["workstation_name"]):
            continue
        doc = frappe.get_doc({
            "doctype": "Workstation",
            "workstation_name": ws["workstation_name"],
            "hour_rate": ws["hour_rate"],
            "production_capacity": 1,
        })
        doc.insert(ignore_permissions=True)
        created += 1
    print(f"✅ Created {created} Workstations")


# ---------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------

OPERATIONS = [
    {"name1": "Xả cuộn", "workstation": "Máy xả cuộn"},
    {"name1": "Cắt dọc", "workstation": "Máy cắt dọc"},
    {"name1": "Cán xà gồ", "workstation": "Máy cán xà gồ C/Z"},
    {"name1": "Cán sàn deck", "workstation": "Máy cán sàn deck"},
    {"name1": "Đột lỗ", "workstation": "Máy đột lỗ"},
    {"name1": "Đóng gói", "workstation": "Trạm đóng gói"},
]


def _create_operations():
    """Create operations."""
    created = 0
    for op in OPERATIONS:
        op_name = op["name1"]
        if frappe.db.exists("Operation", op_name):
            continue
        doc = frappe.get_doc({
            "doctype": "Operation",
            "name": op_name,
            "workstation": op["workstation"],
        })
        doc.insert(ignore_permissions=True, set_name=op_name)
        created += 1
    frappe.db.commit()
    print(f"✅ Đã tạo {created} Công đoạn")


# ---------------------------------------------------------------------------
# BOMs
# ---------------------------------------------------------------------------

def _create_boms(company):
    """Create BOMs for key products with proper operation sequence and warehouses."""
    # Use actual warehouse names (may differ from company abbr)
    wip_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-WIP%"]})
    nvl_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-NVL%"]})
    tp_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-TP%"]})
    if not wip_wh or not nvl_wh or not tp_wh:
        abbr = frappe.db.get_value("Company", company, "abbr") or "VC"
        wip_wh = wip_wh or f"DA-WIP - {abbr}"
        nvl_wh = nvl_wh or f"DA-NVL - {abbr}"
        tp_wh = tp_wh or f"DA-TP - {abbr}"
    created = 0

    # BOM for Xa Go C450 (per 1 cay, 6m length)
    bom_xg = f"BOM-TP-XG-C450x50x20-20-001"
    if not frappe.db.exists("BOM", {"item": "TP-XG-C450x50x20-20", "is_active": 1, "is_default": 1}):
        doc = frappe.get_doc({
            "doctype": "BOM",
            "item": "TP-XG-C450x50x20-20",
            "quantity": 1,
            "company": company,
            "is_active": 1,
            "is_default": 1,
            "with_operations": 1,
            "items": [
                {
                    "item_code": "NVL-HRC-200-1250",
                    "qty": 75,
                    "uom": "Kg",
                    "stock_uom": "Kg",
                    "rate": 15000,
                },
            ],
            "scrap_items": [
                {
                    "item_code": "PL-BIEN-CAT",
                    "stock_qty": 3,
                    "stock_uom": "Kg",
                    "rate": 5000,
                },
            ],
            "operations": [
                {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 10,
                 "sequence_id": 1, "finished_good": "BTP-TAM-PHANG-HRC-20",
                 "source_warehouse": nvl_wh, "wip_warehouse": wip_wh},
                {"operation": "Cắt dọc", "workstation": "Máy cắt dọc", "time_in_mins": 5,
                 "sequence_id": 2, "finished_good": "BTP-THANH-CAT-HRC-20",
                 "wip_warehouse": wip_wh},
                {"operation": "Cán xà gồ", "workstation": "Máy cán xà gồ C/Z", "time_in_mins": 8,
                 "sequence_id": 3, "finished_good": "BTP-XG-C450-CHUA-DOT",
                 "wip_warehouse": wip_wh},
                {"operation": "Đột lỗ", "workstation": "Máy đột lỗ", "time_in_mins": 3,
                 "sequence_id": 4, "finished_good": "BTP-XG-C450-DA-DOT",
                 "wip_warehouse": wip_wh},
                {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 2,
                 "sequence_id": 5, "fg_warehouse": tp_wh},
            ],
        })
        doc.insert(ignore_permissions=True)
        doc.submit()
        created += 1

    # BOM for San Deck PM760 (per 1 tam, 3m length)
    if not frappe.db.exists("BOM", {"item": "TP-DECK-PM760-095", "is_active": 1, "is_default": 1}):
        doc = frappe.get_doc({
            "doctype": "BOM",
            "item": "TP-DECK-PM760-095",
            "quantity": 1,
            "company": company,
            "is_active": 1,
            "is_default": 1,
            "with_operations": 1,
            "items": [
                {
                    "item_code": "NVL-GI-095-1000",
                    "qty": 22,
                    "uom": "Kg",
                    "stock_uom": "Kg",
                    "rate": 18000,
                },
            ],
            "scrap_items": [
                {
                    "item_code": "PL-BIEN-CAT",
                    "stock_qty": 0.8,
                    "stock_uom": "Kg",
                    "rate": 5000,
                },
            ],
            "operations": [
                {"operation": "Xả cuộn", "workstation": "Máy xả cuộn", "time_in_mins": 5,
                 "sequence_id": 1, "finished_good": "BTP-TAM-PHANG-GI-095",
                 "source_warehouse": nvl_wh, "wip_warehouse": wip_wh},
                {"operation": "Cán sàn deck", "workstation": "Máy cán sàn deck", "time_in_mins": 6,
                 "sequence_id": 2, "finished_good": "BTP-DECK-CHUA-DONG-GOI",
                 "wip_warehouse": wip_wh},
                {"operation": "Đóng gói", "workstation": "Trạm đóng gói", "time_in_mins": 2,
                 "sequence_id": 3, "fg_warehouse": tp_wh},
            ],
        })
        doc.insert(ignore_permissions=True)
        doc.submit()
        created += 1

    print(f"✅ Created {created} BOMs")


# ---------------------------------------------------------------------------
# Sample Transactions
# ---------------------------------------------------------------------------

def _create_sample_transactions(company):
    """Create sample transactions: Purchase Receipt, Quotation, SO, Work Orders."""
    abbr = frappe.db.get_value("Company", company, "abbr") or "DA"

    _create_purchase_receipt(company, abbr)
    frappe.db.commit()

    quotation_name = _create_quotation(company)
    frappe.db.commit()

    so_name = _create_sales_order(company, quotation_name)
    frappe.db.commit()

    _create_work_orders(company, abbr, so_name)
    frappe.db.commit()


def _create_purchase_receipt(company, abbr):
    """Create Purchase Receipt with realistic coils: each coil is 1 serial with weight.

    Creates individual coils with proper barem parameters and weight tracking.
    """
    if frappe.db.exists("Purchase Receipt", {"supplier_name": "Công Ty CP Tập Đoàn Hòa Phát", "docstatus": 1}):
        print("⏭️  Purchase Receipt đã tồn tại, bỏ qua")
        return

    supplier = frappe.db.get_value("Supplier", {"supplier_name": "Công Ty CP Tập Đoàn Hòa Phát"}, "name")
    if not supplier:
        print("⚠️  Không tìm thấy Supplier Hòa Phát, bỏ qua Purchase Receipt")
        return

    wh_nvl = frappe.db.get_value("Warehouse", {"name": ["like", "DA-NVL%"]}) or f"DA-NVL - {abbr}"
    if not frappe.db.exists("Warehouse", wh_nvl):
        print(f"⚠️  Warehouse {wh_nvl} không tồn tại, bỏ qua Purchase Receipt")
        return

    # Coil definitions: each coil = 1 qty with weight in custom fields
    # In practice: NVL stock_uom = Kg, qty = total weight of the coil
    COILS = [
        {
            "item_code": "NVL-HRC-200-1250",
            "coil_weight_kg": 4334,
            "rate": 15000,
            "thickness_mm": 2.0,
            "width_mm": 1250,
        },
        {
            "item_code": "NVL-HRC-200-1250",
            "coil_weight_kg": 4850,
            "rate": 15000,
            "thickness_mm": 2.0,
            "width_mm": 1250,
        },
        {
            "item_code": "NVL-GI-095-1000",
            "coil_weight_kg": 5200,
            "rate": 18000,
            "thickness_mm": 0.95,
            "width_mm": 1000,
        },
        {
            "item_code": "NVL-GI-095-1000",
            "coil_weight_kg": 4800,
            "rate": 18000,
            "thickness_mm": 0.95,
            "width_mm": 1000,
        },
        {
            "item_code": "NVL-GI-115-1219",
            "coil_weight_kg": 5100,
            "rate": 17000,
            "thickness_mm": 1.15,
            "width_mm": 1219,
        },
        {
            "item_code": "NVL-PPGI-045-1219",
            "coil_weight_kg": 3500,
            "rate": 21000,
            "thickness_mm": 0.45,
            "width_mm": 1219,
        },
    ]

    try:
        # Each coil = 1 PR line, qty = weight in Kg, 1 batch auto-created per line
        # NVL uses batch tracking (not serial) — each coil is a batch with qty = weight
        items = []
        for coil in COILS:
            items.append({
                "item_code": coil["item_code"],
                "qty": coil["coil_weight_kg"],
                "uom": "Kg",
                "stock_uom": "Kg",
                "rate": coil["rate"],  # price per Kg
                "warehouse": wh_nvl,
                "sf_thickness_mm": coil["thickness_mm"],
                "sf_coil_width_mm": coil["width_mm"],
                "sf_barem_density": 7.85,
                "sf_actual_weight_kg": coil["coil_weight_kg"],
            })

        pr = frappe.get_doc({
            "doctype": "Purchase Receipt",
            "supplier": supplier,
            "company": company,
            "posting_date": add_days(nowdate(), -7),
            "set_warehouse": wh_nvl,
            "items": items,
        })
        pr.insert(ignore_permissions=True)
        pr.submit()
        frappe.db.commit()

        # Set weight on each serial (1 serial per coil)
        created_serials = []
        for i, row in enumerate(pr.items):
            serials = []
            if row.serial_and_batch_bundle:
                serials = frappe.get_all("Serial and Batch Entry",
                    filters={"parent": row.serial_and_batch_bundle},
                    pluck="serial_no")
            elif row.serial_no:
                serials = [s.strip() for s in row.serial_no.split("\n") if s.strip()]

            coil_weight = COILS[i]["coil_weight_kg"]
            for sn in serials:
                if sn and frappe.db.exists("Serial No", sn):
                    frappe.db.set_value("Serial No", sn, {
                        "sf_original_weight_kg": coil_weight,
                        "sf_remaining_weight_kg": coil_weight,
                    })
                    created_serials.append((sn, coil_weight))

        frappe.db.commit()
        print(f"✅ Created Purchase Receipt: {pr.name} ({len(created_serials)} cuộn NVL với trọng lượng)")
        for sn, w in created_serials:
            print(f"   📦 {sn}: {w} kg")
    except Exception as e:
        print(f"⚠️  Lỗi tạo Purchase Receipt: {e}")
        frappe.log_error(message=frappe.get_traceback(), title="Demo PR Error")


def _create_quotation(company):
    """Create Quotation for Thanh Dat: 22 Xa Go C450."""
    customer = frappe.db.get_value("Customer", {"customer_name": "Công Ty TNHH Xây Dựng Thành Đạt"}, "name")
    if not customer:
        print("⚠️  Không tìm thấy Customer Thành Đạt, bỏ qua Quotation")
        return None

    existing = frappe.db.get_value("Quotation", {
        "party_name": customer,
        "docstatus": ["<", 2],
    }, "name")
    if existing:
        print(f"⏭️  Quotation đã tồn tại: {existing}")
        return existing

    try:
        qt = frappe.get_doc({
            "doctype": "Quotation",
            "quotation_to": "Customer",
            "party_name": customer,
            "company": company,
            "transaction_date": add_days(nowdate(), -5),
            "valid_till": add_days(nowdate(), 25),
            "order_type": "Sales",
            "items": [
                {
                    "item_code": "TP-XG-C450x50x20-20",
                    "qty": 22,
                    "uom": "Cái",
                    "rate": 450000,
                    "sf_length_m": 6.0,
                    "sf_width_m": 0.245,
                    "sf_thickness_mm": 2.0,
                },
            ],
        })
        qt.insert(ignore_permissions=True)
        qt.submit()
        print(f"✅ Created Quotation: {qt.name} (22 Xa Go C450)")
        return qt.name
    except Exception as e:
        print(f"⚠️  Lỗi tạo Quotation: {e}")
        frappe.log_error(message=frappe.get_traceback(), title="Demo Quotation Error")
        return None


def _create_sales_order(company, quotation_name):
    """Create Sales Order from the Quotation."""
    if not quotation_name:
        print("⏭️  Không có Quotation, bỏ qua Sales Order")
        return None

    # Check if SO already exists from this quotation
    existing = frappe.db.get_value("Sales Order Item", {"prevdoc_docname": quotation_name}, "parent")
    if existing:
        print(f"⏭️  Sales Order đã tồn tại: {existing}")
        return existing

    try:
        from erpnext.selling.doctype.quotation.quotation import make_sales_order
        so = make_sales_order(quotation_name)
        so.delivery_date = add_days(nowdate(), 14)
        # Set delivery_date on items too
        for item in so.items:
            item.delivery_date = add_days(nowdate(), 14)
        so.insert(ignore_permissions=True)
        so.submit()
        print(f"✅ Created Sales Order: {so.name}")
        return so.name
    except Exception as e:
        print(f"⚠️  Lỗi tạo Sales Order: {e}")
        frappe.log_error(message=frappe.get_traceback(), title="Demo SO Error")
        return None


def _create_work_orders(company, abbr, so_name):
    """Create Work Orders for production."""
    # Use actual warehouse names (may differ from company abbr)
    wh_wip = frappe.db.get_value("Warehouse", {"name": ["like", "DA-WIP%"]}) or f"DA-WIP - {abbr}"
    wh_tp = frappe.db.get_value("Warehouse", {"name": ["like", "DA-TP%"]}) or f"DA-TP - {abbr}"
    wh_nvl = frappe.db.get_value("Warehouse", {"name": ["like", "DA-NVL%"]}) or f"DA-NVL - {abbr}"

    # Work Order 1: 22 Xa Go C450 from SO
    _create_single_work_order(
        company=company,
        item_code="TP-XG-C450x50x20-20",
        qty=22,
        sales_order=so_name,
        wip_warehouse=wh_wip,
        fg_warehouse=wh_tp,
        source_warehouse=wh_nvl,
        label="WO1: 22 Xa Go C450",
    )

    # Work Order 2: 90 San Deck PM760 (standalone, for KH San Phuong Long)
    _create_single_work_order(
        company=company,
        item_code="TP-DECK-PM760-095",
        qty=90,
        sales_order=None,
        wip_warehouse=wh_wip,
        fg_warehouse=wh_tp,
        source_warehouse=wh_nvl,
        label="WO2: 90 San Deck PM760",
    )


def _create_single_work_order(company, item_code, qty, sales_order,
                               wip_warehouse, fg_warehouse, source_warehouse, label):
    """Create a single Work Order."""
    # Check existing
    filters = {"production_item": item_code, "company": company, "docstatus": 1}
    if sales_order:
        filters["sales_order"] = sales_order
    if frappe.db.exists("Work Order", filters):
        print(f"⏭️  Work Order đã tồn tại: {label}")
        return

    bom = frappe.db.get_value("BOM", {"item": item_code, "is_active": 1, "is_default": 1, "docstatus": 1}, "name")
    if not bom:
        print(f"⚠️  Không tìm thấy BOM cho {item_code}, bỏ qua {label}")
        return

    try:
        wo = frappe.get_doc({
            "doctype": "Work Order",
            "production_item": item_code,
            "bom_no": bom,
            "qty": qty,
            "company": company,
            "wip_warehouse": wip_warehouse,
            "fg_warehouse": fg_warehouse,
            "source_warehouse": source_warehouse,
            "sales_order": sales_order,
            "planned_start_date": nowdate(),
            "expected_delivery_date": add_days(nowdate(), 7),
        })
        wo.set_work_order_operations()
        wo.insert(ignore_permissions=True)
        wo.submit()
        # Set status to In Process (requires updating via db)
        frappe.db.set_value("Work Order", wo.name, "status", "In Process")
        print(f"✅ Created Work Order: {wo.name} ({label})")
    except Exception as e:
        print(f"⚠️  Lỗi tạo Work Order {label}: {e}")
        frappe.log_error(message=frappe.get_traceback(), title=f"Demo WO Error: {label}")


# ---------------------------------------------------------------------------
# Fix existing data
# ---------------------------------------------------------------------------

def fix_operation_sequences():
    """Fix sequence_id and warehouse fields on all existing BOM/WO/JC operations.

    Run via: bench --site das.localhost execute steel_fabrication.demo.fix_operation_sequences
    """
    company = frappe.db.get_single_value("Steel Fabrication Settings", "company") \
        or frappe.db.get_value("Company", {}, "name")
    abbr = frappe.db.get_value("Company", company, "abbr") or "VC"

    # Find actual warehouse names (may use different suffix than company abbr)
    wip_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-WIP%"]}) or f"DA-WIP - {abbr}"
    nvl_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-NVL%"]}) or f"DA-NVL - {abbr}"
    tp_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-TP%"]}) or f"DA-TP - {abbr}"

    # Fix BOM Operations
    boms = frappe.get_all("BOM", filters={"docstatus": 1}, pluck="name")
    for bom_name in boms:
        ops = frappe.db.sql("""
            SELECT name, idx FROM `tabBOM Operation`
            WHERE parent=%s ORDER BY idx
        """, bom_name, as_dict=True)
        total = len(ops)
        for i, op in enumerate(ops):
            updates = {"sequence_id": op.idx}
            if i == 0:
                updates["source_warehouse"] = nvl_wh
                updates["wip_warehouse"] = wip_wh
            elif i == total - 1:
                updates["fg_warehouse"] = tp_wh
            else:
                updates["wip_warehouse"] = wip_wh
            frappe.db.set_value("BOM Operation", op.name, updates)

    # Fix WO Operations
    wos = frappe.get_all("Work Order", filters={"docstatus": ["<", 2]}, pluck="name")
    for wo_name in wos:
        ops = frappe.db.sql("""
            SELECT name, idx FROM `tabWork Order Operation`
            WHERE parent=%s ORDER BY idx
        """, wo_name, as_dict=True)
        total = len(ops)
        for i, op in enumerate(ops):
            updates = {"sequence_id": op.idx}
            if i == 0:
                updates["source_warehouse"] = nvl_wh
                updates["wip_warehouse"] = wip_wh
            elif i == total - 1:
                updates["fg_warehouse"] = tp_wh
            else:
                updates["wip_warehouse"] = wip_wh
            frappe.db.set_value("Work Order Operation", op.name, updates)

    # Fix Job Card sequence_id from WO Operations
    frappe.db.sql("""
        UPDATE `tabJob Card` jc
        JOIN `tabWork Order Operation` woo
          ON woo.parent = jc.work_order AND woo.operation = jc.operation
        SET jc.sequence_id = woo.sequence_id
    """)

    # Set finished_good on BOM/WO operations where we know the BTP item
    BTP_MAP = {
        # (BOM item, operation) → BTP item code
        # Xà Gồ C450
        ("TP-XG-C450x50x20-20", "Xả cuộn"): "BTP-TAM-PHANG-HRC-20",
        ("TP-XG-C450x50x20-20", "Cắt dọc"): "BTP-THANH-CAT-HRC-20",
        ("TP-XG-C450x50x20-20", "Cán xà gồ"): "BTP-XG-C450-CHUA-DOT",
        ("TP-XG-C450x50x20-20", "Đột lỗ"): "BTP-XG-C450-DA-DOT",
        # Xà Gồ C200
        ("TP-XG-C200x50x20-15", "Xả cuộn"): "BTP-TAM-PHANG-HRC-15",
        ("TP-XG-C200x50x20-15", "Cắt dọc"): "BTP-THANH-CAT-HRC-15",
        ("TP-XG-C200x50x20-15", "Cán xà gồ"): "BTP-XG-C200-CHUA-DOT",
        ("TP-XG-C200x50x20-15", "Đột lỗ"): "BTP-XG-C200-DA-DOT",
        # Sàn Deck
        ("TP-DECK-PM760-095", "Xả cuộn"): "BTP-TAM-PHANG-GI-095",
        ("TP-DECK-PM760-095", "Cán sàn deck"): "BTP-DECK-CHUA-DONG-GOI",
        # Tôn lợp
        ("TP-TON-5S-045-XANH", "Xả cuộn"): "BTP-TAM-PHANG-PPGI-045",
        # Thép hộp
        ("TP-HOP-40x80-15", "Xả cuộn"): "BTP-TAM-PHANG-GI-115",
        ("TP-HOP-40x80-15", "Cắt dọc"): "BTP-THANH-CAT-GI-115",
    }

    for bom_name in boms:
        bom_item = frappe.db.get_value("BOM", bom_name, "item")
        ops = frappe.db.sql("""
            SELECT name, operation, idx FROM `tabBOM Operation`
            WHERE parent=%s ORDER BY idx
        """, bom_name, as_dict=True)
        total = len(ops)
        for i, op in enumerate(ops):
            if i < total - 1:  # Not the last operation
                btp = BTP_MAP.get((bom_item, op.operation))
                if btp and frappe.db.exists("Item", btp):
                    frappe.db.set_value("BOM Operation", op.name, "finished_good", btp)

    for wo_name in wos:
        prod_item = frappe.db.get_value("Work Order", wo_name, "production_item")
        ops = frappe.db.sql("""
            SELECT name, operation, idx FROM `tabWork Order Operation`
            WHERE parent=%s ORDER BY idx
        """, wo_name, as_dict=True)
        total = len(ops)
        for i, op in enumerate(ops):
            if i < total - 1:
                btp = BTP_MAP.get((prod_item, op.operation))
                if btp and frappe.db.exists("Item", btp):
                    frappe.db.set_value("Work Order Operation", op.name, "finished_good", btp)

    frappe.db.commit()
    print(f"✅ Fixed operation sequences for {len(boms)} BOMs, {len(wos)} WOs")


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def _configure_settings(company):
    """Configure Steel Fabrication Settings."""
    try:
        scrap_wh = frappe.db.get_value("Warehouse", {"name": ["like", "DA-PL%"]}) \
            or f"DA-PL - {frappe.db.get_value('Company', company, 'abbr') or 'VC'}"

        settings = frappe.get_doc("Steel Fabrication Settings")
        settings.company = company
        settings.default_scrap_threshold_kg = 5
        settings.deviation_alert_threshold_pct = 5
        if frappe.db.exists("Warehouse", scrap_wh):
            settings.default_scrap_warehouse = scrap_wh
        settings.save(ignore_permissions=True)
        print(f"✅ Configured Steel Fabrication Settings (company={company}, scrap_wh={scrap_wh})")
    except Exception as e:
        print(f"⚠️  Lỗi cấu hình Settings: {e}")
        frappe.log_error(message=frappe.get_traceback(), title="Demo Settings Error")

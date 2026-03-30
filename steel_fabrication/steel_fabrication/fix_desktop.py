"""Create Shop Floor workspace on desktop.
Run: bench --site das.localhost execute steel_fabrication.fix_desktop.run
"""
import frappe


def run():
    frappe.flags.ignore_permissions = True

    # Clean up all steel_fabrication workspaces
    for ws_name in frappe.db.get_all("Workspace",
        filters={"module": "Steel Fabrication"}, pluck="name"
    ):
        frappe.delete_doc("Workspace", ws_name, force=True)
    frappe.db.commit()

    # Create single workspace "Steel Fabrication"
    ws = frappe.get_doc({
        "doctype": "Workspace",
        "label": "Steel Fabrication",
        "title": "Steel Fabrication",
        "icon": "tool",
        "module": "Steel Fabrication",
        "public": 1,
        "sequence_id": 5,
        "content": "[]",
        "shortcuts": [
            {"type": "URL", "label": "🏭 Xưởng Sản Xuất", "url": "/app/shop-floor"},
            {"type": "DocType", "label": "📋 Lệnh Sản Xuất", "link_to": "Work Order"},
            {"type": "DocType", "label": "💰 Báo Giá", "link_to": "Quotation"},
            {"type": "DocType", "label": "📦 Đơn Hàng", "link_to": "Sales Order"},
            {"type": "DocType", "label": "📊 Barem Thép", "link_to": "Steel Barem"},
            {"type": "DocType", "label": "🔧 Sản Phẩm", "link_to": "Item"},
            {"type": "DocType", "label": "👥 Khách Hàng", "link_to": "Customer"},
            {"type": "DocType", "label": "🏢 Nhà Cung Cấp", "link_to": "Supplier"},
            {"type": "DocType", "label": "📐 Định Mức BOM", "link_to": "BOM"},
            {"type": "DocType", "label": "📥 Phiếu Nhập Kho", "link_to": "Purchase Receipt"},
            {"type": "DocType", "label": "🚛 Phiếu Giao Hàng", "link_to": "Delivery Note"},
            {"type": "DocType", "label": "📄 Hóa Đơn Bán", "link_to": "Sales Invoice"},
            {"type": "DocType", "label": "🔢 Serial No", "link_to": "Serial No"},
            {"type": "DocType", "label": "⚠️ Claim NCC", "link_to": "Material Claim"},
            {"type": "DocType", "label": "⚙️ Cài Đặt", "link_to": "Steel Fabrication Settings"},
        ],
    })
    ws.insert(ignore_permissions=True)
    frappe.db.commit()

    # Also create Workspace Sidebar if missing
    if not frappe.db.exists("Workspace Sidebar", "Steel Fabrication"):
        try:
            sidebar = frappe.new_doc("Workspace Sidebar")
            sidebar.title = "Steel Fabrication"
            sidebar.module = "Steel Fabrication"
            sidebar.standard = 1
            sidebar.app = "steel_fabrication"
            sidebar.flags.ignore_links = True
            sidebar.insert(ignore_permissions=True, set_name="Steel Fabrication")
            frappe.db.commit()
            print("  ✅ Workspace Sidebar created")
        except Exception as e:
            print(f"  ⚠️ Sidebar: {e}")
            frappe.db.rollback()

    print(f"✅ Workspace created: {ws.name}")
    print(f"   Truy cập: /desk/steel-fabrication")
    print(f"   Shop Floor: /app/shop-floor")

    frappe.flags.ignore_permissions = False

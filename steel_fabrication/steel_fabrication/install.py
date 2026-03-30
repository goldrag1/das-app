import frappe


def after_install():
    ensure_shop_floor_icon()


def ensure_shop_floor_icon():
    """Create or restore Shop Floor desktop icon."""
    if frappe.db.exists("Desktop Icon", {"label": "Xưởng SX"}):
        return

    # Also check old English label
    if frappe.db.exists("Desktop Icon", {"label": "Shop Floor"}):
        frappe.db.set_value(
            "Desktop Icon", {"label": "Shop Floor"}, "label", "Xưởng SX"
        )
        frappe.db.commit()
        print("Steel Fabrication: Renamed Shop Floor -> Xưởng SX")
        return

    frappe.get_doc(
        {
            "doctype": "Desktop Icon",
            "label": "Xưởng SX",
            "link_type": "External",
            "link": "/app/shop-floor",
            "icon": "factory",
            "app": "steel_fabrication",
            "standard": 0,
            "hidden": 0,
        }
    ).insert(ignore_permissions=True)
    frappe.db.commit()
    print("Steel Fabrication: Created Xưởng SX desktop icon")

import frappe


def create_workspace():
    """Create the App Store workspace with shortcuts and number cards."""
    # Create Number Cards first
    _create_number_cards()

    # Create or update workspace
    if frappe.db.exists("Workspace", "Nextstar Apps Store"):
        ws = frappe.get_doc("Workspace", "Nextstar Apps Store")
    else:
        ws = frappe.new_doc("Workspace")
        ws.name = "Nextstar Apps Store"

    ws.label = "Nextstar Apps Store"
    ws.title = "Nextstar Apps Store"
    ws.module = "Nextstar Apps Store"
    ws.icon = "apps"
    ws.is_standard = 1

    # Clear existing content
    ws.links = []
    ws.shortcuts = []
    ws.number_cards = []

    # Add shortcuts
    ws.append("shortcuts", {
        "label": "App Store",
        "type": "Page",
        "link_to": "app-store",
        "color": "#0066CC",
    })
    ws.append("shortcuts", {
        "label": "App Store Settings",
        "type": "DocType",
        "link_to": "App Store Settings",
    })
    ws.append("shortcuts", {
        "label": "Install History",
        "type": "DocType",
        "link_to": "App Install Log",
    })

    # Add number cards
    for card_name in ["Installed Apps", "Available Apps", "Install History"]:
        if frappe.db.exists("Number Card", card_name):
            ws.append("number_cards", {
                "number_card_name": card_name,
            })

    ws.save(ignore_permissions=True)
    frappe.db.commit()
    print(f"Workspace '{ws.name}' created/updated successfully")


def _create_number_cards():
    """Create dashboard number cards."""
    cards = [
        {
            "name": "Installed Apps",
            "label": "Installed Apps",
            "document_type": "Installed App Record",
            "function": "Count",
            "color": "#0066CC",
        },
        {
            "name": "Available Apps",
            "label": "Available Apps",
            "document_type": "App Listing",
            "function": "Count",
            "color": "#059669",
        },
        {
            "name": "Install History",
            "label": "Install History",
            "document_type": "App Install Log",
            "function": "Count",
            "color": "#D97706",
        },
    ]

    for card_data in cards:
        if frappe.db.exists("Number Card", card_data["name"]):
            continue
        card = frappe.new_doc("Number Card")
        card.name = card_data["name"]
        card.label = card_data["label"]
        card.document_type = card_data["document_type"]
        card.function = card_data["function"]
        card.color = card_data.get("color")
        card.is_standard = 1
        card.module = "Nextstar Apps Store"
        card.insert(ignore_permissions=True)
        print(f"Number Card '{card.name}' created")

    frappe.db.commit()

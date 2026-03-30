"""
Workflow Diagram API

Cung cap cac endpoint de lay cau hinh quy trinh (workflow) tu cac file JSON cua Workspace Sidebar.
Duoc su dung boi component frontend WorkflowDiagramBlock va script tu dong render.
"""

import json
import os
import frappe


@frappe.whitelist(allow_guest=False)
def get_workflow_config(workspace_name: str) -> dict:
    """
    Lay cau hinh so do quy trinh tu JSON sidebar cua workspace.

    Args:
        workspace_name: Ten cua workspace (vi du: "Mua hang", "Ton kho")

    Returns:
        dict chua danh sach cac node, connections va groups cho so do quy trinh
    """
    sidebar_config = get_sidebar_config(workspace_name)
    if not sidebar_config:
        return {"nodes": [], "connections": [], "groups": []}

    return parse_workflow_from_sidebar(sidebar_config)


def get_sidebar_config(workspace_name: str) -> dict | None:
    """
    Tai cau hinh sidebar tu file JSON hoac tu database.

    Uu tien file JSON trong thu muc workspace_sidebar (cho phep cau hinh workflow
    rieng biet ma khong can thay doi sidebar goc). Neu khong co file JSON,
    thu tai tu DocType 'Workspace Sidebar' trong database.
    """
    # Uu tien file JSON — cho phep overlay workflow config
    app_path = frappe.get_app_path("workflow_diagram")
    sidebar_folder = os.path.join(app_path, "workflow_configs")

    name_to_file = {
        "Buying": "buying.json",
        "Selling": "selling.json",
        "Stock": "stock.json",
        "Manufacturing": "manufacturing.json",
        "Invoicing": "invoicing.json",
        "Products": "products.json",
        "Trade-in": "trade_in.json",
        "Fitting": "fitting.json",
        "Coaching": "coaching.json",
        "CRM": "crm.json",
        "Accounts": "accounts.json",
        "HR": "hr.json",
        "E-Invoice": "integrations.json",
    }

    json_config = _load_json_config(sidebar_folder, workspace_name, name_to_file)
    if json_config:
        return json_config

    # Fallback: lay tu database
    try:
        sidebar = frappe.get_doc("Workspace Sidebar", workspace_name)
        return sidebar.as_dict()
    except frappe.DoesNotExistError:
        pass

    return None


def _load_json_config(sidebar_folder: str, workspace_name: str, name_to_file: dict) -> dict | None:
    """Tai cau hinh tu file JSON trong thu muc workspace_sidebar."""
    if not os.path.exists(sidebar_folder):
        return None

    filename = name_to_file.get(workspace_name)
    if filename:
        filepath = os.path.join(sidebar_folder, filename)
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)

    # Duyet qua tat ca file JSON de tim theo truong 'title' hoac 'name'
    for file in os.listdir(sidebar_folder):
        if file.endswith(".json"):
            filepath = os.path.join(sidebar_folder, file)
            with open(filepath, "r", encoding="utf-8") as f:
                config = json.load(f)
                if config.get("title") == workspace_name or config.get("name") == workspace_name:
                    return config

    return None


def parse_workflow_from_sidebar(sidebar_config: dict) -> dict:
    """
    Phan tich cau hinh sidebar de trich xuat cac node va ket noi cua quy trinh.

    Cac node quy trinh la cac item loai 'Section Break' co danh dau is_workflow_node=1.
    Cac item con nam duoi Section Break do se tro thanh cac hanh dong trong menu dropdown cua node.
    """
    items = sidebar_config.get("items", [])

    nodes = []
    connections = []
    groups = {}

    current_section = None
    current_children = []

    for item in items:
        item_type = item.get("type", "Link")

        if item_type == "Section Break":
            # Save previous section if it was a workflow node
            if current_section and (current_section.get("is_workflow_node") == 1 or current_section.get("is_workflow_node") == "1"):
                node = create_node_from_section(current_section, current_children)
                nodes.append(node)

                # Phan tich cac ket noi (connections) cua node nay
                connects_to = current_section.get("workflow_connects_to", "")
                if connects_to:
                    try:
                        targets = json.loads(connects_to) if isinstance(connects_to, str) else connects_to
                        if isinstance(targets, list):
                            for target in targets:
                                connections.append({
                                    "from": current_section.get("label"),
                                    "to": target
                                })
                    except (json.JSONDecodeError, TypeError):
                        pass

                # Phan loai vao nhom quy trinh (workflow group)
                group = current_section.get("workflow_group")
                if group:
                    if group not in groups:
                        groups[group] = {
                            "name": group,
                            "nodes": []
                        }
                    groups[group]["nodes"].append(current_section.get("label"))

            # Bat dau mot section moi
            current_section = item
            current_children = []

        elif item_type == "Link" and item.get("child"):
            # Day la mot item con thuoc ve section hien tai
            current_children.append({
                "label": item.get("label"),
                "link_to": item.get("link_to"),
                "link_type": item.get("link_type", "DocType"),
                "url": item.get("url"),
                "icon": item.get("icon")
            })

    # Xu ly section cuoi cung trong danh sach
    if current_section and (current_section.get("is_workflow_node") == 1 or current_section.get("is_workflow_node") == "1"):
        node = create_node_from_section(current_section, current_children)
        nodes.append(node)

        connects_to = current_section.get("workflow_connects_to", "")
        if connects_to:
            try:
                targets = json.loads(connects_to) if isinstance(connects_to, str) else connects_to
                if isinstance(targets, list):
                    for target in targets:
                        connections.append({
                            "from": current_section.get("label"),
                            "to": target
                        })
            except (json.JSONDecodeError, TypeError):
                pass

        group = current_section.get("workflow_group")
        if group:
            if group not in groups:
                groups[group] = {
                    "name": group,
                    "nodes": []
                }
            groups[group]["nodes"].append(current_section.get("label"))

    return {
        "nodes": nodes,
        "connections": connections,
        "groups": list(groups.values())
    }


def create_node_from_section(section: dict, children: list) -> dict:
    """Tao doi tuong node quy trinh tu mot section sidebar."""
    return {
        "id": section.get("label"),
        "label": section.get("label"),
        "icon": section.get("icon", "circle"),
        "color": section.get("workflow_color", "auto"),
        "group": section.get("workflow_group"),
        "lane": section.get("custom_lane") or section.get("lane") or "Main",
        "actions": children
    }


@frappe.whitelist(allow_guest=False)
def get_all_workflow_configs() -> dict:
    """
    Lay toan bo cau hinh quy trinh cho tat ca cac workspace.

    Returns:
        dict anh xa ten workspace sang cau hinh quy trinh tuong ung
    """
    app_path = frappe.get_app_path("workflow_diagram")
    sidebar_folder = os.path.join(app_path, "workflow_configs")

    configs = {}

    if os.path.exists(sidebar_folder):
        for filename in os.listdir(sidebar_folder):
            if filename.endswith(".json"):
                filepath = os.path.join(sidebar_folder, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    sidebar_config = json.load(f)
                    workspace_name = sidebar_config.get("title") or sidebar_config.get("name")
                    if workspace_name:
                        configs[workspace_name] = parse_workflow_from_sidebar(sidebar_config)

    return configs

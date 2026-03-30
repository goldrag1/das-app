app_name = "workflow_diagram"
app_title = "Workflow Diagram"
app_publisher = "DCNet"
app_description = "Visual workflow diagrams for ERPNext workspaces"
app_email = "info@dcnet.vn"
app_license = "MIT"
required_apps = ["frappe", "erpnext"]

app_include_css = ["/assets/workflow_diagram/css/workflow_diagram.css"]
app_include_js = ["/assets/workflow_diagram/js/workflow_auto_render.js"]

fixtures = [
    {
        "dt": "Custom Field",
        "filters": [["dt", "=", "Workspace Sidebar Item"], ["fieldname", "in", [
            "workflow_section", "is_workflow_node", "workflow_connects_to",
            "workflow_col", "workflow_color", "workflow_group"
        ]]]
    }
]

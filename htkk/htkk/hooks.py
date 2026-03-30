app_name = "htkk"
app_title = "HTKK"
app_publisher = "DCNet"
app_description = "Ho tro ke khai thue cho ERPNext"
app_icon = "file"
app_color = "#0080ff"
app_email = "info@dcnet.cloud"
app_license = "Proprietary"

required_apps = ["frappe", "erpnext"]

# Fixtures
# --------
fixtures = [
    {
        "doctype": "Workspace",
        "filters": [["module", "in", ["HTKK"]]],
    },
]

# Installation
# ------------
after_install = "htkk.htkk.install.after_install"
after_migrate = "htkk.htkk.install.after_install"

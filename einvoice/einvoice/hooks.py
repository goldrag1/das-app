app_name = "einvoice"
app_title = "EInvoice"
app_publisher = "DCNet"
app_description = "Multi-provider E-Invoice Integration for ERPNext v16"
app_email = "info@dcnet.vn"
app_license = "MIT"
required_apps = ["frappe", "erpnext"]

add_to_apps_screen = [
    {
        "name": "einvoice",
        "logo": "/assets/einvoice/images/logo.png",
        "title": "Hóa đơn điện tử",
        "route": "/app/einvoice-settings",
        "has_permission": "einvoice.einvoice.api.has_app_permission",
    }
]

doctype_js = {
    "Sales Invoice": "public/js/sales_invoice.js",
    "EInvoice Provider": "public/js/einvoice_provider.js",
}

doctype_list_js = {
    "Sales Invoice": "public/js/sales_invoice_list.js",
}

scheduler_events = {
    "cron": {
        "*/15 * * * *": [
            "einvoice.einvoice.tasks.sync_inward_invoices.run_if_frequency_match",
        ],
    },
    "hourly": [
        "einvoice.einvoice.tasks.sync_inward_invoices.run_if_frequency_match",
    ],
    "daily": [
        "einvoice.einvoice.tasks.sync_inward_invoices.run_if_frequency_match",
    ],
    "weekly": [
        "einvoice.einvoice.tasks.sync_inward_invoices.run_if_frequency_match",
    ],
}

after_install = "einvoice.einvoice.install.after_install"
after_uninstall = "einvoice.einvoice.install.after_uninstall"

fixtures = [
    {
        "dt": "Workspace",
        "filters": [["module", "=", "EInvoice"]],
    },
]

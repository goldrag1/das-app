app_name = "steel_fabrication"
app_title = "Steel Fabrication"
app_publisher = "Larry"
app_description = "Steel fabrication module for Vietnamese steel fabricators - barcode traceability, barem pricing, shop floor UI"
app_email = "info@dcnet.vn"
app_license = "mit"

required_apps = ["erpnext"]

after_install = "steel_fabrication.install.after_install"
after_migrate = "steel_fabrication.install.after_install"

app_include_js = ["/assets/steel_fabrication/js/desktop_icon.js"]

fixtures = [
	{
		"doctype": "Custom Field",
		"filters": [["name", "like", "%sf_%"]],
	},
	{
		"doctype": "Property Setter",
		"filters": [["name", "like", "%sf_%"]],
	},
	{
		"doctype": "Steel Barem",
	},
]

doc_events = {
	"Stock Entry": {
		"on_submit": "steel_fabrication.overrides.stock_entry.on_submit",
		"on_cancel": "steel_fabrication.overrides.stock_entry.on_cancel",
	},
	"Purchase Receipt": {
		"on_submit": "steel_fabrication.overrides.purchase_receipt.on_submit",
	},
	"Quotation": {
		"validate": "steel_fabrication.overrides.quotation.validate",
	},
	"Sales Invoice": {
		"validate": "steel_fabrication.overrides.sales_invoice.validate",
	},
	"Work Order": {
		"on_submit": "steel_fabrication.overrides.work_order.on_submit",
	},
}

scheduler_events = {
	"daily_long": [
		"steel_fabrication.api.telegram.send_daily_summary",
	],
}

# Desk JS for barem calculation on Quotation Item
doctype_js = {
	"Quotation": "public/js/quotation.js",
	"Sales Order": "public/js/sales_order.js",
	"Delivery Note": "public/js/delivery_note.js",
	"Sales Invoice": "public/js/sales_invoice.js",
	"Supplier Quotation": "public/js/purchase_common.js",
	"Purchase Order": "public/js/purchase_common.js",
	"Purchase Receipt": "public/js/purchase_common.js",
	"Purchase Invoice": "public/js/purchase_common.js",
	"Work Order": "public/js/work_order.js",
}

website_route_rules = [
	{"from_route": "/order-status/<token>", "to_route": "order_status"},
]

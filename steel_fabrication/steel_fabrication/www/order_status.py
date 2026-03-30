"""Public order status page — no login required.

URL: /order-status/<token>
The token is a UUID stored in Quotation.sf_tracking_token.
"""

import frappe

no_cache = 1


def get_context(context):
	token = frappe.form_dict.get("token")

	if not token:
		context.not_found = True
		return

	# Look up Quotation by tracking token
	quotation_name = frappe.db.get_value(
		"Quotation",
		{"sf_tracking_token": token},
		"name",
	)

	if not quotation_name:
		context.not_found = True
		return

	doc = frappe.get_doc("Quotation", quotation_name)

	# Company info
	context.company_name = doc.company or "Công Ty Thép Đức An"
	company_phone = frappe.db.get_value("Company", doc.company, "phone_no") if doc.company else None
	context.company_phone = company_phone or ""

	# Map workflow/docstatus to order status
	context.order_status, context.status_color, context.status_icon = _get_order_status(doc)

	# Item names only (no prices, no quantities for security)
	context.items = [{"item_name": item.item_name or item.item_code} for item in doc.get("items", [])]

	# Expected delivery date
	if doc.get("sf_expected_delivery"):
		context.expected_delivery = frappe.utils.formatdate(doc.sf_expected_delivery, "dd/MM/yyyy")
	else:
		context.expected_delivery = "Chưa xác định"

	context.not_found = False


def _get_order_status(doc):
	"""Derive a customer-facing status from the Quotation and linked documents.

	Returns (status_label, css_color_class, emoji).
	"""
	# Check if there is a linked Sales Order
	sales_order = frappe.db.get_value(
		"Sales Order Item",
		{"prevdoc_docname": doc.name, "docstatus": 1},
		"parent",
	)

	if not sales_order:
		# No SO yet — still processing the quotation
		return ("Chờ xử lý", "warning", "&#9203;")  # hourglass

	# Check if there is a Delivery Note linked to the SO
	delivery_note = frappe.db.get_value(
		"Delivery Note Item",
		{"against_sales_order": sales_order, "docstatus": 1},
		"parent",
	)

	if delivery_note:
		dn_status = frappe.db.get_value("Delivery Note", delivery_note, "docstatus")
		if dn_status == 1:
			return ("Đã giao", "success", "&#9989;")  # check

	# Check if there is a Work Order linked to the SO
	work_order = frappe.db.get_value(
		"Work Order",
		{"sales_order": sales_order, "docstatus": 1},
	)

	if work_order:
		wo_status = frappe.db.get_value("Work Order", work_order, "status")
		if wo_status == "Completed":
			return ("Sẵn sàng giao", "success-light", "&#128230;")  # package
		return ("Đang sản xuất", "primary", "&#9881;")  # gear

	return ("Chờ xử lý", "warning", "&#9203;")

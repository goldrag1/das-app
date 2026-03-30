import json

import frappe
from frappe.utils import flt


@frappe.whitelist()
def get_print_data_batch(serial_nos):
	"""Return print data for a batch of serial numbers."""
	if isinstance(serial_nos, str):
		serial_nos = json.loads(serial_nos)

	result = []
	for sn in serial_nos:
		sn = (sn or "").strip()
		if not sn:
			continue
		if not frappe.db.exists("Serial No", sn):
			continue

		sn_doc = frappe.get_doc("Serial No", sn)

		wo_name = ""
		customer_name = ""
		stock_entry = frappe.db.get_value(
			"Stock Entry Detail",
			{"serial_no": ["like", "%" + sn + "%"], "docstatus": 1},
			"parent",
		)
		if stock_entry:
			se = frappe.get_doc("Stock Entry", stock_entry)
			if se.work_order:
				wo_name = se.work_order
				customer_name = frappe.db.get_value("Work Order", se.work_order, "customer_name") or ""

		result.append({
			"serial_no": sn_doc.name,
			"item_code": sn_doc.item_code,
			"item_name": sn_doc.item_name,
			"description": sn_doc.description or "",
			"work_order": wo_name,
			"customer_name": customer_name,
			"warehouse": sn_doc.warehouse or "",
			"creation": str(sn_doc.creation)[:10] if sn_doc.creation else "",
		})

	return result


@frappe.whitelist()
def print_batch_labels(serial_nos):
	"""Return a full HTML page with barcode labels for all given serial numbers.

	Opens in a new tab; user can Ctrl+P to print.
	"""
	from steel_fabrication.api.barcode import get_code128_svg

	if isinstance(serial_nos, str):
		serial_nos = json.loads(serial_nos)

	labels_html = []
	for sn in serial_nos:
		sn = (sn or "").strip()
		if not sn or not frappe.db.exists("Serial No", sn):
			continue

		sn_doc = frappe.get_doc("Serial No", sn)
		svg = get_code128_svg(sn_doc.name)

		labels_html.append(f"""
		<div class="label">
			<div class="item-name">{frappe.utils.escape_html(sn_doc.item_name or sn_doc.item_code)}</div>
			<div class="barcode">{svg}</div>
			<div class="serial-text">{frappe.utils.escape_html(sn_doc.name)}</div>
			<div class="date">{str(sn_doc.creation)[:10] if sn_doc.creation else ""}</div>
		</div>
		""")

	page_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Barcode Labels ({len(labels_html)})</title>
<style>
@media print {{
	body {{ margin: 0; }}
	.label {{ page-break-inside: avoid; }}
	.no-print {{ display: none !important; }}
}}
body {{
	font-family: Arial, sans-serif;
	margin: 0;
	padding: 10px;
}}
.print-btn {{
	position: fixed;
	top: 10px;
	right: 10px;
	padding: 10px 24px;
	background: #171717;
	color: #fff;
	border: none;
	border-radius: 6px;
	font-size: 16px;
	cursor: pointer;
	z-index: 100;
}}
.labels-grid {{
	display: flex;
	flex-wrap: wrap;
	gap: 8px;
	justify-content: flex-start;
}}
.label {{
	border: 1px solid #ccc;
	padding: 8px 12px;
	width: 280px;
	text-align: center;
	border-radius: 4px;
}}
.item-name {{
	font-size: 11px;
	font-weight: bold;
	margin-bottom: 4px;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}}
.barcode svg {{
	width: 100%;
	height: 40px;
}}
.serial-text {{
	font-size: 12px;
	font-weight: bold;
	margin-top: 2px;
	font-family: monospace;
}}
.date {{
	font-size: 9px;
	color: #888;
}}
</style>
</head>
<body>
<button class="print-btn no-print" onclick="window.print()">🖨 In ({len(labels_html)} nhãn)</button>
<div class="labels-grid">
{"".join(labels_html)}
</div>
</body>
</html>"""

	return page_html


@frappe.whitelist()
def search_serial_for_print(query="", category="", limit=20):
	"""Search Serial No for label printing. Returns all serials (not just NVL).
	Category filter: NVL, THÀNH PHẨM, PHẾ LIỆU, or empty for all.
	"""
	like_query = f"%{query}%"

	# Use Item Group tree (lft/rgt) to include sub-groups
	category_filter = ""
	if category == "NVL":
		parent_group = frappe.db.get_value("Item Group", {"name": ["like", "%NVL%"]}, ["lft", "rgt"], as_dict=True) \
			or frappe.db.get_value("Item Group", {"name": ["like", "%Nguyên Vật Liệu%"]}, ["lft", "rgt"], as_dict=True) \
			or frappe.db.get_value("Item Group", {"name": ["like", "%Raw Material%"]}, ["lft", "rgt"], as_dict=True)
		if parent_group:
			category_filter = f"AND ig.lft >= {int(parent_group.lft)} AND ig.rgt <= {int(parent_group.rgt)}"
	elif category == "THÀNH PHẨM":
		parent_group = frappe.db.get_value("Item Group", {"name": ["like", "%Thành Phẩm%"]}, ["lft", "rgt"], as_dict=True) \
			or frappe.db.get_value("Item Group", {"name": ["like", "%TP%"]}, ["lft", "rgt"], as_dict=True) \
			or frappe.db.get_value("Item Group", {"name": ["like", "%Finished%"]}, ["lft", "rgt"], as_dict=True)
		if parent_group:
			category_filter = f"AND ig.lft >= {int(parent_group.lft)} AND ig.rgt <= {int(parent_group.rgt)}"
	elif category == "PHẾ LIỆU":
		parent_group = frappe.db.get_value("Item Group", {"name": ["like", "%Phế Liệu%"]}, ["lft", "rgt"], as_dict=True) \
			or frappe.db.get_value("Item Group", {"name": ["like", "%PL%"]}, ["lft", "rgt"], as_dict=True) \
			or frappe.db.get_value("Item Group", {"name": ["like", "%Scrap%"]}, ["lft", "rgt"], as_dict=True)
		if parent_group:
			category_filter = f"AND ig.lft >= {int(parent_group.lft)} AND ig.rgt <= {int(parent_group.rgt)}"

	results = frappe.db.sql(f"""
		SELECT sn.name as serial_no, sn.item_code,
			   IFNULL(sn.item_name, i.item_name) as item_name,
			   sn.warehouse, sn.status,
			   IFNULL(i.item_group, '') as item_group,
			   IFNULL(sn.sf_remaining_weight_kg, 0) as remaining_weight
		FROM `tabSerial No` sn
		LEFT JOIN `tabItem` i ON i.name = sn.item_code
		LEFT JOIN `tabItem Group` ig ON ig.name = i.item_group
		WHERE (
			sn.name LIKE %s
			OR sn.item_code LIKE %s
			OR IFNULL(sn.item_name, '') LIKE %s
			OR IFNULL(i.item_name, '') LIKE %s
			OR IFNULL(i.item_group, '') LIKE %s
		)
		{category_filter}
		ORDER BY sn.creation DESC
		LIMIT %s
	""", (like_query, like_query, like_query, like_query, like_query, int(limit)), as_dict=True)
	return results


@frappe.whitelist()
def get_serial_info(serial_no):
	"""Return serial details for label printing."""
	if not frappe.db.exists("Serial No", serial_no):
		frappe.throw("Không tìm thấy serial: " + serial_no)

	sn = frappe.get_doc("Serial No", serial_no)

	wo_name = ""
	customer_name = ""
	stock_entry = frappe.db.get_value(
		"Stock Entry Detail",
		{"serial_no": ["like", "%" + serial_no + "%"], "docstatus": 1},
		"parent",
	)
	if stock_entry:
		se = frappe.get_doc("Stock Entry", stock_entry)
		if se.work_order:
			wo_name = se.work_order
			customer_name = frappe.db.get_value("Work Order", se.work_order, "customer_name") or ""

	return {
		"serial_no": sn.name,
		"item_code": sn.item_code,
		"item_name": sn.item_name,
		"description": sn.description or "",
		"work_order": wo_name,
		"customer_name": customer_name,
		"warehouse": sn.warehouse or "",
		"creation": str(sn.creation)[:10] if sn.creation else "",
	}

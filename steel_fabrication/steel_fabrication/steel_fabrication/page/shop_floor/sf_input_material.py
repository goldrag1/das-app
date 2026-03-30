import frappe
import json
from frappe.utils import flt

from .sf_utils import _get_batch_remaining_qty, _get_batch_warehouse


@frappe.whitelist()
def add_input_material(job_card, serial_no=None, batch_no=None, input_value=None):
	"""Add an NVL batch or serial to this job card's input.
	Accepts batch_no, serial_no, or input_value (universal).
	Routes to batch or serial based on what the value matches.
	"""
	# Collect input from any param name
	input_value = (
		(input_value or "").strip()
		or (batch_no or "").strip()
		or (serial_no or "").strip()
	)
	if not input_value:
		frappe.throw("Vui lòng nhập serial/lô NVL")

	# Reset and re-route based on what input_value actually is
	serial_no = ""
	batch_no = ""
	if frappe.db.exists("Batch", input_value):
		batch_no = input_value
	elif frappe.db.exists("Serial No", input_value):
		serial_no = input_value
	else:
		# Fuzzy search for batch with stock
		query_like = f"%{input_value}%"
		matches = frappe.db.sql("""
			SELECT b.name
			FROM `tabBatch` b
			JOIN `tabItem` i ON i.name = b.item
			WHERE (b.name LIKE %s OR b.item LIKE %s OR i.item_name LIKE %s)
			  AND IFNULL(b.disabled, 0) = 0
			ORDER BY b.creation DESC
			LIMIT 5
		""", (query_like, query_like, query_like))
		found = False
		for (bname,) in matches:
			if _get_batch_remaining_qty(bname) > 0:
				batch_no = bname
				found = True
				break
		if not found:
			frappe.throw(f"Không tìm thấy lô hoặc serial nào khớp: {input_value}")

	# --- Batch-based input ---
	if batch_no:
		if not frappe.db.exists("Batch", batch_no):
			frappe.throw("Không tìm thấy lô: " + batch_no)

		remaining = _get_batch_remaining_qty(batch_no)
		if remaining <= 0:
			frappe.throw("Lô NVL này không còn tồn kho")

		# Check if already added
		existing = frappe.get_all(
			"Comment",
			filters={
				"reference_doctype": "Job Card",
				"reference_name": job_card,
				"comment_type": "Comment",
				"content": "sf_input_batch:" + batch_no,
			},
			limit=1,
		)
		if existing:
			frappe.throw("NVL này đã được thêm vào công đoạn")

		batch_doc = frappe.db.get_value(
			"Batch", batch_no,
			["name", "item", "batch_qty"],
			as_dict=True,
		)
		item_name = frappe.db.get_value("Item", batch_doc.item, "item_name") or batch_doc.item
		warehouse = _get_batch_warehouse(batch_no)

		jc = frappe.get_doc("Job Card", job_card)
		jc.add_comment("Comment", "sf_input_batch:" + batch_no)

		return {
			"batch_no": batch_doc.name,
			"serial_no": None,
			"item_code": batch_doc.item,
			"item_name": item_name,
			"remaining_weight": flt(remaining, 1),
			"original_weight": flt(batch_doc.batch_qty, 1),
			"warehouse": warehouse,
			"tracking_type": "batch",
		}

	# --- Serial-based input (legacy) ---
	if not frappe.db.exists("Serial No", serial_no):
		frappe.throw("Không tìm thấy serial: " + serial_no)

	sn_doc = frappe.db.get_value(
		"Serial No",
		serial_no,
		["name", "item_code", "item_name", "sf_remaining_weight_kg", "sf_original_weight_kg", "warehouse", "status"],
		as_dict=True,
	)

	if not sn_doc:
		frappe.throw("Không tìm thấy serial: " + serial_no)

	if not sn_doc.warehouse:
		frappe.throw("NVL này không còn trong kho")

	# Check if already added
	existing = frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": "Job Card",
			"reference_name": job_card,
			"comment_type": "Comment",
			"content": ["in", ["sf_input:" + serial_no, "sf_coil:" + serial_no]],
		},
		limit=1,
	)
	if existing:
		frappe.throw("NVL này đã được thêm vào công đoạn")

	jc = frappe.get_doc("Job Card", job_card)
	jc.add_comment("Comment", "sf_input:" + serial_no)

	return {
		"batch_no": None,
		"serial_no": sn_doc.name,
		"item_code": sn_doc.item_code,
		"item_name": sn_doc.item_name,
		"remaining_weight": flt(sn_doc.sf_remaining_weight_kg, 1),
		"original_weight": flt(sn_doc.sf_original_weight_kg, 1),
		"warehouse": sn_doc.warehouse or "",
		"tracking_type": "serial",
	}


@frappe.whitelist()
def remove_input_material(job_card, serial_no=None, batch_no=None):
	"""Remove an NVL from this job card's input.
	Accepts either batch_no or serial_no identifier.
	Deletes sf_input_batch:, sf_input:, and sf_coil: comments.
	"""
	identifier = (batch_no or serial_no or "").strip()
	if not identifier:
		frappe.throw("Vui lòng nhập serial/lô NVL cần bỏ")

	# Delete all possible comment formats for this identifier
	comments = frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": "Job Card",
			"reference_name": job_card,
			"comment_type": "Comment",
			"content": ["in", [
				"sf_input_batch:" + identifier,
				"sf_input:" + identifier,
				"sf_coil:" + identifier,
			]],
		},
		fields=["name"],
	)

	if not comments:
		frappe.throw("Không tìm thấy NVL này trong công đoạn")

	for c in comments:
		frappe.delete_doc("Comment", c.name, force=True)

	return {"status": "ok", "serial_no": identifier, "batch_no": identifier}


# Keep legacy endpoint as alias
@frappe.whitelist()
def scan_coil_for_job_card(job_card, serial_no=None, batch_no=None):
	"""Legacy alias for add_input_material."""
	return add_input_material(job_card, serial_no=serial_no, batch_no=batch_no)

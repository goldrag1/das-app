import frappe
import json
from frappe.utils import flt

from .sf_utils import _get_batch_remaining_qty
from .sf_job_card import _get_input_materials, _get_next_operations, _get_output_serials


@frappe.whitelist()
def transfer_to_next_operation(from_job_card, to_job_card):
	"""Transfer output serials from completed JC to next JC as inputs.
	Reads output serials from from_job_card.
	Adds them as input materials on to_job_card.
	Returns: count of transferred items.
	"""
	from_jc = frappe.get_doc("Job Card", from_job_card)
	wo = frappe.get_doc("Work Order", from_jc.work_order)

	# Get output serials from source JC
	output_serials = _get_output_serials(from_jc.name, wo.name, wo.production_item)

	if not output_serials:
		frappe.throw("Không có serial thành phẩm để chuyển")

	# Validate destination JC exists and belongs to same WO
	to_jc = frappe.get_doc("Job Card", to_job_card)
	if to_jc.work_order != from_jc.work_order:
		frappe.throw("Công đoạn đích không thuộc cùng lệnh sản xuất")

	# Add each output serial as input to the next JC
	transferred = 0
	for serial in output_serials:
		# Check if already added
		existing = frappe.get_all(
			"Comment",
			filters={
				"reference_doctype": "Job Card",
				"reference_name": to_job_card,
				"comment_type": "Comment",
				"content": ["in", ["sf_input:" + serial, "sf_coil:" + serial]],
			},
			limit=1,
		)
		if not existing:
			to_jc.add_comment("Comment", "sf_input:" + serial)
			transferred += 1

	return {
		"status": "ok",
		"transferred": transferred,
		"total_serials": len(output_serials),
		"to_job_card": to_job_card,
	}


@frappe.whitelist()
def get_post_operation_data(job_card):
	"""Get data for post-operation handling screen.

	Returns:
	- remaining_inputs: NVL serials with UPDATED remaining weights (only those with weight > 0)
	- is_last_operation: bool (no more operations after this one)
	- next_operations: list of subsequent JCs
	- weight_summary: {total_consumed, total_scrap, total_remaining_nvl, balance_ok}
	"""
	jc = frappe.get_doc("Job Card", job_card)
	wo = frappe.get_doc("Work Order", jc.work_order)

	# Get input materials with current weights (refreshed from batch/serial)
	input_materials = _get_input_materials(jc.name)

	for mat in input_materials:
		if mat.get("tracking_type") == "batch" and mat.get("batch_no"):
			# Batch-based: refresh remaining from SLE
			mat["remaining_weight"] = flt(_get_batch_remaining_qty(mat["batch_no"]), 1)
		elif mat.get("serial_no"):
			# Serial-based: refresh from Serial No doc
			sn_data = frappe.db.get_value("Serial No", mat["serial_no"],
				["sf_remaining_weight_kg", "sf_original_weight_kg"], as_dict=True)
			if sn_data:
				mat["remaining_weight"] = flt(sn_data.sf_remaining_weight_kg, 1)
				mat["original_weight"] = flt(sn_data.sf_original_weight_kg, 1)

	# Filter to only those with remaining weight > 0
	remaining_inputs = [m for m in input_materials if flt(m.get("remaining_weight", 0)) > 0]

	# Check if last operation
	next_ops = _get_next_operations(wo.name, jc.sequence_id or 0, jc.name)
	is_last = len(next_ops) == 0

	# Weight summary
	completed_qty = sum(flt(row.completed_qty) for row in jc.time_logs or [])

	# Estimate consumed weight from BOM
	total_consumed = 0
	if wo.bom_no:
		bom_items = frappe.get_all("BOM Item",
			filters={"parent": wo.bom_no},
			fields=["qty"],
		)
		nvl_per_unit = sum(flt(bi.qty) for bi in bom_items)
		total_consumed = nvl_per_unit * flt(completed_qty)

	# Scrap weight
	scrap_weight = 0
	if hasattr(jc, "sf_scrap_items") and jc.sf_scrap_items:
		import json as _json
		try:
			scrap_list = _json.loads(jc.sf_scrap_items)
			scrap_weight = sum(flt(s.get("qty", 0)) for s in scrap_list)
		except (ValueError, TypeError):
			pass

	total_remaining = sum(flt(m.get("remaining_weight", 0)) for m in remaining_inputs)

	return {
		"remaining_inputs": remaining_inputs,
		"is_last_operation": is_last,
		"next_operations": next_ops,
		"weight_summary": {
			"total_consumed": flt(total_consumed, 1),
			"total_scrap": flt(scrap_weight, 1),
			"total_remaining_nvl": flt(total_remaining, 1),
			"balance_ok": True,
		}
	}


@frappe.whitelist()
def process_post_operation(job_card, decisions):
	"""Process post-operation decisions.

	decisions is a JSON string:
	{
		"remaining_inputs": [
			{"serial_no": "DA-NVL-001", "action": "return_warehouse"} or
			{"serial_no": "DA-NVL-001", "action": "next_operation", "target_jc": "JC-00200"} or
			{"batch_no": "BATCH-001", "action": "next_operation", "target_jc": "JC-00200"}
		],
		"outputs": [
			{"serial_no": "DA-TP-001", "action": "next_operation", "target_jc": "JC-00200"} or
			{"serial_no": "DA-TP-001", "action": "store_warehouse"} or
			{"batch_no": "BATCH-002", "action": "next_operation", "target_jc": "JC-00200"}
		]
	}
	"""
	import json as _json

	if isinstance(decisions, str):
		decisions = _json.loads(decisions)

	jc = frappe.get_doc("Job Card", job_card)
	wo = frappe.get_doc("Work Order", jc.work_order)

	transferred_count = 0

	# Process remaining inputs
	for inp in decisions.get("remaining_inputs", []):
		serial_no = inp.get("serial_no")
		batch_no = inp.get("batch_no")
		action = inp.get("action", "return_warehouse")

		if action == "next_operation":
			target_jc = inp.get("target_jc")
			if target_jc and (serial_no or batch_no):
				if batch_no:
					comment_tag = "sf_input_batch:" + batch_no
					check_tags = [comment_tag]
				else:
					comment_tag = "sf_input:" + serial_no
					check_tags = ["sf_input:" + serial_no, "sf_coil:" + serial_no]

				existing = frappe.get_all("Comment",
					filters={
						"reference_doctype": "Job Card",
						"reference_name": target_jc,
						"comment_type": "Comment",
						"content": ["in", check_tags],
					},
					limit=1,
				)
				if not existing:
					to_jc = frappe.get_doc("Job Card", target_jc)
					to_jc.add_comment("Comment", comment_tag)
					transferred_count += 1

	# Process outputs
	for out in decisions.get("outputs", []):
		serial_no = out.get("serial_no")
		batch_no = out.get("batch_no")
		action = out.get("action", "store_warehouse")

		if action == "next_operation":
			target_jc = out.get("target_jc")
			if target_jc and (serial_no or batch_no):
				if batch_no:
					comment_tag = "sf_input_batch:" + batch_no
					check_tags = [comment_tag]
				else:
					comment_tag = "sf_input:" + serial_no
					check_tags = ["sf_input:" + serial_no, "sf_coil:" + serial_no]

				existing = frappe.get_all("Comment",
					filters={
						"reference_doctype": "Job Card",
						"reference_name": target_jc,
						"comment_type": "Comment",
						"content": ["in", check_tags],
					},
					limit=1,
				)
				if not existing:
					to_jc = frappe.get_doc("Job Card", target_jc)
					to_jc.add_comment("Comment", comment_tag)
					transferred_count += 1

	return {
		"status": "ok",
		"transferred": transferred_count,
	}

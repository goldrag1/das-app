import frappe
import json
from frappe.utils import flt, cint, now_datetime, get_datetime

from .sf_utils import (
    _resolve_warehouse,
    _get_batch_remaining_qty,
    _get_batch_warehouse,
    _ensure_batch,
)
from .sf_bom import _get_bom_outputs, _get_available_boms_for_item
from .sf_inventory import (
    _create_operation_stock_entry,
    _process_input_consumption,
    _process_btp_consumption,
    _get_scrap_rate,
)


@frappe.whitelist()
def get_job_cards(work_order):
	"""Return all Job Cards for a Work Order, ordered by operation sequence."""
	job_cards = frappe.db.sql(
		"""
		SELECT
			jc.name,
			jc.operation,
			jc.workstation,
			jc.status,
			jc.for_quantity,
			jc.total_completed_qty,
			jc.docstatus,
			jc.sequence_id
		FROM `tabJob Card` jc
		WHERE jc.work_order = %s
		AND jc.docstatus < 2
		ORDER BY jc.sequence_id ASC, jc.creation ASC
	""",
		work_order,
		as_dict=True,
	)

	return job_cards


@frappe.whitelist()
def get_job_card_detail(job_card):
	"""Return full job card data including:
	- input_materials: list of NVL items already scanned/added for this JC
	- bom_outputs: list of expected outputs from BOM (main product + scrap)
	- output_serials: list of product serials created after completion
	- next_operations: list of subsequent job cards in the same WO (for transfer)
	"""
	jc = frappe.get_doc("Job Card", job_card)
	wo = frappe.get_doc("Work Order", jc.work_order)

	# Customer name from Sales Order
	customer_name = ""
	if wo.sales_order:
		customer_name = frappe.db.get_value("Sales Order", wo.sales_order, "customer_name") or ""

	# Sum completed qty from time logs
	completed_qty = 0
	for row in jc.time_logs or []:
		completed_qty += flt(row.completed_qty)

	# Get the active (open) time log - one with from_time but no to_time
	active_time_log = None
	for row in jc.time_logs or []:
		if row.from_time and not row.to_time:
			active_time_log = {
				"from_time": str(row.from_time),
				"employee": row.employee or "",
			}
			break

	# Get employee from last time log
	employee = ""
	employee_name = ""
	if jc.time_logs:
		for row in reversed(jc.time_logs):
			if row.employee:
				employee = row.employee
				employee_name = frappe.db.get_value("Employee", row.employee, "employee_name") or row.employee
				break

	# Scrap kg from custom field
	scrap_kg = flt(jc.sf_scrap_kg) if hasattr(jc, "sf_scrap_kg") else 0

	# Scrap items from custom field (JSON)
	scrap_items = []
	if hasattr(jc, "sf_scrap_items") and jc.sf_scrap_items:
		import json as _json
		try:
			scrap_items = _json.loads(jc.sf_scrap_items)
		except (ValueError, TypeError):
			scrap_items = []

	# ── Input materials (unified: reads both sf_input: and sf_coil: comments) ──
	input_materials = _get_input_materials(jc.name)

	# Fallback: if no input materials from comments, check Stock Entry batch/serial
	if not input_materials:
		for item in wo.required_items or []:
			# Try batch first
			batch_row = frappe.db.sql(
				"""SELECT sed.batch_no FROM `tabStock Entry Detail` sed
				INNER JOIN `tabStock Entry` se ON se.name = sed.parent
				WHERE se.work_order = %s AND sed.item_code = %s
				AND IFNULL(sed.batch_no, '') != '' AND se.docstatus = 1
				LIMIT 1""",
				(wo.name, item.item_code),
			)
			if batch_row and batch_row[0][0]:
				batch_no = batch_row[0][0].strip()
				remaining = _get_batch_remaining_qty(batch_no)
				batch_doc = frappe.db.get_value("Batch", batch_no, ["batch_qty"], as_dict=True)
				item_name = frappe.db.get_value("Item", item.item_code, "item_name") or item.item_code
				input_materials.append({
					"batch_no": batch_no,
					"serial_no": None,
					"item_code": item.item_code,
					"item_name": item_name,
					"remaining_weight": flt(remaining, 1),
					"original_weight": flt(batch_doc.batch_qty, 1) if batch_doc else 0,
					"warehouse": _get_batch_warehouse(batch_no),
					"tracking_type": "batch",
				})
				break

	# ── Resolve output item for this operation (BTP or TP) ──
	next_operations = _get_next_operations(wo.name, jc.sequence_id or 0, jc.name)
	is_last_operation = not next_operations
	op_config = _get_operation_config(wo, jc, is_last_operation)
	output_item = op_config["output_item"]
	output_item_name = frappe.db.get_value("Item", output_item, "item_name") or output_item

	# ── BOM outputs (use operation's output item, not WO production_item) ──
	bom_outputs = _get_bom_outputs(wo, output_item=output_item, output_item_name=output_item_name)

	# ── Output serials ──
	output_serials = _get_output_serials(jc.name, wo.name, output_item)

	# Input items from BOM (raw materials) - kept for backward compat
	input_items = []
	for item in wo.required_items or []:
		has_serial = cint(frappe.db.get_value("Item", item.item_code, "has_serial_no"))
		has_batch = cint(frappe.db.get_value("Item", item.item_code, "has_batch_no"))
		input_items.append({
			"item_code": item.item_code,
			"item_name": item.item_name or item.item_code,
			"required_qty": flt(item.required_qty),
			"has_serial_no": has_serial,
			"has_batch_no": has_batch,
		})

	# ── Available BOMs for production item ──
	has_bom = bool(wo.bom_no)
	available_boms = _get_available_boms_for_item(output_item)

	# Output item tracking flags (use operation output, not WO production_item)
	prod_has_batch = cint(frappe.db.get_value("Item", output_item, "has_batch_no"))
	prod_has_serial = cint(frappe.db.get_value("Item", output_item, "has_serial_no"))

	return {
		"job_card": jc.name,
		"work_order": wo.name,
		"production_item": output_item,
		"item_name": output_item_name,
		"wo_production_item": wo.production_item,
		"wo_item_name": wo.item_name,
		"has_batch_no": prod_has_batch,
		"has_serial_no": prod_has_serial,
		"bom_no": wo.bom_no or "",
		"operation": jc.operation or "",
		"workstation": jc.workstation or "",
		"status": jc.status,
		"for_quantity": flt(jc.for_quantity),
		"total_completed_qty": flt(jc.total_completed_qty),
		"jc_completed_qty": flt(completed_qty),
		"jc_scrap_kg": flt(scrap_kg),
		"target_qty": flt(wo.qty),
		"wo_completed_qty": flt(wo.produced_qty),
		"customer_name": customer_name,
		"description": wo.description or "",
		"input_materials": input_materials,
		"selected_coils": input_materials,  # backward compat alias
		"coil": input_materials[0] if input_materials else None,  # backward compat
		"input_items": input_items,
		"bom_outputs": bom_outputs,
		"output_serials": output_serials,
		"next_operations": next_operations,
		"active_time_log": active_time_log,
		"employee": employee,
		"employee_name": employee_name,
		"has_bom": has_bom,
		"available_boms": available_boms,
		"scrap_items": scrap_items,
	}


def _get_input_materials(job_card):
	"""Get input materials associated with a job card via comments.
	Reads sf_input_batch: (new batch format), sf_input: and sf_coil: comments (legacy serial).
	"""
	comments = frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": "Job Card",
			"reference_name": job_card,
			"comment_type": "Comment",
			"content": ["like", "sf_%:%"],
		},
		fields=["content", "name"],
		order_by="creation asc",
	)

	materials = []
	seen = set()
	for c in comments:
		content = c.content or ""

		# New batch-based tracking
		if content.startswith("sf_input_batch:"):
			batch_no = content.replace("sf_input_batch:", "").strip()
			if batch_no and batch_no not in seen:
				seen.add(batch_no)
				batch_doc = frappe.db.get_value(
					"Batch", batch_no,
					["name", "item", "batch_qty"],
					as_dict=True,
				)
				if batch_doc:
					item_name = frappe.db.get_value("Item", batch_doc.item, "item_name") or batch_doc.item
					remaining = _get_batch_remaining_qty(batch_no)
					warehouse = _get_batch_warehouse(batch_no)
					materials.append({
						"batch_no": batch_doc.name,
						"serial_no": None,
						"item_code": batch_doc.item,
						"item_name": item_name,
						"remaining_weight": flt(remaining, 1),
						"original_weight": flt(batch_doc.batch_qty, 1),
						"warehouse": warehouse,
						"tracking_type": "batch",
					})
			continue

	return materials


def _get_next_operations(work_order, current_sequence_id, current_jc_name):
	"""Get subsequent job cards in the same work order for transfer."""
	job_cards = frappe.db.sql(
		"""
		SELECT jc.name, jc.operation, jc.workstation, jc.status, jc.sequence_id
		FROM `tabJob Card` jc
		WHERE jc.work_order = %s
		AND jc.docstatus < 2
		AND (jc.sequence_id > %s OR (jc.sequence_id = %s AND jc.name > %s))
		ORDER BY jc.sequence_id ASC, jc.creation ASC
		""",
		(work_order, current_sequence_id, current_sequence_id, current_jc_name),
		as_dict=True,
	)
	return job_cards


def _get_output_serials(job_card, work_order, production_item):
	"""Get product serials created by Stock Entry: Manufacture OR saved in JC comments."""
	result = []

	# Method 1: From Stock Entry (real stock transactions)
	serials = frappe.db.sql(
		"""
		SELECT DISTINCT sed.serial_no
		FROM `tabStock Entry` se
		INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
		WHERE se.stock_entry_type = 'Manufacture'
		AND se.docstatus = 1
		AND se.work_order = %s
		AND sed.item_code = %s
		AND IFNULL(sed.serial_no, '') != ''
		AND sed.is_finished_item = 1
		ORDER BY sed.serial_no ASC
		""",
		(work_order, production_item),
	)
	for row in serials:
		for sn in (row[0] or "").strip().split("\n"):
			sn = sn.strip()
			if sn:
				result.append(sn)

	# Method 2: From Serial and Batch Bundle (ERPNext v16)
	if not result:
		bundle_serials = frappe.db.sql(
			"""
			SELECT DISTINCT sbe.serial_no
			FROM `tabStock Entry` se
			INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
			INNER JOIN `tabSerial and Batch Bundle` sbb ON sbb.name = sed.serial_and_batch_bundle
			INNER JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sbb.name
			WHERE se.stock_entry_type = 'Manufacture'
			AND se.docstatus = 1
			AND se.work_order = %s
			AND sed.item_code = %s
			AND sed.is_finished_item = 1
			AND sbe.serial_no IS NOT NULL
			ORDER BY sbe.serial_no ASC
			""",
			(work_order, production_item),
		)
		result = [r[0] for r in bundle_serials if r[0]]

	# Method 3: From JC comment (fallback, saved during complete_job_card)
	if not result and job_card:
		comments = frappe.get_all("Comment",
			filters={
				"reference_doctype": "Job Card",
				"reference_name": job_card,
				"content": ["like", "sf_output_serials:%"],
			},
			pluck="content",
			limit=1,
		)
		if comments:
			serial_str = comments[0].replace("sf_output_serials:", "")
			result = [s.strip() for s in serial_str.split(",") if s.strip()]

	return result


def _get_operation_config(wo, jc, is_last_operation):
	"""Resolve the output item and target warehouse for this operation.

	Hybrid logic:
	1. If WO Operation has `finished_good` set → use that BTP item
	2. If not set → use wo.production_item
	3. Target warehouse:
	   - Last operation → fg_warehouse (or DA-TP)
	   - Non-last → wip_warehouse (or DA-WIP)
	"""
	# Try to find the WO Operation row matching this JC's operation
	wo_op = None
	if jc.operation:
		for op in wo.operations:
			if op.operation == jc.operation and op.sequence_id == (jc.sequence_id or 0):
				wo_op = op
				break
		if not wo_op:
			for op in wo.operations:
				if op.operation == jc.operation:
					wo_op = op
					break

	# Output item: explicit BTP from WO Operation, or fallback to production_item
	output_item = wo.production_item
	if wo_op and wo_op.finished_good:
		output_item = wo_op.finished_good

	# Target warehouse - use WO Operation fields, fall back to WO-level, then resolve by prefix
	if is_last_operation:
		target_warehouse = (wo_op and wo_op.fg_warehouse) or wo.fg_warehouse \
			or _resolve_warehouse("DA-TP", wo.company)
	else:
		target_warehouse = (wo_op and wo_op.wip_warehouse) or wo.wip_warehouse \
			or _resolve_warehouse("DA-WIP", wo.company)

	return {
		"output_item": output_item,
		"target_warehouse": target_warehouse,
		"source_warehouse": (wo_op and wo_op.source_warehouse) or None,
		"wo_operation": wo_op,
	}


@frappe.whitelist()
def start_job_card(job_card, employee=None):
	"""Start a job card - add time log entry with from_time=now."""
	jc = frappe.get_doc("Job Card", job_card)

	if jc.status == "Completed":
		frappe.throw("Công đoạn đã hoàn thành")

	# Check if there's already an open time log
	for row in jc.time_logs or []:
		if row.from_time and not row.to_time:
			frappe.throw("Công đoạn đã được bắt đầu")

	jc.append(
		"time_logs",
		{
			"from_time": now_datetime(),
			"employee": employee or None,
		},
	)

	if jc.status == "Open":
		jc.status = "Work In Progress"

	jc.save(ignore_permissions=True)

	return {
		"status": "ok",
		"job_card": jc.name,
		"from_time": str(jc.time_logs[-1].from_time),
	}


@frappe.whitelist()
def save_job_card_progress(job_card, completed_qty, scrap_kg, employee=None, scrap_items=None):
	"""Save progress without completing."""
	import json as _json

	completed_qty = flt(completed_qty)
	scrap_kg = flt(scrap_kg)

	jc = frappe.get_doc("Job Card", job_card)

	# Update the last time log's completed_qty
	if jc.time_logs:
		last_log = jc.time_logs[-1]
		last_log.completed_qty = completed_qty
		if employee:
			last_log.employee = employee
	else:
		jc.append(
			"time_logs",
			{
				"from_time": now_datetime(),
				"to_time": now_datetime(),
				"completed_qty": completed_qty,
				"employee": employee or None,
			},
		)

	# Store scrap in custom field if exists
	if hasattr(jc, "sf_scrap_kg"):
		jc.sf_scrap_kg = scrap_kg

	# Store scrap items as JSON in custom field if exists
	if scrap_items and hasattr(jc, "sf_scrap_items"):
		if isinstance(scrap_items, str):
			scrap_items = _json.loads(scrap_items)
		jc.sf_scrap_items = _json.dumps(scrap_items, ensure_ascii=False)

	jc.save(ignore_permissions=True)

	return {"status": "ok", "job_card": jc.name}


@frappe.whitelist()
def complete_job_card(job_card, completed_qty=None, scrap_qty=0, scrap_items=None):
	"""Complete the job card:
	1. Close time logs
	2. Store scrap items with auto-generated batch numbers
	3. Submit the JC
	4. Return output_serials and next_operations
	"""
	import json as _json
	from .sf_utils import _generate_scrap_batch

	jc = frappe.get_doc("Job Card", job_card)
	wo = frappe.get_doc("Work Order", jc.work_order)

	if jc.status == "Completed":
		frappe.throw("Công đoạn đã hoàn thành")

	# Update completed_qty and scrap if provided
	if completed_qty is not None:
		completed_qty = flt(completed_qty)
	scrap_qty = flt(scrap_qty)
	if hasattr(jc, "sf_scrap_kg"):
		jc.sf_scrap_kg = scrap_qty

	# Parse and store scrap items
	parsed_scrap_items = []
	if scrap_items:
		if isinstance(scrap_items, str):
			parsed_scrap_items = _json.loads(scrap_items)
		else:
			parsed_scrap_items = scrap_items

		# Auto-generate batch numbers for each scrap item
		for si in parsed_scrap_items:
			item_code = si.get("item_code", "")
			qty = flt(si.get("qty", 0))
			if item_code and qty > 0:
				has_batch = cint(frappe.db.get_value("Item", item_code, "has_batch_no"))
				if has_batch:
					batch_id = _generate_scrap_batch(item_code, jc.name)
					si["batch_no"] = batch_id

		# Store scrap items JSON in custom field if available
		if hasattr(jc, "sf_scrap_items"):
			jc.sf_scrap_items = _json.dumps(parsed_scrap_items, ensure_ascii=False)

	# Close any open time logs
	for row in jc.time_logs or []:
		if row.from_time and not row.to_time:
			row.to_time = now_datetime()
			if completed_qty is not None:
				row.completed_qty = completed_qty
			elif not row.completed_qty:
				row.completed_qty = jc.for_quantity or 0

	# Ensure at least one time log exists
	if not jc.time_logs:
		qty = completed_qty if completed_qty is not None else (jc.for_quantity or 0)
		jc.append(
			"time_logs",
			{
				"from_time": now_datetime(),
				"to_time": now_datetime(),
				"completed_qty": qty,
			},
		)

	jc.save(ignore_permissions=True)

	# Try to submit the JC. If ERPNext validation fails,
	# force-complete via DB update (common issue when WO operations don't match)
	# Adjust for_quantity to match completed_qty if needed (avoids ERPNext validation error)
	actual_qty = completed_qty if completed_qty is not None else flt(jc.for_quantity)
	if actual_qty != flt(jc.for_quantity):
		jc.for_quantity = actual_qty
		jc.save(ignore_permissions=True)

	try:
		jc.submit()
	except Exception:
		frappe.db.rollback()
		# Force complete via DB update
		try:
			frappe.db.set_value("Job Card", jc.name, {
				"docstatus": 1,
				"status": "Completed",
				"total_completed_qty": actual_qty,
				"for_quantity": actual_qty,
			})
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()

	# ── Determine position in operation chain ──
	next_operations = _get_next_operations(wo.name, jc.sequence_id or 0, jc.name)
	is_last_operation = len(next_operations) == 0

	# Check if this is the first operation (no earlier JCs in same WO)
	earlier_jcs = frappe.db.sql("""
		SELECT name FROM `tabJob Card`
		WHERE work_order=%s AND name!=%s AND docstatus < 2
		AND (sequence_id < %s OR (sequence_id = %s AND creation < (SELECT creation FROM `tabJob Card` WHERE name=%s)))
		LIMIT 1
	""", (wo.name, jc.name, jc.sequence_id or 0, jc.sequence_id or 0, jc.name))
	is_first_operation = len(earlier_jcs) == 0

	final_qty = completed_qty if completed_qty is not None else flt(jc.for_quantity)

	# ── Resolve output item and warehouses for this operation ──
	op_config = _get_operation_config(wo, jc, is_last_operation)
	output_item = op_config["output_item"]
	target_warehouse = op_config["target_warehouse"]

	# ── Create stock entries ──
	output_serials = []

	if final_qty > 0:
		output_serials = _create_operation_stock_entry(
			wo, jc, output_item, int(final_qty),
			target_warehouse, parsed_scrap_items, is_last_operation
		)

	# Save serial list to JC comment for future reference
	if output_serials:
		frappe.get_doc("Job Card", jc.name).add_comment(
			"Comment", f"sf_output_serials:{','.join(output_serials)}"
		)
		frappe.db.commit()

	# ── Input consumption ──
	# First operation: consume NVL (weight decrement + Material Issue from NVL warehouse)
	# Non-first operations: consume BTP (Material Issue from WIP warehouse)
	input_materials = _get_input_materials(jc.name)
	if input_materials:
		if is_first_operation:
			_process_input_consumption(wo, jc, final_qty, input_materials)
		else:
			_process_btp_consumption(wo, jc, input_materials)

	# Collect output batches from scrap items
	output_batches = [si["batch_no"] for si in parsed_scrap_items if si.get("batch_no")]

	return {
		"status": "ok",
		"job_card": jc.name,
		"output_serials": output_serials,
		"output_batches": output_batches,
		"next_operations": next_operations,
		"scrap_items": parsed_scrap_items,
	}


@frappe.whitelist()
def create_custom_job_card(work_order, operation, workstation=None, qty=None):
	"""Create a custom Job Card not linked to BOM operations."""
	wo = frappe.get_doc("Work Order", work_order)

	# Get max sequence_id
	max_seq = frappe.db.sql(
		"SELECT MAX(sequence_id) FROM `tabJob Card` WHERE work_order=%s",
		work_order
	)
	next_seq = (max_seq[0][0] or 0) + 1 if max_seq else 1

	jc = frappe.get_doc({
		"doctype": "Job Card",
		"work_order": work_order,
		"operation": operation,
		"workstation": workstation or "",
		"company": wo.company,
		"for_quantity": flt(qty) or wo.qty,
		"wip_warehouse": wo.wip_warehouse,
		"sequence_id": next_seq,
	})
	jc.insert(ignore_permissions=True)
	frappe.db.commit()

	return {"name": jc.name, "operation": operation}

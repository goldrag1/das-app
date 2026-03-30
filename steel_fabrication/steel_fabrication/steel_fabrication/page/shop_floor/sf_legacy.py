import frappe
from frappe.utils import flt, cint, now_datetime

from .sf_utils import _get_batch_remaining_qty


# ── Keep legacy endpoints for backward compatibility ──


@frappe.whitelist()
def get_job_card_data(work_order):
	"""Legacy: Return job card info for a WO (kept for backward compat)."""
	wo = frappe.get_doc("Work Order", work_order)

	job_card_name = frappe.db.get_value(
		"Job Card",
		{
			"work_order": work_order,
			"status": ["in", ["Open", "Work In Progress"]],
			"docstatus": ["<", 2],
		},
		"name",
	)

	job_card = None
	completed_qty = 0
	scrap_kg = 0

	if job_card_name:
		job_card = frappe.get_doc("Job Card", job_card_name)
		for row in job_card.time_logs or []:
			completed_qty += flt(row.completed_qty)

	coil_data = None
	for item in wo.required_items or []:
		has_batch = cint(frappe.db.get_value("Item", item.item_code, "has_batch_no"))
		if not has_batch:
			continue
		# Find batch used in this WO's Stock Entry
		batch_row = frappe.db.sql(
			"""SELECT sbe.batch_no
			FROM `tabStock Entry Detail` sed
			JOIN `tabStock Entry` se ON se.name = sed.parent
			JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sed.serial_and_batch_bundle
			WHERE se.work_order = %s AND sed.item_code = %s
			AND sbe.batch_no IS NOT NULL AND se.docstatus = 1
			LIMIT 1""",
			(work_order, item.item_code),
		)
		if batch_row:
			batch_no = batch_row[0][0]
			from steel_fabrication.api.coil import get_batch_remaining_weight
			batch_doc = frappe.db.get_value("Batch", batch_no,
				["name", "item", "sf_original_weight_kg"], as_dict=True)
			if batch_doc:
				coil_data = {
					"batch_no": batch_doc.name,
					"item_code": batch_doc.item,
					"item_name": frappe.db.get_value("Item", batch_doc.item, "item_name") or batch_doc.item,
					"remaining_weight": flt(get_batch_remaining_weight(batch_no), 1),
					"original_weight": flt(batch_doc.sf_original_weight_kg, 1),
				}
				break

	return {
		"work_order": wo.name,
		"production_item": wo.production_item,
		"item_name": wo.item_name,
		"target_qty": flt(wo.qty),
		"completed_qty": flt(wo.produced_qty),
		"status": wo.status,
		"customer_name": frappe.db.get_value("Sales Order", wo.sales_order, "customer_name") if wo.sales_order else "",
		"description": wo.description or "",
		"workstation": (
			job_card.workstation if job_card else ""
		),
		"job_card": job_card_name or "",
		"jc_completed_qty": flt(completed_qty),
		"jc_scrap_kg": flt(scrap_kg),
		"coil": coil_data,
	}


@frappe.whitelist()
def save_progress(work_order, completed_qty, scrap_kg):
	"""Legacy: Save production progress to Job Card."""
	completed_qty = flt(completed_qty)
	scrap_kg = flt(scrap_kg)

	job_card_name = frappe.db.get_value(
		"Job Card",
		{
			"work_order": work_order,
			"status": ["in", ["Open", "Work In Progress"]],
			"docstatus": ["<", 2],
		},
		"name",
	)

	if not job_card_name:
		frappe.throw("Không tìm thấy Job Card đang hoạt động")

	job_card = frappe.get_doc("Job Card", job_card_name)

	if job_card.time_logs:
		last_log = job_card.time_logs[-1]
		last_log.completed_qty = completed_qty
	else:
		job_card.append(
			"time_logs",
			{
				"from_time": now_datetime(),
				"to_time": now_datetime(),
				"completed_qty": completed_qty,
			},
		)

	if hasattr(job_card, "sf_scrap_kg"):
		job_card.sf_scrap_kg = scrap_kg

	job_card.save(ignore_permissions=True)

	return {"status": "ok", "job_card": job_card_name}


@frappe.whitelist()
def swap_coil(work_order, new_serial):
	"""Validate and swap coil for a work order. Return new coil data.
	Accepts batch_no or serial_no (checks Batch first).
	"""
	identifier = (new_serial or "").strip()
	if not identifier:
		frappe.throw("Vui lòng nhập lô hoặc serial")

	# Check Batch first
	if frappe.db.exists("Batch", identifier):
		from steel_fabrication.api.coil import get_batch_remaining_weight
		batch_doc = frappe.db.get_value("Batch", identifier,
			["name", "item", "sf_original_weight_kg"], as_dict=True)
		remaining = get_batch_remaining_weight(identifier)
		if remaining <= 0:
			frappe.throw("Lô này không còn tồn kho")
		return {
			"batch_no": batch_doc.name,
			"item_code": batch_doc.item,
			"item_name": frappe.db.get_value("Item", batch_doc.item, "item_name") or batch_doc.item,
			"remaining_weight": flt(remaining, 1),
			"original_weight": flt(batch_doc.sf_original_weight_kg, 1),
		}

	# Fallback to Serial No
	if frappe.db.exists("Serial No", identifier):
		sn_doc = frappe.db.get_value("Serial No", identifier,
			["name", "item_code", "item_name", "warehouse"], as_dict=True)
		if not sn_doc.warehouse:
			frappe.throw("Cuộn này không còn trong kho")
		return {
			"serial_no": sn_doc.name,
			"item_code": sn_doc.item_code,
			"item_name": sn_doc.item_name,
			"remaining_weight": 0,
			"original_weight": 0,
		}

	frappe.throw("Không tìm thấy lô hoặc serial: " + identifier)

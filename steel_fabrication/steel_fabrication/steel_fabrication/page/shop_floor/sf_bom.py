import frappe
import json
from frappe.utils import flt, cint, get_datetime


def _get_bom_outputs(wo, output_item=None, output_item_name=None):
	"""Get expected outputs from BOM (main product + scrap items).

	If output_item is provided (e.g. BTP for intermediate operations),
	use that instead of wo.production_item as the main output.
	"""
	item_code = output_item or wo.production_item
	item_name = output_item_name or wo.item_name or item_code
	item_uom = frappe.db.get_value("Item", item_code, "stock_uom") or wo.stock_uom or "Nos"

	outputs = []

	# Main product (operation's output item)
	outputs.append({
		"item_code": item_code,
		"item_name": item_name,
		"qty": flt(wo.qty),
		"uom": item_uom,
		"is_main": True,
		"is_scrap": False,
	})

	# Scrap items from BOM
	if wo.bom_no:
		scrap_items = frappe.db.sql(
			"""
			SELECT bi.item_code, bi.item_name, bi.stock_qty, bi.stock_uom
			FROM `tabBOM Scrap Item` bi
			WHERE bi.parent = %s
			ORDER BY bi.idx ASC
			""",
			wo.bom_no,
			as_dict=True,
		)
		for si in scrap_items:
			# Scale scrap qty to WO qty
			bom_qty = flt(frappe.db.get_value("BOM", wo.bom_no, "quantity")) or 1
			scaled_qty = flt(si.stock_qty) * flt(wo.qty) / bom_qty
			outputs.append({
				"item_code": si.item_code,
				"item_name": si.item_name or si.item_code,
				"qty": flt(scaled_qty, 2),
				"uom": si.stock_uom or "Kg",
				"is_main": False,
				"is_scrap": True,
			})

	return outputs


def _get_available_boms_for_item(item_code):
	"""Internal helper: return active BOMs for a given item."""
	if not item_code:
		return []

	boms = frappe.db.sql(
		"""
		SELECT
			b.name, b.item, b.item_name,
			b.with_operations, b.is_default, b.is_active
		FROM `tabBOM` b
		WHERE b.item = %s
		AND b.is_active = 1
		AND b.docstatus = 1
		ORDER BY b.is_default DESC, b.creation DESC
		""",
		item_code,
		as_dict=True,
	)
	return boms


@frappe.whitelist()
def get_available_boms(item_code=None):
	"""Return list of active BOMs, optionally filtered by item.
	Returns: [{name, item, item_name, with_operations, is_default}]
	"""
	filters = {"is_active": 1, "docstatus": 1}
	if item_code:
		filters["item"] = item_code

	boms = frappe.get_all(
		"BOM",
		filters=filters,
		fields=["name", "item", "item_name", "with_operations", "is_default", "is_active"],
		order_by="is_default desc, creation desc",
	)
	return boms


@frappe.whitelist()
def get_bom_outputs(bom_no, wo_qty=None):
	"""Return BOM outputs (main product + scrap) for a given BOM.
	Used by the frontend when user selects a different BOM in the mode selector.
	"""
	if not bom_no or not frappe.db.exists("BOM", bom_no):
		frappe.throw("BOM không tồn tại: " + (bom_no or ""))

	bom = frappe.get_doc("BOM", bom_no)
	wo_qty = flt(wo_qty) or flt(bom.quantity) or 1
	bom_base_qty = flt(bom.quantity) or 1

	outputs = []

	# Main product
	outputs.append({
		"item_code": bom.item,
		"item_name": bom.item_name or bom.item,
		"qty": flt(wo_qty),
		"uom": bom.uom or "Nos",
		"is_main": True,
		"is_scrap": False,
	})

	# Scrap items
	for si in bom.scrap_items or []:
		scaled_qty = flt(si.stock_qty) * wo_qty / bom_base_qty
		outputs.append({
			"item_code": si.item_code,
			"item_name": si.item_name or si.item_code,
			"qty": flt(scaled_qty, 2),
			"uom": si.stock_uom or "Kg",
			"is_main": False,
			"is_scrap": True,
		})

	# Required items (raw materials) - for BOM hints
	required_items = []
	for item in bom.items or []:
		has_serial = cint(frappe.db.get_value("Item", item.item_code, "has_serial_no"))
		scaled_qty = flt(item.qty) * wo_qty / bom_base_qty
		required_items.append({
			"item_code": item.item_code,
			"item_name": item.item_name or item.item_code,
			"required_qty": flt(scaled_qty, 2),
			"uom": item.uom or item.stock_uom or "",
			"has_serial_no": has_serial,
		})

	return {
		"outputs": outputs,
		"required_items": required_items,
	}


@frappe.whitelist()
def create_bom_from_job_card(job_card):
	"""Create a BOM from a completed Job Card's actual production data.

	Reads:
	- Input materials (from sf_input: comments) -> BOM items
	- Output product (from Work Order production_item) -> BOM item
	- Scrap qty -> BOM scrap items

	Creates a new BOM (draft, not submitted) and returns its name.
	"""
	from .sf_job_card import _get_input_materials

	jc = frappe.get_doc("Job Card", job_card)

	if jc.docstatus != 1:
		frappe.throw("Ch\u1EC9 c\u00F3 th\u1EC3 t\u1EA1o BOM t\u1EEB c\u00F4ng \u0111o\u1EA1n \u0111\u00E3 ho\u00E0n th\u00E0nh")

	wo = frappe.get_doc("Work Order", jc.work_order)

	# Get input materials
	input_materials = _get_input_materials(job_card)
	if not input_materials:
		frappe.throw("Kh\u00F4ng c\u00F3 NVL \u0111\u1EA7u v\u00E0o \u0111\u1EC3 t\u1EA1o BOM")

	# Get completed qty from time logs
	completed_qty = sum(flt(row.completed_qty) for row in jc.time_logs or [])
	if not completed_qty:
		completed_qty = jc.for_quantity or 1

	# Build BOM items from input materials
	bom_items = []
	for mat in input_materials:
		# Calculate qty per unit of output
		mat_qty = flt(mat.get("qty") or mat.get("remaining_weight") or 1)
		qty_per_unit = mat_qty / completed_qty if completed_qty else mat_qty

		bom_items.append({
			"item_code": mat["item_code"],
			"qty": flt(qty_per_unit, 4),
			"uom": frappe.db.get_value("Item", mat["item_code"], "stock_uom") or "Kg",
			"stock_uom": frappe.db.get_value("Item", mat["item_code"], "stock_uom") or "Kg",
		})

	# Create BOM
	bom = frappe.get_doc({
		"doctype": "BOM",
		"item": wo.production_item,
		"company": wo.company,
		"quantity": 1,
		"is_active": 1,
		"is_default": 0,
		"with_operations": 1 if jc.operation else 0,
		"items": bom_items,
		"operations": [{
			"operation": jc.operation,
			"workstation": jc.workstation,
			"time_in_mins": _calculate_time_mins(jc),
		}] if jc.operation else [],
	})

	# Add scrap if present
	scrap_kg = flt(jc.get("sf_scrap_kg") if hasattr(jc, "sf_scrap_kg") else 0)
	if scrap_kg and completed_qty:
		scrap_per_unit = scrap_kg / completed_qty
		# Find a scrap item
		scrap_item = frappe.db.get_value("Item", {"item_group": ["like", "%Ph\u1EBF Li\u1EC7u%"]}, "name")
		if scrap_item:
			bom.append("scrap_items", {
				"item_code": scrap_item,
				"qty": flt(scrap_per_unit, 4),
				"stock_uom": "Kg",
			})

	bom.insert(ignore_permissions=True)
	frappe.db.commit()

	return {"bom_name": bom.name, "item": wo.production_item}


def _calculate_time_mins(jc):
	"""Calculate total time in minutes from job card time logs."""
	total_mins = 0
	for row in jc.time_logs or []:
		if row.from_time and row.to_time:
			diff = get_datetime(row.to_time) - get_datetime(row.from_time)
			total_mins += diff.total_seconds() / 60
	return flt(total_mins, 1) or 10  # default 10 mins

import frappe
import json
from frappe import _
from frappe.utils import today, flt, cint, now_datetime, random_string

from .sf_utils import (
    _resolve_warehouse,
    _get_batch_remaining_qty,
    _get_batch_warehouse,
    _ensure_batch,
    _generate_scrap_batch,
)


def _get_scrap_rate(item_code, wo):
	"""Get scrap valuation rate based on Steel Fabrication Settings.

	Methods:
	- Giá cố định: fixed rate from settings
	- Tỷ lệ % giá NVL: percentage of input NVL price
	- Giá thị trường theo Item: from Item.valuation_rate
	"""
	try:
		settings = frappe.get_cached_doc("Steel Fabrication Settings")
		method = settings.scrap_valuation_method or "Giá cố định"

		if method == "Giá cố định":
			return flt(settings.scrap_fixed_rate) or 5000

		elif method == "Tỷ lệ % giá NVL":
			pct = flt(settings.scrap_pct_of_nvl) or 30
			# Get average NVL price from BOM or WO
			nvl_rate = 0
			if wo.bom_no:
				bom_items = frappe.get_all("BOM Item",
					filters={"parent": wo.bom_no},
					fields=["item_code", "rate"],
					limit=1,
				)
				if bom_items:
					nvl_rate = flt(bom_items[0].rate)
			if not nvl_rate:
				nvl_rate = 15000  # default NVL price
			return flt(nvl_rate * pct / 100, 2)

		elif method == "Giá thị trường theo Item":
			return flt(frappe.db.get_value("Item", item_code, "valuation_rate")) or 5000

	except Exception:
		pass

	return flt(frappe.db.get_value("Item", item_code, "valuation_rate")) or 5000


def _generate_output_serials(item_code, qty, job_card, work_order, company):
	"""Fallback: generate Serial No records directly (without Stock Entry).
	Used when Stock Entry creation fails.
	"""
	serials = []
	try:
		naming_series = frappe.db.get_value("Item", item_code, "serial_no_series")
		for i in range(int(qty)):
			sn = frappe.get_doc({
				"doctype": "Serial No",
				"item_code": item_code,
				"company": company,
				"work_order": work_order,
			})
			if naming_series:
				sn.serial_no = frappe.model.naming.make_autoname(naming_series)
			sn.insert(ignore_permissions=True)
			serials.append(sn.name)
		frappe.db.commit()
	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(f"Lỗi tạo serial thủ công: {e}", "Shop Floor")
	return serials


def _create_operation_stock_entry(wo, jc, output_item, qty, target_warehouse,
                                  scrap_items=None, is_last_operation=True):
	"""Create Stock Entry: Material Receipt for operation output.

	Works for all operation types:
	- First/intermediate: Receipt BTP into WIP warehouse
	- Last: Receipt TP into FG warehouse
	- All: Receipt scrap into PL warehouse

	Returns list of generated serial numbers for the output item.
	"""
	try:
		se = frappe.get_doc({
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Receipt",
			"purpose": "Material Receipt",
			"company": wo.company,
			"posting_date": today(),
			"posting_time": frappe.utils.nowtime(),
		})

		# Output item (TP or BTP)
		fg_uom = frappe.db.get_value("Item", output_item, "stock_uom") or "Cái"
		fg_rate = frappe.db.get_value("Item", output_item, "valuation_rate") or 1
		has_fg_serial = cint(frappe.db.get_value("Item", output_item, "has_serial_no"))
		has_fg_batch = cint(frappe.db.get_value("Item", output_item, "has_batch_no"))

		fg_row_data = {
			"item_code": output_item,
			"qty": qty,
			"uom": fg_uom,
			"stock_uom": fg_uom,
			"t_warehouse": target_warehouse,
			"is_finished_item": 1 if is_last_operation else 0,
			"conversion_factor": 1,
			"basic_rate": flt(fg_rate) or 1,
			"use_serial_batch_fields": 1,
		}

		if has_fg_batch:
			fg_batch_name = _ensure_batch(output_item, jc.name)
			fg_row_data["batch_no"] = fg_batch_name
			# batch+serial: ERPNext auto-creates serials from item's series on submit
			# batch-only (Kg): no serial_no needed, qty tracked via batch stock

		se.append("items", fg_row_data)

		# Scrap items
		output_batches = []
		if scrap_items:
			scrap_warehouse = _resolve_warehouse("DA-PL", wo.company)
			for si in scrap_items:
				item_code = si.get("item_code", "")
				si_qty = flt(si.get("qty"))
				if not item_code or si_qty <= 0:
					continue

				scrap_uom = si.get("uom") or frappe.db.get_value("Item", item_code, "stock_uom") or "Kg"
				has_batch = cint(frappe.db.get_value("Item", item_code, "has_batch_no"))

				row_data = {
					"item_code": item_code,
					"qty": si_qty,
					"uom": scrap_uom,
					"stock_uom": scrap_uom,
					"t_warehouse": scrap_warehouse,
					"conversion_factor": 1,
					"basic_rate": _get_scrap_rate(item_code, wo),
					"allow_zero_valuation_rate": 0,
					"use_serial_batch_fields": 1,
				}

				if has_batch:
					batch_name = si.get("batch_no") or _ensure_batch(item_code, jc.name)
					row_data["batch_no"] = batch_name
					si["batch_no"] = batch_name
					output_batches.append(batch_name)

				se.append("items", row_data)

		se.insert(ignore_permissions=True)
		se.submit()
		frappe.db.commit()

		# Collect generated serial numbers for output item (batch+serial items only)
		output_serials = []
		if has_fg_serial:
			for row in se.items:
				if row.item_code == output_item:
					if row.serial_and_batch_bundle:
						entries = frappe.get_all("Serial and Batch Entry",
							filters={"parent": row.serial_and_batch_bundle},
							pluck="serial_no",
						)
						output_serials.extend([s for s in entries if s])
					elif row.serial_no:
						output_serials.extend([s.strip() for s in row.serial_no.split("\n") if s.strip()])

			# Fallback: generate serials directly if SE succeeded but none auto-created
			if not output_serials:
				output_serials = _generate_output_serials(
					output_item, qty, jc.name, wo.name, wo.company
				)

		# Weight tracking is now via batch stock qty, not custom serial fields.
		# No sf_original_weight_kg / sf_remaining_weight_kg writes needed.

		return output_serials

	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(str(e)[:140], "Shop Floor SE Error")
		return _generate_output_serials(
			output_item, qty, jc.name, wo.name, wo.company
		)


def _process_btp_consumption(wo, jc, input_materials):
	"""Issue BTP from WIP warehouse when a non-first operation consumes it.

	Supports two tracking types:
	- Batch-only BTP (Kg items like BTP-TAM-PHANG): Material Issue with qty in Kg from batch
	- Batch+serial BTP (discrete items): Material Issue with qty=N, batch_no, serial_no list
	Both use use_serial_batch_fields=1 for ERPNext v16 compatibility.
	"""
	try:
		se = frappe.get_doc({
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Issue",
			"purpose": "Material Issue",
			"company": wo.company,
			"posting_date": today(),
			"posting_time": frappe.utils.nowtime(),
		})

		for mat in input_materials:
			item_code = mat.get("item_code")
			if not item_code:
				continue

			has_serial = cint(frappe.db.get_value("Item", item_code, "has_serial_no"))
			has_batch = cint(frappe.db.get_value("Item", item_code, "has_batch_no"))
			stock_uom = frappe.db.get_value("Item", item_code, "stock_uom") or "Cái"

			if has_batch and not has_serial:
				# Batch-only BTP (Kg items): issue qty in Kg from batch
				batch_no = mat.get("batch_no")
				consumed_qty = flt(mat.get("qty") or mat.get("remaining_weight", 0))
				if not batch_no or consumed_qty <= 0:
					continue

				warehouse = mat.get("warehouse") or _resolve_warehouse("DA-WIP", wo.company)

				se.append("items", {
					"item_code": item_code,
					"qty": consumed_qty,
					"uom": stock_uom,
					"stock_uom": stock_uom,
					"s_warehouse": warehouse,
					"batch_no": batch_no,
					"use_serial_batch_fields": 1,
					"conversion_factor": 1,
				})
			else:
				# Batch+serial or serial-only BTP (discrete items): issue qty=1 per serial
				serial_no = mat.get("serial_no")
				if not serial_no:
					continue

				warehouse = frappe.db.get_value("Serial No", serial_no, "warehouse")
				if not warehouse:
					warehouse = _resolve_warehouse("DA-WIP", wo.company)

				row_data = {
					"item_code": item_code,
					"qty": 1,
					"uom": stock_uom,
					"stock_uom": stock_uom,
					"s_warehouse": warehouse,
					"serial_no": serial_no,
					"use_serial_batch_fields": 1,
					"conversion_factor": 1,
				}

				# Include batch_no if the item is batch+serial
				if has_batch:
					batch_no = mat.get("batch_no")
					if batch_no:
						row_data["batch_no"] = batch_no

				se.append("items", row_data)

		if se.items:
			se.insert(ignore_permissions=True)
			se.submit()
			frappe.db.commit()
	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(f"Lỗi consume BTP: {e}", "Shop Floor")


def _create_manufacture_stock_entry(wo, jc, qty, scrap_items=None):
	"""LEGACY: Create Stock Entry: Material Receipt to receive finished goods with serial numbers.

	Uses Material Receipt (not Manufacture) to avoid NVL serial validation issues.
	NVL consumption is tracked separately via the weight ledger system.

	Handles serial and batch creation for all output items:
	- TP (finished goods): has_serial_no -> auto-created via serial_no_series on submit
	- BTP (semi-finished): may have serial and/or batch
	- PL (scrap): typically has_batch_no -> auto-create Batch before SE submit

	Returns list of generated serial numbers for the finished product.
	"""
	try:
		fg_warehouse = wo.fg_warehouse or _resolve_warehouse("DA-TP", wo.company)

		se = frappe.get_doc({
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Receipt",
			"purpose": "Material Receipt",
			"company": wo.company,
			"posting_date": today(),
			"posting_time": frappe.utils.nowtime(),
		})

		# Finished goods
		fg_item_code = wo.production_item
		fg_uom = frappe.db.get_value("Item", fg_item_code, "stock_uom") or "Cái"
		fg_rate = frappe.db.get_value("Item", fg_item_code, "valuation_rate") or 1
		has_fg_serial = cint(frappe.db.get_value("Item", fg_item_code, "has_serial_no"))
		has_fg_batch = cint(frappe.db.get_value("Item", fg_item_code, "has_batch_no"))

		fg_row_data = {
			"item_code": fg_item_code,
			"qty": qty,
			"uom": fg_uom,
			"stock_uom": fg_uom,
			"t_warehouse": fg_warehouse,
			"is_finished_item": 1,
			"conversion_factor": 1,
			"basic_rate": flt(fg_rate) or 1,
		}

		# Pre-create batch for finished goods if needed
		if has_fg_batch:
			fg_batch_name = _ensure_batch(fg_item_code, jc.name)
			fg_row_data["batch_no"] = fg_batch_name

		se.append("items", fg_row_data)

		# Scrap items - handle batch/serial for each
		output_batches = []
		if scrap_items:
			scrap_warehouse = _resolve_warehouse("DA-PL", wo.company)
			for si in scrap_items:
				item_code = si.get("item_code", "")
				si_qty = flt(si.get("qty"))
				if not item_code or si_qty <= 0:
					continue

				scrap_uom = si.get("uom") or frappe.db.get_value("Item", item_code, "stock_uom") or "Kg"
				has_batch = cint(frappe.db.get_value("Item", item_code, "has_batch_no"))
				has_serial = cint(frappe.db.get_value("Item", item_code, "has_serial_no"))

				row_data = {
					"item_code": item_code,
					"qty": si_qty,
					"uom": scrap_uom,
					"stock_uom": scrap_uom,
					"t_warehouse": scrap_warehouse,
					"conversion_factor": 1,
					"basic_rate": _get_scrap_rate(item_code, wo),
					"allow_zero_valuation_rate": 0,
				}

				# Pre-create batch for scrap/BTP if needed
				if has_batch:
					batch_name = si.get("batch_no") or _ensure_batch(item_code, jc.name)
					row_data["batch_no"] = batch_name
					si["batch_no"] = batch_name
					output_batches.append(batch_name)

				se.append("items", row_data)

		se.insert(ignore_permissions=True)
		se.submit()
		frappe.db.commit()

		# Collect generated serial numbers for finished product
		output_serials = []
		for row in se.items:
			if row.item_code == fg_item_code and cint(row.is_finished_item):
				# From Serial and Batch Bundle (v16)
				if row.serial_and_batch_bundle:
					entries = frappe.get_all("Serial and Batch Entry",
						filters={"parent": row.serial_and_batch_bundle},
						pluck="serial_no",
					)
					output_serials.extend([s for s in entries if s])
				# From legacy serial_no field
				elif row.serial_no:
					output_serials.extend([s.strip() for s in row.serial_no.split("\n") if s.strip()])

		# If SE succeeded but no serials, generate manually
		if not output_serials and has_fg_serial:
			output_serials = _generate_output_serials(
				fg_item_code, qty, jc.name, wo.name, wo.company
			)

		# ── Weight balance: assign weight to each TP serial ──
		# NVL consumed (kg) = TP weight + PL weight + hao hụt
		# Each TP serial gets: (NVL consumed - PL total) / qty
		if output_serials:
			total_scrap_weight = sum(flt(si.get("qty")) for si in (scrap_items or []))
			# Estimate NVL consumed from BOM
			nvl_consumed = 0
			if wo.bom_no:
				bom_items = frappe.get_all("BOM Item",
					filters={"parent": wo.bom_no},
					fields=["qty"],
				)
				nvl_consumed = sum(flt(bi.qty) for bi in bom_items) * qty

			tp_total_weight = max(0, nvl_consumed - total_scrap_weight)
			weight_per_unit = flt(tp_total_weight / len(output_serials), 2) if output_serials else 0

			# Set weight metadata on output batch (if batch-tracked)
			# Individual serial weight is not tracked — batch qty is the weight
			for sn_name in output_serials:
				try:
					frappe.db.set_value("Serial No", sn_name, {
						"work_order": wo.name,
					})
				except Exception:
					pass
			frappe.db.commit()

		return output_serials

	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(str(e)[:140], "Shop Floor SE Error")
		# Fallback: generate serials directly
		return _generate_output_serials(
			wo.production_item, qty, jc.name, wo.name, wo.company
		)


def _process_input_consumption(wo, jc, completed_qty, input_materials):
	"""Consume input NVL after production completion.

	Supports two tracking types:
	- Batch-based inputs (has_batch_no=1, has_serial_no=0): Create Material Issue SE
	  with batch_no and qty in Kg. Batch stock qty decreases automatically via SLE.
	- Serial-based inputs (legacy, has_serial_no=1): Keep existing weight decrement
	  logic on Serial No custom fields.

	Args:
		wo: Work Order doc
		jc: Job Card doc
		completed_qty: number of finished goods produced
		input_materials: list of input material dicts from JC comments
	"""
	if not input_materials:
		return

	# Calculate total NVL consumption from BOM
	consumed_per_unit = 0
	if wo.bom_no:
		bom_items = frappe.get_all("BOM Item",
			filters={"parent": wo.bom_no},
			fields=["qty"],
		)
		consumed_per_unit = sum(flt(bi.qty) for bi in bom_items)

	total_consumed = consumed_per_unit * flt(completed_qty) if consumed_per_unit else 0

	# If no BOM exists (flexible mode): estimate consumption from total input weight
	if total_consumed <= 0:
		total_input_weight = sum(
			flt(m.get("remaining_weight", 0) or m.get("qty", 0)) for m in input_materials
		)
		if total_input_weight <= 0:
			return
		total_consumed = total_input_weight

	# Split consumption across inputs (proportional to available weight/qty)
	total_available = sum(
		flt(m.get("remaining_weight", 0) or m.get("qty", 0)) for m in input_materials
	)

	if total_available <= 0:
		return

	# Separate batch-based and serial-based inputs
	batch_inputs = []
	serial_inputs = []

	for mat in input_materials:
		item_code = mat.get("item_code")
		if not item_code:
			continue

		has_serial = cint(frappe.db.get_value("Item", item_code, "has_serial_no"))
		has_batch = cint(frappe.db.get_value("Item", item_code, "has_batch_no"))

		if has_batch and not has_serial:
			batch_inputs.append(mat)
		else:
			serial_inputs.append(mat)

	# ── Batch-based inputs: Material Issue SE ──
	if batch_inputs:
		try:
			se = frappe.get_doc({
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Issue",
				"purpose": "Material Issue",
				"company": wo.company,
				"posting_date": today(),
				"posting_time": frappe.utils.nowtime(),
			})

			for mat in batch_inputs:
				batch_no = mat.get("batch_no")
				if not batch_no:
					continue

				available = flt(mat.get("remaining_weight", 0) or mat.get("qty", 0))
				if available <= 0:
					continue

				proportion = available / total_available
				consumed_kg = flt(total_consumed * proportion, 2)
				if consumed_kg <= 0:
					continue

				item_code = mat.get("item_code")
				warehouse = mat.get("warehouse") or _resolve_warehouse("DA-NVL", wo.company)
				stock_uom = frappe.db.get_value("Item", item_code, "stock_uom") or "Kg"

				se.append("items", {
					"item_code": item_code,
					"qty": consumed_kg,
					"uom": stock_uom,
					"stock_uom": stock_uom,
					"s_warehouse": warehouse,
					"batch_no": batch_no,
					"use_serial_batch_fields": 1,
					"conversion_factor": 1,
				})

			if se.items:
				se.insert(ignore_permissions=True)
				se.submit()
				frappe.db.commit()
		except Exception as e:
			frappe.db.rollback()
			frappe.log_error(f"Lỗi Material Issue NVL batch: {e}", "Shop Floor")

	# ── Serial-based inputs (legacy): weight decrement on Serial No ──
	if serial_inputs:
		scrap_threshold = 0
		try:
			settings = frappe.get_cached_doc("Steel Fabrication Settings")
			scrap_threshold = flt(settings.default_scrap_threshold_kg)
		except Exception:
			pass

		# Serial weight decrement is no longer needed.
		# ERPNext handles batch qty changes automatically via Stock Entry.
		# Legacy serial inputs are kept for backward compatibility but
		# weight tracking is via batch stock qty only.


def _create_jc_waste_journal_entry(jc, waste_kg, input_rate, company):
	"""Create Journal Entry for JC hao hụt (material loss).

	Dr TK 632 (loss account)
	Cr TK 152 (stock account)

	Args:
		jc: Job Card document
		waste_kg: Total waste weight in kg
		input_rate: Valuation rate per kg
		company: Company name
	"""
	if flt(waste_kg) <= 0:
		return

	waste_value = flt(waste_kg * input_rate, 2)
	if waste_value <= 0:
		return

	settings = frappe.get_cached_doc("Steel Fabrication Settings")
	loss_account = settings.get("cp_loss_account")
	if not loss_account:
		return  # No loss account configured, skip JE

	stock_account = frappe.db.get_value(
		"Company", company, "default_inventory_account"
	)
	if not stock_account:
		return

	je = frappe.new_doc("Journal Entry")
	je.voucher_type = "Journal Entry"
	je.company = company
	je.posting_date = frappe.utils.today()
	je.user_remark = _("Hao hụt Job Card {0}: {1} kg").format(jc.name, waste_kg)

	cost_center = frappe.db.get_value("Company", company, "cost_center")

	je.append("accounts", {
		"account": loss_account,
		"debit_in_account_currency": waste_value,
		"cost_center": cost_center,
	})
	je.append("accounts", {
		"account": stock_account,
		"credit_in_account_currency": waste_value,
		"cost_center": cost_center,
	})

	je.flags.ignore_permissions = True
	je.insert()
	je.submit()


def _set_jc_output_batch_metadata(batch_name, job_card_name, input_batch_name):
	"""Set metadata on output batch from Job Card.

	Inherits steel_type, thickness from input batch.
	Sets sf_source_job_card for traceability.
	"""
	if not batch_name or not input_batch_name:
		return

	input_batch = frappe.get_cached_doc("Batch", input_batch_name)
	updates = {
		"sf_source_job_card": job_card_name,
		"sf_steel_type": input_batch.get("sf_steel_type"),
		"sf_thickness_mm": flt(input_batch.get("sf_thickness_mm")),
		"sf_generation": (cint(input_batch.get("sf_generation")) or 0) + 1,
	}
	frappe.db.set_value("Batch", batch_name, updates, update_modified=False)

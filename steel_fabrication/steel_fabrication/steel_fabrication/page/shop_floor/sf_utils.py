import frappe
from frappe.utils import today, flt, now_datetime, random_string


def _resolve_warehouse(prefix, company=None):
	"""Find actual warehouse name by prefix (e.g. 'DA-PL' → 'DA-PL - VC').
	Handles cases where company abbreviation differs from warehouse suffix.
	"""
	wh = frappe.db.get_value("Warehouse", {"name": ["like", f"{prefix}%"]})
	if wh:
		return wh
	if company:
		abbr = frappe.db.get_value("Company", company, "abbr") or "VC"
		return f"{prefix} - {abbr}"
	return f"{prefix} - VC"


def _get_batch_remaining_qty(batch_no):
	"""Get remaining qty for a batch.

	ERPNext v16 stores batch in Serial and Batch Bundle, not directly on SLE.
	Uses Serial and Batch Entry which has qty (positive inward, negative outward).
	"""
	from steel_fabrication.api.coil import get_batch_remaining_weight
	return get_batch_remaining_weight(batch_no)


def _get_batch_warehouse(batch_no):
	"""Get the warehouse where a batch currently has stock."""
	wh = frappe.db.sql("""
		SELECT sbe.warehouse, SUM(sbe.qty) as qty
		FROM `tabSerial and Batch Entry` sbe
		WHERE sbe.batch_no = %s AND sbe.is_cancelled = 0
		GROUP BY sbe.warehouse HAVING SUM(sbe.qty) > 0
		ORDER BY qty DESC LIMIT 1
	""", batch_no, as_dict=True)
	return wh[0].warehouse if wh else ""


def _ensure_batch(item_code, job_card_name):
	"""Create a Batch for an item, using batch_number_series if available,
	otherwise falling back to _generate_scrap_batch naming.

	Returns the batch name.
	"""
	batch_series = frappe.db.get_value("Item", item_code, "batch_number_series")
	if batch_series:
		batch_name = frappe.model.naming.make_autoname(batch_series)
	else:
		batch_name = _generate_scrap_batch(item_code, job_card_name)
		# _generate_scrap_batch already creates the Batch doc, so return directly
		return batch_name

	# Create Batch doc
	try:
		batch_doc = frappe.get_doc({
			"doctype": "Batch",
			"batch_id": batch_name,
			"item": item_code,
			"manufacturing_date": today(),
			"reference_doctype": "Job Card",
			"reference_name": job_card_name,
		})
		batch_doc.insert(ignore_permissions=True)
		return batch_doc.name
	except Exception:
		# If creation fails (e.g. duplicate), return the generated name
		return batch_name


def _generate_scrap_batch(item_code, job_card_name):
	"""Auto-generate a batch number for a scrap item from a job card."""
	today_str = today().replace("-", "")
	# Sanitize job card name for batch ID
	jc_short = (job_card_name or "").replace("JC-", "").replace(" ", "")[-8:]
	batch_id = f"PL-{jc_short}-{today_str}-{random_string(4).upper()}"

	# Create batch if the item has batch enabled
	if frappe.db.exists("Item", item_code):
		try:
			batch = frappe.get_doc({
				"doctype": "Batch",
				"batch_id": batch_id,
				"item": item_code,
				"manufacturing_date": today(),
				"reference_doctype": "Job Card",
				"reference_name": job_card_name,
			})
			batch.insert(ignore_permissions=True)
			return batch.name
		except Exception:
			# If batch creation fails (e.g., duplicate), return the ID anyway
			return batch_id

	return batch_id

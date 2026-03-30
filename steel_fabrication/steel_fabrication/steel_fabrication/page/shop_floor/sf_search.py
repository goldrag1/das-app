import frappe
from frappe.utils import flt, cint

from .sf_utils import _get_batch_remaining_qty, _get_batch_warehouse


@frappe.whitelist()
def search_nvl_input(query="", limit=10):
	"""Search both Batch and Serial No for NVL/BTP input materials.
	Returns batches with remaining stock > 0, plus legacy serial results.
	Used by the NVL input autocomplete on shop floor.
	"""
	query_like = f"%{query}%"
	limit = int(limit)
	results = []

	# Search Batches with remaining stock
	batch_results = frappe.db.sql(
		"""
		SELECT b.name as batch_no, b.item as item_code,
			   IFNULL(i.item_name, b.item) as item_name,
			   IFNULL(b.batch_qty, 0) as original_qty
		FROM `tabBatch` b
		INNER JOIN `tabItem` i ON i.name = b.item
		WHERE (b.name LIKE %s OR b.item LIKE %s OR IFNULL(i.item_name, '') LIKE %s)
		AND IFNULL(b.disabled, 0) = 0
		ORDER BY b.creation DESC
		LIMIT %s
	""",
		(query_like, query_like, query_like, limit),
		as_dict=True,
	)

	for b in batch_results:
		remaining = _get_batch_remaining_qty(b.batch_no)
		if remaining > 0:
			warehouse = _get_batch_warehouse(b.batch_no)
			results.append(
				{
					"batch_no": b.batch_no,
					"serial_no": None,
					"item_code": b.item_code,
					"item_name": b.item_name,
					"remaining_qty": flt(remaining, 1),
					"original_qty": flt(b.original_qty, 1),
					"warehouse": warehouse,
					"tracking_type": "batch",
				}
			)

	# Also search Serial No (legacy) if we haven't filled the limit
	remaining_limit = limit - len(results)
	if remaining_limit > 0:
		serial_results = frappe.db.sql(
			"""
			SELECT sn.name, sn.item_code, sn.item_name, sn.warehouse,
				   IFNULL(sn.sf_remaining_weight_kg, 0) as remaining_weight,
				   IFNULL(sn.sf_original_weight_kg, 0) as original_weight
			FROM `tabSerial No` sn
			WHERE sn.status = 'Active'
			AND sn.warehouse IS NOT NULL AND sn.warehouse != ''
			AND (sn.name LIKE %s OR sn.item_code LIKE %s OR IFNULL(sn.item_name, '') LIKE %s)
			ORDER BY sn.creation DESC
			LIMIT %s
		""",
			(query_like, query_like, query_like, remaining_limit),
			as_dict=True,
		)

		for sn in serial_results:
			results.append(
				{
					"batch_no": None,
					"serial_no": sn.name,
					"item_code": sn.item_code,
					"item_name": sn.item_name,
					"remaining_qty": flt(sn.remaining_weight, 1),
					"original_qty": flt(sn.original_weight, 1),
					"warehouse": sn.warehouse or "",
					"tracking_type": "serial",
				}
			)

	return results


@frappe.whitelist()
def search_serial_no(query="", limit=10):
	"""Search Batch and Serial No for NVL input materials.
	Returns batches with remaining stock, plus active serials.
	Delegates to search_nvl_input for unified search.
	"""
	return search_nvl_input(query=query, limit=limit)


@frappe.whitelist()
def search_items(query="", limit=10):
	"""Search Items by item_code or item_name.
	Returns items that are finished products (has_serial_no or not).
	Used by the output product input autocomplete on shop floor.
	"""
	query = f"%{query}%"
	results = frappe.db.sql("""
		SELECT name as item_code, item_name, stock_uom, item_group
		FROM tabItem
		WHERE disabled = 0
		AND (name LIKE %s OR item_name LIKE %s)
		ORDER BY
			CASE WHEN item_group LIKE '%%Thành Phẩm%%' OR item_group LIKE '%%TP%%' THEN 0
				 WHEN item_group LIKE '%%Bán Thành Phẩm%%' OR item_group LIKE '%%BTP%%' THEN 1
				 ELSE 2 END,
			item_name ASC
		LIMIT %s
	""", (query, query, int(limit)), as_dict=True)
	return results


@frappe.whitelist()
def search_scrap_items(query="", limit=10):
	"""Search Items in Phe Lieu groups for scrap autocomplete."""
	query = f"%{query}%"
	results = frappe.db.sql("""
		SELECT name as item_code, item_name, stock_uom, has_batch_no, has_serial_no
		FROM tabItem
		WHERE disabled = 0
		AND (item_group LIKE '%%Ph\u1EBF Li\u1EC7u%%' OR item_group LIKE '%%PL%%'
		     OR item_group LIKE '%%Scrap%%' OR item_group LIKE '%%phe lieu%%')
		AND (name LIKE %s OR item_name LIKE %s)
		ORDER BY item_name ASC
		LIMIT %s
	""", (query, query, int(limit)), as_dict=True)

	# If no results with scrap filter, fall back to all items
	if not results:
		results = frappe.db.sql("""
			SELECT name as item_code, item_name, stock_uom, has_batch_no, has_serial_no
			FROM tabItem
			WHERE disabled = 0
			AND (name LIKE %s OR item_name LIKE %s)
			ORDER BY
				CASE WHEN item_group LIKE '%%Ph\u1EBF Li\u1EC7u%%' OR item_group LIKE '%%PL%%'
				          OR item_group LIKE '%%Scrap%%' THEN 0
				     ELSE 1 END,
				item_name ASC
			LIMIT %s
		""", (query, query, int(limit)), as_dict=True)

	return results


@frappe.whitelist()
def search_operations(query="", limit=10):
	"""Search Operations by name."""
	query = f"%{query}%"
	return frappe.db.sql(
		"SELECT name FROM tabOperation WHERE name LIKE %s LIMIT %s",
		(query, int(limit)), as_dict=True
	)


@frappe.whitelist()
def search_workstations(query="", limit=10):
	"""Search Workstations by name."""
	query = f"%{query}%"
	return frappe.db.sql(
		"SELECT name FROM tabWorkstation WHERE name LIKE %s LIMIT %s",
		(query, int(limit)), as_dict=True
	)

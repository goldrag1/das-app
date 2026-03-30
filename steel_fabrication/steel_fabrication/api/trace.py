"""Traceability query engine -- forward and reverse trace through batch chain.

Traces the production chain:
  PR -> Batch -> CP -> output Batches -> JC -> output Batches -> DN

Uses sf_source_cutting_plan and sf_source_job_card on Batch for links.
Includes max_depth guard and cycle detection (TODOS.md P1 item).
"""

import frappe
from frappe import _
from frappe.utils import flt

MAX_DEPTH = 50


@frappe.whitelist()
def trace_backward(batch_no, max_depth=MAX_DEPTH):
	"""Trace backward from a batch to its origin (Purchase Receipt).

	Returns a list of trace nodes from the target batch to the root.
	Each node: {batch, item, type (CP/JC/PR), source_doc, dimensions, weight}
	"""
	visited = set()
	chain = []
	_trace_back(batch_no, chain, visited, int(max_depth))
	return chain


def _trace_back(batch_no, chain, visited, depth):
	if depth <= 0 or batch_no in visited:
		if batch_no in visited:
			chain.append({"batch": batch_no, "warning": "Cycle detected"})
		return
	visited.add(batch_no)

	batch = frappe.db.get_value(
		"Batch", batch_no,
		["name", "item", "sf_steel_type", "sf_thickness_mm", "sf_width_mm",
		 "sf_original_length_m", "sf_original_weight_kg", "sf_generation",
		 "sf_source_cutting_plan", "sf_source_job_card"],
		as_dict=True,
	)
	if not batch:
		return

	node = {
		"batch": batch.name,
		"item": batch.item,
		"steel_type": batch.sf_steel_type,
		"thickness_mm": batch.sf_thickness_mm,
		"width_mm": batch.sf_width_mm,
		"length_m": batch.sf_original_length_m,
		"weight_kg": batch.sf_original_weight_kg,
		"generation": batch.sf_generation,
	}

	if batch.sf_source_job_card:
		node["source_type"] = "JC"
		node["source_doc"] = batch.sf_source_job_card
		chain.append(node)
		# TODO: trace through JC input batches when JC batch tracking is implemented
	elif batch.sf_source_cutting_plan:
		node["source_type"] = "CP"
		node["source_doc"] = batch.sf_source_cutting_plan
		chain.append(node)
		# Trace to CP's input batch
		input_batch = frappe.db.get_value(
			"Cutting Plan", batch.sf_source_cutting_plan, "input_batch"
		)
		if input_batch:
			_trace_back(input_batch, chain, visited, depth - 1)
	else:
		# Root batch (from Purchase Receipt)
		node["source_type"] = "PR"
		node["source_doc"] = _find_purchase_receipt(batch_no)
		chain.append(node)


@frappe.whitelist()
def trace_forward(batch_no, max_depth=MAX_DEPTH):
	"""Trace forward from a batch to all its descendants.

	Returns a tree structure showing what was produced from this batch.
	"""
	visited = set()
	tree = _trace_fwd(batch_no, visited, int(max_depth))
	return tree


def _trace_fwd(batch_no, visited, depth):
	if depth <= 0 or batch_no in visited:
		return {"batch": batch_no, "warning": "Cycle or depth limit"}
	visited.add(batch_no)

	batch = frappe.db.get_value(
		"Batch", batch_no,
		["name", "item", "sf_steel_type", "sf_thickness_mm", "sf_width_mm",
		 "sf_original_weight_kg", "sf_generation"],
		as_dict=True,
	)
	if not batch:
		return None

	node = {
		"batch": batch.name,
		"item": batch.item,
		"weight_kg": batch.sf_original_weight_kg,
		"generation": batch.sf_generation,
		"children": [],
	}

	# Find CPs that used this batch as input
	cps = frappe.get_all(
		"Cutting Plan",
		filters={"input_batch": batch_no, "status": "Completed", "docstatus": 1},
		fields=["name"],
	)
	for cp in cps:
		outputs = frappe.get_all(
			"Cutting Plan Item",
			filters={"parent": cp.name, "output_batch": ["is", "set"]},
			fields=["output_batch", "output_type", "weight_kg", "width_mm", "length_m"],
		)
		for out in outputs:
			child = _trace_fwd(out.output_batch, visited, depth - 1)
			if child:
				child["source_type"] = "CP"
				child["source_doc"] = cp.name
				child["output_type"] = out.output_type
				node["children"].append(child)

	# TODO: Find JCs that used this batch as input (via scan)

	return node


@frappe.whitelist()
def search_trace(query):
	"""Universal search -- accepts batch, DN, SO, PR, WO, or customer/supplier name.

	Returns: {type, name, batches: [...]} for trace entry point.
	"""
	query = (query or "").strip()
	if not query:
		return None

	# Try Batch
	if frappe.db.exists("Batch", query):
		return {"type": "Batch", "name": query, "batches": [query]}

	# Try Cutting Plan
	if frappe.db.exists("Cutting Plan", query):
		cp = frappe.get_doc("Cutting Plan", query)
		return {"type": "Cutting Plan", "name": query, "batches": [cp.input_batch]}

	# Try Work Order
	if frappe.db.exists("Work Order", query):
		return {"type": "Work Order", "name": query}

	# Try Delivery Note
	if frappe.db.exists("Delivery Note", query):
		return {"type": "Delivery Note", "name": query}

	# Try Sales Order
	if frappe.db.exists("Sales Order", query):
		return {"type": "Sales Order", "name": query}

	# Try Purchase Receipt
	if frappe.db.exists("Purchase Receipt", query):
		return {"type": "Purchase Receipt", "name": query}

	# Try customer/supplier name search
	customers = frappe.get_all(
		"Customer", filters={"customer_name": ["like", f"%{query}%"]},
		fields=["name", "customer_name"], limit=5,
	)
	if customers:
		return {"type": "Customer", "name": customers[0].name, "results": customers}

	suppliers = frappe.get_all(
		"Supplier", filters={"supplier_name": ["like", f"%{query}%"]},
		fields=["name", "supplier_name"], limit=5,
	)
	if suppliers:
		return {"type": "Supplier", "name": suppliers[0].name, "results": suppliers}

	return None


def _find_purchase_receipt(batch_no):
	"""Find the Purchase Receipt that created a batch."""
	result = frappe.db.sql(
		"""
		SELECT pri.parent
		FROM `tabSerial and Batch Entry` sbe
		INNER JOIN `tabPurchase Receipt Item` pri
			ON pri.serial_and_batch_bundle = sbe.parent
		WHERE sbe.batch_no = %s
		LIMIT 1
		""",
		batch_no,
	)
	return result[0][0] if result else None

"""Coil Inventory Detail -- batch-level stock with dimensions.

Shows all batches with remaining stock, grouped by steel_type + thickness.
Filters: steel_type, thickness, min_width, warehouse.
"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"fieldname": "batch_no", "label": _("Batch"), "fieldtype": "Link", "options": "Batch", "width": 180},
		{"fieldname": "item_code", "label": _("Item"), "fieldtype": "Link", "options": "Item", "width": 150},
		{"fieldname": "steel_type", "label": _("Steel Type"), "fieldtype": "Data", "width": 100},
		{"fieldname": "thickness_mm", "label": _("Thickness (mm)"), "fieldtype": "Float", "width": 80},
		{"fieldname": "width_mm", "label": _("Width (mm)"), "fieldtype": "Float", "width": 90},
		{"fieldname": "length_m", "label": _("Length (m)"), "fieldtype": "Float", "width": 80},
		{"fieldname": "remaining_kg", "label": _("Remaining (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "warehouse", "label": _("Warehouse"), "fieldtype": "Link", "options": "Warehouse", "width": 150},
		{"fieldname": "generation", "label": _("Gen"), "fieldtype": "Int", "width": 50},
		{"fieldname": "source_cp", "label": _("Source CP"), "fieldtype": "Link", "options": "Cutting Plan", "width": 120},
		{"fieldname": "creation", "label": _("Created"), "fieldtype": "Date", "width": 100},
	]


def get_data(filters):
	conditions = []
	values = {}

	if filters and filters.get("steel_type"):
		conditions.append("b.sf_steel_type = %(steel_type)s")
		values["steel_type"] = filters["steel_type"]

	if filters and filters.get("thickness_mm"):
		conditions.append("b.sf_thickness_mm = %(thickness_mm)s")
		values["thickness_mm"] = flt(filters["thickness_mm"])

	if filters and filters.get("min_width_mm"):
		conditions.append("b.sf_width_mm >= %(min_width_mm)s")
		values["min_width_mm"] = flt(filters["min_width_mm"])

	if filters and filters.get("warehouse"):
		conditions.append("sbe.warehouse = %(warehouse)s")
		values["warehouse"] = filters["warehouse"]

	where_clause = " AND ".join(conditions) if conditions else "1=1"

	data = frappe.db.sql(
		f"""
		SELECT
			b.name AS batch_no,
			b.item AS item_code,
			b.sf_steel_type AS steel_type,
			b.sf_thickness_mm AS thickness_mm,
			b.sf_width_mm AS width_mm,
			b.sf_original_length_m AS length_m,
			SUM(sbe.qty) AS remaining_kg,
			sbe.warehouse,
			b.sf_generation AS generation,
			b.sf_source_cutting_plan AS source_cp,
			b.creation
		FROM `tabBatch` b
		INNER JOIN `tabSerial and Batch Entry` sbe
			ON sbe.batch_no = b.name
			AND sbe.is_cancelled = 0
		WHERE b.disabled = 0
			AND b.sf_original_weight_kg > 0
			AND {where_clause}
		GROUP BY b.name, sbe.warehouse
		HAVING remaining_kg > 0
		ORDER BY b.sf_steel_type, b.sf_thickness_mm, b.sf_width_mm DESC, b.creation ASC
		""",
		values,
		as_dict=True,
	)

	return data

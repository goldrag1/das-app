"""Scrap Report (Phe Lieu) -- tracks scrap generation and inventory.

Views:
1. by_document: Per CP/JC scrap breakdown (phe tam vs phe vun)
2. by_worker: Per employee scrap classification quality
3. by_material: Per steel_type scrap rates
4. inventory: Current scrap inventory in warehouse
"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	view = (filters or {}).get("view", "by_document")
	if view == "by_worker":
		return get_by_worker(filters)
	elif view == "by_material":
		return get_by_material(filters)
	elif view == "inventory":
		return get_inventory(filters)
	else:
		return get_by_document(filters)


def get_by_document(filters):
	columns = [
		{"fieldname": "parent", "label": _("Cutting Plan"), "fieldtype": "Link", "options": "Cutting Plan", "width": 140},
		{"fieldname": "posting_date", "label": _("Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "input_weight_kg", "label": _("Input (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "phe_tam_kg", "label": _("Sheet Scrap (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "phe_vun_kg", "label": _("Offcut Scrap (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "total_scrap_kg", "label": _("Total Scrap (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "scrap_pct", "label": _("Scrap %"), "fieldtype": "Percent", "width": 80},
	]

	date_filters = _get_date_conditions(filters)

	data = frappe.db.sql(
		f"""
		SELECT
			cp.name as parent,
			cp.posting_date,
			cp.input_weight_kg,
			COALESCE(SUM(CASE WHEN cpi.output_type = 'Phế tấm' THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) END), 0) as phe_tam_kg,
			COALESCE(SUM(CASE WHEN cpi.output_type = 'Phế vụn' THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) END), 0) as phe_vun_kg,
			COALESCE(SUM(CASE WHEN cpi.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) END), 0) as total_scrap_kg,
			CASE WHEN cp.input_weight_kg > 0
				THEN COALESCE(SUM(CASE WHEN cpi.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) END), 0) / cp.input_weight_kg * 100
				ELSE 0 END as scrap_pct
		FROM `tabCutting Plan` cp
		LEFT JOIN `tabCutting Plan Item` cpi ON cpi.parent = cp.name
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			{date_filters}
		GROUP BY cp.name
		HAVING total_scrap_kg > 0
		ORDER BY total_scrap_kg DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data


def get_by_worker(filters):
	columns = [
		{"fieldname": "owner", "label": _("Owner"), "fieldtype": "Data", "width": 150},
		{"fieldname": "cp_count", "label": _("CP Count"), "fieldtype": "Int", "width": 80},
		{"fieldname": "total_scrap_kg", "label": _("Total Scrap"), "fieldtype": "Float", "width": 100},
		{"fieldname": "phe_tam_kg", "label": _("Sheet Scrap"), "fieldtype": "Float", "width": 100},
		{"fieldname": "phe_vun_kg", "label": _("Offcut Scrap"), "fieldtype": "Float", "width": 100},
		{"fieldname": "tam_pct", "label": _("% Sheet/Total"), "fieldtype": "Percent", "width": 100},
	]

	date_filters = _get_date_conditions(filters)

	data = frappe.db.sql(
		f"""
		SELECT
			cp.owner,
			COUNT(DISTINCT cp.name) as cp_count,
			SUM(CASE WHEN cpi.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) as total_scrap_kg,
			SUM(CASE WHEN cpi.output_type = 'Phế tấm' THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) as phe_tam_kg,
			SUM(CASE WHEN cpi.output_type = 'Phế vụn' THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) as phe_vun_kg,
			CASE WHEN SUM(CASE WHEN cpi.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) > 0
				THEN SUM(CASE WHEN cpi.output_type = 'Phế tấm' THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) /
					 SUM(CASE WHEN cpi.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) * 100
				ELSE 0 END as tam_pct
		FROM `tabCutting Plan` cp
		LEFT JOIN `tabCutting Plan Item` cpi ON cpi.parent = cp.name
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			{date_filters}
		GROUP BY cp.owner
		ORDER BY total_scrap_kg DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data


def get_by_material(filters):
	columns = [
		{"fieldname": "steel_type", "label": _("Steel Type"), "fieldtype": "Data", "width": 120},
		{"fieldname": "thickness_mm", "label": _("Thickness"), "fieldtype": "Float", "width": 80},
		{"fieldname": "total_scrap_kg", "label": _("Total Scrap"), "fieldtype": "Float", "width": 100},
		{"fieldname": "avg_scrap_pct", "label": _("Avg Scrap %"), "fieldtype": "Percent", "width": 120},
	]

	date_filters = _get_date_conditions(filters)

	data = frappe.db.sql(
		f"""
		SELECT
			cp.steel_type,
			cp.thickness_mm,
			SUM(CASE WHEN cpi.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi.actual_weight_kg, cpi.weight_kg) ELSE 0 END) as total_scrap_kg,
			AVG(
				CASE WHEN cp.input_weight_kg > 0
				THEN (
					SELECT COALESCE(SUM(CASE WHEN cpi2.output_type IN ('Phế tấm', 'Phế vụn') THEN COALESCE(cpi2.actual_weight_kg, cpi2.weight_kg) ELSE 0 END), 0)
					FROM `tabCutting Plan Item` cpi2 WHERE cpi2.parent = cp.name
				) / cp.input_weight_kg * 100
				ELSE 0 END
			) as avg_scrap_pct
		FROM `tabCutting Plan` cp
		LEFT JOIN `tabCutting Plan Item` cpi ON cpi.parent = cp.name
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			{date_filters}
		GROUP BY cp.steel_type, cp.thickness_mm
		ORDER BY total_scrap_kg DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data


def get_inventory(filters):
	columns = [
		{"fieldname": "batch_no", "label": _("Batch"), "fieldtype": "Link", "options": "Batch", "width": 160},
		{"fieldname": "item_code", "label": _("Item"), "fieldtype": "Link", "options": "Item", "width": 130},
		{"fieldname": "remaining_kg", "label": _("Remaining (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "warehouse", "label": _("Warehouse"), "fieldtype": "Link", "options": "Warehouse", "width": 140},
		{"fieldname": "age_days", "label": _("Age (days)"), "fieldtype": "Int", "width": 80},
		{"fieldname": "source_cp", "label": _("Source CP"), "fieldtype": "Link", "options": "Cutting Plan", "width": 120},
	]

	data = frappe.db.sql(
		"""
		SELECT
			b.name as batch_no,
			b.item as item_code,
			SUM(sbe.qty) as remaining_kg,
			sbe.warehouse,
			DATEDIFF(CURDATE(), b.creation) as age_days,
			b.sf_source_cutting_plan as source_cp
		FROM `tabBatch` b
		INNER JOIN `tabSerial and Batch Entry` sbe
			ON sbe.batch_no = b.name AND sbe.is_cancelled = 0
		INNER JOIN `tabCutting Plan Item` cpi
			ON cpi.output_batch = b.name AND cpi.output_type IN ('Phế tấm', 'Phế vụn')
		WHERE b.disabled = 0
		GROUP BY b.name, sbe.warehouse
		HAVING remaining_kg > 0
		ORDER BY age_days DESC
		""",
		as_dict=True,
	)
	return columns, data


def _get_date_conditions(filters):
	conditions = ""
	if filters and filters.get("from_date"):
		conditions += " AND cp.posting_date >= %(from_date)s"
	if filters and filters.get("to_date"):
		conditions += " AND cp.posting_date <= %(to_date)s"
	return conditions

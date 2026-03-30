"""Loss Report (Hao Hut) -- tracks waste across Cutting Plans and Job Cards.

4 views controlled by the 'view' filter:
1. by_time: Weekly/monthly totals
2. by_document: Per CP/JC with % waste
3. by_worker: Per employee
4. by_material: Per steel_type + thickness
"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	view = (filters or {}).get("view", "by_document")
	if view == "by_time":
		return get_by_time(filters)
	elif view == "by_worker":
		return get_by_worker(filters)
	elif view == "by_material":
		return get_by_material(filters)
	else:
		return get_by_document(filters)


def get_by_document(filters):
	columns = [
		{"fieldname": "name", "label": _("Document"), "fieldtype": "Dynamic Link", "options": "doc_type", "width": 140},
		{"fieldname": "doc_type", "label": _("Type"), "fieldtype": "Data", "width": 80},
		{"fieldname": "posting_date", "label": _("Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "input_weight_kg", "label": _("Input (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "waste_kg", "label": _("Waste (kg)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "waste_pct", "label": _("Waste %"), "fieldtype": "Percent", "width": 80},
		{"fieldname": "owner", "label": _("Owner"), "fieldtype": "Data", "width": 120},
	]

	date_filters = _get_date_conditions(filters)

	data = frappe.db.sql(
		f"""
		SELECT
			cp.name, 'Cutting Plan' as doc_type,
			cp.posting_date,
			cp.input_weight_kg,
			cp.waste_weight_kg as waste_kg,
			cp.waste_pct,
			cp.owner
		FROM `tabCutting Plan` cp
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			AND cp.waste_weight_kg > 0
			{date_filters}
		ORDER BY cp.waste_pct DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data


def get_by_time(filters):
	columns = [
		{"fieldname": "period", "label": _("Period"), "fieldtype": "Data", "width": 120},
		{"fieldname": "total_input_kg", "label": _("Total Input (kg)"), "fieldtype": "Float", "width": 120},
		{"fieldname": "total_waste_kg", "label": _("Total Waste (kg)"), "fieldtype": "Float", "width": 120},
		{"fieldname": "avg_waste_pct", "label": _("Avg Waste %"), "fieldtype": "Percent", "width": 100},
		{"fieldname": "cp_count", "label": _("CP Count"), "fieldtype": "Int", "width": 80},
	]

	date_filters = _get_date_conditions(filters)
	group_by = "YEARWEEK(cp.posting_date, 1)" if (filters or {}).get("period") == "week" else "DATE_FORMAT(cp.posting_date, '%Y-%m')"

	data = frappe.db.sql(
		f"""
		SELECT
			{group_by} as period,
			SUM(cp.input_weight_kg) as total_input_kg,
			SUM(cp.waste_weight_kg) as total_waste_kg,
			AVG(cp.waste_pct) as avg_waste_pct,
			COUNT(*) as cp_count
		FROM `tabCutting Plan` cp
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			{date_filters}
		GROUP BY period
		ORDER BY period DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data


def get_by_worker(filters):
	columns = [
		{"fieldname": "owner", "label": _("Owner"), "fieldtype": "Data", "width": 150},
		{"fieldname": "cp_count", "label": _("CP/JC Count"), "fieldtype": "Int", "width": 80},
		{"fieldname": "total_input_kg", "label": _("Total Input"), "fieldtype": "Float", "width": 120},
		{"fieldname": "total_waste_kg", "label": _("Total Waste"), "fieldtype": "Float", "width": 100},
		{"fieldname": "avg_waste_pct", "label": _("Avg %"), "fieldtype": "Percent", "width": 80},
	]

	date_filters = _get_date_conditions(filters)

	data = frappe.db.sql(
		f"""
		SELECT
			cp.owner,
			COUNT(*) as cp_count,
			SUM(cp.input_weight_kg) as total_input_kg,
			SUM(cp.waste_weight_kg) as total_waste_kg,
			AVG(cp.waste_pct) as avg_waste_pct
		FROM `tabCutting Plan` cp
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			{date_filters}
		GROUP BY cp.owner
		ORDER BY avg_waste_pct ASC
		""",
		filters,
		as_dict=True,
	)
	return columns, data


def get_by_material(filters):
	columns = [
		{"fieldname": "steel_type", "label": _("Steel Type"), "fieldtype": "Data", "width": 120},
		{"fieldname": "thickness_mm", "label": _("Thickness (mm)"), "fieldtype": "Float", "width": 80},
		{"fieldname": "cp_count", "label": _("CP Count"), "fieldtype": "Int", "width": 80},
		{"fieldname": "total_input_kg", "label": _("Total Input"), "fieldtype": "Float", "width": 120},
		{"fieldname": "total_waste_kg", "label": _("Total Waste"), "fieldtype": "Float", "width": 100},
		{"fieldname": "avg_waste_pct", "label": _("Avg %"), "fieldtype": "Percent", "width": 80},
	]

	date_filters = _get_date_conditions(filters)

	data = frappe.db.sql(
		f"""
		SELECT
			cp.steel_type,
			cp.thickness_mm,
			COUNT(*) as cp_count,
			SUM(cp.input_weight_kg) as total_input_kg,
			SUM(cp.waste_weight_kg) as total_waste_kg,
			AVG(cp.waste_pct) as avg_waste_pct
		FROM `tabCutting Plan` cp
		WHERE cp.status = 'Completed' AND cp.docstatus = 1
			{date_filters}
		GROUP BY cp.steel_type, cp.thickness_mm
		ORDER BY avg_waste_pct DESC
		""",
		filters,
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

import frappe
from frappe.utils import today, flt, cint


@frappe.whitelist()
def get_dashboard_data():
	"""Return pending WO count and today's production summary."""
	pending_count = frappe.db.count(
		"Work Order",
		filters={
			"status": ["in", ["Not Started", "In Process"]],
			"docstatus": 1,
		},
	)

	# Today's production from Stock Entry (Manufacture)
	today_date = today()
	today_qty = (
		frappe.db.sql(
			"""
		SELECT COALESCE(SUM(se.fg_completed_qty), 0)
		FROM `tabStock Entry` se
		WHERE se.stock_entry_type = 'Manufacture'
		AND se.docstatus = 1
		AND DATE(se.posting_date) = %s
	""",
			today_date,
		)[0][0]
		or 0
	)

	today_scrap = (
		frappe.db.sql(
			"""
		SELECT COALESCE(SUM(sed.qty * sed.conversion_factor), 0)
		FROM `tabStock Entry` se
		INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
		WHERE se.stock_entry_type = 'Manufacture'
		AND se.docstatus = 1
		AND DATE(se.posting_date) = %s
		AND sed.is_scrap_item = 1
	""",
			today_date,
		)[0][0]
		or 0
	)

	# Cutting Plan pending count
	cp_pending_count = frappe.db.count(
		"Cutting Plan",
		filters={"status": ["in", ["Submitted", "In Progress"]], "docstatus": 1},
	)

	return {
		"pending_count": cint(pending_count),
		"today_qty": flt(today_qty, 1),
		"today_scrap": flt(today_scrap, 1),
		"cp_pending_count": cint(cp_pending_count),
	}


@frappe.whitelist()
def get_work_orders():
	"""Return active Work Orders with progress data based on Job Card completion."""
	work_orders = frappe.db.sql(
		"""
		SELECT
			wo.name,
			wo.production_item,
			wo.item_name,
			wo.qty as target_qty,
			wo.produced_qty,
			wo.status,
			wo.sales_order,
			so.customer_name,
			wo.description,
			wo.expected_delivery_date
		FROM `tabWork Order` wo
		LEFT JOIN `tabSales Order` so ON wo.sales_order = so.name
		WHERE wo.status IN ('Not Started', 'In Process')
		AND wo.docstatus = 1
		ORDER BY
			CASE wo.status
				WHEN 'In Process' THEN 0
				WHEN 'Not Started' THEN 1
			END,
			wo.expected_delivery_date ASC
	""",
		as_dict=True,
	)

	for wo in work_orders:
		# Calculate progress from Job Cards (more accurate than produced_qty)
		jc_stats = frappe.db.sql("""
			SELECT
				COUNT(*) as total_ops,
				SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) as completed_ops
			FROM `tabJob Card`
			WHERE work_order = %s AND docstatus < 2
		""", wo["name"], as_dict=True)

		total_ops = jc_stats[0].total_ops if jc_stats else 0
		completed_ops = jc_stats[0].completed_ops if jc_stats else 0

		wo["completed_qty"] = flt(wo["produced_qty"])
		wo["completed_ops"] = completed_ops
		wo["total_ops"] = total_ops

		if total_ops > 0:
			wo["progress"] = flt(completed_ops / total_ops * 100, 1)
		else:
			wo["progress"] = 0

	return work_orders

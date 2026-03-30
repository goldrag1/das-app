frappe.query_reports["Loss Report"] = {
	filters: [
		{
			fieldname: "view",
			label: __("View"),
			fieldtype: "Select",
			options: "by_document\nby_time\nby_worker\nby_material",
			default: "by_document",
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -1),
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "period",
			label: __("Group By"),
			fieldtype: "Select",
			options: "month\nweek",
			default: "month",
			depends_on: "eval:doc.view=='by_time'",
		},
	],
};

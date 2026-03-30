frappe.query_reports["Coil Inventory Detail"] = {
	filters: [
		{
			fieldname: "steel_type",
			label: __("Steel Type"),
			fieldtype: "Link",
			options: "Steel Barem",
		},
		{
			fieldname: "thickness_mm",
			label: __("Thickness (mm)"),
			fieldtype: "Float",
		},
		{
			fieldname: "min_width_mm",
			label: __("Min Width (mm)"),
			fieldtype: "Float",
		},
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
		},
	],
};

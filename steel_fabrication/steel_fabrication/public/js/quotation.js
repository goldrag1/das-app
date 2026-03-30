// Barem auto-calculation on Quotation Item
// Auto-fill dimensions from Item master when item is selected
// Auto-calculate barem weight when dimensions change

frappe.ui.form.on("Quotation Item", {
	item_code: function (frm, cdt, cdn) {
		// When item is selected, fetch default dimensions from Item master
		let row = locals[cdt][cdn];
		if (!row.item_code) return;

		frappe.db.get_value(
			"Item",
			row.item_code,
			[
				"sf_default_length_m",
				"sf_default_width_m",
				"sf_default_thickness_mm",
				"sf_default_density",
				"sf_default_weight_kg",
			],
			function (values) {
				if (!values) return;

				// Only auto-fill if dimensions are not already set
				if (!row.sf_length_m && values.sf_default_length_m) {
					frappe.model.set_value(cdt, cdn, "sf_length_m", values.sf_default_length_m);
				}
				if (!row.sf_width_m && values.sf_default_width_m) {
					frappe.model.set_value(cdt, cdn, "sf_width_m", values.sf_default_width_m);
				}
				if (!row.sf_thickness_mm && values.sf_default_thickness_mm) {
					frappe.model.set_value(
						cdt,
						cdn,
						"sf_thickness_mm",
						values.sf_default_thickness_mm,
					);
				}
				if (values.sf_default_density) {
					frappe.model.set_value(
						cdt,
						cdn,
						"sf_barem_density",
						values.sf_default_density,
					);
				}

				// Trigger barem calculation after a short delay
				setTimeout(function () {
					calculate_barem_weight(frm, cdt, cdn);
				}, 500);
			},
		);
	},

	sf_length_m: function (frm, cdt, cdn) {
		calculate_barem_weight(frm, cdt, cdn);
	},
	sf_width_m: function (frm, cdt, cdn) {
		calculate_barem_weight(frm, cdt, cdn);
	},
	sf_thickness_mm: function (frm, cdt, cdn) {
		calculate_barem_weight(frm, cdt, cdn);
	},
});

function calculate_barem_weight(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let length_m = row.sf_length_m;
	let width_m = row.sf_width_m;
	let thickness_mm = row.sf_thickness_mm;

	if (!length_m || !width_m || !thickness_mm) {
		return;
	}

	if (length_m <= 0 || width_m <= 0 || thickness_mm <= 0) {
		return;
	}

	// If density already set (from Item master), calculate locally
	if (row.sf_barem_density && row.sf_barem_density > 0) {
		let weight = length_m * width_m * thickness_mm * row.sf_barem_density;
		frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", flt(weight, 3));
		return;
	}

	// Otherwise call server to look up density from Steel Barem
	let steel_type = row.item_group || "";

	frappe.call({
		method: "steel_fabrication.api.barem.calculate_weight",
		args: {
			length_m: length_m,
			width_m: width_m,
			thickness_mm: thickness_mm,
			steel_type: steel_type,
		},
		callback: function (r) {
			if (r.message) {
				frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", r.message.weight_kg);
				frappe.model.set_value(cdt, cdn, "sf_barem_density", r.message.density);
			}
		},
		error: function () {
			frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", 0);
			frappe.model.set_value(cdt, cdn, "sf_barem_density", 0);
		},
	});
}

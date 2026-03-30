// Shared barem logic for all buying documents
// Auto-fill coil dimensions from Item master
// Auto-calc barem weight and deviation

function sf_buying_item_code(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	if (!row.item_code) return;

	frappe.db.get_value(
		"Item",
		row.item_code,
		["sf_default_width_m", "sf_default_thickness_mm", "sf_default_density"],
		function (values) {
			if (!values) return;

			if (!row.sf_coil_width_mm && values.sf_default_width_m) {
				// Item stores width in meters, buying form uses mm
				frappe.model.set_value(
					cdt,
					cdn,
					"sf_coil_width_mm",
					flt(values.sf_default_width_m * 1000),
				);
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
				frappe.model.set_value(cdt, cdn, "sf_barem_density", values.sf_default_density);
			}

			// Calculate barem weight: qty (kg) is the barem weight for NVL
			// For coils: barem weight = qty ordered (already in kg)
			setTimeout(function () {
				sf_buying_calc_barem(frm, cdt, cdn);
			}, 500);
		},
	);
}

function sf_buying_calc_barem(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	// For NVL, qty IS the weight (UOM = Kg)
	// Barem weight = qty (what NCC says the coil weighs)
	if (row.qty && row.stock_uom === "Kg") {
		frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", flt(row.qty, 2));
	}
}

function sf_buying_calc_deviation(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let actual = row.sf_actual_weight_kg;
	let barem = row.sf_barem_weight_kg;

	if (actual && barem && barem > 0) {
		let dev = ((actual - barem) / barem) * 100;
		frappe.model.set_value(cdt, cdn, "sf_weight_deviation_pct", flt(dev, 2));
	}
}

// Register for all buying child doctypes
$.each(
	[
		"Supplier Quotation Item",
		"Purchase Order Item",
		"Purchase Receipt Item",
		"Purchase Invoice Item",
	],
	function (i, dt) {
		frappe.ui.form.on(dt, {
			item_code: function (frm, cdt, cdn) {
				sf_buying_item_code(frm, cdt, cdn);
			},
			qty: function (frm, cdt, cdn) {
				sf_buying_calc_barem(frm, cdt, cdn);
			},
			sf_actual_weight_kg: function (frm, cdt, cdn) {
				sf_buying_calc_deviation(frm, cdt, cdn);
			},
			sf_barem_weight_kg: function (frm, cdt, cdn) {
				sf_buying_calc_deviation(frm, cdt, cdn);
			},
		});
	},
);

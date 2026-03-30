// Barem + actual weight on Delivery Note Item
// Auto-fill from Item master, auto-calc deviation

frappe.ui.form.on("Delivery Note", {
	refresh: function (frm) {
		if (frm.doc.docstatus === 0) {
			_show_batch_info(frm);
		}
	},
});

function _show_batch_info(frm) {
	// Display batch traceability info for each item with a batch
	frm.doc.items.forEach(function (item) {
		if (item.batch_no) {
			frappe.db
				.get_value("Batch", item.batch_no, [
					"sf_steel_type",
					"sf_thickness_mm",
					"sf_width_mm",
					"sf_original_weight_kg",
					"sf_source_cutting_plan",
				])
				.then(function (r) {
					if (r.message) {
						const b = r.message;
						const info = [
							b.sf_steel_type,
							b.sf_thickness_mm ? b.sf_thickness_mm + "mm" : "",
							b.sf_width_mm ? b.sf_width_mm + "mm" : "",
						]
							.filter(Boolean)
							.join(" | ");

						if (info && frm.fields_dict.items.grid.grid_rows_by_docname[item.name]) {
							frm.fields_dict.items.grid.grid_rows_by_docname[item.name].$row
								.find(".row-index")
								.attr("title", "Ma truy xuat: " + info);
						}
					}
				});
		}
	});
}

frappe.ui.form.on("Delivery Note Item", {
	item_code: function (frm, cdt, cdn) {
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
				// Auto-fill barem weight
				if (values.sf_default_weight_kg && !row.sf_barem_weight_kg) {
					let barem = flt(values.sf_default_weight_kg) * flt(row.qty || 1);
					frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", flt(barem, 2));
				}
			},
		);
	},
	sf_actual_weight_kg: function (frm, cdt, cdn) {
		sf_dn_calc_deviation(frm, cdt, cdn);
	},
	sf_barem_weight_kg: function (frm, cdt, cdn) {
		sf_dn_calc_deviation(frm, cdt, cdn);
	},
});

function sf_dn_calc_deviation(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let actual = row.sf_actual_weight_kg;
	let barem = row.sf_barem_weight_kg;
	if (actual && barem && barem > 0) {
		let dev = ((actual - barem) / barem) * 100;
		frappe.model.set_value(cdt, cdn, "sf_weight_deviation_pct", flt(dev, 2));
	}
}

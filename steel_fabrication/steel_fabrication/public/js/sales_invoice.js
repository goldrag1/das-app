// Actual weight + deviation display on Sales Invoice Item
// Auto-fill barem weight from Item master when item is selected
frappe.ui.form.on("Sales Invoice Item", {
	item_code: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (!row.item_code) return;

		// Fetch default weight from Item master
		frappe.db.get_value(
			"Item",
			row.item_code,
			["sf_default_weight_kg", "sf_default_density"],
			function (values) {
				if (!values) return;
				if (values.sf_default_weight_kg && !row.sf_barem_weight_kg) {
					// Barem weight per unit × qty
					let barem_total = flt(values.sf_default_weight_kg) * flt(row.qty || 1);
					frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", flt(barem_total, 2));
				}
			},
		);
	},
	qty: function (frm, cdt, cdn) {
		// Recalculate barem weight when qty changes
		let row = locals[cdt][cdn];
		if (!row.item_code) return;

		frappe.db.get_value("Item", row.item_code, "sf_default_weight_kg", function (values) {
			if (values && values.sf_default_weight_kg) {
				let barem_total = flt(values.sf_default_weight_kg) * flt(row.qty || 1);
				frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", flt(barem_total, 2));
			}
		});
	},
	sf_actual_weight_kg: function (frm, cdt, cdn) {
		update_deviation_display(frm, cdt, cdn);
	},
	sf_barem_weight_kg: function (frm, cdt, cdn) {
		update_deviation_display(frm, cdt, cdn);
	},
});

frappe.ui.form.on("Sales Invoice", {
	refresh: function (frm) {
		// Color all deviation indicators on form load
		(frm.doc.items || []).forEach(function (row) {
			if (
				row.sf_weight_deviation_pct !== undefined &&
				row.sf_weight_deviation_pct !== null
			) {
				color_deviation_field(frm, row);
			}
		});
	},
});

function update_deviation_display(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let actual = row.sf_actual_weight_kg;
	let barem = row.sf_barem_weight_kg;

	if (actual && barem && barem > 0) {
		let deviation = ((actual - barem) / barem) * 100;
		frappe.model.set_value(cdt, cdn, "sf_weight_deviation_pct", flt(deviation, 2));
		// Apply color after a short delay to ensure the field is rendered
		setTimeout(function () {
			color_deviation_field(frm, row);
		}, 200);
	}
}

function color_deviation_field(frm, row) {
	let deviation = Math.abs(row.sf_weight_deviation_pct || 0);
	let color;

	if (deviation < 3) {
		color = "green";
	} else if (deviation <= 5) {
		color = "orange";
	} else {
		color = "red";
	}

	// Find the grid row and apply indicator color
	let grid_row = frm.fields_dict.items.grid.grid_rows_by_docname[row.name];
	if (grid_row) {
		let $cell = $(grid_row.wrapper).find('[data-fieldname="sf_weight_deviation_pct"]');
		$cell.find(".static-area, .like-disabled-input").css("color", color);
		$cell.find(".static-area, .like-disabled-input").css("font-weight", "bold");

		// Add indicator dot
		let indicator_class = "indicator-pill " + color;
		let $indicator = $cell.find(".sf-deviation-indicator");
		if ($indicator.length === 0) {
			$cell
				.find(".static-area, .like-disabled-input")
				.prepend('<span class="sf-deviation-indicator indicator ' + color + '"></span> ');
		} else {
			$indicator.removeClass("green orange red").addClass(color);
		}
	}
}

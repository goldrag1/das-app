// Barem auto-fill + auto-calculation on Sales Order Item
// Same logic as Quotation: auto-fill from Item master, auto-calc weight

frappe.ui.form.on("Sales Order", {
	refresh: function (frm) {
		if (frm.doc.docstatus < 2 && frm.doc.items && frm.doc.items.length) {
			_show_nvl_estimate(frm);
		}
	},
});

function _show_nvl_estimate(frm) {
	// Remove previous estimate section if present
	$(frm.fields_dict.items.wrapper).prev(".sf-nvl-section").remove();

	frappe.call({
		method: "steel_fabrication.api.nvl_estimate.get_nvl_estimate",
		args: { sales_order: frm.doc.name },
		callback: function (r) {
			if (!r.message || !r.message.items.length) return;

			const data = r.message;
			let html = `<div class="sf-nvl-estimate">
				<h6>\u01af\u1edcC T\u00cdNH NGUY\u00caN V\u1eacT LI\u1ec6U (n\u1ed9i b\u1ed9)</h6>
				<table class="table table-sm table-bordered">
					<thead><tr>
						<th>Item</th><th>SL</th><th>TL/c\u00e1i (kg)</th>
						<th>T\u1ed5ng NVL (kg)</th><th>Lo\u1ea1i</th><th>T\u1ed3n kho</th><th>Tr\u1ea1ng th\u00e1i</th>
					</tr></thead><tbody>`;

			for (const item of data.items) {
				const status = item.sufficient
					? '<span class="text-success">Du</span>'
					: '<span class="text-warning">Thieu ' + item.shortage_kg + " kg</span>";
				html += `<tr>
					<td>${item.item_name}</td>
					<td>${item.qty}</td>
					<td>${item.weight_per_unit}</td>
					<td>${item.total_with_loss_kg}</td>
					<td>${item.steel_type} ${item.thickness_mm}mm</td>
					<td>${item.available_kg} kg</td>
					<td>${status}</td>
				</tr>`;
			}

			html += `</tbody></table>
				<div class="text-muted small">
					T\u1ed5ng NVL: ${data.total_nvl_kg} kg (\u0111\u00e3 bao g\u1ed3m ${data.loss_pct}% hao h\u1ee5t \u01b0\u1edbc t\u00ednh)
				</div></div>`;

			// Insert above the items table
			if (frm.fields_dict.items) {
				$(frm.fields_dict.items.wrapper).before(
					'<div class="sf-nvl-section">' + html + "</div>",
				);
			}
		},
	});
}

frappe.ui.form.on("Sales Order Item", {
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
				setTimeout(function () {
					sf_calc_barem(frm, cdt, cdn);
				}, 500);
			},
		);
	},
	sf_length_m: function (frm, cdt, cdn) {
		sf_calc_barem(frm, cdt, cdn);
	},
	sf_width_m: function (frm, cdt, cdn) {
		sf_calc_barem(frm, cdt, cdn);
	},
	sf_thickness_mm: function (frm, cdt, cdn) {
		sf_calc_barem(frm, cdt, cdn);
	},
});

function sf_calc_barem(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let l = row.sf_length_m,
		w = row.sf_width_m,
		t = row.sf_thickness_mm,
		d = row.sf_barem_density;
	if (l > 0 && w > 0 && t > 0 && d > 0) {
		frappe.model.set_value(cdt, cdn, "sf_barem_weight_kg", flt(l * w * t * d, 3));
	}
}

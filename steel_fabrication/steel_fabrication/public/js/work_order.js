frappe.ui.form.on("Work Order", {
	refresh: function (frm) {
		if (frm.doc.docstatus === 1 && frm.doc.status !== "Completed") {
			frm.add_custom_button(
				__("Tạo Lệnh Xả"),
				function () {
					_create_cutting_plan(frm);
				},
				__("Actions"),
			);
		}
	},
});

function _create_cutting_plan(frm) {
	// Get BOM input item info
	if (!frm.doc.bom_no) {
		frappe.msgprint(__("Work Order không có BOM"));
		return;
	}

	frappe.call({
		method: "frappe.client.get_list",
		args: {
			doctype: "BOM Item",
			filters: { parent: frm.doc.bom_no },
			fields: ["item_code", "qty"],
			limit_page_length: 5,
		},
		callback: function (r) {
			const items = r.message || [];
			if (!items.length) {
				frappe.msgprint(__("BOM không có nguyên vật liệu"));
				return;
			}

			// Open new Cutting Plan
			frappe.new_doc("Cutting Plan", {
				company: frm.doc.company,
			});
		},
	});
}

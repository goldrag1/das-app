frappe.ui.form.on("Steel Fabrication Settings", {
	refresh: function (frm) {
		// Render demo data buttons inside the HTML field
		let status = frm.doc.demo_data_status || "";
		let status_html = "";
		if (status) {
			let color = status.includes("✅")
				? "#16a34a"
				: status.includes("Đang")
					? "#2563eb"
					: "#666";
			status_html = `<div style="margin-bottom:12px; padding:10px 14px; border-radius:8px; background:#f8fafc; border:1px solid #e2e8f0;">
				<span style="color:${color}; font-weight:600;">${status}</span>
			</div>`;
		}

		let html = `
			<div style="padding:4px 0;">
				<p style="color:#666; font-size:13px; margin-bottom:16px;">
					Tạo dữ liệu mẫu đầy đủ 15 tháng (01/2025 → 03/2026) bao gồm:
					PO, PR, Quotation, SO, Production Plan, Work Order, DN, SI, Payment Entry.
					<br>Dữ liệu mẫu giúp demo hệ thống cho khách hàng.
					<br><b>Chỉ xóa dữ liệu có gắn tag "demo_data", không ảnh hưởng dữ liệu thật.</b>
				</p>
				${status_html}
				<div style="display:flex; gap:12px; flex-wrap:wrap;">
					<button class="btn btn-primary btn-sm" id="btn-generate-demo"
						style="padding:10px 24px; font-size:14px; font-weight:600; border-radius:8px;">
						🏭 Tạo dữ liệu mẫu (15 tháng)
					</button>
					<button class="btn btn-danger btn-sm" id="btn-cleanup-demo"
						style="padding:10px 24px; font-size:14px; font-weight:600; border-radius:8px;">
						🗑️ Xóa dữ liệu mẫu
					</button>
				</div>
			</div>
		`;

		$(frm.fields_dict.demo_data_html.wrapper).html(html);

		// Bind button events
		$("#btn-generate-demo").on("click", function () {
			frappe.confirm(
				"Bạn có chắc muốn tạo dữ liệu mẫu đầy đủ 15 tháng?<br><br>" +
					"<b>Quá trình sẽ chạy trong nền và mất vài phút.</b>",
				function () {
					frappe.call({
						method: "steel_fabrication.steel_fabrication.doctype.steel_fabrication_settings.steel_fabrication_settings.generate_demo_data",
						callback: function (r) {
							if (r.message) {
								frappe.show_alert({
									message: r.message.message,
									indicator: "blue",
								});
								frm.reload_doc();
							}
						},
					});
				},
			);
		});

		$("#btn-cleanup-demo").on("click", function () {
			frappe.confirm(
				"<b style='color:red'>⚠️ Cảnh báo:</b> Thao tác này sẽ xóa toàn bộ chứng từ giao dịch " +
					"<b>có gắn tag demo_data</b>.<br><br>" +
					"Dữ liệu do người dùng tạo thủ công sẽ <b>KHÔNG bị ảnh hưởng</b>.<br><br>" +
					"Bạn có chắc chắn muốn xóa?",
				function () {
					frappe.call({
						method: "steel_fabrication.steel_fabrication.doctype.steel_fabrication_settings.steel_fabrication_settings.cleanup_demo_data",
						callback: function (r) {
							if (r.message) {
								frappe.show_alert({
									message: r.message.message,
									indicator: "orange",
								});
								frm.reload_doc();
							}
						},
					});
				},
			);
		});
	},
});

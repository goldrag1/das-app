// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast
window.SF = window.SF || {};

SF.showWorkOrders = function () {
	this.$screen.html(`
		<button class="sf-back" onclick="location.hash='#/'">\u2190 Quay lại</button>
		<div class="sf-subtitle">LỆNH SẢN XUẤT</div>
		<div class="sf-skeleton sf-skeleton--card"></div>
		<div class="sf-skeleton sf-skeleton--card"></div>
		<div class="sf-skeleton sf-skeleton--card"></div>
	`);

	sfCall({
		method: SF_API + "get_work_orders",
		freeze: false,
	})
		.then((r) => {
			const orders = r.message || [];
			let html = `
			<button class="sf-back" onclick="location.hash='#/'">\u2190 Quay lại</button>
			<div class="sf-subtitle">LỆNH SẢN XUẤT</div>
		`;

			if (!orders.length) {
				html += '<div class="sf-empty">Không có lệnh SX nào</div>';
			} else {
				orders.forEach((wo) => {
					const statusClass =
						wo.status === "In Process" ? "sf-card--in-progress" : "sf-card--pending";
					const pct = Math.min(100, Math.round(wo.progress || 0));
					html += `
					<div class="sf-card ${statusClass}" data-wo="${encodeURIComponent(wo.name)}">
						<div class="sf-card__wo">${frappe.utils.escape_html(wo.name)}</div>
						<div class="sf-card__product">${frappe.utils.escape_html(wo.item_name || wo.production_item)}</div>
						<div class="sf-card__spec">${frappe.utils.escape_html(wo.description || "")}</div>
						<div class="sf-card__customer">${frappe.utils.escape_html(wo.customer_name || "")}</div>
						<div class="sf-card__progress-row">
							<div class="sf-progress">
								<div class="sf-progress__fill" style="width:${pct}%"></div>
							</div>
							<div class="sf-card__qty">${wo.completed_ops || 0}/${wo.total_ops || 0} CĐ · ${wo.target_qty} SP</div>
						</div>
					</div>
				`;
				});
			}

			this.$screen.html(html);
			this.$screen.find(".sf-card").on("click", function () {
				const wo = $(this).data("wo");
				location.hash = "#job-cards/" + wo;
			});
		})
		.catch(() => {
			this.$screen.html(`
			<button class="sf-back" onclick="location.hash='#/'">\u2190 Quay lại</button>
			<div class="sf-subtitle">LỆNH SẢN XUẤT</div>
			<div class="sf-error-state">
				<div class="sf-error-state__msg">Lỗi kết nối máy chủ</div>
				<button class="sf-btn sf-btn--primary" style="max-width:200px;margin:0 auto;"
					onclick="location.hash='#work-orders'">Thử lại</button>
			</div>
		`);
		});
};

// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast
window.SF = window.SF || {};

SF.showJobCardList = function (workOrder) {
	this.$screen.html(`
		<button class="sf-back" onclick="location.hash='#work-orders'">\u2190 ${frappe.utils.escape_html(workOrder)}</button>
		<div class="sf-subtitle">CÔNG ĐOẠN SẢN XUẤT</div>
		<div class="sf-skeleton sf-skeleton--card"></div>
		<div class="sf-skeleton sf-skeleton--card"></div>
	`);

	sfCall({
		method: SF_API + "get_job_cards",
		args: { work_order: workOrder },
		freeze: false,
	})
		.then((r) => {
			const cards = r.message || [];
			let html = `
			<button class="sf-back" onclick="location.hash='#work-orders'">\u2190 ${frappe.utils.escape_html(workOrder)}</button>
			<div class="sf-subtitle">CÔNG ĐOẠN SẢN XUẤT</div>
		`;

			if (!cards.length) {
				html += '<div class="sf-empty">Không có thẻ công đoạn nào</div>';
			} else {
				cards.forEach((jc) => {
					let statusLabel, statusClass;
					if (jc.status === "Completed") {
						statusLabel = "Xong";
						statusClass = "sf-status--done";
					} else if (jc.status === "Work In Progress") {
						statusLabel = "Đang làm";
						statusClass = "sf-status--wip";
					} else {
						statusLabel = "Chờ";
						statusClass = "sf-status--waiting";
					}

					const completedQty = flt(jc.total_completed_qty || 0);
					const targetQty = flt(jc.for_quantity || 0);
					const pct =
						targetQty > 0
							? Math.min(100, Math.round((completedQty / targetQty) * 100))
							: 0;

					html += `
					<div class="sf-card sf-jcl-card" data-jc="${encodeURIComponent(jc.name)}">
						<div class="sf-jcl-card__header">
							<div class="sf-jcl-card__operation">${frappe.utils.escape_html(jc.operation || "---")}</div>
							<span class="sf-status-badge ${statusClass}">${statusLabel}</span>
						</div>
						${jc.workstation ? '<div class="sf-jcl-card__workstation">Máy: ' + frappe.utils.escape_html(jc.workstation) + "</div>" : ""}
						<div class="sf-card__progress-row">
							<div class="sf-progress">
								<div class="sf-progress__fill" style="width:${pct}%"></div>
							</div>
							<div class="sf-card__qty">${completedQty}/${targetQty}</div>
						</div>
					</div>
				`;
				});
			}

			this.$screen.html(html);
			this.$screen.find(".sf-jcl-card").on("click", function () {
				const jc = $(this).data("jc");
				location.hash = "#job-card/" + jc;
			});
		})
		.catch(() => {
			this.$screen.html(`
			<button class="sf-back" onclick="location.hash='#work-orders'">\u2190 ${frappe.utils.escape_html(workOrder)}</button>
			<div class="sf-subtitle">CÔNG ĐOẠN SẢN XUẤT</div>
			<div class="sf-error-state">
				<div class="sf-error-state__msg">Lỗi kết nối máy chủ</div>
				<button class="sf-btn sf-btn--primary" style="max-width:200px;margin:0 auto;"
					onclick="location.hash='#job-cards/${encodeURIComponent(workOrder)}'">Thử lại</button>
			</div>
		`);
		});
};

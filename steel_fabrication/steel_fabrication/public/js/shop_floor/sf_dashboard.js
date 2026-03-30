// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast
window.SF = window.SF || {};

SF.showDashboard = function () {
	this.$screen.html(`
		<div class="sf-title">XƯỞNG SẢN XUẤT</div>
		<div class="sf-nav-grid">
			<div class="sf-skeleton sf-skeleton--nav"></div>
			<div class="sf-skeleton sf-skeleton--nav"></div>
			<div class="sf-skeleton sf-skeleton--nav"></div>
			<div class="sf-skeleton sf-skeleton--nav"></div>
		</div>
	`);

	sfCall({
		method: SF_API + "get_dashboard_data",
		freeze: false,
	})
		.then((r) => {
			const d = r.message;
			this.$screen.html(`
			<div class="sf-title">XƯỞNG SẢN XUẤT</div>
			<div class="sf-nav-grid">
				<div class="sf-nav-btn" data-route="#work-orders">
					<span class="sf-nav-icon">📋</span>
					LỆNH SẢN XUẤT
					${d.pending_count ? '<span class="sf-badge">' + d.pending_count + "</span>" : ""}
				</div>
				<div class="sf-nav-btn" data-route="#cutting-plans">
					<span class="sf-nav-icon">✂️</span>
					LỆNH XẢ ${d.cp_pending_count ? '<span class="sf-badge">' + d.cp_pending_count + "</span>" : ""}
				</div>
				<div class="sf-nav-btn" data-route="#print-label">
					<span class="sf-nav-icon">📷</span>
					QUÉT BARCODE
				</div>
				<div class="sf-nav-btn" data-route="#print-label">
					<span class="sf-nav-icon">🏷️</span>
					IN NHÃN
				</div>
				<div class="sf-nav-btn" data-route="#/report">
					<span class="sf-nav-icon">📊</span>
					BÁO CÁO NGÀY
				</div>
			</div>
			<div class="sf-footer">
				Hôm nay: SX ${d.today_qty} sản phẩm | ${d.today_scrap}kg phế liệu
			</div>
		`);
			SF.bindNavButtons.call(this);
		})
		.catch(() => {
			this.$screen.html(`
			<div class="sf-title">XƯỞNG SẢN XUẤT</div>
			<div class="sf-error-state">
				<div class="sf-error-state__msg">Lỗi kết nối máy chủ</div>
				<button class="sf-btn sf-btn--primary" style="max-width:200px;margin:0 auto;"
					onclick="location.hash='#/'">Thử lại</button>
			</div>
		`);
		});
};

SF.bindNavButtons = function () {
	this.$screen.find(".sf-nav-btn").on("click", function () {
		const route = $(this).data("route");
		if (route) location.hash = route;
	});
};

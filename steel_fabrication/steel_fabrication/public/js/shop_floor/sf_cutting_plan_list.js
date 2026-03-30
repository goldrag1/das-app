// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast()
window.SF = window.SF || {};

/**
 * Show list of Cutting Plans (Lệnh Xả) for the factory floor.
 * Displays Submitted and In Progress CPs with input coil info.
 */
SF.showCuttingPlanList = function () {
	const app = this;
	app.$screen.html(`
		<div class="sf-header">
			<button class="sf-back-btn" onclick="location.hash='#/'">&larr;</button>
			<div class="sf-title">LỆNH XẢ</div>
			<button class="sf-btn sf-btn--primary sf-header-btn" onclick="location.hash='#cutting-plan-new'">+ TẠO MỚI</button>
		</div>
		<div id="sf-cp-list">
			<div class="sf-skeleton sf-skeleton--list"></div>
			<div class="sf-skeleton sf-skeleton--list"></div>
			<div class="sf-skeleton sf-skeleton--list"></div>
		</div>
	`);

	sfCall({
		method: SF_API + "get_cutting_plans",
		args: { limit: 50 },
		freeze: false,
	})
		.then((r) => {
			const plans = r.message || [];
			SF._renderCPList.call(app, plans);
		})
		.catch(() => {
			app.$screen.find("#sf-cp-list").html(`
				<div class="sf-error-state">
					<div class="sf-error-state__msg">Lỗi tải danh sách Lệnh Xả</div>
					<button class="sf-btn sf-btn--primary" onclick="location.hash='#cutting-plans'">
						Thử lại
					</button>
				</div>
			`);
		});
};

SF._renderCPList = function (plans) {
	const $list = this.$screen.find("#sf-cp-list");

	if (!plans.length) {
		$list.html(`
			<div class="sf-empty-state">
				<div class="sf-empty-state__msg">Không có Lệnh Xả nào</div>
			</div>
		`);
		return;
	}

	const statusLabel = {
		Submitted: "Chờ thực hiện",
		"In Progress": "Đang thực hiện",
		Completed: "Đã hoàn thành",
		Draft: "Nháp",
		Cancelled: "Đã hủy",
	};

	const statusClass = {
		Submitted: "sf-status--pending",
		"In Progress": "sf-status--active",
		Completed: "sf-status--done",
		Draft: "sf-status--draft",
		Cancelled: "sf-status--cancelled",
	};

	let html = "";
	for (const cp of plans) {
		const label = statusLabel[cp.status] || cp.status;
		const cls = statusClass[cp.status] || "";
		html += `
			<div class="sf-card sf-card--clickable" data-cp="${cp.name}">
				<div class="sf-card__header">
					<span class="sf-card__title">${cp.name}</span>
					<span class="sf-status ${cls}">${label}</span>
				</div>
				<div class="sf-card__body">
					<div>${cp.input_batch || ""} | ${cp.steel_type || ""} ${cp.thickness_mm || ""}mm | ${cp.input_width_mm || ""}×${cp.input_length_m || ""}m</div>
					<div class="sf-card__meta">${cp.output_count || 0} đầu ra | ${flt(cp.input_weight_kg, 0)} kg</div>
				</div>
			</div>
		`;
	}
	$list.html(html);

	// Bind click
	$list.find(".sf-card--clickable").on("click", function () {
		const name = $(this).data("cp");
		location.hash = "#cutting-plan/" + encodeURIComponent(name);
	});
};

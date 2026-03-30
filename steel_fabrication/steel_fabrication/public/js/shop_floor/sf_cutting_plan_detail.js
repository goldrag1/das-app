// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast(), this.startTimer(), this.stopTimer()
window.SF = window.SF || {};

/**
 * Cutting Plan detail screen — view input, scan coil, start cutting, view outputs.
 */
SF.showCuttingPlanDetail = function (cpName) {
	const app = this;
	app.$screen.html(`
		<div class="sf-header">
			<button class="sf-back-btn" onclick="location.hash='#cutting-plans'">&larr;</button>
			<div class="sf-title">Lệnh Xả</div>
		</div>
		<div id="sf-cp-detail">
			<div class="sf-skeleton sf-skeleton--detail"></div>
		</div>
	`);

	sfCall({
		method: SF_API + "get_cutting_plan_detail",
		args: { name: cpName },
		freeze: false,
	})
		.then((r) => {
			const cp = r.message;
			SF._renderCPDetail.call(app, cp);
		})
		.catch(() => {
			app.$screen.find("#sf-cp-detail").html(`
				<div class="sf-error-state">
					<div class="sf-error-state__msg">Lỗi tải Lệnh Xả</div>
					<button class="sf-btn sf-btn--primary" onclick="location.hash='#cutting-plans'">
						Quay lại
					</button>
				</div>
			`);
		});
};

SF._renderCPDetail = function (cp) {
	const app = this;
	const $detail = app.$screen.find("#sf-cp-detail");

	const statusLabel = {
		Submitted: "Chờ thực hiện",
		"In Progress": "Đang thực hiện",
		Completed: "Đã hoàn thành",
	};

	// Input info
	let html = `
		<div class="sf-cp-status">${statusLabel[cp.status] || cp.status}</div>
		<div class="sf-section">
			<div class="sf-section__title">ĐẦU VÀO</div>
			<div class="sf-info-grid">
				<div class="sf-info-item">
					<div class="sf-info-label">Mã truy xuất</div>
					<div class="sf-info-value sf-info-value--large">${cp.input_batch}</div>
				</div>
				<div class="sf-info-item">
					<div class="sf-info-label">Loại thép</div>
					<div class="sf-info-value">${cp.steel_type || ""} ${cp.thickness_mm || ""}mm</div>
				</div>
				<div class="sf-info-item">
					<div class="sf-info-label">Kích thước</div>
					<div class="sf-info-value">${cp.input_width_mm || ""}mm × ${cp.input_length_m || ""}m</div>
				</div>
				<div class="sf-info-item">
					<div class="sf-info-label">Trọng lượng</div>
					<div class="sf-info-value">${flt(cp.input_weight_kg, 0)} kg</div>
				</div>
			</div>
		</div>
	`;

	// Output plan
	html += `<div class="sf-section"><div class="sf-section__title">KẾ HOẠCH ĐẦU RA</div>`;
	for (const item of cp.items || []) {
		const w = flt(item.actual_weight_kg || item.weight_kg, 1);
		html += `
			<div class="sf-output-row">
				<span class="sf-output-type sf-output-type--${(item.output_type || "").replace(/\s+/g, "-").toLowerCase()}">${item.output_type}</span>
				<span class="sf-output-desc">
					${item.item_name || item.item_code || ""}
					${item.width_mm ? item.width_mm + "mm" : ""}
					${item.length_m ? "× " + item.length_m + "m" : ""}
					${item.qty > 1 ? " × " + item.qty : ""}
				</span>
				<span class="sf-output-weight">${w} kg</span>
			</div>
		`;
	}
	html += `
		<div class="sf-totals-row">
			<span>Tổng: ${flt(cp.total_output_weight_kg, 1)} kg</span>
			<span>Hao: ${flt(cp.waste_pct, 2)}%</span>
		</div>
	</div>`;

	// Action buttons based on status
	if (cp.status === "Submitted") {
		html += `
			<div class="sf-actions">
				<button class="sf-btn sf-btn--primary sf-btn--large" id="sf-cp-start">
					BẮT ĐẦU XẢ
				</button>
			</div>
		`;
	} else if (cp.status === "In Progress") {
		html += `
			<div class="sf-actions">
				<button class="sf-btn sf-btn--success sf-btn--large" id="sf-cp-complete">
					HOÀN THÀNH LỆNH XẢ
				</button>
			</div>
		`;
	} else if (cp.status === "Completed") {
		html += SF._renderCompletedActions(cp);
	}

	$detail.html(html);

	// Bind actions
	$detail.find("#sf-cp-start").on("click", function () {
		SF._startCP.call(app, cp.name);
	});

	$detail.find("#sf-cp-complete").on("click", function () {
		SF.showCuttingPlanComplete.call(app, cp);
	});

	// Bind chain navigation
	$detail.find(".sf-chain-btn").on("click", function () {
		const action = $(this).data("action");
		const name = $(this).data("name");
		if (action === "open") {
			location.hash = "#cutting-plan/" + encodeURIComponent(name);
		} else if (action === "create-next") {
			const batch = $(this).data("batch");
			SF._createNextCP.call(app, cp.name, batch);
		}
	});
};

SF._renderCompletedActions = function (cp) {
	let html = '<div class="sf-section"><div class="sf-section__title">ĐÃ HOÀN THÀNH</div>';

	for (const item of cp.items || []) {
		if (item.output_type === "Hao hụt" || !item.output_batch) continue;

		// Check if there's a child CP for this batch
		html += `
			<div class="sf-output-completed-row">
				<div>${item.output_type}: ${item.output_batch}</div>
				<div>${item.width_mm || ""}mm × ${item.length_m || ""}m | ${flt(item.weight_kg, 1)} kg</div>
				<button class="sf-btn sf-btn--small sf-chain-btn" data-action="create-next" data-batch="${item.output_batch}">
					Tạo Lệnh Xả tiếp
				</button>
			</div>
		`;
	}

	html += "</div>";
	return html;
};

SF._startCP = function (cpName) {
	const app = this;
	sfCall({
		method: SF_API + "start_cutting_plan",
		args: { name: cpName },
		freeze: true,
		freeze_message: "Đang bắt đầu...",
	})
		.then(() => {
			app.toast("Đã bắt đầu Lệnh Xả");
			// Reload to show In Progress state
			SF.showCuttingPlanDetail.call(app, cpName);
		})
		.catch((err) => {
			app.toast(err.message || "Lỗi khi bắt đầu", "error");
		});
};

SF._createNextCP = function (parentCp, outputBatch) {
	const app = this;
	sfCall({
		method: SF_API + "create_next_cutting_plan",
		args: { parent_cp: parentCp, output_batch: outputBatch },
		freeze: true,
		freeze_message: "Đang tạo Lệnh Xả...",
	})
		.then((r) => {
			const newName = r.message.name;
			app.toast("Đã tạo " + newName);
			location.hash = "#cutting-plan/" + encodeURIComponent(newName);
		})
		.catch((err) => {
			app.toast(err.message || "Lỗi khi tạo Lệnh Xả", "error");
		});
};

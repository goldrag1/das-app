// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast()
window.SF = window.SF || {};

/**
 * Create new Cutting Plan from Shop Floor.
 * Flow: scan/search batch → view coil info → add output lines → save + submit.
 */
SF.showCuttingPlanCreate = function () {
	const app = this;
	app._cpCreate = { batch: null, items: [] };

	app.$screen.html(`
		<div class="sf-header">
			<button class="sf-back-btn" onclick="location.hash='#cutting-plans'">&larr;</button>
			<div class="sf-title">TẠO LỆNH XẢ MỚI</div>
		</div>
		<div id="sf-cp-create">
			<div class="sf-section">
				<div class="sf-section__title">QUÉT / TÌM MÃ TRUY XUẤT ĐẦU VÀO</div>
				<div class="sf-scan-row">
					<input type="text" class="sf-input sf-input--large" id="sf-cp-batch-input"
						placeholder="Quét barcode hoặc nhập mã truy xuất..." autofocus>
				</div>
				<div id="sf-cp-batch-results"></div>
			</div>
			<div id="sf-cp-input-info" style="display:none"></div>
			<div id="sf-cp-output-section" style="display:none"></div>
		</div>
	`);

	// Setup autocomplete on batch input
	const $input = app.$screen.find("#sf-cp-batch-input")[0];
	sfAutocomplete(
		$input,
		SF_API + "search_batch_for_cp",
		function (selected) {
			SF._selectBatchForCP.call(app, selected);
		},
		function (item) {
			return `<div><b>${item.batch_no}</b> — ${item.item_name || item.item_code}</div>
				<div class="sf-ac-sub">${item.steel_type || ""} ${item.thickness_mm || ""}mm | ${item.width_mm || ""}mm × ${item.length_m || ""}m | ${flt(item.remaining_kg, 0)} kg</div>`;
		},
	);

	// Also handle Enter key for direct batch name
	app.$screen.find("#sf-cp-batch-input").on("keydown", function (e) {
		if (e.key === "Enter") {
			const val = $(this).val().trim();
			if (val) {
				SF._lookupBatchDirect.call(app, val);
			}
		}
	});
};

SF._lookupBatchDirect = function (batchName) {
	const app = this;
	sfCall({
		method: SF_API + "search_batch_for_cp",
		args: { query: batchName, limit: 1 },
		freeze: false,
	}).then((r) => {
		const results = r.message || [];
		const exact = results.find((b) => b.batch_no === batchName);
		if (exact) {
			SF._selectBatchForCP.call(app, exact);
		} else if (results.length) {
			SF._selectBatchForCP.call(app, results[0]);
		} else {
			app.toast("Không tìm thấy mã truy xuất", "error");
		}
	});
};

SF._selectBatchForCP = function (batch) {
	const app = this;
	app._cpCreate.batch = batch;

	// Show input info
	const $info = app.$screen.find("#sf-cp-input-info");
	$info
		.html(
			`
		<div class="sf-section">
			<div class="sf-section__title">ĐẦU VÀO</div>
			<div class="sf-info-grid">
				<div class="sf-info-item">
					<div class="sf-info-label">Mã truy xuất</div>
					<div class="sf-info-value sf-info-value--large">${batch.batch_no}</div>
				</div>
				<div class="sf-info-item">
					<div class="sf-info-label">Loại thép</div>
					<div class="sf-info-value">${batch.steel_type || "—"} ${batch.thickness_mm ? batch.thickness_mm + "mm" : ""}</div>
				</div>
				<div class="sf-info-item">
					<div class="sf-info-label">Kích thước</div>
					<div class="sf-info-value">${batch.width_mm || "—"}mm × ${batch.length_m || "—"}m</div>
				</div>
				<div class="sf-info-item">
					<div class="sf-info-label">Trọng lượng tồn</div>
					<div class="sf-info-value">${flt(batch.remaining_kg, 0)} kg</div>
				</div>
			</div>
			<button class="sf-btn sf-btn--small sf-btn--secondary" id="sf-cp-change-batch">Đổi cuộn</button>
		</div>
	`,
		)
		.show();

	// Hide scan input
	app.$screen.find("#sf-cp-batch-input").closest(".sf-section").hide();

	// Bind change batch
	$info.find("#sf-cp-change-batch").on("click", function () {
		$info.hide();
		app.$screen.find("#sf-cp-batch-input").closest(".sf-section").show();
		app.$screen.find("#sf-cp-batch-input").val("").focus();
		app.$screen.find("#sf-cp-output-section").hide();
		app._cpCreate = { batch: null, items: [] };
	});

	// Show output section
	SF._renderOutputSection.call(app);
};

SF._renderOutputSection = function () {
	const app = this;
	const batch = app._cpCreate.batch;
	const $section = app.$screen.find("#sf-cp-output-section");

	$section
		.html(
			`
		<div class="sf-section">
			<div class="sf-section__title">ĐẦU RA</div>
			<div id="sf-cp-output-list"></div>
			<button class="sf-btn sf-btn--secondary" id="sf-cp-add-output">
				+ Thêm dòng đầu ra
			</button>
		</div>
		<div class="sf-cp-balance" id="sf-cp-create-balance">
			<div class="sf-cp-balance-row">
				<span>Input:</span><span>${flt(batch.remaining_kg, 1)} kg</span>
			</div>
			<div class="sf-cp-balance-row">
				<span>Output:</span><span id="sf-cp-new-total">0 kg</span>
			</div>
			<div class="sf-cp-balance-row sf-cp-balance-row--total">
				<span>Còn lại:</span><span id="sf-cp-new-remain">${flt(batch.remaining_kg, 1)} kg</span>
			</div>
		</div>
		<div class="sf-actions">
			<button class="sf-btn sf-btn--secondary" onclick="location.hash='#cutting-plans'">HỦY</button>
			<button class="sf-btn sf-btn--primary sf-btn--large" id="sf-cp-save-submit">
				TẠO & DUYỆT LỆNH XẢ
			</button>
		</div>
	`,
		)
		.show();

	// Add first output line
	SF._addOutputLine.call(app);

	// Bind add output
	$section.find("#sf-cp-add-output").on("click", function () {
		SF._addOutputLine.call(app);
	});

	// Bind save+submit
	$section.find("#sf-cp-save-submit").on("click", function () {
		SF._submitNewCP.call(app);
	});
};

SF._addOutputLine = function () {
	const app = this;
	const batch = app._cpCreate.batch;
	const idx = app._cpCreate.items.length + 1;

	const outputTypes = ["TP", "BTP", "NVL dư", "Phế tấm", "Phế vụn", "Hao hụt"];

	const $list = app.$screen.find("#sf-cp-output-list");
	const $row = $(`
		<div class="sf-cp-output-card sf-cp-new-output" data-idx="${idx}">
			<div class="sf-cp-output-header">
				<select class="sf-input sf-cp-out-field" data-field="output_type">
					${outputTypes.map((t) => '<option value="' + t + '">' + t + "</option>").join("")}
				</select>
				<button class="sf-btn sf-btn--small sf-btn--danger sf-cp-remove-output">✕</button>
			</div>
			<div class="sf-cp-output-fields">
				<label>Item
					<div class="sf-ac-wrapper">
						<input type="text" class="sf-input sf-cp-item-search" placeholder="Tìm item...">
						<input type="hidden" class="sf-cp-out-field" data-field="item_code">
					</div>
				</label>
				<label>Rộng (mm)
					<input type="number" class="sf-input sf-cp-out-field" data-field="width_mm" value="${batch.width_mm || ""}" step="1">
				</label>
				<label>Dài (m)
					<input type="number" class="sf-input sf-cp-out-field" data-field="length_m" step="0.1">
				</label>
				<label>SL
					<input type="number" class="sf-input sf-cp-out-field" data-field="qty" value="1" min="1" step="1">
				</label>
				<label>TL thực (kg)
					<input type="number" class="sf-input sf-cp-out-field" data-field="actual_weight_kg" step="0.1">
				</label>
			</div>
		</div>
	`);

	$list.append($row);
	app._cpCreate.items.push({ idx: idx });

	// Setup item autocomplete
	const $itemInput = $row.find(".sf-cp-item-search")[0];
	sfAutocomplete(
		$itemInput,
		SF_API + "search_items",
		function (selected) {
			$row.find('[data-field="item_code"]').val(selected.name);
			$($itemInput).val(selected.item_name || selected.name);
		},
		function (item) {
			return `<b>${item.name}</b> — ${item.item_name || ""}`;
		},
	);

	// Bind remove
	$row.find(".sf-cp-remove-output").on("click", function () {
		$row.remove();
		SF._recalcCreateBalance.call(app);
	});

	// Bind field changes for balance recalc
	$row.find(".sf-cp-out-field").on("input change", function () {
		SF._recalcCreateBalance.call(app);
	});
};

SF._recalcCreateBalance = function () {
	const app = this;
	const batch = app._cpCreate.batch;
	if (!batch) return;

	const density = flt(batch.density) || 7.85; // default steel density
	const thickness = flt(batch.thickness_mm);
	const inputKg = flt(batch.remaining_kg);
	let totalOutput = 0;

	app.$screen.find(".sf-cp-new-output").each(function () {
		const $card = $(this);
		const actualW = flt($card.find('[data-field="actual_weight_kg"]').val());

		if (actualW > 0) {
			totalOutput += actualW;
		} else {
			const w = flt($card.find('[data-field="width_mm"]').val());
			const l = flt($card.find('[data-field="length_m"]').val());
			const q = Math.max(flt($card.find('[data-field="qty"]').val()), 1);
			if (w > 0 && l > 0 && thickness > 0) {
				totalOutput += (w / 1000) * l * thickness * density * q;
			}
		}
	});

	const remain = inputKg - totalOutput;
	app.$screen.find("#sf-cp-new-total").text(flt(totalOutput, 1) + " kg");
	const $remain = app.$screen.find("#sf-cp-new-remain");
	$remain.text(flt(remain, 1) + " kg");
	$remain.toggleClass("sf-cp-balance--warning", remain < -0.5);
};

SF._submitNewCP = function () {
	const app = this;
	const batch = app._cpCreate.batch;
	if (!batch) {
		app.toast("Chọn cuộn đầu vào trước", "error");
		return;
	}

	// Collect output items
	const items = [];
	let hasError = false;

	app.$screen.find(".sf-cp-new-output").each(function () {
		const $card = $(this);
		const row = {};

		$card.find(".sf-cp-out-field").each(function () {
			const field = $(this).data("field");
			const val = $(this).val();
			if (val !== "" && val !== undefined) {
				row[field] = val;
			}
		});

		if (!row.output_type) {
			hasError = true;
			app.toast("Mỗi dòng phải có loại đầu ra", "error");
			return false;
		}

		// item_code required for non-waste types
		if (!row.item_code && row.output_type !== "Hao hụt" && row.output_type !== "Phế vụn") {
			hasError = true;
			app.toast("Chọn Item cho dòng " + row.output_type, "error");
			return false;
		}

		row.target_warehouse = batch.warehouse;
		items.push(row);
	});

	if (hasError || !items.length) {
		if (!items.length) app.toast("Thêm ít nhất 1 dòng đầu ra", "error");
		return;
	}

	sfCall({
		method: SF_API + "create_cutting_plan",
		args: {
			input_batch: batch.batch_no,
			input_warehouse: batch.warehouse,
			company:
				frappe.boot.sysdefaults.company || frappe.defaults.get_user_default("Company"),
			items: JSON.stringify(items),
		},
		freeze: true,
		freeze_message: "Đang tạo Lệnh Xả...",
	})
		.then((r) => {
			const result = r.message;
			app.toast("Đã tạo " + result.name);
			location.hash = "#cutting-plan/" + encodeURIComponent(result.name);
		})
		.catch((err) => {
			app.toast(err.message || "Lỗi khi tạo Lệnh Xả", "error");
		});
};

// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast()
window.SF = window.SF || {};

/**
 * Cutting Plan completion screen — confirm outputs, adjust, complete.
 * Called from CP detail when worker taps "HOÀN THÀNH LỆNH XẢ".
 */
SF.showCuttingPlanComplete = function (cp) {
	const app = this;
	const $detail = app.$screen.find("#sf-cp-detail");

	// Store current cp data for later
	app._currentCP = cp;

	let html = `
		<div class="sf-section">
			<div class="sf-section__title">XÁC NHẬN KẾT QUẢ CẮT</div>
			<div class="sf-cp-input-summary">
				${cp.input_batch} | ${cp.steel_type || ""} ${cp.thickness_mm || ""}mm | ${flt(cp.input_weight_kg, 0)} kg
			</div>
		</div>
		<div id="sf-cp-outputs">
	`;

	for (const item of cp.items || []) {
		const w = flt(item.actual_weight_kg || item.weight_kg, 1);
		const isHaoHut = item.output_type === "Hao hụt";
		html += `
			<div class="sf-cp-output-card" data-idx="${item.idx}">
				<div class="sf-cp-output-header">
					<span class="sf-output-type sf-output-type--${(item.output_type || "").replace(/\s+/g, "-").toLowerCase()}">${item.output_type}</span>
					<span>${item.item_name || item.item_code || ""}</span>
				</div>
				<div class="sf-cp-output-fields">
					${
						!isHaoHut
							? `
					<label>Rộng (mm)
						<input type="number" class="sf-input sf-cp-field" data-field="width_mm" value="${item.width_mm || ""}" step="1">
					</label>
					<label>Dài (m)
						<input type="number" class="sf-input sf-cp-field" data-field="length_m" value="${item.length_m || ""}" step="0.1">
					</label>
					<label>SL
						<input type="number" class="sf-input sf-cp-field" data-field="qty" value="${item.qty || 1}" min="1" step="1">
					</label>
					`
							: ""
					}
					<label>TL thực (kg)
						<input type="number" class="sf-input sf-cp-field" data-field="actual_weight_kg" value="${item.actual_weight_kg || ""}" step="0.1" placeholder="${w}">
					</label>
				</div>
				<div class="sf-cp-output-weight">
					<span class="sf-cp-weight-label">TL lý thuyết:</span>
					<span class="sf-cp-weight-value">${w} kg</span>
				</div>
			</div>
		`;
	}

	html += `
		</div>
		<div class="sf-cp-balance" id="sf-cp-balance">
			<div class="sf-cp-balance-row">
				<span>Input:</span><span id="sf-cp-bal-input">${flt(cp.input_weight_kg, 1)} kg</span>
			</div>
			<div class="sf-cp-balance-row">
				<span>Output:</span><span id="sf-cp-bal-output">${flt(cp.total_output_weight_kg, 1)} kg</span>
			</div>
			<div class="sf-cp-balance-row">
				<span>Hao hụt:</span><span id="sf-cp-bal-waste">${flt(cp.waste_weight_kg, 1)} kg (${flt(cp.waste_pct, 2)}%)</span>
			</div>
			<div class="sf-cp-balance-row sf-cp-balance-row--total">
				<span>Chênh lệch:</span><span id="sf-cp-bal-diff">${flt(cp.weight_balance_kg, 1)} kg</span>
			</div>
		</div>
		<div class="sf-actions">
			<button class="sf-btn sf-btn--secondary" id="sf-cp-cancel-complete"
				onclick="SF.showCuttingPlanDetail.call(window._sfApp, '${cp.name}')">
				QUAY LẠI
			</button>
			<button class="sf-btn sf-btn--success sf-btn--large" id="sf-cp-confirm-complete">
				HOÀN THÀNH
			</button>
		</div>
	`;

	$detail.html(html);

	// Store app ref for inline onclick
	window._sfApp = app;

	// Bind field changes for real-time weight recalculation
	$detail.find(".sf-cp-field").on("input", function () {
		SF._recalculateCPBalance.call(app, cp);
	});

	// Bind complete button
	$detail.find("#sf-cp-confirm-complete").on("click", function () {
		SF._confirmComplete.call(app, cp);
	});
};

SF._recalculateCPBalance = function (cp) {
	const density = flt(cp.barem_density);
	const thickness = flt(cp.thickness_mm);
	const inputWeight = flt(cp.input_weight_kg);

	let totalOutput = 0;
	let totalWaste = 0;

	this.$screen.find(".sf-cp-output-card").each(function () {
		const $card = $(this);
		const idx = $card.data("idx");
		const item = (cp.items || []).find((i) => i.idx === idx);
		if (!item) return;

		const actualW = flt($card.find('[data-field="actual_weight_kg"]').val());
		let w;

		if (actualW > 0) {
			w = actualW;
		} else if (item.output_type === "Hao hụt" || item.output_type === "Phế vụn") {
			w = flt(item.weight_kg);
		} else {
			const widthMm = flt($card.find('[data-field="width_mm"]').val());
			const lengthM = flt($card.find('[data-field="length_m"]').val());
			const qty = Math.max(flt($card.find('[data-field="qty"]').val()), 1);
			w = (widthMm / 1000) * lengthM * thickness * density * qty;
		}

		if (item.output_type === "Hao hụt") {
			totalWaste += w;
		} else {
			totalOutput += w;
		}
	});

	const diff = inputWeight - totalOutput - totalWaste;
	const wastePct = inputWeight > 0 ? (totalWaste / inputWeight) * 100 : 0;

	this.$screen.find("#sf-cp-bal-output").text(flt(totalOutput, 1) + " kg");
	this.$screen
		.find("#sf-cp-bal-waste")
		.text(flt(totalWaste, 1) + " kg (" + flt(wastePct, 2) + "%)");

	const $diff = this.$screen.find("#sf-cp-bal-diff");
	$diff.text(flt(diff, 1) + " kg");
	$diff.toggleClass("sf-cp-balance--warning", Math.abs(diff) > 0.5);
};

SF._confirmComplete = function (cp) {
	const app = this;

	// Collect updated items
	const items = [];
	app.$screen.find(".sf-cp-output-card").each(function () {
		const $card = $(this);
		const idx = $card.data("idx");
		const update = { idx: idx };

		$card.find(".sf-cp-field").each(function () {
			const field = $(this).data("field");
			const val = $(this).val();
			if (val !== "" && val !== undefined) {
				update[field] = parseFloat(val) || 0;
			}
		});

		items.push(update);
	});

	sfCall({
		method: SF_API + "complete_cutting_plan",
		args: {
			name: cp.name,
			items: JSON.stringify(items),
		},
		freeze: true,
		freeze_message: "Đang hoàn thành Lệnh Xả...",
	})
		.then((r) => {
			const result = r.message;
			app.toast("Lệnh Xả hoàn thành!");
			SF._showCPCompletionResult.call(app, cp, result);
		})
		.catch((err) => {
			app.toast(err.message || "Lỗi khi hoàn thành", "error");
		});
};

SF._showCPCompletionResult = function (cp, result) {
	const app = this;
	const $detail = app.$screen.find("#sf-cp-detail");

	let html = `
		<div class="sf-cp-success">
			<div class="sf-cp-success__icon">✅</div>
			<div class="sf-cp-success__title">Lệnh Xả ${cp.name} hoàn thành!</div>
		</div>
		<div class="sf-section">
			<div class="sf-section__title">ĐÃ TẠO</div>
	`;

	for (const b of result.output_batches || []) {
		html += `
			<div class="sf-output-completed-row">
				<span>${b.output_type}: ${b.output_batch}</span>
				<label class="sf-checkbox">
					<input type="checkbox" class="sf-print-check" data-batch="${b.output_batch}"
						${b.output_type !== "Phế vụn" ? "checked" : ""}>
					In tem
				</label>
			</div>
		`;
	}

	html += `
		</div>
		<div class="sf-actions">
			<button class="sf-btn sf-btn--primary" id="sf-cp-print-labels">
				IN TEM ĐÃ CHỌN
			</button>
			<button class="sf-btn sf-btn--secondary" onclick="location.hash='#cutting-plans'">
				VỀ DANH SÁCH
			</button>
		</div>
	`;

	$detail.html(html);

	$detail.find("#sf-cp-print-labels").on("click", function () {
		const batches = [];
		$detail.find(".sf-print-check:checked").each(function () {
			batches.push($(this).data("batch"));
		});
		if (batches.length) {
			// Reuse existing print label infrastructure
			app.toast("In " + batches.length + " nhãn...");
			// TODO: integrate with sf_print_label.js batch printing
		} else {
			app.toast("Chọn ít nhất 1 nhãn để in", "error");
		}
	});
};

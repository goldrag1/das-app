// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast, this.startTimer, this.stopTimer
window.SF = window.SF || {};

SF.showJobCardDetail = function (jobCard) {
	this._jcdData = null;
	this._jcdOutputSerials = [];
	this.$screen.html(`
		<button class="sf-back" onclick="location.hash='#work-orders'">\u2190 Quay lại</button>
		<div class="sf-skeleton sf-skeleton--card"></div>
		<div class="sf-skeleton sf-skeleton--card" style="height:300px;"></div>
	`);

	sfCall({
		method: SF_API + "get_job_card_detail",
		args: { job_card: jobCard },
		freeze: false,
	})
		.then((r) => {
			const d = r.message;
			this._jcdData = d;
			this._jcdOutputSerials = d.output_serials || [];
			SF.renderJobCardDetail.call(this, d);
		})
		.catch((err) => {
			console.error("SF JC Detail Error:", err);
			this.$screen.html(`
			<button class="sf-back" onclick="location.hash='#work-orders'">\u2190 Quay lại</button>
			<div class="sf-error-state">
				<div class="sf-error-state__msg">Lỗi kết nối máy chủ</div>
				<button class="sf-btn sf-btn--primary" style="max-width:200px;margin:0 auto;"
					onclick="location.hash='#job-card/${encodeURIComponent(jobCard)}'">Thử lại</button>
			</div>
		`);
		});
};

SF._renderWeightBar = function (remaining, original) {
	const total = original || 1;
	const pct = Math.min(100, Math.round((remaining / total) * 100));
	const filled = Math.round(pct / 20); // 0-5 blocks
	const blocks = Array.from({ length: 5 }, (_, i) =>
		i < filled
			? '<span class="sf-weight-block sf-weight-block--filled"></span>'
			: '<span class="sf-weight-block"></span>',
	).join("");
	return `<span class="sf-weight-bar">${blocks} ${pct}%</span>`;
};

SF._renderInputMaterialCard = function (material, index, isCompleted) {
	const weightBar = material.original_weight
		? SF._renderWeightBar.call(
				this,
				material.remaining_weight || 0,
				material.original_weight || 1,
			)
		: "";
	const weightLine = material.original_weight
		? `<div class="sf-nvl-weight">TL: ${material.remaining_weight} kg ${weightBar}</div>`
		: "";

	const materialId = material.batch_no;
	const idLabel = material.batch_no ? "Lô: " : "";

	return `
		<div class="sf-nvl-card" data-id="${frappe.utils.escape_html(materialId)}">
			<div class="sf-nvl-card__body">
				<div class="sf-nvl-card__index">${index + 1}</div>
				<div class="sf-nvl-card__info">
					<div class="sf-nvl-serial">${idLabel}${frappe.utils.escape_html(materialId)}</div>
					<div class="sf-nvl-item">${frappe.utils.escape_html(material.item_name || material.item_code)}</div>
					${weightLine}
				</div>
				${!isCompleted ? `<button class="sf-nvl-remove-btn" data-id="${frappe.utils.escape_html(materialId)}" title="Bỏ">&times; Bỏ</button>` : ""}
			</div>
		</div>
	`;
};

SF.renderJobCardDetail = function (d) {
	const isOpen = d.status === "Open";
	const isWIP = d.status === "Work In Progress";
	const isCompleted = d.status === "Completed";

	// Determine production mode
	this._productionMode = d.has_bom ? "bom" : "flexible";

	// Status badge
	let statusLabel, statusClass;
	if (isCompleted) {
		statusLabel = "XONG";
		statusClass = "sf-status--done";
	} else if (isWIP) {
		statusLabel = "ĐANG LÀM";
		statusClass = "sf-status--wip";
	} else {
		statusLabel = "CHỜ";
		statusClass = "sf-status--waiting";
	}

	// ── MODE SELECTOR ──
	const availableBoms = d.available_boms || [];
	const bomChecked = this._productionMode === "bom" ? "checked" : "";
	const flexChecked = this._productionMode === "flexible" ? "checked" : "";
	const bomActiveClass = this._productionMode === "bom" ? "sf-mode-option--active" : "";
	const flexActiveClass = this._productionMode === "flexible" ? "sf-mode-option--active" : "";
	const bomSelectorDisplay = this._productionMode === "bom" ? "" : "display:none;";

	let bomOptionsHTML = '<option value="">-- Ch\u1ECDn \u0111\u1ECBnh m\u1EE9c --</option>';
	availableBoms.forEach((bom) => {
		const selected = bom.name === d.bom_no ? "selected" : "";
		const defaultTag = bom.is_default ? " (m\u1EB7c \u0111\u1ECBnh)" : "";
		bomOptionsHTML += `<option value="${frappe.utils.escape_html(bom.name)}" ${selected}>${frappe.utils.escape_html(bom.name)}${defaultTag} - ${frappe.utils.escape_html(bom.item_name || bom.item)}</option>`;
	});

	const modeSelectorHTML = isCompleted
		? ""
		: `
		<div class="sf-mode-selector">
			<div class="sf-mode-label">Ch\u1EBF \u0111\u1ED9 s\u1EA3n xu\u1EA5t:</div>
			<div class="sf-mode-options">
				<label class="sf-mode-option ${bomActiveClass}">
					<input type="radio" name="sf-mode" value="bom" ${bomChecked} style="display:none;">
					<span>\uD83D\uDCD0 Theo BOM</span>
				</label>
				<label class="sf-mode-option ${flexActiveClass}">
					<input type="radio" name="sf-mode" value="flexible" ${flexChecked} style="display:none;">
					<span>\uD83D\uDD27 Linh ho\u1EA1t</span>
				</label>
			</div>
			<div class="sf-bom-selector" id="sf-bom-selector" style="${bomSelectorDisplay}">
				<label>Ch\u1ECDn BOM:</label>
				<select id="sf-bom-select">
					${bomOptionsHTML}
				</select>
			</div>
		</div>
	`;

	// ── INPUT PANEL (NVL) ──
	const materials = d.input_materials || [];
	let inputBodyHTML = "";

	if (!isCompleted) {
		inputBodyHTML += `
			<div class="sf-nvl-scan-label">Quét hoặc nhập lô/seri NVL:</div>
			<div class="sf-scan-row sf-nvl-scan-row">
				<input type="text" class="sf-input" id="sf-nvl-serial-input"
					placeholder="Quét hoặc nhập lô/seri NVL..." inputmode="text">
				<button class="sf-scan-btn" id="sf-nvl-scan-btn">QUÉT</button>
			</div>
		`;
	}

	if (materials.length > 0) {
		inputBodyHTML += `<div class="sf-nvl-list-label">NVL đã chọn:</div>`;
		inputBodyHTML += `<div class="sf-nvl-list" id="sf-nvl-list">`;
		materials.forEach((mat, i) => {
			inputBodyHTML += SF._renderInputMaterialCard.call(this, mat, i, isCompleted);
		});
		inputBodyHTML += `</div>`;
	} else if (isCompleted) {
		inputBodyHTML += `<div class="sf-nvl-list-label" style="color:var(--sf-text-muted);">Không có NVL nào</div>`;
	}

	if (!isCompleted) {
		inputBodyHTML += `
			<button class="sf-btn sf-btn--outline sf-btn--sm" id="sf-add-nvl-btn" style="margin-top:12px;">
				+ Thêm NVL
			</button>
		`;
	}

	const inputPanelHTML = `
		<div class="sf-detail-panel">
			<div class="sf-detail-panel__title">ĐẦU VÀO (NVL)</div>
			<div class="sf-detail-panel__body">
				${inputBodyHTML}
			</div>
		</div>
	`;

	// ── OUTPUT PANEL (Thành phẩm) ──
	const bomOutputs = d.bom_outputs || [];
	const outputSerials = this._jcdOutputSerials || [];

	const bomOutputBodyHTML = SF._buildBomOutputHTML.call(
		this,
		bomOutputs,
		outputSerials,
		d,
		isCompleted,
	);
	const flexOutputBodyHTML = SF._buildFlexibleOutputHTML.call(
		this,
		outputSerials,
		d,
		isCompleted,
	);

	const bomDisplay = this._productionMode === "bom" ? "" : "display:none;";
	const flexDisplay = this._productionMode === "flexible" ? "" : "display:none;";

	// Feature 2: BTP label for intermediate operations
	const isLastOperation = !d.next_operations || d.next_operations.length === 0;
	const outputLabel = isLastOperation
		? "\u0110\u1EA6U RA (Th\u00E0nh ph\u1EA9m)"
		: "\u0110\u1EA6U RA (B\u00E1n th\u00E0nh ph\u1EA9m)";
	const outputItemLabel = isLastOperation
		? d.item_name
		: `BTP sau ${d.operation || "c\u00F4ng \u0111o\u1EA1n"}`;

	const outputPanelHTML = `
		<div class="sf-detail-panel">
			<div class="sf-detail-panel__title">${outputLabel}</div>
			<div class="sf-detail-panel__body">
				<div id="sf-output-bom" style="${bomDisplay}">
					${bomOutputBodyHTML}
				</div>
				<div id="sf-output-flexible" style="${flexDisplay}">
					${flexOutputBodyHTML}
				</div>
			</div>
		</div>
	`;

	// Timer section
	const timerHTML = `
		<div class="sf-timer-section">
			<div class="sf-timer-row">
				<span class="sf-timer-icon">⏱</span>
				<span class="sf-timer-label">Thời gian:</span>
				<span class="sf-timer-value" id="sf-timer-display">${d.active_time_log ? "00:00:00" : "--:--:--"}</span>
			</div>
			<div class="sf-worker-row">
				<span class="sf-worker-icon">👷</span>
				<span class="sf-worker-label">Nhân công:</span>
				<input type="text" class="sf-input sf-input--inline" id="sf-employee-input"
					placeholder="Nhập tên nhân công..."
					value="${frappe.utils.escape_html(d.employee_name || "")}"
					${isCompleted ? "disabled" : ""}>
			</div>
		</div>
	`;

	// Action buttons
	let actionsHTML = "";
	if (!isCompleted) {
		actionsHTML = '<div class="sf-actions-grid">';

		if (isOpen) {
			actionsHTML += `
				<button class="sf-btn sf-btn--success sf-btn--action" id="sf-start-btn">
					▶ BẮT ĐẦU
				</button>
			`;
		} else if (isWIP) {
			actionsHTML += `
				<button class="sf-btn sf-btn--success sf-btn--action sf-btn--disabled" id="sf-start-btn" disabled>
					▶ ĐANG CHẠY
				</button>
			`;
		}

		actionsHTML += `
			<button class="sf-btn sf-btn--primary sf-btn--action" id="sf-save-btn">
				💾 LƯU
			</button>
			<button class="sf-btn sf-btn--outline sf-btn--action" id="sf-print-btn">
				🏷 IN BARCODE TP
			</button>
		</div>
		<button class="sf-btn sf-btn--complete" id="sf-complete-btn">
			✅ HOÀN THÀNH CÔNG ĐOẠN
		</button>
		`;
	}

	// Transfer section (shown after completion with output serials)
	let transferHTML = "";
	if (isCompleted && outputSerials.length > 0) {
		const nextOps = d.next_operations || [];
		if (nextOps.length > 0) {
			let optionsHTML = nextOps
				.map(
					(op) =>
						`<option value="${frappe.utils.escape_html(op.name)}">${frappe.utils.escape_html(op.operation || "---")} - ${frappe.utils.escape_html(op.workstation || "---")}</option>`,
				)
				.join("");

			transferHTML = `
				<div class="sf-transfer-card">
					<div class="sf-transfer-title">Chuyển sang công đoạn sau:</div>
					<div class="sf-transfer-body">
						<div class="sf-transfer-label">Chọn công đoạn tiếp theo:</div>
						<select class="sf-input sf-transfer-select" id="sf-next-op-select">
							${optionsHTML}
						</select>
						<div class="sf-transfer-summary" id="sf-transfer-summary">
							Sẽ chuyển: ${outputSerials.length} x ${frappe.utils.escape_html(d.item_name || d.production_item)}
						</div>
						<button class="sf-btn sf-btn--primary" id="sf-transfer-btn">
							CHUYỂN SANG CÔNG ĐOẠN SAU
						</button>
					</div>
				</div>
			`;
		}
	}

	// Back route
	const backRoute = "#job-cards/" + encodeURIComponent(d.work_order);

	this.$screen.html(`
		<button class="sf-back" onclick="location.hash='${backRoute}'">\u2190 ${frappe.utils.escape_html(d.work_order)}</button>

		<div class="sf-jcd-header">
			<div class="sf-jcd-header__top">
				<div class="sf-jcd-header__operation">CÔNG ĐOẠN: ${frappe.utils.escape_html(d.operation || "---")}</div>
				<span class="sf-status-badge ${statusClass}">${statusLabel}</span>
			</div>
			<div class="sf-jcd-header__meta-grid">
				<div class="sf-jcd-meta">
					<span class="sf-jcd-meta__label">Máy:</span>
					<span class="sf-jcd-meta__value">${frappe.utils.escape_html(d.workstation || "---")}</span>
				</div>
				<div class="sf-jcd-meta">
					<span class="sf-jcd-meta__label">Lệnh SX:</span>
					<span class="sf-jcd-meta__value">${frappe.utils.escape_html(d.work_order)}</span>
				</div>
				<div class="sf-jcd-meta">
					<span class="sf-jcd-meta__label">Sản phẩm:</span>
					<span class="sf-jcd-meta__value">${frappe.utils.escape_html(d.wo_item_name || d.item_name || d.production_item)}</span>
				</div>
				<div class="sf-jcd-meta">
					<span class="sf-jcd-meta__label">KH:</span>
					<span class="sf-jcd-meta__value">${frappe.utils.escape_html(d.customer_name || "---")}</span>
				</div>
				<div class="sf-jcd-meta">
					<span class="sf-jcd-meta__label">Mục tiêu:</span>
					<span class="sf-jcd-meta__value">${d.for_quantity} cái</span>
				</div>
			</div>
		</div>

		${modeSelectorHTML}

		<div class="sf-weight-balance-live" id="sf-weight-balance-live">
			<div class="sf-wb-title">\u2696\uFE0F C\u00E2n b\u1EB1ng kh\u1ED1i l\u01B0\u1EE3ng</div>
			<div class="sf-wb-grid">
				<div class="sf-wb-item sf-wb-input">
					<div class="sf-wb-value" id="sf-wb-input-val">0</div>
					<div class="sf-wb-label">\u0110\u1EA7u v\u00E0o (kg)</div>
				</div>
				<div class="sf-wb-equals">=</div>
				<div class="sf-wb-item sf-wb-tp">
					<div class="sf-wb-value" id="sf-wb-tp-val">0</div>
					<div class="sf-wb-label">Th\u00E0nh ph\u1EA9m (kg)</div>
				</div>
				<div class="sf-wb-plus">+</div>
				<div class="sf-wb-item sf-wb-pl">
					<div class="sf-wb-value" id="sf-wb-pl-val">0</div>
					<div class="sf-wb-label">Ph\u1EBF li\u1EC7u (kg)</div>
				</div>
				<div class="sf-wb-plus">+</div>
				<div class="sf-wb-item sf-wb-loss">
					<div class="sf-wb-value" id="sf-wb-loss-val">0</div>
					<div class="sf-wb-label">Hao h\u1EE5t (kg)</div>
				</div>
			</div>
			<div class="sf-wb-status" id="sf-wb-status"></div>
		</div>

		<div class="sf-panels-row">
			${inputPanelHTML}
			${outputPanelHTML}
		</div>

		${timerHTML}
		${actionsHTML}
		${transferHTML}
	`);

	// Initialize flexible output items list
	this._flexOutputItems = this._flexOutputItems || [];

	// Start timer if active
	if (d.active_time_log && d.active_time_log.from_time) {
		this.startTimer(d.active_time_log.from_time);
	}

	// Bind events
	SF.bindJobCardDetailEvents.call(this, d);

	// Initial weight balance calculation
	SF._updateWeightBalance.call(this);
};

SF._buildBomOutputHTML = function (bomOutputs, outputSerials, d, isCompleted) {
	let html = "";
	const mainOutput = bomOutputs.find((o) => o.is_main);
	if (mainOutput) {
		html += `
			<div class="sf-output-section-label">S\u1EA3n ph\u1EA9m ch\u00EDnh:</div>
			<div class="sf-output-product-name">${frappe.utils.escape_html(mainOutput.item_name || mainOutput.item_code)}</div>
			<div class="sf-output-qty-row">
				<span class="sf-output-qty-label">S\u1ED1 l\u01B0\u1EE3ng:</span>
				<input type="number" class="sf-input sf-input--compact sf-completed-qty-input" id="sf-completed-qty"
					value="${d.jc_completed_qty || 0}" min="0" inputmode="numeric"
					${isCompleted ? "disabled" : ""}>
				<div class="sf-output-target">/ ${d.for_quantity} ${frappe.utils.escape_html(mainOutput.uom || "c\u00E1i")}</div>
			</div>
		`;
	} else {
		html += `
			<div class="sf-output-section-label">\u0110\u00E3 ho\u00E0n th\u00E0nh:</div>
			<div class="sf-output-qty-row">
				<input type="number" class="sf-input sf-input--compact sf-completed-qty-input" id="sf-completed-qty"
					value="${d.jc_completed_qty || 0}" min="0" inputmode="numeric"
					${isCompleted ? "disabled" : ""}>
				<div class="sf-output-target">/ ${d.for_quantity} c\u00E1i</div>
			</div>
		`;
	}

	// Scrap section with dynamic list
	// Use saved scrap_items if available, otherwise fall back to BOM scrap outputs
	const savedScrapItems = d.scrap_items || [];
	const scrapOutputs = bomOutputs.filter((o) => o.is_scrap);
	const scrapRows =
		savedScrapItems.length > 0
			? savedScrapItems.map((si) => ({
					item_code: si.item_code,
					item_name: si.item_name || si.item_code,
					qty: si.qty || 0,
					uom: si.uom || "kg",
				}))
			: scrapOutputs.map((scrap, i) => ({
					item_code: scrap.item_code,
					item_name: scrap.item_name || scrap.item_code,
					qty: i === 0 ? d.jc_scrap_kg || 0 : 0,
					uom: scrap.uom || "kg",
				}));

	html += `
		<div class="sf-scrap-section">
			<div class="sf-output-section-label">Ph\u1EBF li\u1EC7u:</div>
			<div class="sf-scrap-list" id="sf-scrap-list">
	`;

	if (scrapRows.length > 0) {
		scrapRows.forEach((scrap, i) => {
			html += `
				<div class="sf-scrap-row" data-idx="${i}">
					<input type="text" class="sf-scrap-item-input" value="${frappe.utils.escape_html(scrap.item_code)}"
						data-item-name="${frappe.utils.escape_html(scrap.item_name || scrap.item_code)}"
						placeholder="Ch\u1ECDn lo\u1EA1i ph\u1EBF li\u1EC7u..." ${isCompleted ? "readonly" : ""}>
					<input type="number" class="sf-scrap-qty-input" value="${scrap.qty}"
						min="0" step="0.1" inputmode="decimal" ${isCompleted ? "disabled" : ""}>
					<span class="sf-scrap-uom">${frappe.utils.escape_html(scrap.uom || "kg")}</span>
					${!isCompleted ? '<button class="sf-scrap-remove">\u2715</button>' : ""}
				</div>
			`;
		});
	}

	html += `
			</div>
			${!isCompleted ? '<button class="sf-scrap-add-btn" id="sf-add-scrap-btn">+ Th\u00EAm ph\u1EBF li\u1EC7u</button>' : ""}
		</div>
	`;

	html += SF._buildOutputSerialsHTML.call(this, outputSerials, isCompleted);
	return html;
};

SF._buildFlexibleOutputHTML = function (outputSerials, d, isCompleted) {
	let html = "";

	if (isCompleted) {
		// In completed state, show read-only view
		html += `
			<div class="sf-output-section-label">\u0110\u1EA6U RA (Th\u00E0nh ph\u1EA9m)</div>
			<div class="sf-output-qty-row">
				<span class="sf-output-qty-label">S\u1ED1 l\u01B0\u1EE3ng:</span>
				<input type="number" class="sf-input sf-input--compact sf-completed-qty-input" id="sf-completed-qty-flex"
					value="${d.jc_completed_qty || 0}" min="0" inputmode="numeric" disabled>
				<div class="sf-output-target">c\u00E1i</div>
			</div>
		`;
	} else {
		html += `
			<div class="sf-output-section-label">S\u1EA3n ph\u1EA9m \u0111\u1EA7u ra:</div>
			<div class="sf-flex-output-list" id="sf-flex-output-list">
			</div>
			<button class="sf-btn sf-btn--outline sf-btn--sm sf-flex-add-btn" id="sf-flex-add-btn" style="margin-top:8px;">
				+ Th\u00EAm s\u1EA3n ph\u1EA9m
			</button>

			<div class="sf-scrap-section">
				<div class="sf-output-section-label">Ph\u1EBF li\u1EC7u:</div>
				<div class="sf-scrap-list" id="sf-scrap-list-flex">
				</div>
				<button class="sf-scrap-add-btn" id="sf-add-scrap-btn-flex">+ Th\u00EAm ph\u1EBF li\u1EC7u</button>
			</div>
		`;
	}

	html += SF._buildOutputSerialsHTML.call(this, outputSerials, isCompleted);
	return html;
};

SF._buildOutputSerialsHTML = function (outputSerials, isCompleted) {
	let html = "";
	if (outputSerials.length > 0) {
		html += `
			<div class="sf-output-serials-section">
				<div class="sf-output-serial-header">Serial \u0111\u00E3 t\u1EA1o (sau ho\u00E0n th\u00E0nh)</div>
				<div class="sf-output-serial-list" id="sf-serial-list">
					${outputSerials.map((sn) => `<div class="sf-output-serial-row"><span class="sf-output-serial-check">&#10003;</span> ${frappe.utils.escape_html(sn)}</div>`).join("")}
				</div>
				<button class="sf-btn sf-btn--primary sf-btn--sm" id="sf-print-all-btn" style="margin-top:12px;">
					IN T\u1EA4T C\u1EA2 BARCODE
				</button>
			</div>
		`;
	} else if (isCompleted) {
		html += `
			<div class="sf-output-serials-section">
				<div class="sf-output-serial-header" style="color:var(--sf-text-muted);font-style:italic;">
					Kh\u00F4ng c\u00F3 serial th\u00E0nh ph\u1EA9m \u0111\u01B0\u1EE3c t\u1EA1o t\u1EF1 \u0111\u1ED9ng
				</div>
			</div>
		`;
	} else {
		html += `
			<div class="sf-output-serials-section">
				<div class="sf-output-serial-header" style="color:var(--sf-text-muted);font-style:italic;">
					Serial th\u00E0nh ph\u1EA9m s\u1EBD hi\u1EC7n sau khi \u1EA5n HO\u00C0N TH\u00C0NH
				</div>
			</div>
		`;
	}
	// "Create BOM from results" button - only when completed
	if (isCompleted) {
		html += `
			<button class="sf-create-bom-btn" id="sf-create-bom-btn">
				\uD83D\uDCD0 T\u1EA1o BOM t\u1EEB k\u1EBFt qu\u1EA3 s\u1EA3n xu\u1EA5t
			</button>
		`;
	}
	return html;
};

SF._addFlexOutputItem = function (itemCode, qty) {
	const $list = this.$screen.find("#sf-flex-output-list");
	if (!$list.length) return;

	const idx = $list.find(".sf-flex-output-item").length;
	const itemHTML = `
		<div class="sf-flex-output-item" data-idx="${idx}">
			<input type="text" placeholder="Nh\u1EADp m\u00E3 s\u1EA3n ph\u1EA9m..." class="sf-flex-item-input"
				value="${frappe.utils.escape_html(itemCode || "")}" data-idx="${idx}">
			<input type="number" placeholder="SL" class="sf-flex-qty-input" value="${qty || 0}" min="0"
				inputmode="numeric" data-idx="${idx}">
			<span class="sf-flex-uom">c\u00E1i</span>
			<button class="sf-flex-remove" data-idx="${idx}">\u2715</button>
		</div>
	`;
	$list.append(itemHTML);

	// Apply autocomplete to the newly added input
	const newInput = $list.find(`.sf-flex-output-item[data-idx="${idx}"] .sf-flex-item-input`)[0];
	if (newInput) {
		SF._applyFlexItemAutocompleteToInput.call(this, newInput);
	}
};

SF._applyFlexItemAutocomplete = function () {
	this.$screen.find(".sf-flex-item-input").each((i, el) => {
		SF._applyFlexItemAutocompleteToInput.call(this, el);
	});
};

SF._applyFlexItemAutocompleteToInput = function (el) {
	sfAutocomplete(
		el,
		SF_API + "search_items",
		(item) => {
			el.value = item.item_code;
			let uomSpan = $(el).closest(".sf-flex-output-item").find(".sf-flex-uom");
			if (uomSpan.length) uomSpan.text(item.stock_uom || "cái");
		},
		(item) => {
			return `<strong>${frappe.utils.escape_html(item.item_code)}</strong><br>
					<span style="color:#666">${frappe.utils.escape_html(item.item_name)}</span>
					<span style="color:#999; font-size:12px"> &middot; ${frappe.utils.escape_html(item.item_group || "")}</span>`;
		},
	);
};

SF._getFlexOutputData = function () {
	const items = [];
	this.$screen.find(".sf-flex-output-item").each(function () {
		const itemCode = $(this).find(".sf-flex-item-input").val().trim();
		const qty = parseFloat($(this).find(".sf-flex-qty-input").val()) || 0;
		if (itemCode) {
			items.push({ item_code: itemCode, qty: qty });
		}
	});
	const scrapItems = SF._collectScrapItems.call(this, "#sf-scrap-list-flex");
	return { items, scrap_items: scrapItems };
};

SF._addScrapRow = function (listSelector, itemCode, itemName, qty, uom) {
	const $list = this.$screen.find(listSelector);
	if (!$list.length) return;

	const idx = $list.find(".sf-scrap-row").length;
	const rowHTML = `
		<div class="sf-scrap-row" data-idx="${idx}">
			<input type="text" class="sf-scrap-item-input" value="${frappe.utils.escape_html(itemCode || "")}"
				data-item-name="${frappe.utils.escape_html(itemName || "")}"
				placeholder="Ch\u1ECDn lo\u1EA1i ph\u1EBF li\u1EC7u...">
			<input type="number" class="sf-scrap-qty-input" value="${qty || 0}"
				min="0" step="0.1" inputmode="decimal">
			<span class="sf-scrap-uom">${frappe.utils.escape_html(uom || "kg")}</span>
			<button class="sf-scrap-remove">\u2715</button>
		</div>
	`;
	$list.append(rowHTML);

	// Apply autocomplete to the newly added input
	const newInput = $list.find(`.sf-scrap-row[data-idx="${idx}"] .sf-scrap-item-input`)[0];
	if (newInput) {
		SF._applyScrapItemAutocomplete.call(this, newInput);
	}
};

SF._applyScrapItemAutocomplete = function (el) {
	sfAutocomplete(
		el,
		SF_API + "search_scrap_items",
		(item) => {
			el.value = item.item_code;
			el.setAttribute("data-item-name", item.item_name || "");
			let uomSpan = $(el).closest(".sf-scrap-row").find(".sf-scrap-uom");
			if (uomSpan.length) uomSpan.text(item.stock_uom || "kg");
		},
		(item) => {
			return `<strong>${frappe.utils.escape_html(item.item_code)}</strong><br>
					<span style="color:#666">${frappe.utils.escape_html(item.item_name)}</span>
					<span style="color:#999; font-size:12px"> &middot; ${frappe.utils.escape_html(item.stock_uom || "")}</span>`;
		},
	);
};

SF._applyAllScrapAutocomplete = function (listSelector) {
	this.$screen.find(listSelector + " .sf-scrap-item-input").each((i, el) => {
		SF._applyScrapItemAutocomplete.call(this, el);
	});
};

SF._collectScrapItems = function (listSelector) {
	const items = [];
	this.$screen.find(listSelector + " .sf-scrap-row").each(function () {
		const itemCode = $(this).find(".sf-scrap-item-input").val().trim();
		const qty = parseFloat($(this).find(".sf-scrap-qty-input").val()) || 0;
		const uom = $(this).find(".sf-scrap-uom").text().trim() || "kg";
		if (itemCode && qty > 0) {
			items.push({ item_code: itemCode, qty: qty, uom: uom });
		}
	});
	return items;
};

SF.bindJobCardDetailEvents = function (d) {
	const jcName = d.job_card;
	const woName = d.work_order;
	const isCompleted = d.status === "Completed";

	// ── Mode selector events ──
	if (!isCompleted) {
		this.$screen.find('input[name="sf-mode"]').on("change", (e) => {
			const mode = e.target.value;
			this._productionMode = mode;

			// Toggle active class on labels
			this.$screen.find(".sf-mode-option").removeClass("sf-mode-option--active");
			$(e.target).closest(".sf-mode-option").addClass("sf-mode-option--active");

			if (mode === "bom") {
				this.$screen.find("#sf-bom-selector").show();
				this.$screen.find("#sf-output-bom").show();
				this.$screen.find("#sf-output-flexible").hide();
			} else {
				this.$screen.find("#sf-bom-selector").hide();
				this.$screen.find("#sf-output-bom").hide();
				this.$screen.find("#sf-output-flexible").show();
				// Add a default empty output row if none exist
				if (this.$screen.find(".sf-flex-output-item").length === 0) {
					SF._addFlexOutputItem.call(this, "", 0);
				}
			}
		});

		// BOM select change
		this.$screen.find("#sf-bom-select").on("change", (e) => {
			const bomNo = e.target.value;
			if (!bomNo) return;

			sfCall({
				method: SF_API + "get_bom_outputs",
				args: { bom_no: bomNo, wo_qty: d.for_quantity || d.target_qty },
				freeze: false,
			})
				.then((r) => {
					const result = r.message;
					const newOutputs = result.outputs || [];
					// Re-render BOM output panel content
					const newHTML = SF._buildBomOutputHTML.call(
						this,
						newOutputs,
						this._jcdOutputSerials || [],
						d,
						isCompleted,
					);
					this.$screen.find("#sf-output-bom").html(newHTML);
					// Update local data
					this._jcdData.bom_outputs = newOutputs;
					this.toast("BOM \u0111\u00E3 c\u1EADp nh\u1EADt");
				})
				.catch(() => {
					this.toast("L\u1ED7i khi t\u1EA3i BOM", "error");
				});
		});

		// Flexible mode: add product button
		this.$screen.find("#sf-flex-add-btn").on("click", () => {
			SF._addFlexOutputItem.call(this, "", 0);
		});

		// Flexible mode: remove product (delegated)
		this.$screen.on("click", ".sf-flex-remove", (e) => {
			$(e.currentTarget).closest(".sf-flex-output-item").remove();
		});

		// If flexible mode is active on load, add a default row
		if (
			this._productionMode === "flexible" &&
			this.$screen.find(".sf-flex-output-item").length === 0
		) {
			SF._addFlexOutputItem.call(this, "", 0);
		}

		// ── Scrap row management (BOM mode) ──
		this.$screen.find("#sf-add-scrap-btn").on("click", () => {
			SF._addScrapRow.call(this, "#sf-scrap-list", "", "", 0, "kg");
		});

		// ── Scrap row management (Flexible mode) ──
		this.$screen.find("#sf-add-scrap-btn-flex").on("click", () => {
			SF._addScrapRow.call(this, "#sf-scrap-list-flex", "", "", 0, "kg");
		});

		// ── Scrap row remove (delegated for both modes) ──
		this.$screen.on("click", ".sf-scrap-remove", (e) => {
			$(e.currentTarget).closest(".sf-scrap-row").remove();
		});

		// Apply autocomplete to existing scrap item inputs (BOM mode pre-filled rows)
		SF._applyAllScrapAutocomplete.call(this, "#sf-scrap-list");
		SF._applyAllScrapAutocomplete.call(this, "#sf-scrap-list-flex");
	}

	// ── NVL scanning (input materials) ──
	const doScanNVL = () => {
		const val = this.$screen.find("#sf-nvl-serial-input").val().trim();
		if (!val) return;

		sfCall({
			method: SF_API + "add_input_material",
			args: { job_card: jcName, input_value: val },
			freeze: false,
		})
			.then((r) => {
				sfAudio.scanSuccess();
				this.toast("Đã thêm NVL " + r.message.batch_no);
				if (!this._jcdData.input_materials) this._jcdData.input_materials = [];
				this._jcdData.input_materials.push(r.message);
				// Also update backward-compat alias
				this._jcdData.selected_coils = this._jcdData.input_materials;
				SF._refreshNVLList.call(this);
				this.$screen.find("#sf-nvl-serial-input").val("");
			})
			.catch((err) => {
				sfAudio.scanError();
				const msg =
					err && err.responseJSON && err.responseJSON._server_messages
						? JSON.parse(JSON.parse(err.responseJSON._server_messages)[0]).message
						: "Lỗi quét NVL";
				this.toast(msg, "error");
			});
	};

	this.$screen.find("#sf-nvl-scan-btn").on("click", doScanNVL);
	this.$screen.find("#sf-nvl-serial-input").on("keydown", (e) => {
		if (e.key === "Enter") doScanNVL();
	});

	// NVL input autocomplete
	let nvlInput = this.$screen.find("#sf-nvl-serial-input")[0];
	if (nvlInput) {
		sfAutocomplete(
			nvlInput,
			SF_API + "search_nvl_input",
			(item) => {
				// Same logic as scanning: call add_input_material
				const val = item.batch_no || item.name;
				if (!val) return;
				sfCall({
					method: SF_API + "add_input_material",
					args: { job_card: jcName, input_value: val },
					freeze: false,
				})
					.then((r) => {
						sfAudio.scanSuccess();
						this.toast("Đã thêm NVL " + r.message.batch_no);
						if (!this._jcdData.input_materials) this._jcdData.input_materials = [];
						this._jcdData.input_materials.push(r.message);
						this._jcdData.selected_coils = this._jcdData.input_materials;
						SF._refreshNVLList.call(this);
						SF._updateWeightBalance.call(this);
						this.$screen.find("#sf-nvl-serial-input").val("");
					})
					.catch((err) => {
						sfAudio.scanError();
						const msg =
							err && err.responseJSON && err.responseJSON._server_messages
								? JSON.parse(JSON.parse(err.responseJSON._server_messages)[0])
										.message
								: "Lỗi thêm NVL";
						this.toast(msg, "error");
					});
			},
			(item) => {
				const typeTag = item.batch_no ? '<span style="color:#1890ff">[Lô]</span> ' : "";
				return `<strong>${typeTag}${frappe.utils.escape_html(item.name)}</strong><br>
						<span style="color:#666">${frappe.utils.escape_html(item.item_name || item.item_code)}</span>
						${item.remaining_weight ? " &middot; " + item.remaining_weight + "kg" : ""}`;
			},
		);
	}

	// Product item autocomplete for flexible mode outputs
	SF._applyFlexItemAutocomplete.call(this);

	// Add NVL button - focus the scan input
	this.$screen.find("#sf-add-nvl-btn").on("click", () => {
		this.$screen.find("#sf-nvl-serial-input").focus();
	});

	// Remove NVL buttons (delegated)
	this.$screen.find("#sf-nvl-list").on("click", ".sf-nvl-remove-btn", (e) => {
		const materialId = $(e.currentTarget).data("id");
		if (!materialId) return;

		sfCall({
			method: SF_API + "remove_input_material",
			args: { job_card: jcName, batch_no: materialId },
			freeze: false,
		})
			.then(() => {
				sfAudio.scanSuccess();
				this.toast("Đã bỏ NVL " + materialId);
				// Remove from local data
				if (this._jcdData.input_materials) {
					this._jcdData.input_materials = this._jcdData.input_materials.filter(
						(m) => m.batch_no !== String(materialId),
					);
					this._jcdData.selected_coils = this._jcdData.input_materials;
				}
				SF._refreshNVLList.call(this);
				SF._updateWeightBalance.call(this);
			})
			.catch((err) => {
				sfAudio.scanError();
				const msg =
					err && err.responseJSON && err.responseJSON._server_messages
						? JSON.parse(JSON.parse(err.responseJSON._server_messages)[0]).message
						: "Lỗi khi bỏ NVL";
				this.toast(msg, "error");
			});
	});

	// ── Auto-update weight balance on input changes ──
	const self = this;
	this.$screen.on(
		"input change",
		"#sf-completed-qty, #sf-completed-qty-flex, .sf-scrap-qty-input, #sf-scrap-kg",
		function () {
			SF._updateWeightBalance.call(self);
		},
	);

	// ── Print all barcodes ──
	this.$screen.find("#sf-print-all-btn").on("click", () => {
		const serials = this._jcdOutputSerials || [];
		if (!serials.length) return;
		SF._printBatchBarcodes.call(this, serials);
	});

	// ── Create BOM from production results ──
	this.$screen.find("#sf-create-bom-btn").on("click", () => {
		sfCall({
			method: SF_API + "create_bom_from_job_card",
			args: { job_card: jcName },
			freeze: false,
		})
			.then((r) => {
				const result = r.message;
				sfAudio.scanSuccess();
				const bomName = result.bom_name;
				const linkUrl = "/app/bom/" + encodeURIComponent(bomName);
				this.toast("\u0110\u00E3 t\u1EA1o BOM: " + bomName);
				// Open BOM in new tab after short delay
				setTimeout(() => {
					window.open(linkUrl, "_blank");
				}, 500);
			})
			.catch((err) => {
				sfAudio.scanError();
				const msg =
					err && err.responseJSON && err.responseJSON._server_messages
						? JSON.parse(JSON.parse(err.responseJSON._server_messages)[0]).message
						: "L\u1ED7i khi t\u1EA1o BOM";
				this.toast(msg, "error");
			});
	});

	// Start button
	this.$screen.find("#sf-start-btn").on("click", () => {
		if (d.status !== "Open") return;
		const employee = this.$screen.find("#sf-employee-input").val().trim();

		sfCall({
			method: SF_API + "start_job_card",
			args: { job_card: jcName, employee: employee || undefined },
			freeze: false,
		})
			.then(() => {
				sfAudio.scanSuccess();
				this.toast("Đã bắt đầu");
				SF.showJobCardDetail.call(this, jcName);
			})
			.catch(() => {
				sfAudio.scanError();
				this.toast("Lỗi khi bắt đầu", "error");
			});
	});

	// Save button
	this.$screen.find("#sf-save-btn").on("click", () => {
		const qty =
			this._productionMode === "flexible"
				? this.$screen.find("#sf-completed-qty-flex").val() ||
					this.$screen.find("#sf-completed-qty").val()
				: this.$screen.find("#sf-completed-qty").val();
		const scrapListSelector =
			this._productionMode === "flexible" ? "#sf-scrap-list-flex" : "#sf-scrap-list";
		const scrapItems = SF._collectScrapItems.call(this, scrapListSelector);
		const scrapKg = scrapItems.reduce((sum, s) => sum + (s.qty || 0), 0);
		const employee = this.$screen.find("#sf-employee-input").val().trim();

		if (!navigator.onLine) {
			sfDB.enqueue("save_job_card_progress", {
				job_card: jcName,
				completed_qty: qty,
				scrap_kg: scrapKg,
				scrap_items: JSON.stringify(scrapItems),
				employee: employee || undefined,
			});
			this.updateQueueCount();
			this.toast("Đã lưu (chờ đồng bộ)");
			return;
		}

		sfCall({
			method: SF_API + "save_job_card_progress",
			args: {
				job_card: jcName,
				completed_qty: qty,
				scrap_kg: scrapKg,
				scrap_items: JSON.stringify(scrapItems),
				employee: employee || undefined,
			},
			freeze: false,
		})
			.then(() => {
				sfAudio.scanSuccess();
				this.toast("Đã lưu");
			})
			.catch(() => {
				sfAudio.scanError();
				this.toast("Lỗi khi lưu", "error");
			});
	});

	// Print barcode button
	this.$screen.find("#sf-print-btn").on("click", () => {
		location.hash = "#print-label";
	});

	// Complete button
	this.$screen.find("#sf-complete-btn").on("click", () => {
		const qty =
			parseFloat(
				this._productionMode === "flexible"
					? this.$screen.find("#sf-completed-qty-flex").val() ||
							this.$screen.find("#sf-completed-qty").val()
					: this.$screen.find("#sf-completed-qty").val(),
			) || 0;
		const scrapListSelector =
			this._productionMode === "flexible" ? "#sf-scrap-list-flex" : "#sf-scrap-list";
		const scrapItems = SF._collectScrapItems.call(this, scrapListSelector);
		const scrapKg = scrapItems.reduce((sum, s) => sum + (s.qty || 0), 0);
		const employee = this.$screen.find("#sf-employee-input").val().trim();
		const targetQty = parseFloat(this._jcdData.for_quantity) || 0;

		const doCompleteFlow = () => {
			// Save progress first
			const saveArgs = {
				job_card: jcName,
				completed_qty: qty,
				scrap_kg: scrapKg,
				scrap_items: JSON.stringify(scrapItems),
				employee: employee || undefined,
			};

			const doComplete = () => {
				sfCall({
					method: SF_API + "complete_job_card",
					args: {
						job_card: jcName,
						completed_qty: qty,
						scrap_qty: scrapKg,
						scrap_items: JSON.stringify(scrapItems),
					},
					freeze: false,
				})
					.then((r) => {
						sfAudio.woComplete();
						SF.showPostOperationScreen.call(this, jcName, r.message);
					})
					.catch(() => {
						sfAudio.scanError();
						this.toast("Lỗi khi hoàn thành", "error");
					});
			};

			sfCall({
				method: SF_API + "save_job_card_progress",
				args: saveArgs,
				freeze: false,
			})
				.then(() => doComplete())
				.catch(() => doComplete());
		};

		if (qty < targetQty && targetQty > 0) {
			// Short qty: show warning confirmation
			SF.showConfirmDialog.call(
				this,
				"\u26A0\uFE0F X\u00E1c nh\u1EADn ho\u00E0n th\u00E0nh\n\nS\u1ED1 l\u01B0\u1EE3ng ho\u00E0n th\u00E0nh (" +
					qty +
					") \u00EDt h\u01A1n m\u1EE5c ti\u00EAu (" +
					targetQty +
					").\nB\u1EA1n c\u00F3 ch\u1EAFc mu\u1ED1n ho\u00E0n th\u00E0nh v\u1EDBi s\u1ED1 l\u01B0\u1EE3ng n\u00E0y?",
				doCompleteFlow,
				"X\u00E1c nh\u1EADn ho\u00E0n th\u00E0nh",
			);
		} else if (qty > targetQty && targetQty > 0) {
			// Over qty: show warning confirmation
			SF.showConfirmDialog.call(
				this,
				"⚠️ Xác nhận hoàn thành\n\nSố lượng hoàn thành (" +
					qty +
					") nhiều hơn mục tiêu (" +
					targetQty +
					").\nBạn có chắc muốn hoàn thành với số lượng này?",
				doCompleteFlow,
				"Xác nhận hoàn thành",
			);
		} else {
			// Normal: standard confirm
			SF.showConfirmDialog.call(
				this,
				"X\u00E1c nh\u1EADn ho\u00E0n th\u00E0nh c\u00F4ng \u0111o\u1EA1n?",
				doCompleteFlow,
			);
		}
	});

	// ── Transfer to next operation ──
	this.$screen.find("#sf-transfer-btn").on("click", () => {
		const toJC = this.$screen.find("#sf-next-op-select").val();
		if (!toJC) return;

		sfCall({
			method: SF_API + "transfer_to_next_operation",
			args: { from_job_card: jcName, to_job_card: toJC },
			freeze: false,
		})
			.then((r) => {
				sfAudio.woComplete();
				const result = r.message;
				this.toast(`Đã chuyển ${result.transferred} NVL sang công đoạn sau`);
				// Navigate to the destination job card
				setTimeout(() => {
					location.hash = "#job-card/" + encodeURIComponent(toJC);
				}, 800);
			})
			.catch((err) => {
				sfAudio.scanError();
				const msg =
					err && err.responseJSON && err.responseJSON._server_messages
						? JSON.parse(JSON.parse(err.responseJSON._server_messages)[0]).message
						: "Lỗi khi chuyển sang công đoạn sau";
				this.toast(msg, "error");
			});
	});
};

SF._refreshNVLList = function () {
	const materials = this._jcdData.input_materials || [];
	const isCompleted = this._jcdData.status === "Completed";
	const $list = this.$screen.find("#sf-nvl-list");

	if ($list.length) {
		let html = "";
		materials.forEach((mat, i) => {
			html += SF._renderInputMaterialCard.call(this, mat, i, isCompleted);
		});
		$list.html(html);
	} else {
		// Create the list after the scan row
		const $scanRow = this.$screen.find(".sf-nvl-scan-row");
		if ($scanRow.length && materials.length) {
			let html = `<div class="sf-nvl-list-label">NVL đã chọn:</div>`;
			html += `<div class="sf-nvl-list" id="sf-nvl-list">`;
			materials.forEach((mat, i) => {
				html += SF._renderInputMaterialCard.call(this, mat, i, isCompleted);
			});
			html += `</div>`;
			$scanRow.after(html);
		}
	}
};

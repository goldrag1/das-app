// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.$parent, this.toast
window.SF = window.SF || {};

SF.showPostOperationScreen = function (jcName, completionData) {
	this.stopTimer();

	// Show loading state
	this.$screen.html(`
		<div class="sf-post-op">
			<div class="sf-post-op-header">XU LY SAU CONG DOAN...</div>
			<div class="sf-skeleton sf-skeleton--card"></div>
			<div class="sf-skeleton sf-skeleton--card"></div>
		</div>
	`);

	// Fetch updated post-operation data
	sfCall({
		method: SF_API + "get_post_operation_data",
		args: { job_card: jcName },
		freeze: false,
	})
		.then((r) => {
			const postData = r.message;
			SF._renderPostOperationScreen.call(this, jcName, completionData, postData);
		})
		.catch(() => {
			// Fallback: render with just completionData
			SF._renderPostOperationScreen.call(this, jcName, completionData, {
				remaining_inputs: [],
				is_last_operation: true,
				next_operations: completionData.next_operations || [],
				weight_summary: {
					total_consumed: 0,
					total_scrap: 0,
					total_remaining_nvl: 0,
					balance_ok: true,
				},
			});
		});
};

SF._renderPostOperationScreen = function (jcName, completionData, postData) {
	const outputSerials = completionData.output_serials || [];
	const scrapItems = completionData.scrap_items || [];
	const remainingInputs = postData.remaining_inputs || [];
	const nextOps = postData.next_operations || [];
	const isLast = postData.is_last_operation;
	const ws = postData.weight_summary || {};
	const operationName = this._jcdData ? this._jcdData.operation || jcName : jcName;
	const workOrder = this._jcdData ? this._jcdData.work_order : "";
	const backRoute = workOrder ? "#job-cards/" + encodeURIComponent(workOrder) : "#work-orders";

	// ── Weight Balance Section ──
	const balanceIcon = ws.balance_ok ? "\u2705" : "\u26A0\uFE0F";
	const weightBalanceHTML = `
		<div class="sf-post-section">
			<div class="sf-post-section-title">C\u00C2N B\u1EB0NG KH\u1ED0I L\u01AF\u1EE2NG ${balanceIcon}</div>
			<div class="sf-weight-balance">
				<div class="sf-weight-balance-item">
					<div class="sf-weight-balance-value">${ws.total_consumed || 0}</div>
					<div class="sf-weight-balance-label">NVL ti\u00EAu hao (kg)</div>
				</div>
				<div class="sf-weight-balance-item">
					<div class="sf-weight-balance-value">${ws.total_scrap || 0}</div>
					<div class="sf-weight-balance-label">Ph\u1EBF li\u1EC7u (kg)</div>
				</div>
				<div class="sf-weight-balance-item">
					<div class="sf-weight-balance-value">${ws.total_remaining_nvl || 0}</div>
					<div class="sf-weight-balance-label">NVL c\u00F2n d\u01B0 (kg)</div>
				</div>
			</div>
		</div>
	`;

	// ── Remaining NVL Section ──
	let remainingNVLHTML = "";
	if (remainingInputs.length > 0) {
		let itemsHTML = "";
		remainingInputs.forEach((mat, i) => {
			// Build next op options for this input
			let nextOpOptions = nextOps
				.map(
					(op) =>
						`<option value="${frappe.utils.escape_html(op.name)}">${frappe.utils.escape_html(op.operation || "---")} - ${frappe.utils.escape_html(op.workstation || "---")}</option>`,
				)
				.join("");

			const matId = mat.batch_no;
			const matLabel = mat.batch_no
				? "Lô: " + frappe.utils.escape_html(matId)
				: frappe.utils.escape_html(matId);
			itemsHTML += `
				<div class="sf-post-item" data-id="${frappe.utils.escape_html(matId)}">
					<div class="sf-post-item-info">${matLabel}</div>
					<div class="sf-post-item-detail">${frappe.utils.escape_html(mat.item_name || mat.item_code)} | C\u00F2n: ${mat.remaining_weight} kg</div>
					<div class="sf-post-radio-group">
						<label class="sf-post-radio">
							<input type="radio" name="nvl-action-${i}" value="return_warehouse" checked>
							<span>C\u1EA5t l\u1EA1i kho NVL</span>
						</label>
						${
							nextOps.length > 0
								? `
						<label class="sf-post-radio">
							<input type="radio" name="nvl-action-${i}" value="next_operation">
							<span>Chuy\u1EC3n c\u00F4ng \u0111o\u1EA1n sau</span>
						</label>
						<select class="sf-input sf-post-next-op-select" data-for="nvl-${i}" style="display:none;margin-top:4px;">
							${nextOpOptions}
						</select>
						`
								: ""
						}
					</div>
				</div>
			`;
		});

		remainingNVLHTML = `
			<div class="sf-post-section">
				<div class="sf-post-section-title">NVL C\u00D2N D\u01AF</div>
				${itemsHTML}
			</div>
		`;
	}

	// ── Output Products Section ──
	let outputHTML = "";
	if (outputSerials.length > 0) {
		let outputItemsHTML = "";
		const itemName = this._jcdData
			? this._jcdData.item_name || this._jcdData.production_item
			: "";

		if (isLast) {
			// Last operation: auto to finished goods
			outputItemsHTML = outputSerials
				.map(
					(sn) => `
				<div class="sf-post-item">
					<div class="sf-post-item-info">${frappe.utils.escape_html(sn)}</div>
					<div class="sf-post-item-detail">${frappe.utils.escape_html(itemName)}</div>
					<div class="sf-post-auto">\u2192 Nh\u1EADp kho th\u00E0nh ph\u1EA9m DA-TP \u2705</div>
				</div>
			`,
				)
				.join("");
		} else {
			// Not last: let worker choose
			let nextOpOptions = nextOps
				.map(
					(op) =>
						`<option value="${frappe.utils.escape_html(op.name)}">${frappe.utils.escape_html(op.operation || "---")} - ${frappe.utils.escape_html(op.workstation || "---")}</option>`,
				)
				.join("");

			outputItemsHTML = `
				<div class="sf-post-item">
					<div class="sf-post-item-info">${outputSerials.length} x ${frappe.utils.escape_html(itemName)}</div>
					<div class="sf-post-item-detail">Serial: ${outputSerials.map((s) => frappe.utils.escape_html(s)).join(", ")}</div>
					<div class="sf-post-radio-group">
						<label class="sf-post-radio">
							<input type="radio" name="output-action" value="next_operation" checked>
							<span>Chuy\u1EC3n c\u00F4ng \u0111o\u1EA1n sau:</span>
						</label>
						<select class="sf-input sf-post-output-next-op" id="sf-post-output-next-op">
							${nextOpOptions}
						</select>
						<label class="sf-post-radio">
							<input type="radio" name="output-action" value="store_warehouse">
							<span>C\u1EA5t kho BTP/TP</span>
						</label>
					</div>
				</div>
			`;
		}

		outputHTML = `
			<div class="sf-post-section">
				<div class="sf-post-section-title">TH\u00C0NH PH\u1EA8M / B\u00C1N TH\u00C0NH PH\u1EA8M</div>
				${outputItemsHTML}
			</div>
		`;
	}

	// ── Scrap Section ──
	let scrapHTML = "";
	if (scrapItems.length > 0) {
		let scrapItemsHTML = scrapItems
			.map(
				(si) => `
			<div class="sf-post-item">
				<div class="sf-post-item-info">${frappe.utils.escape_html(si.item_code || "")}</div>
				<div class="sf-post-item-detail">${si.qty || 0} ${si.uom || "kg"}${si.batch_no ? " | L\u00F4: " + frappe.utils.escape_html(si.batch_no) : ""}</div>
				<div class="sf-post-auto">\u2192 T\u1EF1 \u0111\u1ED9ng chuy\u1EC3n kho DA-PL \u2705</div>
			</div>
		`,
			)
			.join("");

		scrapHTML = `
			<div class="sf-post-section">
				<div class="sf-post-section-title">PH\u1EBE LI\u1EC6U</div>
				${scrapItemsHTML}
			</div>
		`;
	}

	// ── Actions ──
	const actionsHTML = `
		<div class="sf-post-actions">
			<button class="sf-btn sf-btn--success sf-btn--action" id="sf-post-confirm-btn">
				\u2705 X\u00C1C NH\u1EACN & T\u1EA0O PHI\u1EBEU KHO
			</button>
			<button class="sf-btn sf-btn--primary sf-btn--action" id="sf-post-print-btn" style="display:none;">
				\uD83C\uDFF7 IN T\u1EA4T C\u1EA2 BARCODE
			</button>
			<button class="sf-btn sf-btn--outline sf-btn--action" id="sf-post-back-btn">
				\u2190 Quay l\u1EA1i danh s\u00E1ch c\u00F4ng \u0111o\u1EA1n
			</button>
		</div>
	`;

	// ── Render full screen ──
	this.$screen.html(`
		<div class="sf-post-op">
			<div class="sf-post-op-header">X\u1EECE L\u00DD SAU C\u00D4NG \u0110O\u1EA0N: ${frappe.utils.escape_html(operationName)}</div>
			${weightBalanceHTML}
			${remainingNVLHTML}
			${outputHTML}
			${scrapHTML}
			${actionsHTML}
		</div>
	`);

	// Store data for actions
	this._postOpData = {
		jcName,
		completionData,
		postData,
		outputSerials,
		remainingInputs,
		nextOps,
	};

	// ── Bind events ──

	// Show/hide next-op select for NVL radio buttons
	this.$screen.find('.sf-post-radio-group input[type="radio"]').on("change", (e) => {
		const $group = $(e.target).closest(".sf-post-item");
		const name = e.target.name;
		if (name.startsWith("nvl-action-")) {
			const idx = name.replace("nvl-action-", "");
			const $select = $group.find(`select[data-for="nvl-${idx}"]`);
			if (e.target.value === "next_operation") {
				$select.show();
			} else {
				$select.hide();
			}
		}
	});

	// Show/hide output next-op select
	this.$screen.find('input[name="output-action"]').on("change", (e) => {
		const $select = this.$screen.find("#sf-post-output-next-op");
		if (e.target.value === "next_operation") {
			$select.show();
		} else {
			$select.hide();
		}
	});

	// Confirm button
	this.$screen.find("#sf-post-confirm-btn").on("click", () => {
		SF._processPostOperationDecisions.call(this);
	});

	// Print button
	this.$screen.find("#sf-post-print-btn").on("click", () => {
		if (outputSerials.length > 0) {
			SF._printBatchBarcodes.call(this, outputSerials);
		}
	});

	// Back button
	this.$screen.find("#sf-post-back-btn").on("click", () => {
		location.hash = backRoute;
	});
};

SF._processPostOperationDecisions = function () {
	const data = this._postOpData;
	if (!data) return;

	const decisions = {
		remaining_inputs: [],
		outputs: [],
	};

	// Collect NVL decisions
	const remainingInputs = data.remainingInputs || [];
	remainingInputs.forEach((mat, i) => {
		const action =
			this.$screen.find(`input[name="nvl-action-${i}"]:checked`).val() || "return_warehouse";
		const entry = {
			batch_no: mat.batch_no || null,
			action: action,
		};
		if (action === "next_operation") {
			const targetJC = this.$screen.find(`select[data-for="nvl-${i}"]`).val();
			entry.target_jc = targetJC;
		}
		decisions.remaining_inputs.push(entry);
	});

	// Collect output decisions
	const outputSerials = data.outputSerials || [];
	if (outputSerials.length > 0 && !data.postData.is_last_operation) {
		const outputAction =
			this.$screen.find('input[name="output-action"]:checked').val() || "next_operation";
		const targetJC = this.$screen.find("#sf-post-output-next-op").val();
		outputSerials.forEach((sn) => {
			const entry = { serial_no: sn, action: outputAction };
			if (outputAction === "next_operation") {
				entry.target_jc = targetJC;
			}
			decisions.outputs.push(entry);
		});
	}

	const $btn = this.$screen.find("#sf-post-confirm-btn");
	$btn.prop("disabled", true).text("Dang xu ly...");

	sfCall({
		method: SF_API + "process_post_operation",
		args: {
			job_card: data.jcName,
			decisions: JSON.stringify(decisions),
		},
		freeze: false,
	})
		.then((r) => {
			sfAudio.woComplete();
			const result = r.message;
			$btn.text("\u2705 \u0110\u00E3 x\u00E1c nh\u1EADn!").addClass("sf-btn--disabled");

			// Show print button
			if (outputSerials.length > 0) {
				this.$screen.find("#sf-post-print-btn").show();
			}

			const msg =
				result.transferred > 0
					? `\u0110\u00E3 x\u00E1c nh\u1EADn v\u00E0 chuy\u1EC3n ${result.transferred} NVL/TP`
					: "\u0110\u00E3 x\u00E1c nh\u1EADn th\u00E0nh c\u00F4ng!";
			this.toast(msg);
		})
		.catch((err) => {
			sfAudio.scanError();
			$btn.prop("disabled", false).text(
				"\u2705 X\u00C1C NH\u1EACN & T\u1EA0O PHI\u1EBEU KHO",
			);
			const msg =
				err && err.responseJSON && err.responseJSON._server_messages
					? JSON.parse(JSON.parse(err.responseJSON._server_messages)[0]).message
					: "L\u1ED7i khi x\u00E1c nh\u1EADn";
			this.toast(msg, "error");
		});
};

SF._showCompleteWithSerials = function (workOrder, jobCard, serials, nextOps, d) {
	// Brief green overlay, then reload to show serials and transfer section
	const $overlay = $(`
		<div class="sf-complete-overlay">
			<div class="sf-complete-overlay__check">\u2713</div>
			<div class="sf-complete-overlay__text">Hoàn thành!</div>
			<div style="font-size:18px;margin-top:12px;">Đã tạo ${serials.length} serial thành phẩm.</div>
		</div>
	`);
	$("body").append($overlay);
	setTimeout(() => {
		$overlay.remove();
		// Reload the detail screen to show the serial list, print button, and transfer section
		SF.showJobCardDetail.call(this, jobCard);
	}, 2000);
};

SF._printBatchBarcodes = function (serials) {
	sfCall({
		method: SF_API + "print_batch_labels",
		args: { serial_nos: JSON.stringify(serials) },
		freeze: false,
	})
		.then((r) => {
			const html = r.message;
			if (!html) {
				this.toast("Không có dữ liệu in", "error");
				return;
			}
			const blob = new Blob([html], { type: "text/html" });
			const url = URL.createObjectURL(blob);
			this.toast("Đang in " + serials.length + " nhãn barcode");
			sfAudio.scanSuccess();
			window.open(url, "_blank");
		})
		.catch(() => {
			this.toast("Lỗi khi lấy dữ liệu in", "error");
		});
};

SF.showCompleteOverlay = function (workOrder) {
	const $overlay = $(`
		<div class="sf-complete-overlay">
			<div class="sf-complete-overlay__check">\u2713</div>
			<div class="sf-complete-overlay__text">Hoàn thành!</div>
		</div>
	`);
	$("body").append($overlay);
	setTimeout(() => {
		$overlay.remove();
		location.hash = "#job-cards/" + encodeURIComponent(workOrder);
	}, 2000);
};

SF.showConfirmDialog = function (title, onConfirm, confirmLabel) {
	const okText = confirmLabel || "X\u00E1c nh\u1EADn";
	const titleHTML = frappe.utils.escape_html(title).replace(/\n/g, "<br>");
	const $dialog = $(`
		<div class="sf-dialog-overlay">
			<div class="sf-dialog">
				<div class="sf-dialog__title">${titleHTML}</div>
				<div class="sf-dialog__actions">
					<button class="sf-btn sf-btn--outline sf-dialog__cancel">H\u1EE7y</button>
					<button class="sf-btn sf-btn--primary sf-dialog__ok">${frappe.utils.escape_html(okText)}</button>
				</div>
			</div>
		</div>
	`);
	$("body").append($dialog);
	$dialog.find(".sf-dialog__cancel").on("click", () => $dialog.remove());
	$dialog.find(".sf-dialog__ok").on("click", () => {
		$dialog.remove();
		onConfirm();
	});
};

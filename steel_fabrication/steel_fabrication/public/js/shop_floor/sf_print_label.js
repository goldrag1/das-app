// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen, this.toast
window.SF = window.SF || {};

SF.showPrintLabel = function () {
	this._printCategory = "";
	this._selectedSerials = []; // {serial_no, item_name, item_code, qty}
	this._searchTimer = null;

	this.$screen.html(`
		<button class="sf-back" onclick="location.hash='#/'">\u2190 Quay lại</button>
		<div class="sf-subtitle">IN NHÃN</div>

		<div class="sf-cat-row">
			<button class="sf-cat-btn sf-cat-btn--active" data-cat="">TẤT CẢ</button>
			<button class="sf-cat-btn" data-cat="NVL">NVL</button>
			<button class="sf-cat-btn" data-cat="THÀNH PHẨM">THÀNH PHẨM</button>
			<button class="sf-cat-btn" data-cat="PHẾ LIỆU">PHẾ LIỆU</button>
		</div>

		<div class="sf-scan-row" style="position:relative;">
			<input type="text" class="sf-input" id="sf-serial-input"
				placeholder="Gõ số seri hoặc tên mặt hàng..." inputmode="text"
				autocomplete="off">
			<button class="sf-scan-btn" id="sf-scan-cam">📷</button>
			<div class="sf-autocomplete-list" id="sf-serial-suggestions"
				style="display:none; position:absolute; top:100%; left:0; right:0;
				z-index:50; background:#fff; border:1px solid #ddd;
				border-radius:0 0 8px 8px; max-height:300px; overflow-y:auto;
				box-shadow:0 4px 12px rgba(0,0,0,0.15);"></div>
		</div>

		<div id="sf-selected-serials" style="margin:8px 0;"></div>

		<div id="sf-print-summary" style="display:none; padding:8px 12px;
			background:#f0f7ff; border-radius:8px; margin-bottom:8px;
			font-size:14px; color:#333; text-align:center;">
		</div>

		<div class="sf-print-row" style="display:flex; gap:8px; align-items:center;">
			<button class="sf-btn sf-btn--primary sf-btn--disabled" id="sf-print-btn"
				style="flex:1; min-height:48px; font-size:16px;">IN NHÃN</button>
			<button class="sf-btn" id="sf-clear-btn"
				style="min-height:48px; background:#f5f5f5; color:#666; border:1px solid #ddd;
				display:none;">XÓA TẤT CẢ</button>
		</div>
	`);

	// Category buttons
	this.$screen.find(".sf-cat-btn").on("click", (e) => {
		this._printCategory = $(e.currentTarget).data("cat");
		this.$screen.find(".sf-cat-btn").removeClass("sf-cat-btn--active");
		$(e.currentTarget).addClass("sf-cat-btn--active");
		const q = this.$screen.find("#sf-serial-input").val().trim();
		if (q.length >= 2) SF._searchSerialForPrint.call(this, q);
	});

	// Serial input — live search with debounce
	this.$screen.find("#sf-serial-input").on("input", (e) => {
		clearTimeout(this._searchTimer);
		const q = $(e.target).val().trim();
		if (q.length < 2) {
			this.$screen.find("#sf-serial-suggestions").hide();
			return;
		}
		this._searchTimer = setTimeout(() => SF._searchSerialForPrint.call(this, q), 300);
	});

	// Serial input — on Enter, select first suggestion or do exact lookup
	this.$screen.find("#sf-serial-input").on("keydown", (e) => {
		if (e.key === "Enter") {
			e.preventDefault();
			const $first = this.$screen.find("#sf-serial-suggestions .sf-suggestion-item").first();
			if ($first.length) {
				$first.trigger("click");
			} else {
				SF._addSerialByName.call(this, this.$screen.find("#sf-serial-input").val().trim());
			}
		}
	});

	// Hide suggestions when clicking outside
	$(document).on("click.sf-print-ac", (e) => {
		if (!$(e.target).closest("#sf-serial-input, #sf-serial-suggestions").length) {
			this.$screen.find("#sf-serial-suggestions").hide();
		}
	});

	// Camera button
	this.$screen.find("#sf-scan-cam").on("click", () => {
		SF._addSerialByName.call(this, this.$screen.find("#sf-serial-input").val().trim());
	});

	// Print button
	this.$screen.find("#sf-print-btn").on("click", () => {
		if (!this._selectedSerials.length) return;
		SF.printLabel.call(this);
	});

	// Clear all button
	this.$screen.find("#sf-clear-btn").on("click", () => {
		this._selectedSerials = [];
		SF._renderSelectedSerials.call(this);
	});
};

SF._searchSerialForPrint = function (query) {
	sfCall({
		method: SF_API + "search_serial_for_print",
		args: { query: query, category: this._printCategory },
		freeze: false,
	}).then((r) => {
		const results = r.message || [];
		const $list = this.$screen.find("#sf-serial-suggestions");
		if (!results.length) {
			$list
				.html(
					'<div style="padding:12px;color:#888;text-align:center;">Không tìm thấy</div>',
				)
				.show();
			return;
		}
		let html = "";
		const alreadySelected = this._selectedSerials.map((s) => s.serial_no);
		for (const item of results) {
			const isSelected = alreadySelected.includes(item.serial_no);
			const weightInfo = item.remaining_weight
				? `<span style="color:#888;font-size:12px;"> | ${item.remaining_weight} kg</span>`
				: "";
			const statusColor = item.status === "Active" ? "#28a745" : "#888";
			const selectedMark = isSelected
				? '<span style="color:#28a745;font-size:16px;float:right;">✓</span>'
				: "";
			html += `
				<div class="sf-suggestion-item" data-serial="${frappe.utils.escape_html(item.serial_no)}"
					data-item-name="${frappe.utils.escape_html(item.item_name || item.item_code)}"
					data-item-code="${frappe.utils.escape_html(item.item_code)}"
					style="padding:10px 14px; cursor:pointer; border-bottom:1px solid #f0f0f0;
					${isSelected ? "background:#f0fff0;" : ""}">
					<div style="font-weight:600; font-size:14px;">
						${selectedMark}
						<span style="color:${statusColor};">●</span>
						${frappe.utils.escape_html(item.serial_no)}
					</div>
					<div style="font-size:12px; color:#555;">
						${frappe.utils.escape_html(item.item_name || item.item_code)}${weightInfo}
					</div>
					<div style="font-size:11px; color:#999;">
						${frappe.utils.escape_html(item.item_group ? item.item_group + " · " : "")}${frappe.utils.escape_html(item.warehouse || "Chưa có kho")}
					</div>
				</div>
			`;
		}
		$list.html(html).show();

		$list.find(".sf-suggestion-item").on("click", (e) => {
			const $el = $(e.currentTarget);
			const serial = $el.data("serial");
			const itemName = $el.data("item-name");
			const itemCode = $el.data("item-code");
			SF._toggleSerial.call(this, serial, itemName, itemCode);
			// Re-render suggestions to update checkmarks
			SF._searchSerialForPrint.call(
				this,
				this.$screen.find("#sf-serial-input").val().trim(),
			);
			// Keep input focused for quick multi-select
			this.$screen.find("#sf-serial-input").focus();
		});

		$list
			.find(".sf-suggestion-item")
			.on("mouseenter touchstart", function () {
				$(this).css(
					"background",
					$(this).css("background-color") === "rgb(240, 255, 240)"
						? "#e0ffe0"
						: "#f5f7fa",
				);
			})
			.on("mouseleave touchend", function () {
				$(this).css("background", "");
			});
	});
};

SF._toggleSerial = function (serialNo, itemName, itemCode) {
	const idx = this._selectedSerials.findIndex((s) => s.serial_no === serialNo);
	if (idx >= 0) {
		this._selectedSerials.splice(idx, 1);
		sfAudio.scanError();
	} else {
		this._selectedSerials.push({
			serial_no: serialNo,
			item_name: itemName || itemCode,
			item_code: itemCode,
			qty: 1,
		});
		sfAudio.scanSuccess();
	}
	SF._renderSelectedSerials.call(this);
};

SF._addSerialByName = function (serial) {
	if (!serial) return;
	if (this._selectedSerials.find((s) => s.serial_no === serial)) {
		this.toast("Đã có trong danh sách", "warning");
		return;
	}
	sfCall({
		method: SF_API + "get_serial_info",
		args: { serial_no: serial },
		freeze: false,
	})
		.then((r) => {
			const d = r.message;
			sfAudio.scanSuccess();
			this._selectedSerials.push({
				serial_no: d.serial_no,
				item_name: d.item_name || d.item_code,
				item_code: d.item_code,
				qty: 1,
			});
			SF._renderSelectedSerials.call(this);
			this.$screen.find("#sf-serial-input").val("").focus();
			this.$screen.find("#sf-serial-suggestions").hide();
		})
		.catch(() => {
			sfAudio.scanError();
			this.toast("Không tìm thấy: " + serial, "error");
		});
};

SF._renderSelectedSerials = function () {
	const $container = this.$screen.find("#sf-selected-serials");
	const $summary = this.$screen.find("#sf-print-summary");
	const $printBtn = this.$screen.find("#sf-print-btn");
	const $clearBtn = this.$screen.find("#sf-clear-btn");

	if (!this._selectedSerials.length) {
		$container.html("");
		$summary.hide();
		$printBtn.addClass("sf-btn--disabled").text("IN NHÃN");
		$clearBtn.hide();
		return;
	}

	let totalLabels = 0;
	let html = "";
	this._selectedSerials.forEach((s, i) => {
		totalLabels += s.qty;
		html += `
			<div style="display:flex; align-items:center; gap:8px; padding:8px 10px;
				background:#fff; border:1px solid #e0e0e0; border-radius:8px; margin-bottom:6px;">
				<div style="flex:1; min-width:0;">
					<div style="font-weight:600; font-size:13px; white-space:nowrap;
						overflow:hidden; text-overflow:ellipsis;">
						${frappe.utils.escape_html(s.serial_no)}
					</div>
					<div style="font-size:11px; color:#888; white-space:nowrap;
						overflow:hidden; text-overflow:ellipsis;">
						${frappe.utils.escape_html(s.item_name)}
					</div>
				</div>
				<div style="display:flex; align-items:center; gap:4px; flex-shrink:0;">
					<button class="sf-serial-qty-btn" data-idx="${i}" data-action="minus"
						style="width:32px; height:32px; border:1px solid #ddd; border-radius:6px;
						background:#f8f8f8; font-size:18px; cursor:pointer; display:flex;
						align-items:center; justify-content:center;">−</button>
					<span style="min-width:24px; text-align:center; font-weight:600;
						font-size:14px;" id="sf-sq-${i}">${s.qty}</span>
					<button class="sf-serial-qty-btn" data-idx="${i}" data-action="plus"
						style="width:32px; height:32px; border:1px solid #ddd; border-radius:6px;
						background:#f8f8f8; font-size:18px; cursor:pointer; display:flex;
						align-items:center; justify-content:center;">+</button>
				</div>
				<button class="sf-serial-remove-btn" data-idx="${i}"
					style="width:32px; height:32px; border:none; background:#fee; color:#d33;
					border-radius:6px; font-size:16px; cursor:pointer; flex-shrink:0;
					display:flex; align-items:center; justify-content:center;">✕</button>
			</div>
		`;
	});
	$container.html(html);
	$summary
		.html(
			`<strong>${this._selectedSerials.length}</strong> seri đã chọn · <strong>${totalLabels}</strong> nhãn sẽ in`,
		)
		.show();
	$printBtn.removeClass("sf-btn--disabled").html(`IN ${totalLabels} NHÃN`);
	$clearBtn.show();

	// Qty +/- buttons
	$container.find(".sf-serial-qty-btn").on("click", (e) => {
		const idx = parseInt($(e.currentTarget).data("idx"));
		const action = $(e.currentTarget).data("action");
		if (action === "plus") {
			this._selectedSerials[idx].qty++;
		} else {
			if (this._selectedSerials[idx].qty > 1) {
				this._selectedSerials[idx].qty--;
			}
		}
		SF._renderSelectedSerials.call(this);
	});

	// Remove button
	$container.find(".sf-serial-remove-btn").on("click", (e) => {
		const idx = parseInt($(e.currentTarget).data("idx"));
		this._selectedSerials.splice(idx, 1);
		SF._renderSelectedSerials.call(this);
	});
};

SF.printLabel = function () {
	if (!this._selectedSerials.length) return;

	// Build flat array: each serial repeated by its qty
	const serials = [];
	this._selectedSerials.forEach((s) => {
		for (let i = 0; i < s.qty; i++) {
			serials.push(s.serial_no);
		}
	});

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
			this.toast("Đang in " + serials.length + " nhãn");
			sfAudio.scanSuccess();
			window.open(url, "_blank");
		})
		.catch(() => {
			this.toast("Lỗi khi in nhãn", "error");
		});
};

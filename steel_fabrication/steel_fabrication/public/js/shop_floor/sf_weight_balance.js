// Requires ShopFloorApp context via .call(this)
// Uses: this.$screen
window.SF = window.SF || {};

SF._updateWeightBalance = function () {
	const wb = this.$screen.find("#sf-weight-balance-live");
	if (!wb.length) return;

	// Input weight: sum of remaining weights from scanned NVL
	let inputWeight = 0;
	if (this._jcdData && this._jcdData.input_materials) {
		this._jcdData.input_materials.forEach(function (m) {
			inputWeight += window.flt(m.remaining_weight || m.original_weight || 0);
		});
	}

	// TP weight from completed qty
	let tpWeight = 0;
	const completedQty = parseFloat(this.$screen.find("#sf-completed-qty").val()) || 0;
	if (this._jcdData && this._jcdData.bom_outputs) {
		const mainOutput = this._jcdData.bom_outputs.find(function (o) {
			return o.is_main;
		});
		if (mainOutput && this._jcdData.for_quantity) {
			const weightPerUnit =
				(inputWeight || mainOutput.qty || 0) / (this._jcdData.for_quantity || 1);
			tpWeight = window.flt(completedQty * weightPerUnit, 1);
		}
	}
	if (!tpWeight && completedQty > 0 && inputWeight > 0) {
		tpWeight = window.flt(inputWeight * (completedQty / (this._jcdData.for_quantity || 1)), 1);
	}

	// Scrap weight from scrap inputs
	let scrapWeight = 0;
	this.$screen.find(".sf-scrap-qty-input").each(function () {
		scrapWeight += parseFloat($(this).val()) || 0;
	});
	if (!scrapWeight) {
		scrapWeight = parseFloat(this.$screen.find("#sf-scrap-kg").val()) || 0;
	}

	// Loss
	const loss = window.flt(inputWeight - tpWeight - scrapWeight, 1);

	// Update display
	wb.find("#sf-wb-input-val").text(window.flt(inputWeight, 1));
	wb.find("#sf-wb-tp-val").text(window.flt(tpWeight, 1));
	wb.find("#sf-wb-pl-val").text(window.flt(scrapWeight, 1));
	wb.find("#sf-wb-loss-val").text(window.flt(Math.abs(loss), 1));

	// Status
	const pct = inputWeight > 0 ? (Math.abs(loss) / inputWeight) * 100 : 0;
	const statusEl = wb.find("#sf-wb-status");
	if (inputWeight <= 0) {
		statusEl.html('<span style="color:#999">Chưa có dữ liệu đầu vào</span>');
	} else if (pct < 1) {
		statusEl.html('<span style="color:var(--sf-success)">✅ Cân bằng</span>');
	} else {
		statusEl.html(
			'<span style="color:var(--sf-warning)">⚠️ Chênh lệch ' +
				window.flt(Math.abs(loss), 1) +
				" kg (" +
				window.flt(pct, 1) +
				"%)</span>",
		);
	}
};

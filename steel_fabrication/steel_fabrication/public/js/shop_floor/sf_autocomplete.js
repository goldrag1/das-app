// ─── Autocomplete Helper ────────────────────────────────────────────
window.sfAutocomplete = function (inputEl, searchMethod, onSelect, formatResult) {
	let dropdown = document.createElement("div");
	dropdown.className = "sf-autocomplete-dropdown";
	dropdown.style.display = "none";
	inputEl.parentElement.style.position = "relative";
	inputEl.parentElement.appendChild(dropdown);

	let debounceTimer = null;

	inputEl.addEventListener("input", function () {
		clearTimeout(debounceTimer);
		let val = this.value.trim();
		if (val.length < 1) {
			dropdown.style.display = "none";
			return;
		}
		debounceTimer = setTimeout(function () {
			frappe.call({
				method: searchMethod,
				args: { query: val },
				callback: function (r) {
					if (!r.message || r.message.length === 0) {
						dropdown.style.display = "none";
						return;
					}
					dropdown.innerHTML = r.message
						.map(function (item, idx) {
							return (
								'<div class="sf-ac-item" data-idx="' +
								idx +
								'">' +
								formatResult(item) +
								"</div>"
							);
						})
						.join("");
					dropdown.style.display = "block";
					dropdown._results = r.message;
				},
			});
		}, 250);
	});

	dropdown.addEventListener("click", function (e) {
		let item = e.target.closest(".sf-ac-item");
		if (item) {
			let idx = parseInt(item.dataset.idx);
			let selected = dropdown._results[idx];
			onSelect(selected);
			dropdown.style.display = "none";
		}
	});

	// Also handle touchend for tablet support
	dropdown.addEventListener("touchend", function (e) {
		let item = e.target.closest(".sf-ac-item");
		if (item) {
			e.preventDefault();
			let idx = parseInt(item.dataset.idx);
			let selected = dropdown._results[idx];
			onSelect(selected);
			dropdown.style.display = "none";
		}
	});

	// Close dropdown on blur (with delay for click)
	inputEl.addEventListener("blur", function () {
		setTimeout(function () {
			dropdown.style.display = "none";
		}, 200);
	});
};

window.formatElapsed = function (seconds) {
	const h = Math.floor(seconds / 3600);
	const m = Math.floor((seconds % 3600) / 60);
	const s = Math.floor(seconds % 60);
	return (
		String(h).padStart(2, "0") +
		":" +
		String(m).padStart(2, "0") +
		":" +
		String(s).padStart(2, "0")
	);
};

window.flt = function (v, precision) {
	const val = parseFloat(v);
	if (isNaN(val)) return 0;
	if (precision !== undefined) {
		return parseFloat(val.toFixed(precision));
	}
	return val;
};

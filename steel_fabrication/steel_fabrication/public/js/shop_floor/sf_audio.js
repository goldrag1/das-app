// ─── Audio Feedback ─────────────────────────────────────────────────
window.sfAudio = {
	_ctx: null,
	_getCtx() {
		if (!this._ctx) {
			this._ctx = new (window.AudioContext || window.webkitAudioContext)();
		}
		return this._ctx;
	},
	_beep(freq, duration) {
		const ctx = this._getCtx();
		const osc = ctx.createOscillator();
		const gain = ctx.createGain();
		osc.connect(gain);
		gain.connect(ctx.destination);
		osc.frequency.value = freq;
		gain.gain.value = 0.3;
		osc.start(ctx.currentTime);
		osc.stop(ctx.currentTime + duration / 1000);
	},
	scanSuccess() {
		this._beep(440, 100);
	},
	scanError() {
		const ctx = this._getCtx();
		const now = ctx.currentTime;
		const osc1 = ctx.createOscillator();
		const gain1 = ctx.createGain();
		osc1.connect(gain1);
		gain1.connect(ctx.destination);
		osc1.frequency.value = 220;
		gain1.gain.value = 0.3;
		osc1.start(now);
		osc1.stop(now + 0.1);

		const osc2 = ctx.createOscillator();
		const gain2 = ctx.createGain();
		osc2.connect(gain2);
		gain2.connect(ctx.destination);
		osc2.frequency.value = 220;
		gain2.gain.value = 0.3;
		osc2.start(now + 0.15);
		osc2.stop(now + 0.25);
	},
	woComplete() {
		const ctx = this._getCtx();
		const now = ctx.currentTime;
		[440, 660, 880].forEach((freq, i) => {
			const osc = ctx.createOscillator();
			const gain = ctx.createGain();
			osc.connect(gain);
			gain.connect(ctx.destination);
			osc.frequency.value = freq;
			gain.gain.value = 0.3;
			osc.start(now + i * 0.15);
			osc.stop(now + i * 0.15 + 0.12);
		});
	},
};

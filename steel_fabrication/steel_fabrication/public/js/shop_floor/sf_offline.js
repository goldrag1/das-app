// ─── IndexedDB for Offline Queue ────────────────────────────────────
window.sfDB = {
	_db: null,
	async open() {
		if (this._db) return this._db;
		return new Promise((resolve, reject) => {
			const req = indexedDB.open("sf_shop_floor", 1);
			req.onupgradeneeded = (e) => {
				const db = e.target.result;
				if (!db.objectStoreNames.contains("queue")) {
					db.createObjectStore("queue", {
						keyPath: "id",
						autoIncrement: true,
					});
				}
			};
			req.onsuccess = (e) => {
				this._db = e.target.result;
				resolve(this._db);
			};
			req.onerror = () => reject(req.error);
		});
	},
	async enqueue(action, data) {
		const db = await this.open();
		return new Promise((resolve, reject) => {
			const tx = db.transaction("queue", "readwrite");
			tx.objectStore("queue").add({
				action,
				data,
				ts: Date.now(),
			});
			tx.oncomplete = () => resolve();
			tx.onerror = () => reject(tx.error);
		});
	},
	async getAll() {
		const db = await this.open();
		return new Promise((resolve, reject) => {
			const tx = db.transaction("queue", "readonly");
			const req = tx.objectStore("queue").getAll();
			req.onsuccess = () => resolve(req.result);
			req.onerror = () => reject(req.error);
		});
	},
	async remove(id) {
		const db = await this.open();
		return new Promise((resolve, reject) => {
			const tx = db.transaction("queue", "readwrite");
			tx.objectStore("queue").delete(id);
			tx.oncomplete = () => resolve();
			tx.onerror = () => reject(tx.error);
		});
	},
};

// ─── Service Worker Registration ────────────────────────────────────
if ("serviceWorker" in navigator) {
	navigator.serviceWorker
		.register(
			"/api/method/steel_fabrication.steel_fabrication.page.shop_floor.shop_floor.sw_js",
			{
				scope: "/app/shop-floor",
			},
		)
		.catch(() => {
			// Service worker registration failed — page works without it
		});
}

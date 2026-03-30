// ─── CSRF Token Refresh Wrapper ─────────────────────────────────────
window.sfCall = function (opts) {
	return new Promise((resolve, reject) => {
		frappe.call({
			...opts,
			callback: (r) => resolve(r),
			error: (r) => {
				if (r && r.status === 403) {
					// Refresh CSRF and retry
					frappe.xcall("frappe.auth.get_csrf_token").then((token) => {
						frappe.csrf_token = token;
						frappe.call({
							...opts,
							callback: (r2) => resolve(r2),
							error: (r2) => reject(r2),
						});
					});
				} else {
					reject(r);
				}
			},
		});
	});
};

// ─── API path prefix ────────────────────────────────────────────────
window.SF_API = "steel_fabrication.steel_fabrication.page.shop_floor.shop_floor.";

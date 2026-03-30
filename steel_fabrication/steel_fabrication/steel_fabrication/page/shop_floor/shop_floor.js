/**
 * Shop Floor — Loader + App Shell
 *
 * All screen logic lives in public/js/shop_floor/sf_*.js modules,
 * loaded via frappe.require(). This file only contains the page
 * bootstrap, routing, and core app infrastructure (toast, timer,
 * offline queue sync).
 */

frappe.pages["shop-floor"].on_page_load = function (wrapper) {
	const base = "/assets/steel_fabrication/js/shop_floor/";
	const modules = [
		"sf_utils.js",
		"sf_audio.js",
		"sf_offline.js",
		"sf_api.js",
		"sf_autocomplete.js",
		"sf_dashboard.js",
		"sf_work_orders.js",
		"sf_job_card_list.js",
		"sf_job_card_detail.js",
		"sf_post_operation.js",
		"sf_print_label.js",
		"sf_weight_balance.js",
		"sf_cutting_plan_list.js",
		"sf_cutting_plan_detail.js",
		"sf_cutting_plan_complete.js",
		"sf_cutting_plan_create.js",
	];

	frappe.require(
		modules.map((m) => base + m),
		() => {
			// Hide navbar/sidebar
			document.body.classList.add("sf-page");

			frappe.ui.make_app_page({
				parent: wrapper,
				title: "",
				single_column: true,
			});

			const page = wrapper.page;
			const $parent = $(page.body);
			$parent.html(frappe.render_template("shop_floor"));

			// Initialize app
			const app = new ShopFloorApp($parent);
			app.init();

			// Cleanup on page hide
			$(wrapper).on("page-change", function () {
				document.body.classList.remove("sf-page");
			});
		},
	);
};

frappe.pages["shop-floor"].on_page_show = function () {
	document.body.classList.add("sf-page");
};

// ─── Main App (shell only — screens delegated to SF.*) ──────────────
window.ShopFloorApp = class ShopFloorApp {
	constructor($parent) {
		this.$parent = $parent;
		this.$screen = $parent.find("#sf-screen");
		this.$toast = $parent.find("#sf-toast");
		this.$offlineBar = $parent.find("#sf-offline-bar");
		this.$queueCount = $parent.find("#sf-queue-count");
		this._toastTimer = null;
		this._timerInterval = null;
	}

	init() {
		$(window).on("hashchange", () => this.route());
		this.route();

		window.addEventListener("online", () => this.onOnline());
		window.addEventListener("offline", () => this.onOffline());
		if (!navigator.onLine) this.onOffline();

		sfDB.open();
	}

	route() {
		this.stopTimer();
		const hash = (location.hash || "#/").replace(/^#\/?/, "");
		if (hash === "" || hash === "dashboard") {
			SF.showDashboard.call(this);
		} else if (hash === "work-orders") {
			SF.showWorkOrders.call(this);
		} else if (hash.startsWith("job-cards/")) {
			const wo = hash.replace("job-cards/", "");
			SF.showJobCardList.call(this, decodeURIComponent(wo));
		} else if (hash.startsWith("job-card/")) {
			const jc = hash.replace("job-card/", "");
			SF.showJobCardDetail.call(this, decodeURIComponent(jc));
		} else if (hash === "print-label") {
			SF.showPrintLabel.call(this);
		} else if (hash === "cutting-plans") {
			SF.showCuttingPlanList.call(this);
		} else if (hash === "cutting-plan-new") {
			SF.showCuttingPlanCreate.call(this);
		} else if (hash.startsWith("cutting-plan/")) {
			const cp = hash.replace("cutting-plan/", "");
			SF.showCuttingPlanDetail.call(this, decodeURIComponent(cp));
		} else {
			SF.showDashboard.call(this);
		}
	}

	// ─── Toast ───────────────────────────────────────────────────────
	toast(msg, type) {
		clearTimeout(this._toastTimer);
		this.$toast
			.text(msg)
			.removeClass("sf-toast--error")
			.toggleClass("sf-toast--error", type === "error")
			.show();
		this._toastTimer = setTimeout(() => this.$toast.hide(), 2000);
	}

	// ─── Online/Offline ──────────────────────────────────────────────
	onOffline() {
		this.$offlineBar.show();
		this.updateQueueCount();
	}

	async onOnline() {
		await this.syncQueue();
		this.$offlineBar.hide();
	}

	async updateQueueCount() {
		try {
			const items = await sfDB.getAll();
			this.$queueCount.text(items.length);
		} catch (e) {
			// ignore
		}
	}

	async syncQueue() {
		try {
			const items = await sfDB.getAll();
			for (const item of items) {
				try {
					await sfCall({
						method: SF_API + item.action,
						args: item.data,
						freeze: false,
					});
					await sfDB.remove(item.id);
				} catch (e) {
					// keep in queue
				}
			}
			this.updateQueueCount();
		} catch (e) {
			// ignore
		}
	}

	// ─── Timer ───────────────────────────────────────────────────────
	startTimer(fromTimeStr) {
		this.stopTimer();
		const fromTime = new Date(fromTimeStr);
		const $el = this.$screen.find("#sf-timer-display");

		const tick = () => {
			const elapsed = Math.max(0, Math.floor((Date.now() - fromTime.getTime()) / 1000));
			$el.text(formatElapsed(elapsed));
		};
		tick();
		this._timerInterval = setInterval(tick, 1000);
	}

	stopTimer() {
		if (this._timerInterval) {
			clearInterval(this._timerInterval);
			this._timerInterval = null;
		}
	}
};

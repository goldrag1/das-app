frappe.pages["app-store"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: "App Store",
		single_column: true,
	});
	new AppStore(page);
};

const APP_ICONS = {
	hrms: "\u{1F465}",
	webshop: "\u{1F6D2}",
	helpdesk: "\u{1F3AB}",
	raven: "\u{1F4AC}",
	wiki: "\u{1F4D6}",
	erpnext: "\u{1F4CA}",
	frappe: "\u{2699}\uFE0F",
	telephony: "\u{1F4DE}",
	lms: "\u{1F393}",
	payments: "\u{1F4B3}",
	insights: "\u{1F50D}",
	crm: "\u{1F4C8}",
	drive: "\u{1F4C1}",
	builder: "\u{1F3D7}\uFE0F",
	gameplan: "\u{1F3AF}",
	print_designer: "\u{1F5A8}\uFE0F",
	lending: "\u{1F3E6}",
	india_compliance: "\u{1F1EE}\u{1F1F3}",
	healthcare: "\u{1F3E5}",
	education: "\u{1F4DA}",
	non_profit: "\u{1F91D}",
	posawesome: "\u{1F4B0}",
	frappe_whatsapp: "\u{1F4F1}",
	setup_for_vn: "\u{1F1FB}\u{1F1F3}",
	erpnext_germany: "\u{1F1E9}\u{1F1EA}",
	erpnext_france: "\u{1F1EB}\u{1F1F7}",
	attendance_matrix: "\u{1F4CB}",
};

function get_icon(app_name, icon_url, title) {
	if (icon_url && icon_url.startsWith("http")) {
		return `<img src="${frappe.utils.escape_html(icon_url)}" alt="${frappe.utils.escape_html(app_name)}" style="width:48px;height:48px;border-radius:var(--ns-radius-lg);object-fit:cover;">`;
	}
	if (APP_ICONS[app_name]) {
		return APP_ICONS[app_name];
	}
	// Letter avatar fallback
	const letter = (title || app_name || "A").charAt(0).toUpperCase();
	return `<span class="ns-letter-avatar">${letter}</span>`;
}

function format_count(n) {
	if (n >= 1000) return (n / 1000).toFixed(1).replace(/\.0$/, "") + "k";
	return String(n);
}

function trust_class(tier) {
	if (tier === "Frappe Official") return "trust-frappe-official";
	if (tier === "Verified") return "trust-verified";
	if (tier === "Local") return "trust-local";
	return "trust-community";
}

function badge_class(tier) {
	if (tier === "Frappe Official") return "frappe-official";
	if (tier === "Verified") return "verified";
	if (tier === "Local") return "local";
	return "community";
}

function badge_label(tier) {
	if (tier === "Frappe Official") return "FRAPPE";
	return tier;
}

function render_stars(rating, size) {
	const cls = size === "input" ? "ns-star-input" : "ns-star";
	let html = '<span class="ns-stars">';
	for (let i = 1; i <= 5; i++) {
		const filled = i <= Math.round(rating) ? " filled" : "";
		html += `<span class="${cls}${filled}" data-star="${i}">\u2605</span>`;
	}
	html += "</span>";
	return html;
}

function format_date(dateStr) {
	if (!dateStr) return "";
	const d = new Date(dateStr);
	return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

function health_badge_html(status) {
	if (!status) return "";
	const map = {
		Healthy: { cls: "ns-health-green", label: "\u25CF Healthy" },
		Attention: { cls: "ns-health-yellow", label: "\u25CF Attention" },
		Issues: { cls: "ns-health-red", label: "\u25CF Issues" },
	};
	const info = map[status] || map["Healthy"];
	return `<span class="ns-health-badge ${info.cls}">${info.label}</span>`;
}

function render_scan_badge(app) {
	if (app.integrity_status === "Flagged") {
		return '<span class="ns-scan-badge ns-scan-changed">\u26A0 CHANGED</span>';
	}
	if (app.ai_scan_ran || app.ai_scanned) {
		return '<span class="ns-scan-badge ns-scan-ai">\u2713 AI SCANNED</span>';
	}
	if (app.approved_commit_hash) {
		return '<span class="ns-scan-badge ns-scan-lint">LINT</span>';
	}
	return "";
}

class AppStore {
	constructor(page) {
		this.page = page;
		this.currentTab = "today";
		this.catalog = [];
		this.categories = [];
		this.filteredCatalog = [];
		this.activeCategory = null;
		this.searchQuery = "";
		this.searchTimer = null;
		this.$root = null;
		this.detailApp = null;
		this.bundles = [];
		this.installProgress = {};
		this.reviews = {};
		this.healthStatuses = [];
		this.healthMap = {};
		this.updates = [];
		this.recommendations = [];
		this.changelog = [];
		this.detailScreenshots = [];
		this.detailReviews = null;
		this.reviewFormOpen = false;
		this.reviewRating = 0;
		this.licenses = {};
		this.featuredListings = [];
		this.spotlight = null;

		this.init();
	}

	async init() {
		this.$root = $(this.page.body).find("#app-store-root");
		if (!this.$root.length) {
			this.$root = $('<div id="app-store-root"></div>').appendTo(this.page.body);
		}
		this.$root.addClass("ns-app-store");
		this.render_skeleton();
		await this.load_catalog();
		this.render();
		this.setup_realtime();
	}

	// ------------------------------------------------------------------
	// Data
	// ------------------------------------------------------------------

	async load_catalog() {
		try {
			const [r, cr, br] = await Promise.all([
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_catalog",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_app_categories",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_bundles",
					freeze: false,
				}),
			]);

			this.catalog = r.message || [];
			this.filteredCatalog = [...this.catalog];
			this.categories = cr.message || [];
			this.bundles = br.message || [];

			// Load supplementary data in parallel (non-blocking)
			this._load_supplementary();
		} catch (e) {
			frappe.msgprint({
				title: __("Error"),
				message: __("Failed to load the app catalog. Please try again."),
				indicator: "red",
			});
			this.catalog = [];
			this.filteredCatalog = [];
			this.categories = [];
			this.bundles = [];
		}
	}

	async _load_supplementary() {
		try {
			const promises = [
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_health_statuses",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_changelog_feed",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_app_recommendations",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_app_updates",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_featured_listings",
					freeze: false,
				}),
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.get_developer_spotlight",
					freeze: false,
				}),
			];

			const [hr, clr, recr, upr, flr, slr] = await Promise.all(promises);

			this.healthStatuses = hr.message || [];
			this.healthMap = {};
			for (const h of this.healthStatuses) {
				this.healthMap[h.app_name] = h;
			}

			this.changelog = clr.message || [];
			this.recommendations = recr.message || [];
			this.updates = upr.message || [];
			this.featuredListings = flr.message || [];
			this.spotlight = slr.message || null;

			// Load license status for paid installed apps
			await this._load_licenses();

			// Re-render to show supplementary data
			this.render();
		} catch (e) {
			// Supplementary data is optional — don't break the UI
			console.warn("Failed to load supplementary data:", e);
		}
	}

	async _load_licenses() {
		const paidInstalled = this.catalog.filter(
			(a) => a.is_installed && a.pricing_type === "Paid",
		);
		if (!paidInstalled.length) return;

		const checks = paidInstalled.map((a) =>
			frappe
				.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.check_license",
					args: { app_name: a.app_name },
					freeze: false,
				})
				.then((r) => {
					if (r.message) {
						this.licenses[a.app_name] = r.message;
					}
				})
				.catch(() => {}),
		);
		await Promise.all(checks);
	}

	async _load_detail_reviews(app_name) {
		try {
			const r = await frappe.call({
				method: "nextstar_apps_store.nextstar_apps_store.api.get_app_reviews",
				args: { app_name },
				freeze: false,
			});
			this.detailReviews = r.message || { reviews: [], total: 0, average_rating: 0 };
		} catch (e) {
			this.detailReviews = { reviews: [], total: 0, average_rating: 0 };
		}
	}

	// ------------------------------------------------------------------
	// Rendering
	// ------------------------------------------------------------------

	render() {
		const html = `
			${this.render_tab_nav()}
			<div class="ns-tab-content">
				${this.render_current_tab()}
			</div>
			${this.render_detail_panel()}
		`;
		this.$root.html(html);
		this.bind_events();
	}

	render_tab_nav() {
		const tabs = [
			{ key: "today", label: "Today" },
			{ key: "apps", label: "Apps" },
			{ key: "updates", label: "Updates" },
			{ key: "installed", label: "Installed" },
		];

		const updateCount = this.updates.length;
		const btns = tabs
			.map((t) => {
				const badge =
					t.key === "updates" && updateCount > 0
						? ` <span class="ns-tab-badge">${updateCount}</span>`
						: "";
				return `<button class="ns-tab-btn ${t.key === this.currentTab ? "active" : ""}"
					data-tab="${t.key}" role="tab"
					aria-selected="${t.key === this.currentTab}"
					tabindex="${t.key === this.currentTab ? "0" : "-1"}">${t.label}${badge}</button>`;
			})
			.join("");
		return `<nav class="ns-tab-nav" role="tablist">${btns}</nav>`;
	}

	render_current_tab() {
		switch (this.currentTab) {
			case "today":
				return this.render_today_tab();
			case "apps":
				return this.render_apps_tab();
			case "updates":
				return this.render_updates_tab();
			case "installed":
				return this.render_installed_tab();
			default:
				return this.render_today_tab();
		}
	}

	// ------------------------------------------------------------------
	// Today Tab
	// ------------------------------------------------------------------

	render_today_tab() {
		if (!this.catalog.length) {
			return this.render_empty_state();
		}

		// Show banner if catalog is from static fallback (no registry configured)
		const hasStaticFallback = this.catalog.some((a) => a.source === "static_fallback");
		const fallbackBanner = hasStaticFallback
			? `<div class="ns-fallback-banner">
				<span class="ns-fallback-banner-icon">\u2139\uFE0F</span>
				Connect to a registry for live app data
			</div>`
			: "";

		// Use featured app as hero if available, else first catalog app
		const featuredApp = this._get_featured_hero();
		const hero = featuredApp || this.catalog[0];
		const topApps = this.catalog.slice(0, 5);

		return `
			${fallbackBanner}
			${this.render_hero_card(hero, !!featuredApp)}
			${this.render_spotlight_card()}
			${this.render_changelog_section()}
			${this.render_bundles_section()}
			${this.render_recommendations_section()}
			<div class="ns-section-header">
				<h2 class="ns-section-subtitle">Top Apps</h2>
			</div>
			<div class="ns-app-grid">
				${topApps.map((app) => this.render_app_card(app)).join("")}
			</div>
		`;
	}

	_get_featured_hero() {
		if (!this.featuredListings || !this.featuredListings.length) return null;
		const featured = this.featuredListings[0];
		const appName = featured.app_name || featured.app;
		return this.catalog.find((a) => a.app_name === appName) || null;
	}

	_is_featured(app_name) {
		return this.featuredListings.some((f) => (f.app_name || f.app) === app_name);
	}

	render_spotlight_card() {
		if (!this.spotlight) return "";
		const s = this.spotlight;
		const devName = frappe.utils.escape_html(s.developer_name || s.developer || "");
		const title = frappe.utils.escape_html(s.title || "Developer Spotlight");
		const desc = frappe.utils.escape_html(s.description || "");
		const appName = s.featured_app || s.app_name || "";
		const appLink = appName
			? `<a href="javascript:void(0)" class="ns-section-link" data-app="${appName}">View App</a>`
			: "";

		return `
			<div class="ns-spotlight-card">
				<div class="ns-spotlight-title">${title}</div>
				<div class="ns-spotlight-desc">${desc}</div>
				<div class="ns-spotlight-developer">by ${devName} ${appLink}</div>
			</div>
		`;
	}

	render_hero_card(app, isFeatured) {
		const heroLabel = isFeatured ? "Featured" : "Popular on Nextstar";
		return `
			<div class="ns-hero-card" tabindex="0" role="button"
				aria-label="${app.title} \u2014 ${heroLabel}"
				data-app="${app.app_name}">
				<div class="ns-hero-label">${heroLabel}</div>
				<div class="ns-hero-title">${frappe.utils.escape_html(app.title)}</div>
				<div class="ns-hero-subtitle">${frappe.utils.escape_html(app.developer_name)}</div>
				<div class="ns-hero-desc">${frappe.utils.escape_html(app.description)}</div>
				<div class="ns-hero-meta">
					<span class="ns-trust-badge ${badge_class(app.trust_tier)}">${badge_label(app.trust_tier)}</span>${render_scan_badge(app)}
					<span class="ns-rating"><span class="ns-rating-star">\u2605</span> ${app.rating}</span>
					<span class="ns-install-count">${format_count(app.install_count)} installs</span>
				</div>
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Changelog Feed Section (Today tab)
	// ------------------------------------------------------------------

	render_changelog_section() {
		if (!this.changelog || !this.changelog.length) return "";

		const entries = this.changelog
			.slice(0, 5)
			.map((entry) => {
				const icon = get_icon(
					entry.app || entry.app_name || "",
					entry.icon_url,
					entry.title,
				);
				const name = frappe.utils.escape_html(
					entry.app || entry.app_name || entry.title || "",
				);
				const version = frappe.utils.escape_html(entry.version || "");
				const date = format_date(entry.release_date);
				const notes = frappe.utils.escape_html(
					(entry.release_notes || "").substring(0, 120),
				);

				return `
				<div class="ns-changelog-entry">
					<div class="ns-changelog-icon">${icon}</div>
					<div class="ns-changelog-info">
						<div>
							<span class="ns-changelog-app">${name}</span>
							${version ? `<span class="ns-changelog-version">${version}</span>` : ""}
							<span class="ns-changelog-date">${date}</span>
						</div>
						${notes ? `<div class="ns-changelog-notes">${notes}</div>` : ""}
					</div>
				</div>
			`;
			})
			.join("");

		return `
			<div class="ns-changelog-section">
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">Recent Updates</h2>
					<a class="ns-section-link ns-go-updates-tab" href="javascript:void(0)">View all updates</a>
				</div>
				${entries}
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Recommendations Section (Today tab)
	// ------------------------------------------------------------------

	render_recommendations_section() {
		if (!this.recommendations || !this.recommendations.length) return "";

		const tiles = this.recommendations
			.map((app) => {
				const reason = frappe.utils.escape_html(
					app.recommendation_reason || "Recommended for you",
				);
				return `
				<div class="ns-app-tile ${trust_class(app.trust_tier || "Community")}" tabindex="0" role="button"
					aria-label="${frappe.utils.escape_html(app.title || app.app_name)} \u2014 Recommended"
					data-app="${app.app_name}">
					<div class="ns-recommended-label">\u2728 Recommended</div>
					<div class="ns-tile-header">
						<div class="ns-tile-icon">${get_icon(app.app_name, app.icon_url, app.title)}</div>
						<div>
							<div class="ns-tile-title">${frappe.utils.escape_html(app.title || app.app_name)}</div>
							<div class="ns-tile-developer">${frappe.utils.escape_html(app.developer_name || "")}</div>
						</div>
					</div>
					<div class="ns-tile-desc">${frappe.utils.escape_html(app.description || reason)}</div>
				</div>
			`;
			})
			.join("");

		return `
			<div class="ns-recommendations-section">
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">Recommended for You</h2>
				</div>
				<div class="ns-scroll-row">
					${tiles}
				</div>
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Bundles Section
	// ------------------------------------------------------------------

	render_bundles_section() {
		if (!this.bundles || !this.bundles.length) return "";

		return `
			<div class="ns-bundles-section">
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">App Bundles</h2>
				</div>
				<div class="ns-bundles-grid">
					${this.bundles.map((b) => this.render_bundle_card(b)).join("")}
				</div>
			</div>
		`;
	}

	render_bundle_card(bundle) {
		const apps = bundle.apps || [];
		const totalApps = apps.length;
		const installedCount = bundle.installed_count || 0;
		const allInstalled = bundle.all_installed;

		const appRows = apps
			.map((app) => {
				const statusCls = app.is_installed ? "installed" : "not-installed";
				const statusIcon = app.is_installed ? "\u2713" : "\u2022";
				return `
					<div class="ns-bundle-app">
						<span class="ns-bundle-app-icon">${get_icon(app.app || "", app.icon_url, app.title)}</span>
						<span class="ns-bundle-app-name">${frappe.utils.escape_html(app.title || app.app || "")}</span>
						<span class="ns-bundle-app-status ${statusCls}">${statusIcon}</span>
					</div>
				`;
			})
			.join("");

		const actionBtn = allInstalled
			? `<button class="ns-btn ns-btn-installed ns-btn-sm" disabled>\u2713 All Installed</button>`
			: `<button class="ns-btn ns-btn-primary ns-btn-sm ns-install-bundle-btn"
				data-bundle="${frappe.utils.escape_html(bundle.bundle_name || "")}">Install All</button>`;

		const countLabel = totalApps === 1 ? `1 app` : `${totalApps} apps`;
		const installedLabel = installedCount > 0 ? ` \u00b7 ${installedCount} installed` : "";

		return `
			<div class="ns-bundle-card" data-bundle="${frappe.utils.escape_html(bundle.bundle_name || "")}">
				<div class="ns-bundle-header">
					<div class="ns-bundle-icon">\u{1F4E6}</div>
					<div>
						<div class="ns-bundle-title">${frappe.utils.escape_html(bundle.title || bundle.bundle_name || "")}</div>
						<div class="ns-bundle-category">${frappe.utils.escape_html(bundle.category || "")}</div>
					</div>
				</div>
				<div class="ns-bundle-desc">${frappe.utils.escape_html(bundle.description || "")}</div>
				<div class="ns-bundle-apps">${appRows}</div>
				<div class="ns-bundle-footer">
					<span class="ns-bundle-count">${countLabel}${installedLabel}</span>
					${actionBtn}
				</div>
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Apps Tab
	// ------------------------------------------------------------------

	render_apps_tab() {
		if (!this.catalog.length) {
			return this.render_empty_state();
		}

		const frappeOfficial = this.filteredCatalog.filter(
			(a) => a.trust_tier === "Frappe Official",
		);
		const verified = this.filteredCatalog.filter((a) => a.trust_tier === "Verified");
		const community = this.filteredCatalog.filter((a) => a.trust_tier === "Community");
		const localApps = this.filteredCatalog.filter((a) => a.trust_tier === "Local");

		return `
			${this.render_search()}
			${this.render_category_pills()}

			${
				frappeOfficial.length
					? `
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">Frappe Official</h2>
				</div>
				<div class="ns-scroll-row">
					${frappeOfficial.map((app) => this.render_app_tile(app)).join("")}
				</div>
			`
					: ""
			}

			${
				verified.length
					? `
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">Verified Apps</h2>
				</div>
				<div class="ns-scroll-row">
					${verified.map((app) => this.render_app_tile(app)).join("")}
				</div>
			`
					: ""
			}

			${
				community.length
					? `
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">Community Apps</h2>
				</div>
				<div class="ns-scroll-row">
					${community.map((app) => this.render_app_tile(app)).join("")}
				</div>
			`
					: ""
			}

			${
				localApps.length
					? `
				<div class="ns-section-header">
					<h2 class="ns-section-subtitle">On This Bench</h2>
				</div>
				<div class="ns-scroll-row">
					${localApps.map((app) => this.render_app_tile(app)).join("")}
				</div>
			`
					: ""
			}

			${
				!frappeOfficial.length &&
				!verified.length &&
				!community.length &&
				!localApps.length
					? `
				<div class="ns-empty-state">
					<div class="ns-empty-icon">\u{1F50E}</div>
					<div class="ns-empty-title">No apps match your search</div>
					<div class="ns-empty-desc">Try a different keyword or browse all categories.</div>
					<button class="ns-btn ns-btn-primary ns-clear-search">Clear Search</button>
				</div>
			`
					: ""
			}

			${this.render_github_install()}
		`;
	}

	render_search() {
		return `
			<div class="ns-search-wrap">
				<span class="ns-search-icon">\u{1F50D}</span>
				<input type="search" class="ns-search-input" placeholder="Search apps..."
					value="${frappe.utils.escape_html(this.searchQuery)}"
					aria-label="Search apps">
			</div>
		`;
	}

	render_category_pills() {
		const all = `<button class="ns-pill ${!this.activeCategory ? "active" : ""}" data-category="">All</button>`;
		const pills = this.categories
			.map(
				(cat) =>
					`<button class="ns-pill ${this.activeCategory === cat ? "active" : ""}"
						data-category="${frappe.utils.escape_html(cat)}">${frappe.utils.escape_html(cat)}</button>`,
			)
			.join("");
		return `<div class="ns-category-pills">${all}${pills}</div>`;
	}

	render_app_tile(app) {
		const benchLabel =
			app.on_bench && !app.is_installed && app.source === "local"
				? `<span class="ns-bench-label">On bench</span>`
				: "";
		return `
			<div class="ns-app-tile ${trust_class(app.trust_tier)}" tabindex="0" role="button"
				aria-label="${frappe.utils.escape_html(app.title)} by ${frappe.utils.escape_html(app.developer_name)}, ${app.trust_tier}"
				data-app="${app.app_name}">
				<div class="ns-tile-header">
					<div class="ns-tile-icon">${get_icon(app.app_name, app.icon_url, app.title)}</div>
					<div>
						<div class="ns-tile-title">${frappe.utils.escape_html(app.title)}${benchLabel}</div>
						<div class="ns-tile-developer">${frappe.utils.escape_html(app.developer_name)}</div>
					</div>
				</div>
				<div class="ns-tile-desc">${frappe.utils.escape_html(app.description)}</div>
			</div>
		`;
	}

	_get_card_action_btn(app) {
		const isPaid = app.pricing_type === "Paid";
		const license = this.licenses[app.app_name];
		const isLicensed = license && license.status === "Active";
		const price = app.price || 0;
		const currency = app.currency || "USD";
		const priceLabel = currency === "USD" ? `$${price}` : `${price} ${currency}`;

		if (app.is_installed) {
			if (isPaid && isLicensed) {
				return `<span class="ns-license-badge ns-license-active">Licensed</span>`;
			}
			if (isPaid && !isLicensed) {
				return `<button class="ns-btn ns-btn-buy ns-btn-sm ns-buy-btn"
					data-app="${app.app_name}" data-price="${price}" data-currency="${currency}">Buy ${priceLabel}</button>`;
			}
			return `<button class="ns-btn ns-btn-installed ns-btn-sm">\u2713 Installed</button>`;
		}

		if (isPaid) {
			return `<span class="ns-price-badge">${priceLabel}</span>`;
		}

		// Bench-only app: already on disk, just needs install-app
		if (app.on_bench && !app.is_installed && app.source === "local") {
			return `<button class="ns-btn ns-btn-primary ns-btn-sm ns-install-btn"
				data-app="${app.app_name}" data-url="">Install</button>`;
		}

		return `<button class="ns-btn ns-btn-primary ns-btn-sm ns-install-btn"
			data-app="${app.app_name}" data-url="${frappe.utils.escape_html(app.github_url)}">Install</button>`;
	}

	render_app_card(app) {
		const actionBtn = this._get_card_action_btn(app);
		const featuredLabel = this._is_featured(app.app_name)
			? `<span class="ns-featured-label">Featured</span>`
			: "";

		return `
			<div class="ns-app-card ${trust_class(app.trust_tier)}" tabindex="0"
				role="button"
				aria-label="${frappe.utils.escape_html(app.title)} by ${frappe.utils.escape_html(app.developer_name)}, ${app.trust_tier}, rated ${app.rating}"
				data-app="${app.app_name}">
				<div class="ns-app-card-header">
					<div class="ns-app-icon">${get_icon(app.app_name, app.icon_url, app.title)}</div>
					<div class="ns-app-info">
						${featuredLabel}
						<div class="ns-app-title">${frappe.utils.escape_html(app.title)}</div>
						<div class="ns-app-developer">${frappe.utils.escape_html(app.developer_name)}</div>
					</div>
				</div>
				<div class="ns-app-desc">${frappe.utils.escape_html(app.description)}</div>
				<div class="ns-app-card-footer">
					<div class="ns-app-meta">
						<span class="ns-trust-badge ${badge_class(app.trust_tier)}">${badge_label(app.trust_tier)}</span>${render_scan_badge(app)}
						<span class="ns-rating"><span class="ns-rating-star">\u2605</span> ${app.rating}</span>
						<span class="ns-install-count">${format_count(app.install_count)}</span>
					</div>
					${actionBtn}
				</div>
			</div>
		`;
	}

	render_github_install() {
		return `
			<div class="ns-github-install">
				<div class="ns-github-install-title">Install from GitHub</div>
				<div class="ns-github-install-desc">
					Paste a GitHub repository URL to install any Frappe app.
				</div>
				<div class="ns-github-input-row">
					<input type="url" class="ns-search-input ns-github-url"
						placeholder="https://github.com/owner/repo"
						aria-label="GitHub repository URL">
					<button class="ns-btn ns-btn-primary ns-github-install-btn">Install</button>
				</div>
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Updates Tab
	// ------------------------------------------------------------------

	render_updates_tab() {
		if (!this.updates || !this.updates.length) {
			return `
				<div class="ns-up-to-date">
					<div class="ns-checkmark">\u2713</div>
					<div class="ns-up-to-date-title">All Up to Date</div>
					<div class="ns-up-to-date-desc">
						All your installed apps are running the latest versions.<br>
						Check back later for updates.
					</div>
				</div>
			`;
		}

		const cards = this.updates
			.map((upd) => {
				const icon = get_icon(upd.app_name, upd.icon_url, upd.app_name);
				const name = frappe.utils.escape_html(upd.app_name);
				const curVer = frappe.utils.escape_html(upd.current_version || "unknown");
				const newVer = frappe.utils.escape_html(upd.new_version || "");
				const notes = frappe.utils.escape_html(upd.release_notes || "");
				const date = format_date(upd.release_date);

				return `
				<div class="ns-update-card">
					<div class="ns-update-icon">${icon}</div>
					<div class="ns-update-info">
						<div class="ns-update-name">${name}</div>
						<div class="ns-update-versions">
							${curVer} <span class="ns-update-version-arrow">\u2192</span> ${newVer}
							${date ? `<span class="ns-changelog-date" style="margin-left:8px">${date}</span>` : ""}
						</div>
						${
							notes
								? `<div class="ns-update-notes ns-update-notes-collapsed">${notes}</div>
						<button class="ns-update-notes-toggle ns-section-link">Show release notes</button>`
								: ""
						}
					</div>
					<button class="ns-btn ns-btn-primary ns-update-btn"
						data-app="${upd.app_name}"
						data-url="${frappe.utils.escape_html(upd.github_url || "")}">Update</button>
				</div>
			`;
			})
			.join("");

		return `
			<div class="ns-section-header">
				<h2 class="ns-section-subtitle">Available Updates</h2>
				<span class="ns-review-count">${this.updates.length} update${this.updates.length !== 1 ? "s" : ""} available</span>
			</div>
			${cards}
		`;
	}

	// ------------------------------------------------------------------
	// Installed Tab
	// ------------------------------------------------------------------

	render_installed_tab() {
		const installed = this.catalog.filter((a) => a.is_installed);
		const benchOnly = this.catalog.filter(
			(a) => !a.is_installed && a.on_bench && a.source === "local",
		);

		if (!installed.length && !benchOnly.length) {
			return `
				<div class="ns-empty-state">
					<div class="ns-empty-icon">\u{1F4E6}</div>
					<div class="ns-empty-title">No Apps Installed Yet</div>
					<div class="ns-empty-desc">
						Your App Store is empty. Browse apps to supercharge your ERPNext.
					</div>
					<button class="ns-btn ns-btn-primary ns-go-browse">Browse Apps</button>
				</div>
			`;
		}

		const rows = installed
			.map((app) => {
				const isCoreApp = ["frappe", "nextstar_apps_store"].includes(app.app_name);
				const uninstallBtn = isCoreApp
					? ""
					: `<button class="ns-btn ns-btn-danger ns-btn-sm ns-uninstall-btn"
						data-app="${app.app_name}">Uninstall</button>`;

				const health = this.healthMap[app.app_name];
				const healthHtml = health ? health_badge_html(health.status) : "";

				return `
					<div class="ns-installed-row">
						<div class="ns-installed-row-icon">${get_icon(app.app_name, app.icon_url, app.title)}</div>
						<div class="ns-installed-row-info">
							<div class="ns-installed-row-name">
								${frappe.utils.escape_html(app.title)}
								${healthHtml}
							</div>
							<div class="ns-installed-row-version">v${frappe.utils.escape_html(app.latest_version)}</div>
						</div>
						<div class="ns-installed-row-actions">
							<span class="ns-trust-badge ${badge_class(app.trust_tier)}">${badge_label(app.trust_tier)}</span>${render_scan_badge(app)}
							${uninstallBtn}
						</div>
					</div>
				`;
			})
			.join("");

		const benchRows = benchOnly
			.map((app) => {
				return `
					<div class="ns-installed-row ns-bench-only-row">
						<div class="ns-installed-row-icon">${get_icon(app.app_name, app.icon_url, app.title)}</div>
						<div class="ns-installed-row-info">
							<div class="ns-installed-row-name">
								${frappe.utils.escape_html(app.title)}
								<span class="ns-bench-label">On bench</span>
							</div>
							<div class="ns-installed-row-version">${frappe.utils.escape_html(app.developer_name)}</div>
						</div>
						<div class="ns-installed-row-actions">
							<button class="ns-btn ns-btn-primary ns-btn-sm ns-install-btn"
								data-app="${app.app_name}" data-url="">Install</button>
						</div>
					</div>
				`;
			})
			.join("");

		return `
			${
				installed.length
					? `
			<div class="ns-section-header">
				<h2 class="ns-section-subtitle">Installed Apps</h2>
			</div>
			<div class="ns-installed-list">${rows}</div>
			`
					: ""
			}
			${
				benchOnly.length
					? `
			<div class="ns-section-header" style="margin-top: var(--ns-space-lg)">
				<h2 class="ns-section-subtitle">Available on Bench</h2>
			</div>
			<div class="ns-installed-list">${benchRows}</div>
			`
					: ""
			}
		`;
	}

	// ------------------------------------------------------------------
	// Detail Panel
	// ------------------------------------------------------------------

	render_detail_panel() {
		const isOpen = !!this.detailApp;
		const app = this.detailApp;

		if (!app) {
			return `
				<div class="ns-detail-overlay" aria-hidden="true"></div>
				<div class="ns-detail-panel" role="dialog" aria-label="App details" aria-hidden="true"></div>
			`;
		}

		const labels = app.safety_labels || {};
		const isPaid = app.pricing_type === "Paid";
		const license = this.licenses[app.app_name];
		const isLicensed = license && license.status === "Active";
		const isExpired = license && license.status === "Expired";
		const price = app.price || 0;
		const currency = app.currency || "USD";
		const priceLabel = currency === "USD" ? `$${price}` : `${price} ${currency}`;

		let installBtn;
		if (app.is_installed) {
			installBtn = `<button class="ns-btn ns-btn-installed">\u2713 Installed</button>`;
		} else if (isPaid) {
			installBtn = `<button class="ns-btn ns-btn-buy ns-detail-buy"
				data-app="${app.app_name}" data-price="${price}" data-currency="${currency}">Buy ${priceLabel}</button>`;
		} else {
			installBtn = `<button class="ns-btn ns-btn-primary ns-detail-install"
				data-app="${app.app_name}" data-url="${frappe.utils.escape_html(app.github_url)}">Install</button>`;
		}

		const uninstallBtn =
			app.is_installed && !["frappe", "nextstar_apps_store"].includes(app.app_name)
				? `<button class="ns-btn ns-btn-danger ns-detail-uninstall" data-app="${app.app_name}">Uninstall</button>`
				: "";

		// License status badge and key entry for paid apps
		let licenseHtml = "";
		if (isPaid) {
			if (isLicensed) {
				licenseHtml = `
					<div class="ns-detail-license">
						<span class="ns-license-badge ns-license-active">Licensed</span>
					</div>`;
			} else if (isExpired) {
				licenseHtml = `
					<div class="ns-detail-license">
						<span class="ns-license-badge ns-license-expired">License Expired</span>
						<button class="ns-btn ns-btn-buy ns-btn-sm ns-detail-buy"
							data-app="${app.app_name}" data-price="${price}" data-currency="${currency}">Renew</button>
					</div>`;
			} else {
				licenseHtml = `
					<div class="ns-detail-license">
						<div class="ns-license-input">
							<input type="text" class="ns-license-key-input" placeholder="Enter license key"
								data-app="${app.app_name}">
							<button class="ns-btn ns-btn-primary ns-btn-sm ns-activate-license-btn"
								data-app="${app.app_name}">Activate</button>
						</div>
					</div>`;
			}
		}

		const progress = this.installProgress[app.app_name];
		const progressHtml = progress
			? `
			<div class="ns-progress-wrap">
				<div class="ns-progress-bar" role="progressbar"
					aria-valuenow="${progress.progress}" aria-valuemin="0" aria-valuemax="100">
					<div class="ns-progress-fill" style="width: ${progress.progress}%"></div>
				</div>
				<div class="ns-progress-label">
					<span class="ns-spinner"></span>
					${frappe.utils.escape_html(progress.status)}
				</div>
			</div>
		`
			: "";

		// Rating display in header
		const reviewData = this.detailReviews;
		const avgRating = reviewData
			? reviewData.average_rating || app.rating || 0
			: app.rating || 0;
		const reviewCount = reviewData ? reviewData.total || 0 : 0;
		const ratingDisplay = `<div class="ns-detail-rating-inline">
			${render_stars(avgRating, "display")}
			<span class="ns-rating-large">${Number(avgRating).toFixed(1)}</span>
			${reviewCount > 0 ? `<span class="ns-review-count">(${reviewCount} review${reviewCount !== 1 ? "s" : ""})</span>` : ""}
		</div>`;

		// Health badge
		const health = this.healthMap[app.app_name];
		const healthMeta = health
			? `<div class="ns-detail-meta-item">
				<span class="ns-detail-meta-label">Health</span>
				${health_badge_html(health.status)}
			</div>`
			: "";

		// Screenshots
		const screenshotsHtml = this.render_detail_screenshots();

		// Reviews section
		const reviewsHtml = this.render_detail_reviews(app);

		const panelHtml = `
			<div class="ns-detail-overlay ${isOpen ? "open" : ""}" aria-hidden="${!isOpen}"></div>
			<div class="ns-detail-panel ${isOpen ? "open" : ""}" role="dialog"
				aria-label="${frappe.utils.escape_html(app.title)} details" aria-hidden="${!isOpen}">
				<button class="ns-detail-close" aria-label="Close">\u00D7</button>
				<div class="ns-detail-body">
					<div class="ns-detail-icon">${get_icon(app.app_name, app.icon_url, app.title)}</div>
					<h2 class="ns-detail-title">${frappe.utils.escape_html(app.title)}</h2>
					<div class="ns-detail-developer">${frappe.utils.escape_html(app.developer_name)}</div>
					${ratingDisplay}

					<div class="ns-detail-meta-row">
						<div class="ns-detail-meta-item">
							<span class="ns-detail-meta-label">Version</span>
							<span class="ns-detail-meta-value">${frappe.utils.escape_html(app.latest_version)}</span>
						</div>
						<div class="ns-detail-meta-item">
							<span class="ns-detail-meta-label">Installs</span>
							<span class="ns-detail-meta-value">${format_count(app.install_count)}</span>
						</div>
						<div class="ns-detail-meta-item">
							<span class="ns-detail-meta-label">License</span>
							<span class="ns-detail-meta-value">${frappe.utils.escape_html(app.license || "N/A")}</span>
						</div>
						<div class="ns-detail-meta-item">
							<span class="ns-detail-meta-label">Trust</span>
							<span class="ns-trust-badge ${badge_class(app.trust_tier)}">${badge_label(app.trust_tier)}</span>${render_scan_badge(app)}
						</div>
						${healthMeta}
					</div>

					<div class="ns-detail-actions">
						${installBtn}
						${uninstallBtn}
						<a href="${frappe.utils.escape_html(app.github_url)}" target="_blank" rel="noopener"
							class="ns-btn ns-btn-secondary">View on GitHub</a>
					</div>

					${licenseHtml}

					${progressHtml}

					${
						app.demo_url
							? `<div class="ns-demo-card">
						<div class="ns-demo-header">
							<span class="ns-demo-icon">\uD83D\uDDA5\uFE0F</span>
							<span class="ns-demo-title">Try this app</span>
						</div>
						<div class="ns-demo-url">${frappe.utils.escape_html(app.demo_url)}</div>
						<div class="ns-demo-credentials">
							Login: <code>${frappe.utils.escape_html(app.demo_username)}</code> / <code>${frappe.utils.escape_html(app.demo_password)}</code>
						</div>
						${app.demo_notes ? `<div class="ns-demo-notes">${frappe.utils.escape_html(app.demo_notes)}</div>` : ""}
						<a href="${frappe.utils.escape_html(app.demo_url)}" target="_blank" rel="noopener"
							class="ns-btn ns-btn-secondary ns-demo-btn">Open Demo \u2192</a>
					</div>`
							: ""
					}

					${screenshotsHtml}

					<div class="ns-detail-desc">${frappe.utils.escape_html(app.description)}</div>

					${reviewsHtml}

					<h3 class="ns-section-subtitle ns-mb-lg">Safety Scan</h3>
					<div class="ns-safety-grid">
						<div class="ns-safety-label">
							<div class="ns-safety-label-title">DocTypes Modified</div>
							<div class="ns-safety-label-value">${labels.doctypes_modified != null ? labels.doctypes_modified : "N/A"}</div>
							<div class="ns-safety-label-desc">Standard DocTypes changed</div>
						</div>
						<div class="ns-safety-label">
							<div class="ns-safety-label-title">Custom Fields</div>
							<div class="ns-safety-label-value">${labels.custom_fields != null ? labels.custom_fields : "N/A"}</div>
							<div class="ns-safety-label-desc">Fields added to standard DocTypes</div>
						</div>
						<div class="ns-safety-label">
							<div class="ns-safety-label-title">Scheduler Jobs</div>
							<div class="ns-safety-label-value">${labels.scheduler_jobs != null ? labels.scheduler_jobs : "N/A"}</div>
							<div class="ns-safety-label-desc">Background tasks registered</div>
						</div>
						<div class="ns-safety-label">
							<div class="ns-safety-label-title">External APIs</div>
							<div class="ns-safety-label-value">${labels.external_apis ? "Yes" : "No"}</div>
							<div class="ns-safety-label-desc">Makes outbound network calls</div>
						</div>
					</div>

					<div class="ns-detail-meta-row">
						<div class="ns-detail-meta-item">
							<span class="ns-detail-meta-label">Compatibility</span>
							<span class="ns-detail-meta-value">${(app.frappe_compat || []).join(", ") || "N/A"}</span>
						</div>
					</div>
				</div>
			</div>
		`;

		return panelHtml;
	}

	// ------------------------------------------------------------------
	// Detail: Screenshots
	// ------------------------------------------------------------------

	render_detail_screenshots() {
		if (!this.detailScreenshots || !this.detailScreenshots.length) return "";

		const mainSrc = frappe.utils.escape_html(
			this.detailScreenshots[0].url || this.detailScreenshots[0],
		);
		const thumbs = this.detailScreenshots
			.map((s, i) => {
				const url = frappe.utils.escape_html(s.url || s);
				return `<img class="ns-screenshot-thumb ${i === 0 ? "active" : ""}"
				src="${url}" data-index="${i}" alt="Screenshot ${i + 1}">`;
			})
			.join("");

		return `
			<div class="ns-screenshots">
				<img class="ns-screenshot-main" src="${mainSrc}" alt="App screenshot">
				${this.detailScreenshots.length > 1 ? `<div class="ns-screenshot-thumbs">${thumbs}</div>` : ""}
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Detail: Reviews Section
	// ------------------------------------------------------------------

	render_detail_reviews(app) {
		const data = this.detailReviews;
		if (!data) {
			return `<div class="ns-reviews-section"><p class="ns-review-count">Loading reviews...</p></div>`;
		}

		const avg = Number(data.average_rating || 0).toFixed(1);
		const total = data.total || 0;
		const reviews = (data.reviews || []).slice(0, 3);

		const reviewCards = reviews
			.map((r) => {
				const authorName = frappe.utils.escape_html(r.author || r.user || "Anonymous");
				const date = format_date(r.date || r.creation);
				const title = r.title
					? `<div class="ns-review-title">${frappe.utils.escape_html(r.title)}</div>`
					: "";
				const body = r.body
					? `<div class="ns-review-body">${frappe.utils.escape_html(r.body)}</div>`
					: "";
				const devResp = r.developer_response
					? `<div class="ns-dev-response">
					<div class="ns-dev-response-label">Developer Response</div>
					<div class="ns-review-body">${frappe.utils.escape_html(r.developer_response)}</div>
				</div>`
					: "";

				return `
				<div class="ns-review-card">
					<div class="ns-review-header">
						${render_stars(r.rating || 0, "display")}
						<span class="ns-review-author">${authorName}</span>
						<span class="ns-review-date">${date}</span>
					</div>
					${title}
					${body}
					${devResp}
				</div>
			`;
			})
			.join("");

		const formHtml = this.reviewFormOpen
			? `
			<div class="ns-review-form">
				<div class="ns-review-form-stars" style="margin-bottom: var(--ns-space-sm);">
					<label style="font-weight:600; font-size:13px; margin-bottom:4px; display:block;">Your Rating</label>
					${render_stars(this.reviewRating, "input")}
				</div>
				<input type="text" class="ns-review-title-input" placeholder="Review title" maxlength="100">
				<textarea class="ns-review-body-input" placeholder="Write your review..." maxlength="2000"></textarea>
				<div style="display:flex; gap:var(--ns-space-sm);">
					<button class="ns-btn ns-btn-primary ns-submit-review-btn" data-app="${app.app_name}">Submit Review</button>
					<button class="ns-btn ns-btn-secondary ns-cancel-review-btn">Cancel</button>
				</div>
			</div>
		`
			: `<button class="ns-btn ns-btn-secondary ns-write-review-btn">Write a Review</button>`;

		const ratingDisplay =
			total > 0
				? `<div style="display:flex; align-items:center; gap:var(--ns-space-md); margin-bottom:var(--ns-space-md);">
					<span class="ns-rating-large">${avg}</span>
					${render_stars(parseFloat(avg), "display")}
					<span class="ns-review-count">(${total} review${total !== 1 ? "s" : ""})</span>
				</div>`
				: `<p class="ns-review-count" style="margin-bottom:var(--ns-space-md); color:var(--ns-text-muted);">No reviews yet. Be the first to review this app.</p>`;

		return `
			<div class="ns-reviews-section">
				<h3 class="ns-section-subtitle ns-mb-lg">Reviews</h3>
				${ratingDisplay}
				${reviewCards}
				${formHtml}
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Skeleton Loading
	// ------------------------------------------------------------------

	render_skeleton() {
		const cards = Array(6)
			.fill(0)
			.map(
				() => `
			<div class="ns-skeleton-card">
				<div class="ns-skeleton ns-skeleton-icon"></div>
				<div class="ns-skeleton ns-skeleton-title"></div>
				<div class="ns-skeleton ns-skeleton-text"></div>
				<div class="ns-skeleton ns-skeleton-text-short"></div>
			</div>
		`,
			)
			.join("");

		this.$root.html(`
			<div class="ns-app-store">
				<div class="ns-app-grid">${cards}</div>
			</div>
		`);
	}

	render_empty_state() {
		return `
			<div class="ns-empty-state">
				<div class="ns-empty-icon">\u{1F3EA}</div>
				<div class="ns-empty-title">Welcome to the App Store</div>
				<div class="ns-empty-desc">
					Your App Store is empty. Browse apps to supercharge your ERPNext.
				</div>
				<button class="ns-btn ns-btn-primary ns-go-browse">Browse Apps</button>
			</div>
		`;
	}

	// ------------------------------------------------------------------
	// Events
	// ------------------------------------------------------------------

	bind_events() {
		const self = this;

		// Tab navigation
		this.$root.find(".ns-tab-btn").on("click", function () {
			self.currentTab = $(this).data("tab");
			self.render();
		});

		// Keyboard navigation for tabs
		this.$root.find(".ns-tab-nav").on("keydown", function (e) {
			const tabs = $(this).find(".ns-tab-btn");
			const current = tabs.index(document.activeElement);
			if (current < 0) return;

			let next = -1;
			if (e.key === "ArrowRight") next = (current + 1) % tabs.length;
			else if (e.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;

			if (next >= 0) {
				e.preventDefault();
				tabs.eq(next).focus();
			}
		});

		// App card / tile / hero click
		this.$root.find("[data-app]").on("click keydown", function (e) {
			if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
			if (
				$(e.target).closest(
					".ns-install-btn, .ns-uninstall-btn, .ns-update-btn, .ns-write-review-btn, .ns-submit-review-btn, .ns-cancel-review-btn, .ns-buy-btn, .ns-detail-buy, .ns-activate-license-btn, .ns-license-key-input",
				).length
			)
				return;
			e.preventDefault();
			const appName = $(this).data("app");
			self.show_app_detail(appName);
		});

		// Install button on cards
		this.$root.find(".ns-install-btn").on("click", function (e) {
			e.stopPropagation();
			const url = $(this).data("url");
			const name = $(this).data("app");
			self.handle_install(url, name);
		});

		// Uninstall button on installed list
		this.$root.find(".ns-uninstall-btn").on("click", function (e) {
			e.stopPropagation();
			const name = $(this).data("app");
			self.handle_uninstall(name);
		});

		// Bundle install button
		this.$root.find(".ns-install-bundle-btn").on("click", function (e) {
			e.stopPropagation();
			const bundleName = $(this).data("bundle");
			self.handle_bundle_install(bundleName);
		});

		// Detail panel install
		this.$root.find(".ns-detail-install").on("click", function () {
			const url = $(this).data("url");
			const name = $(this).data("app");
			self.handle_install(url, name);
		});

		// Detail panel uninstall
		this.$root.find(".ns-detail-uninstall").on("click", function () {
			const name = $(this).data("app");
			self.handle_uninstall(name);
		});

		// Close detail panel
		this.$root.find(".ns-detail-close, .ns-detail-overlay").on("click", function () {
			self.close_detail();
		});

		// Escape closes detail
		$(document)
			.off("keydown.ns-detail")
			.on("keydown.ns-detail", function (e) {
				if (e.key === "Escape" && self.detailApp) {
					self.close_detail();
				}
			});

		// Search
		this.$root.find(".ns-search-input:not(.ns-github-url)").on("input", function () {
			self.handle_search($(this).val());
		});

		// Category pills
		this.$root.find(".ns-pill").on("click", function () {
			const cat = $(this).data("category") || null;
			self.activeCategory = cat;
			self.apply_filters();
			self.render();
		});

		// Clear search
		this.$root.find(".ns-clear-search").on("click", function () {
			self.searchQuery = "";
			self.activeCategory = null;
			self.apply_filters();
			self.render();
		});

		// Browse Apps button
		this.$root.find(".ns-go-browse").on("click", function () {
			self.currentTab = "apps";
			self.render();
		});

		// GitHub install
		this.$root.find(".ns-github-install-btn").on("click", function () {
			self.handle_github_install();
		});

		this.$root.find(".ns-github-url").on("keydown", function (e) {
			if (e.key === "Enter") {
				self.handle_github_install();
			}
		});

		// "View all updates" link in changelog
		this.$root.find(".ns-go-updates-tab").on("click", function (e) {
			e.preventDefault();
			self.currentTab = "updates";
			self.render();
		});

		// Screenshot thumbnail clicks
		this.$root.find(".ns-screenshot-thumb").on("click", function () {
			const idx = $(this).data("index");
			const src = self.detailScreenshots[idx];
			const url = src.url || src;
			self.$root.find(".ns-screenshot-main").attr("src", url);
			self.$root.find(".ns-screenshot-thumb").removeClass("active");
			$(this).addClass("active");
		});

		// Write a Review button
		this.$root.find(".ns-write-review-btn").on("click", function () {
			self.reviewFormOpen = true;
			self.reviewRating = 0;
			self.render();
		});

		// Cancel review
		this.$root.find(".ns-cancel-review-btn").on("click", function () {
			self.reviewFormOpen = false;
			self.render();
		});

		// Star rating input (interactive)
		this.$root.find(".ns-review-form-stars .ns-star-input").on("click", function () {
			self.reviewRating = parseInt($(this).data("star"));
			self.$root.find(".ns-review-form-stars .ns-star-input").each(function () {
				const val = parseInt($(this).data("star"));
				$(this).toggleClass("filled", val <= self.reviewRating);
			});
		});

		// Submit review
		this.$root.find(".ns-submit-review-btn").on("click", function () {
			const appName = $(this).data("app");
			self.handle_submit_review(appName);
		});

		// Update button
		this.$root.find(".ns-update-btn").on("click", function (e) {
			e.stopPropagation();
			const appName = $(this).data("app");
			const url = $(this).data("url");
			if (url) {
				self.handle_install(url, appName);
			} else {
				frappe.show_alert({
					message: __("Update URL not available. Please update manually."),
					indicator: "orange",
				});
			}
		});

		// Release notes toggle
		this.$root.find(".ns-update-notes-toggle").on("click", function () {
			const $notes = $(this).prev(".ns-update-notes");
			$notes.toggleClass("ns-update-notes-collapsed");
			$(this).text(
				$notes.hasClass("ns-update-notes-collapsed")
					? "Show release notes"
					: "Hide release notes",
			);
		});

		// Buy button (card + detail)
		this.$root.find(".ns-buy-btn, .ns-detail-buy").on("click", function (e) {
			e.stopPropagation();
			const appName = $(this).data("app");
			self.handle_buy(appName);
		});

		// Activate license button
		this.$root.find(".ns-activate-license-btn").on("click", function (e) {
			e.stopPropagation();
			const appName = $(this).data("app");
			const $input = self.$root.find(`.ns-license-key-input[data-app="${appName}"]`);
			const key = $input.val().trim();
			if (!key) {
				frappe.show_alert({
					message: __("Please enter a license key"),
					indicator: "orange",
				});
				return;
			}
			self.handle_activate_license(appName, key);
		});

		// Prevent detail panel close when clicking license key input
		this.$root.find(".ns-license-key-input").on("click", function (e) {
			e.stopPropagation();
		});
	}

	// ------------------------------------------------------------------
	// Detail Panel
	// ------------------------------------------------------------------

	async show_app_detail(app_name) {
		const app = this.catalog.find((a) => a.app_name === app_name);
		if (!app) return;
		this.detailApp = app;
		this.detailReviews = null;
		this.detailScreenshots = [];
		this.reviewFormOpen = false;
		this.reviewRating = 0;
		this.render();

		// Load reviews asynchronously
		await this._load_detail_reviews(app_name);
		if (this.detailApp && this.detailApp.app_name === app_name) {
			this.render();
		}

		// Focus trap: focus the close button
		setTimeout(() => {
			this.$root.find(".ns-detail-close").focus();
		}, 50);
	}

	close_detail() {
		this.detailApp = null;
		this.detailReviews = null;
		this.detailScreenshots = [];
		this.reviewFormOpen = false;
		this.render();
	}

	// ------------------------------------------------------------------
	// Review Submission
	// ------------------------------------------------------------------

	handle_submit_review(app_name) {
		const rating = this.reviewRating;
		const title = this.$root.find(".ns-review-title-input").val().trim();
		const body = this.$root.find(".ns-review-body-input").val().trim();

		if (!rating) {
			frappe.show_alert({ message: __("Please select a rating"), indicator: "orange" });
			return;
		}
		if (!title) {
			frappe.show_alert({ message: __("Please enter a review title"), indicator: "orange" });
			return;
		}

		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.submit_review",
			args: { app_name, rating, title, body },
			callback: (r) => {
				frappe.show_alert({
					message: __("Review submitted successfully!"),
					indicator: "green",
				});
				this.reviewFormOpen = false;
				this.reviewRating = 0;
				// Reload reviews
				this._load_detail_reviews(app_name).then(() => {
					if (this.detailApp && this.detailApp.app_name === app_name) {
						this.render();
					}
				});
			},
			error: () => {
				frappe.show_alert({ message: __("Failed to submit review"), indicator: "red" });
			},
		});
	}

	// ------------------------------------------------------------------
	// Search & Filter
	// ------------------------------------------------------------------

	handle_search(query) {
		clearTimeout(this.searchTimer);
		this.searchTimer = setTimeout(() => {
			this.searchQuery = query;
			this.apply_filters();
			// Re-render only the tab content
			this.$root.find(".ns-tab-content").html(this.render_current_tab());
			this.bind_events();
		}, 300);
	}

	apply_filters() {
		let items = [...this.catalog];

		if (this.activeCategory) {
			items = items.filter((a) => a.category === this.activeCategory);
		}

		if (this.searchQuery) {
			const q = this.searchQuery.toLowerCase();
			items = items.filter(
				(a) =>
					(a.app_name || "").toLowerCase().includes(q) ||
					(a.title || "").toLowerCase().includes(q) ||
					(a.description || "").toLowerCase().includes(q),
			);
		}

		this.filteredCatalog = items;
	}

	// ------------------------------------------------------------------
	// Install / Uninstall
	// ------------------------------------------------------------------

	handle_install(app_url, app_name) {
		// Check integrity status from catalog data
		const app = this.catalog.find((a) => a.app_name === app_name);
		if (app && app.integrity_status === "Flagged") {
			frappe.confirm(
				`<b>\u26A0 Code Changed Since Last Scan</b><br><br>` +
					`This app's code has changed since version <b>${app.approved_version || "unknown"}</b> was scanned and approved.<br><br>` +
					`Installing the current version may include unreviewed code changes.<br><br>` +
					`<b>Recommended:</b> Wait for the developer to publish and get a new scan.`,
				() => this.show_preflight_modal(app_url, app_name),
			);
			return;
		}
		// Run pre-flight checks before installing
		this.show_preflight_modal(app_url, app_name);
	}

	show_preflight_modal(app_url, app_name) {
		const d = new frappe.ui.Dialog({
			title: __("Pre-flight Checks — {0}", [app_name]),
			size: "large",
			fields: [
				{
					fieldtype: "HTML",
					fieldname: "preflight_content",
					options: `<div class="ns-preflight-modal">
						<div style="text-align:center; padding: var(--ns-space-xl);">
							<div class="spinner-border text-primary" role="status"></div>
							<p style="margin-top: var(--ns-space-md); color: var(--ns-text-secondary);">
								${__("Running pre-flight checks...")}
							</p>
						</div>
					</div>`,
				},
			],
		});
		d.show();
		d.$wrapper.find(".modal-dialog").addClass("ns-preflight-dialog");

		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.run_preflight",
			args: { app_name: app_name, app_url: app_url },
			callback: (r) => {
				const result = r.message;
				if (!result) {
					d.hide();
					frappe.show_alert({
						message: __("Pre-flight check failed"),
						indicator: "red",
					});
					return;
				}

				const checksHtml = (result.checks || [])
					.map((c) => {
						const icon =
							c.status === "pass"
								? "\u2713"
								: c.status === "warn"
									? "\u26a0"
									: "\u2717";
						const cls =
							c.status === "pass" ? "pass" : c.status === "warn" ? "warn" : "fail";
						return `<div class="ns-preflight-check ${cls}">
							<span class="ns-preflight-icon">${icon}</span>
							<div>
								<span class="ns-preflight-name">${frappe.utils.escape_html(c.name)}</span>
								<span class="ns-preflight-message"> — ${frappe.utils.escape_html(c.message)}</span>
								${c.detail ? `<div class="ns-preflight-detail">${frappe.utils.escape_html(c.detail)}</div>` : ""}
							</div>
						</div>`;
					})
					.join("");

				const summaryClass = result.passed ? "passed" : "failed";
				const html = `<div class="ns-preflight-modal">
					${checksHtml}
					<div class="ns-preflight-summary ${summaryClass}">
						${frappe.utils.escape_html(result.summary)}
					</div>
				</div>`;

				d.fields_dict.preflight_content.$wrapper.html(html);

				// Update dialog actions based on result
				if (result.passed) {
					d.set_primary_action(__("Proceed with Install"), () => {
						d.hide();
						this._execute_install(app_url, app_name);
					});
				} else {
					d.set_primary_action(__("Close"), () => d.hide());
					d.$wrapper
						.find(".btn-primary-dark, .btn-primary")
						.addClass("btn-danger")
						.removeClass("btn-primary-dark btn-primary");
				}
			},
			error: () => {
				d.hide();
				// Fallback: proceed with install directly if preflight fails
				frappe.confirm(
					__("Pre-flight checks could not run. Install <b>{0}</b> anyway?", [app_name]),
					() => this._execute_install(app_url, app_name),
				);
			},
		});
	}

	_execute_install(app_url, app_name) {
		this.installProgress[app_name] = { status: "Queued", progress: 5 };

		const STAGES = ["Download", "Install", "Migrate", "Build", "Health Check", "Done"];

		const stagesHtml = STAGES.map(
			(s) =>
				`<li class="ns-install-stage pending" data-stage="${s}">
				<span class="ns-stage-dot pending"></span>
				<span>${s}</span>
			</li>`,
		).join("");

		// Show persistent install progress dialog
		const installDialog = new frappe.ui.Dialog({
			title: __("Installing {0}", [app_name]),
			fields: [
				{
					fieldtype: "HTML",
					fieldname: "install_progress",
					options: `<div class="ns-install-dialog">
					<div class="ns-install-status">
						<div class="ns-spinner"></div>
						<span class="ns-install-label">Queuing installation...</span>
					</div>
					<ul class="ns-install-stages">${stagesHtml}</ul>
					<div class="ns-postflight-results" style="display:none;"></div>
					<div class="ns-install-advanced-toggle" style="margin-top:var(--ns-space-md);">
						<button class="ns-btn-link ns-toggle-terminal">&#9654; Show terminal output</button>
					</div>
					<div class="ns-terminal" style="display:none;"></div>
					<p class="ns-install-hint" style="margin-top:var(--ns-space-md); font-size:13px; color:var(--ns-text-muted);">
						This may take a few minutes. The app will be downloaded, installed, and configured on your site.
						You can close this dialog &mdash; installation continues in the background.
					</p>
				</div>`,
				},
			],
			size: "large",
			static: false,
		});
		installDialog.show();
		installDialog.$wrapper.find(".modal-footer").hide();

		const $dlg = installDialog.$wrapper;

		// Terminal toggle
		$dlg.find(".ns-toggle-terminal").on("click", function () {
			const $terminal = $dlg.find(".ns-terminal");
			const isVisible = $terminal.is(":visible");
			$terminal.toggle();
			$(this).html(
				isVisible ? "&#9654; Show terminal output" : "&#9660; Hide terminal output",
			);
		});

		// Terminal output tracking
		let logName = null;
		let lastTerminalLength = 0;

		const updateTerminal = (terminalOutput) => {
			if (!terminalOutput || terminalOutput.length <= lastTerminalLength) return;
			const $terminal = $dlg.find(".ns-terminal");
			// Replace entire content (the backend keeps the full buffer)
			$terminal.text(terminalOutput);
			$terminal.scrollTop($terminal[0]?.scrollHeight || 0);
			lastTerminalLength = terminalOutput.length;
		};

		// Also listen for realtime if socket.io is available
		const terminalHandler = (data) => {
			if (data.app_name !== app_name) return;
			if (data.log_name) logName = data.log_name;
			const $terminal = $dlg.find(".ns-terminal");
			$terminal.append(frappe.utils.escape_html(data.line) + "\n");
			$terminal.scrollTop($terminal[0]?.scrollHeight || 0);
		};
		if (frappe.realtime) {
			frappe.realtime.on("install_terminal_output", terminalHandler);
		}

		installDialog.on_hide = () => {
			if (pollInterval) clearInterval(pollInterval);
			if (frappe.realtime) {
				frappe.realtime.off("install_terminal_output", terminalHandler);
			}
		};

		const setStage = (currentStage) => {
			const idx = STAGES.indexOf(currentStage);
			$dlg.find(".ns-install-stage").each(function (i) {
				const $li = $(this);
				const $dot = $li.find(".ns-stage-dot");
				$li.removeClass("completed current pending");
				$dot.removeClass("completed current pending");
				if (i < idx) {
					$li.addClass("completed");
					$dot.addClass("completed");
				} else if (i === idx) {
					$li.addClass("current");
					$dot.addClass("current");
				} else {
					$li.addClass("pending");
					$dot.addClass("pending");
				}
			});
			$dlg.find(".ns-install-label").text(
				currentStage === "Done" ? "Complete!" : currentStage + "...",
			);
		};

		const showPostflight = (result) => {
			const $pf = $dlg.find(".ns-postflight-results");
			let html = result.checks
				.map((c) => {
					const icon = c.status === "pass" ? "\u2713" : "\u2717";
					const cls = c.status === "pass" ? "pass" : "fail";
					let row = `<div class="ns-postflight-check ${cls}"><span>${icon}</span> ${frappe.utils.escape_html(c.name)}: ${frappe.utils.escape_html(c.message)}</div>`;
					if (c.fix && c.status !== "pass") {
						row += `<div class="ns-postflight-fix">${frappe.utils.escape_html(c.fix)}</div>`;
					}
					return row;
				})
				.join("");

			if (!result.passed) {
				html = `<div class="ns-install-issues"><div class="ns-install-issues-title">Installed with issues</div>${html}</div>`;
			}
			$pf.html(html).show();
		};

		const runPostflight = () => {
			setStage("Health Check");
			frappe.call({
				method: "nextstar_apps_store.nextstar_apps_store.api.run_postflight",
				args: { app_name: app_name },
				callback: (r) => {
					setStage("Done");
					$dlg.find(".ns-spinner").hide();
					if (r.message && r.message.passed) {
						$dlg.find(".ns-install-label")
							.css("color", "var(--ns-verified)")
							.css("font-weight", "700")
							.text("\u2713 Installed!");
						showPostflight(r.message);
						$dlg.find(".ns-install-hint").html(
							'<span style="color:var(--ns-verified); font-weight:600;">' +
								app_name +
								" installed and verified.</span><br>Reload the page to see the app.",
						);
					} else if (r.message) {
						$dlg.find(".ns-install-label")
							.css("color", "var(--ns-community)")
							.css("font-weight", "700")
							.text("Installed with issues");
						showPostflight(r.message);
						$dlg.find(".ns-install-hint").html(
							"<span>The app was installed but some health checks did not pass. See details above.</span>",
						);
					} else {
						$dlg.find(".ns-install-label")
							.css("color", "var(--ns-verified)")
							.css("font-weight", "700")
							.text("\u2713 Installed!");
						$dlg.find(".ns-install-hint").html(
							'<span style="color:var(--ns-verified);">' +
								app_name +
								" installed.</span>",
						);
					}
					$dlg.find(".modal-footer").show();
					installDialog.set_primary_action(__("Reload Page"), () => {
						installDialog.hide();
						window.location.reload();
					});
					delete this.installProgress[app_name];
				},
				error: () => {
					// Postflight failed but install succeeded
					setStage("Done");
					$dlg.find(".ns-spinner").hide();
					$dlg.find(".ns-install-label")
						.css("color", "var(--ns-verified)")
						.css("font-weight", "700")
						.text("\u2713 Installed!");
					$dlg.find(".ns-install-hint").html(
						'<span style="color:var(--ns-verified);">' +
							app_name +
							" installed.</span><br>Health checks could not run.",
					);
					$dlg.find(".modal-footer").show();
					installDialog.set_primary_action(__("Reload Page"), () => {
						installDialog.hide();
						window.location.reload();
					});
					delete this.installProgress[app_name];
				},
			});
		};

		let pollInterval = null;

		const startPolling = () => {
			let pollCount = 0;
			pollInterval = setInterval(() => {
				pollCount++;
				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.check_install_status",
					args: { app_name: app_name },
					async: true,
					freeze: false,
					silent: true,
					callback: (r) => {
						if (!r.message) return;
						const status = r.message.status;

						if (r.message.terminal_output) {
							updateTerminal(r.message.terminal_output);
						}
						if (r.message.log_name) {
							logName = r.message.log_name;
						}

						if (status === "installed") {
							clearInterval(pollInterval);
							runPostflight();
						} else if (status === "failed") {
							clearInterval(pollInterval);
							const error = r.message.error || "Unknown error";
							$dlg.find(".ns-install-label")
								.text("Installation failed")
								.css("color", "var(--ns-error)")
								.css("font-weight", "700");
							$dlg.find(".ns-spinner").hide();
							$dlg.find(".ns-terminal").show();
							$dlg.find(".ns-toggle-terminal").html("&#9660; Hide terminal output");
							$dlg.find(".ns-install-hint").html(
								'<span style="color:var(--ns-error);">' +
									frappe.utils.escape_html(error) +
									"</span>" +
									'<div style="margin-top:var(--ns-space-md); display:flex; gap:var(--ns-space-sm); flex-wrap:wrap;">' +
									'<button class="ns-btn ns-btn-primary ns-btn-sm ns-auto-fix-btn"' +
									` data-app="${frappe.utils.escape_html(app_name)}"` +
									` data-log="${frappe.utils.escape_html(logName || "")}">` +
									"\uD83D\uDD27 Try Auto-Fix</button>" +
									'<button class="ns-btn ns-btn-secondary ns-btn-sm ns-report-error-btn"' +
									` data-app="${frappe.utils.escape_html(app_name)}"` +
									` data-log="${frappe.utils.escape_html(logName || "")}">` +
									"Report Error to Developer</button></div>",
							);
							// Auto-fix button handler
							$dlg.find(".ns-auto-fix-btn").on("click", function () {
								const btn = $(this);
								btn.prop("disabled", true).text("Fixing...");
								frappe.call({
									method: "nextstar_apps_store.nextstar_apps_store.api.auto_fix_install",
									args: { app_name: btn.data("app"), log_name: btn.data("log") },
									timeout: 300,
									callback: (resp) => {
										if (resp.message && resp.message.fix_applied) {
											btn.text(
												"\u2713 " + resp.message.detected + " — fixed!",
											).css("color", "var(--ns-verified)");
											$dlg.find(".ns-install-hint").prepend(
												'<div style="color:var(--ns-verified); font-weight:600; margin-bottom:var(--ns-space-sm);">' +
													"\u2713 " +
													frappe.utils.escape_html(
														resp.message.fix_result,
													) +
													"</div>",
											);
											if (resp.message.retry_status === "success") {
												// Install succeeded after fix!
												setTimeout(() => runPostflight(), 500);
											}
										} else if (resp.message && resp.message.detected) {
											btn.text(
												"Could not auto-fix: " + resp.message.detected,
											).css("color", "var(--ns-community)");
										} else {
											btn.text("No known fix available").css(
												"color",
												"var(--ns-text-muted)",
											);
										}
										btn.prop("disabled", true);
									},
									error: () => {
										btn.text("Auto-fix failed").css(
											"color",
											"var(--ns-error)",
										);
										btn.prop("disabled", false);
									},
								});
							});
							$dlg.find(".ns-report-error-btn").on("click", function () {
								const btn = $(this);
								btn.prop("disabled", true).text("Sending...");
								frappe.call({
									method: "nextstar_apps_store.nextstar_apps_store.api.report_install_error",
									args: { app_name: btn.data("app"), log_name: btn.data("log") },
									callback: (resp) => {
										if (resp.message) {
											btn.text("\u2713 Reported").css(
												"color",
												"var(--ns-verified)",
											);
										}
									},
									error: () => {
										btn.text("Failed to send").css("color", "var(--ns-error)");
										btn.prop("disabled", false);
									},
								});
							});
							$dlg.find(".modal-footer").show();
							installDialog.set_primary_action(__("Close"), () =>
								installDialog.hide(),
							);
							delete this.installProgress[app_name];
						} else if (status === "downloading") {
							setStage("Download");
						} else if (status === "installing") {
							setStage("Install");
						} else if (pollCount > 3) {
							setStage("Install");
						}
					},
					error: (r) => {
						// During install, bench adds app to apps.txt before install-app finishes.
						// This causes ModuleNotFoundError on every request until install completes.
						// Don't crash the dialog — just skip this poll cycle and try again.
						const errMsg = (r && r.responseText) || "";
						if (
							errMsg.includes("ModuleNotFoundError") ||
							errMsg.includes("No module named")
						) {
							// Expected during install — app is being set up
							setStage("Install");
							$dlg.find(".ns-install-label").text("Installing dependencies...");
						}
						// For any other error, also don't crash — just wait for next poll
					},
				});
			}, 3000);
		};

		// Start the actual install
		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.install_from_url",
			args: { app_url: app_url },
			timeout: 600,
			callback: (r) => {
				if (r.message) {
					if (r.message.log) logName = r.message.log;
					if (r.message.status === "complete") {
						// Synchronous install done — fetch terminal output then run postflight
						frappe.call({
							method: "nextstar_apps_store.nextstar_apps_store.api.check_install_status",
							args: { app_name: app_name },
							callback: (sr) => {
								if (sr.message && sr.message.terminal_output) {
									updateTerminal(sr.message.terminal_output);
								}
							},
						});
						runPostflight();
					} else {
						// Async (queued) — NOW start polling
						setStage("Download");
						startPolling();
					}
				}
			},
			error: () => {
				clearInterval(pollInterval);
				$dlg.find(".ns-install-label")
					.text("Failed to start installation")
					.css("color", "var(--ns-error)");
				$dlg.find(".ns-spinner").hide();
				$dlg.find(".ns-install-hint").text(
					"Could not start the installation. Check the error log.",
				);
				$dlg.find(".modal-footer").show();
				installDialog.set_primary_action(__("Close"), () => installDialog.hide());
				delete this.installProgress[app_name];
			},
		});
	}

	handle_uninstall(app_name) {
		frappe.confirm(
			__(
				"Uninstall <b>{0}</b>? This will remove the app and all its data from your site. This cannot be undone.",
				[app_name],
			),
			() => {
				this.installProgress[app_name] = {
					status: "Uninstalling...",
					progress: 30,
				};
				this.render();

				frappe.call({
					method: "nextstar_apps_store.nextstar_apps_store.api.uninstall",
					args: { app_name: app_name },
					timeout: 300,
					callback: (r) => {
						if (r.message && r.message.status === "complete") {
							// Synchronous uninstall done
							delete this.installProgress[app_name];
							frappe.show_alert({
								message: __("App uninstalled"),
								indicator: "green",
							});
							setTimeout(async () => {
								await this.load_catalog();
								this.apply_filters();
								this.render();
							}, 500);
						} else if (r.message) {
							this.installProgress[app_name] = {
								status: "Uninstalling...",
								progress: 50,
							};
							this.render();
						}
					},
					error: () => {
						delete this.installProgress[app_name];
						this.render();
					},
				});
			},
		);
	}

	handle_github_install() {
		const $input = this.$root.find(".ns-github-url");
		const url = $input.val().trim();

		if (!url) {
			frappe.show_alert({ message: __("Please enter a GitHub URL"), indicator: "orange" });
			return;
		}

		// Basic validation
		const ghPattern = /^https:\/\/github\.com\/[\w.\-]+\/[\w.\-]+(\.git)?$/;
		if (!ghPattern.test(url)) {
			frappe.show_alert({
				message: __("Invalid GitHub URL. Expected format: https://github.com/owner/repo"),
				indicator: "red",
			});
			return;
		}

		const appName = url
			.replace(/\.git$/, "")
			.split("/")
			.pop()
			.replace(/-/g, "_");

		// Skip scanning — apps are scanned at publish time on the registry
		frappe.confirm(__("Install <b>{0}</b> from GitHub?", [appName]), () =>
			this.handle_install(url, appName),
		);
	}

	show_scan_modal(result, url, appName) {
		const findings = (result.findings || [])
			.map(
				(f) => `
			<div class="ns-scan-finding">
				<span class="ns-scan-severity ${f.severity}">${f.severity}</span>
				<div>
					<div class="ns-scan-detail">${frappe.utils.escape_html(f.detail)}</div>
					${f.file ? `<div class="ns-scan-file">${frappe.utils.escape_html(f.file)}${f.line ? ":" + f.line : ""}</div>` : ""}
				</div>
			</div>
		`,
			)
			.join("");

		const d = new frappe.ui.Dialog({
			title: __("Safety Scan Results"),
			size: "large",
			fields: [
				{
					fieldtype: "HTML",
					options: `
						<div class="ns-scan-modal-content">
							<div class="ns-scan-summary">${frappe.utils.escape_html(result.summary)}</div>
							${findings}
						</div>
					`,
				},
			],
			primary_action_label: __("Install Anyway"),
			primary_action: () => {
				d.hide();
				this.handle_install(url, appName);
			},
			secondary_action_label: __("Cancel"),
			secondary_action: () => d.hide(),
		});
		d.show();
	}

	// ------------------------------------------------------------------
	// Buy / License
	// ------------------------------------------------------------------

	handle_buy(app_name) {
		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.buy_app",
			args: { app_name },
			callback: (r) => {
				const result = r.message || {};
				if (result.checkout_url) {
					window.open(result.checkout_url, "_blank");
				} else {
					frappe.show_alert({
						message: __("Could not create checkout session. Please try again."),
						indicator: "red",
					});
				}
			},
			error: () => {
				frappe.show_alert({
					message: __("Failed to initiate purchase. Please try again."),
					indicator: "red",
				});
			},
		});
	}

	handle_activate_license(app_name, license_key) {
		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.activate_license",
			args: { app_name, license_key },
			callback: (r) => {
				const result = r.message || {};
				if (result.status === "activated") {
					this.licenses[app_name] = { status: "Active", app: app_name };
					frappe.show_alert({
						message: __("License activated successfully!"),
						indicator: "green",
					});
					this.render();
				}
			},
			error: () => {
				frappe.show_alert({
					message: __("License activation failed. Please check your key."),
					indicator: "red",
				});
			},
		});
	}

	// ------------------------------------------------------------------
	// Bundle Install
	// ------------------------------------------------------------------

	handle_bundle_install(bundleName) {
		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.get_bundle_install_plan",
			args: { bundle_name: bundleName },
			callback: (r) => {
				const apps = r.message || [];
				const toInstall = apps.filter((a) => !a.is_installed && a.github_url);

				if (!toInstall.length) {
					frappe.show_alert({
						message: __("All apps in this bundle are already installed."),
						indicator: "green",
					});
					return;
				}

				const appList = toInstall
					.map((a) => `<li>${frappe.utils.escape_html(a.title || a.app)}</li>`)
					.join("");

				frappe.confirm(
					__("Install {0} app(s) from this bundle?<br><ul>{1}</ul>", [
						toInstall.length,
						appList,
					]),
					() => {
						this._install_bundle_apps(toInstall, 0);
					},
				);
			},
		});
	}

	_install_bundle_apps(apps, index) {
		if (index >= apps.length) {
			frappe.show_alert({
				message: __("All bundle apps have been queued for installation."),
				indicator: "green",
			});
			return;
		}

		const app = apps[index];
		this.installProgress[app.app] = { status: "Queued", progress: 5 };
		this.render();

		frappe.call({
			method: "nextstar_apps_store.nextstar_apps_store.api.install_from_url",
			args: { app_url: app.github_url },
			callback: () => {
				this.installProgress[app.app] = { status: "Queued...", progress: 10 };
				this.render();
				// Queue the next app installation
				this._install_bundle_apps(apps, index + 1);
			},
			error: () => {
				delete this.installProgress[app.app];
				this.render();
				frappe.show_alert({
					message: __("Failed to queue {0}. Stopping bundle install.", [
						app.title || app.app,
					]),
					indicator: "red",
				});
			},
		});
	}

	// ------------------------------------------------------------------
	// Realtime Progress
	// ------------------------------------------------------------------

	setup_realtime() {
		frappe.realtime.on("app_install_progress", (data) => {
			this.show_install_progress(data);
		});
	}

	show_install_progress(data) {
		if (!data || !data.app_name) return;

		const statusLabels = {
			downloading: "Downloading...",
			installing: "Installing...",
			complete: "Installation Complete",
			failed: "Installation Failed",
			uninstalling: "Uninstalling...",
			uninstalled: "Uninstall Complete",
		};

		const label = statusLabels[data.status] || data.status;

		if (data.status === "complete" || data.status === "uninstalled") {
			this.installProgress[data.app_name] = {
				status: label,
				progress: 100,
			};
			this.render();

			frappe.show_alert({
				message: __(
					data.status === "complete" ? "App installed successfully" : "App uninstalled",
				),
				indicator: "green",
			});

			// Refresh catalog after a moment
			setTimeout(async () => {
				delete this.installProgress[data.app_name];
				await this.load_catalog();
				this.apply_filters();
				this.render();
			}, 1500);
		} else if (data.status === "failed") {
			delete this.installProgress[data.app_name];
			this.render();

			frappe.msgprint({
				title: __("Installation Failed"),
				message: data.error || __("An unknown error occurred."),
				indicator: "red",
			});
		} else {
			this.installProgress[data.app_name] = {
				status: label,
				progress: data.progress || 0,
			};
			this.render();
		}
	}
}

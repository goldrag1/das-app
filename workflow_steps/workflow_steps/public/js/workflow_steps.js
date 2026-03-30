/**
 * Workflow Steps — Dynamic visual stepper for form sidebar
 *
 * Two modes:
 * 1. DocType has Frappe Workflow → render from workflow states
 * 2. DocType is submittable (no Workflow) → render from docstatus + status field + permissions
 *
 * No configuration needed. Fully dynamic.
 */

frappe.provide("workflow_steps");

workflow_steps = {
	_last_rendered: null,

	init() {
		const self = this;
		$(document).on("page-change", () => self._check_form());
		$(document).on("form-refresh", () => {
			self._last_rendered = null;
			self._check_form();
		});
	},

	_check_form() {
		if (!cur_frm || !cur_frm.sidebar || !cur_frm.sidebar.sidebar) return;
		const key =
			cur_frm.doctype +
			":" +
			cur_frm.docname +
			":" +
			(cur_frm.doc.workflow_state || cur_frm.doc.status || cur_frm.doc.docstatus);
		if (this._last_rendered === key) return;
		this._last_rendered = key;
		this.render(cur_frm);
	},

	async render(frm) {
		const has_workflow = !!frappe.workflow.get_state_fieldname(frm.doctype);
		const is_submittable = frm.meta.is_submittable;

		if (!has_workflow && !is_submittable) {
			this._remove_panel(frm);
			return;
		}

		let steps;
		if (has_workflow) {
			steps = await this._build_workflow_steps(frm);
		} else {
			steps = this._build_docstatus_steps(frm);
		}

		if (!steps || !steps.length) {
			this._remove_panel(frm);
			return;
		}

		const html = this._render_html(steps);
		this._inject_panel(frm, html);
	},

	// ─── Mode 1: Frappe Workflow ───────────────────────────────

	async _build_workflow_steps(frm) {
		const workflow = frappe.workflow.workflows[frm.doctype];
		if (!workflow || !workflow.states || !workflow.states.length) return null;

		const state_field = frappe.workflow.get_state_fieldname(frm.doctype);
		const current_state = frm.doc[state_field];
		const states = workflow.states;
		const current_idx = states.findIndex((s) => s.state === current_state);

		const [history, transitions] = await Promise.all([
			this._fetch_comments(frm),
			this._fetch_transitions(frm),
		]);

		const history_map = {};
		for (const entry of history) {
			for (const s of states) {
				if (entry.content && entry.content.includes(s.state)) {
					history_map[s.state] = entry;
				}
			}
		}

		return states.map((s, idx) => {
			let status;
			if (frm.doc.docstatus === 2 && idx === current_idx) status = "rejected";
			else if (idx < current_idx) status = "completed";
			else if (idx === current_idx) status = "current";
			else status = "pending";

			const hist = history_map[s.state];
			let actions = [];
			if (status === "current" && transitions.length) {
				actions = transitions.map((t) => ({
					action: t.action,
					is_reject: this._is_reject(t, states, current_idx),
				}));
			}

			return {
				label: s.workflow_step_label || s.state,
				status,
				role: s.allow_edit || "",
				actor: hist ? hist.owner : null,
				timestamp: hist ? hist.creation : null,
				actions,
			};
		});
	},

	// ─── Mode 2: Docstatus + Status + Permissions ─────────────

	_build_docstatus_steps(frm) {
		const docstatus = frm.doc.docstatus || 0;
		const status_val = frm.doc.status || "";

		// Get roles from permissions
		const perms = (frm.meta.permissions || []).filter((p) => p.permlevel === 0);
		const submit_roles = perms
			.filter((p) => p.submit)
			.map((p) => p.role)
			.filter((r) => !["Administrator", "All", "Guest"].includes(r));
		const create_roles = perms
			.filter((p) => p.create)
			.map((p) => p.role)
			.filter((r) => !["Administrator", "All", "Guest"].includes(r));

		const creator_role = create_roles[0] || "";
		const approver_role =
			submit_roles.find((r) => r.includes("Manager")) || submit_roles[0] || creator_role;

		// Build steps based on docstatus
		const steps = [];

		// Step 1: Draft
		steps.push({
			label: __("Nháp"),
			status: docstatus === 0 ? "current" : "completed",
			role: creator_role,
			actor: docstatus > 0 ? frm.doc.owner : null,
			timestamp: docstatus > 0 ? frm.doc.creation : null,
			actions:
				docstatus === 0 && !frm.is_new()
					? [
							{
								action: __("Ghi sổ"),
								is_reject: false,
								is_submit: true,
							},
						]
					: [],
		});

		// Step 2: Submitted
		if (docstatus === 2) {
			// Cancelled
			steps.push({
				label: __("Đã ghi sổ"),
				status: "completed",
				role: approver_role,
				actor: frm.doc.modified_by,
				timestamp: frm.doc.modified,
				actions: [],
			});
			steps.push({
				label: __("Đã hủy"),
				status: "rejected",
				role: approver_role,
				actor: frm.doc.modified_by,
				timestamp: frm.doc.modified,
				actions: [],
			});
		} else {
			steps.push({
				label: __("Đã ghi sổ"),
				status: docstatus === 1 ? "current" : "pending",
				role: approver_role,
				actor: docstatus === 1 ? frm.doc.modified_by : null,
				timestamp: docstatus === 1 ? frm.doc.modified : null,
				actions: [],
			});
		}

		// Step 3+: Status-based sub-steps (only if submitted and has status field)
		if (docstatus === 1 && status_val) {
			const status_steps = this._get_status_progression(frm, status_val);
			if (status_steps.length) {
				// Replace the "Đã ghi sổ" current marker — actual current is the status step
				steps[1].status = "completed";
				steps.push(...status_steps);
			}
		}

		return steps;
	},

	_get_status_progression(frm, current_status) {
		// Find status field and its options
		const status_field = frm.meta.fields.find(
			(f) => f.fieldname === "status" && f.fieldtype === "Select",
		);
		if (!status_field || !status_field.options) return [];

		const all_statuses = status_field.options.split("\n").filter((s) => s.trim());

		// Filter to meaningful post-submit statuses
		const skip = ["Draft", "Cancelled", "Closed", "On Hold"];
		const post_submit = all_statuses.filter((s) => !skip.includes(s));
		if (post_submit.length <= 1) return [];

		const current_idx = post_submit.indexOf(current_status);
		if (current_idx < 0) return [];

		return post_submit.map((s, idx) => ({
			label: __(s),
			status: idx < current_idx ? "completed" : idx === current_idx ? "current" : "pending",
			role: "",
			actor: idx === current_idx ? frm.doc.modified_by : null,
			timestamp: idx === current_idx ? frm.doc.modified : null,
			actions: [],
		}));
	},

	// ─── Shared: Fetch & Render ───────────────────────────────

	async _fetch_comments(frm) {
		if (frm.is_new()) return [];
		try {
			return await frappe.xcall("frappe.client.get_list", {
				doctype: "Comment",
				filters: {
					reference_doctype: frm.doctype,
					reference_name: frm.docname,
					comment_type: "Workflow",
				},
				fields: ["content", "owner", "creation"],
				order_by: "creation asc",
				limit_page_length: 100,
			});
		} catch (e) {
			return [];
		}
	},

	async _fetch_transitions(frm) {
		if (frm.is_new() || frm.doc.docstatus === 2) return [];
		try {
			return await frappe.xcall("frappe.model.workflow.get_transitions", { doc: frm.doc });
		} catch (e) {
			return [];
		}
	},

	_is_reject(transition, states, current_idx) {
		const next_idx = states.findIndex((s) => s.state === transition.next_state);
		if (next_idx >= 0 && next_idx < current_idx) return true;
		return /reject|cancel|từ chối|hủy/i.test(transition.action || "");
	},

	_render_html(steps) {
		const check_svg =
			'<svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="3" stroke-linecap="round"><polyline points="20 6 9 17 4 12"></polyline></svg>';
		const x_svg =
			'<svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="3" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>';

		const html = steps
			.map((step) => {
				let circle = "";
				if (step.status === "completed") circle = check_svg;
				else if (step.status === "current") circle = '<div class="wf-dot"></div>';
				else if (step.status === "rejected") circle = x_svg;

				let meta = "";
				if ((step.status === "completed" || step.status === "rejected") && step.actor) {
					const initial = (step.actor || "?")[0].toUpperCase();
					const time = step.timestamp ? frappe.datetime.prettyDate(step.timestamp) : "";
					meta = `<div class="wf-step-meta"><span class="wf-step-avatar">${initial}</span>${frappe.user.full_name(step.actor)} · ${time}</div>`;
				} else if (step.status === "current" && step.role) {
					meta = `<div class="wf-step-meta">${__("Chờ")}: ${step.role}</div>`;
				}

				let actions = "";
				if (step.actions.length) {
					const btns = step.actions
						.map((a) => {
							if (a.is_submit) {
								return `<button class="btn-wf-action btn-wf-approve" data-submit="1">${a.action}</button>`;
							}
							const cls = a.is_reject
								? "btn-wf-action btn-wf-reject"
								: "btn-wf-action btn-wf-approve";
							return `<button class="${cls}" data-action="${encodeURIComponent(a.action)}">${a.action}</button>`;
						})
						.join("");
					actions = `<div class="wf-step-actions">${btns}</div>`;
				}

				return `
			<div class="wf-step wf-step--${step.status}">
				<div class="wf-step-indicator">
					<div class="wf-step-circle">${circle}</div>
					<div class="wf-step-line"></div>
				</div>
				<div class="wf-step-content">
					<div class="wf-step-label">${step.label}</div>
					${meta}
					${actions}
				</div>
			</div>`;
			})
			.join("");

		return `<div class="wf-steps-panel sidebar-section">${html}</div>`;
	},

	_inject_panel(frm, html) {
		if (!frm.sidebar || !frm.sidebar.sidebar) return;
		frm.sidebar.sidebar.find(".wf-steps-panel").remove();

		const $panel = $(html);

		// Workflow action buttons
		$panel.find(".btn-wf-action[data-action]").on("click", function (e) {
			e.preventDefault();
			const action = decodeURIComponent($(this).data("action"));
			workflow_steps._apply_workflow_action(frm, action);
		});

		// Submit button (for non-workflow submittable docs)
		$panel.find(".btn-wf-action[data-submit]").on("click", function (e) {
			e.preventDefault();
			if (frm.doc.docstatus === 0) {
				frm.savesubmit();
			}
		});

		const $first = frm.sidebar.sidebar.find(".sidebar-section").first();
		if ($first.length) $first.after($panel);
		else frm.sidebar.sidebar.prepend($panel);
	},

	_remove_panel(frm) {
		if (frm && frm.sidebar && frm.sidebar.sidebar) {
			frm.sidebar.sidebar.find(".wf-steps-panel").remove();
		}
	},

	async _apply_workflow_action(frm, action) {
		try {
			await frappe.xcall("frappe.model.workflow.apply_workflow", { doc: frm.doc, action });
			frm.reload_doc();
		} catch (e) {
			frappe.msgprint({
				title: __("Lỗi"),
				message: e.message || __("Không thể thực hiện"),
				indicator: "red",
			});
		}
	},
};

workflow_steps.init();

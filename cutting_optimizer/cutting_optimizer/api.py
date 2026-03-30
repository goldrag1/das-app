"""Cutting Optimizer API -- suggest cutting plans and compare with actuals.

Graceful degradation: if steel_fabrication is not installed,
this app does nothing (but that shouldn't happen in practice).
"""

import frappe
from frappe import _
from frappe.utils import flt


@frappe.whitelist()
def suggest_cutting_plans():
    """Run optimization and return suggested Cutting Plans.

    Fetches pending WO demands and available coil inventory from
    steel_fabrication APIs, runs the configured algorithm, and
    returns suggestions.
    """
    settings = frappe.get_single("Optimizer Settings")
    if not settings.enabled:
        return {"status": "disabled"}

    config = _get_config(settings)
    demands = _get_pending_demands()
    inventory = _get_available_coils()

    if not demands or not inventory:
        return {"status": "no_data", "demands": len(demands), "coils": len(inventory)}

    from .algorithms.greedy import optimize
    from .algorithms.common import Demand, Coil

    # Convert to algorithm types
    demand_objs = [
        Demand(
            wo=d["wo"], item=d["item"],
            steel_type=d["steel_type"], thickness_mm=d["thickness_mm"],
            unfolded_width_mm=d["unfolded_width_mm"],
            product_length_m=d["product_length_m"],
            qty=d["qty"], priority=d.get("priority", 0),
        )
        for d in demands
    ]
    coil_objs = [
        Coil(
            batch=c["batch"], item=c["item"],
            steel_type=c["steel_type"], thickness_mm=c["thickness_mm"],
            width_mm=c["width_mm"], length_m=c["length_m"],
            weight_kg=c["weight_kg"], warehouse=c["warehouse"],
        )
        for c in inventory
    ]

    suggestions = optimize(demand_objs, coil_objs, config)

    # Log the run
    _log_run(len(demands), len(inventory), len(suggestions), suggestions)

    return {
        "status": "ok",
        "suggestions": [_format_suggestion(s) for s in suggestions],
        "demands_total": len(demands),
        "coils_checked": len(inventory),
    }


@frappe.whitelist()
def compare_with_actual(cutting_plan):
    """Compare a completed Cutting Plan with what the optimizer would have suggested.

    Used in shadow mode (Phase 2) to measure algorithm quality.
    """
    cp = frappe.get_doc("Cutting Plan", cutting_plan)
    if cp.status != "Completed":
        return {"error": "CP not completed"}

    # Get the actual metrics from the CP
    actual_metrics = {
        "waste_pct": flt(cp.waste_pct),
        "waste_kg": flt(cp.waste_weight_kg),
    }

    # TODO: Run optimizer with same input constraints and compare
    return {
        "actual": actual_metrics,
        "suggested": None,  # Implement when shadow mode is active
        "delta_waste_pct": None,
    }


def _get_pending_demands():
    """Get pending WO demands from steel_fabrication."""
    try:
        wos = frappe.get_all(
            "Work Order",
            filters={"status": ["in", ["Not Started", "In Process"]], "docstatus": 1},
            fields=["name", "production_item", "qty", "bom_no", "sales_order"],
        )
    except Exception:
        return []

    demands = []
    for wo in wos:
        item = frappe.get_cached_doc("Item", wo.production_item)
        if not item.get("sf_unfolded_width_mm"):
            continue

        demands.append({
            "wo": wo.name,
            "item": wo.production_item,
            "steel_type": item.get("sf_steel_type"),
            "thickness_mm": flt(item.get("sf_thickness_mm")),
            "unfolded_width_mm": flt(item.get("sf_unfolded_width_mm")),
            "product_length_m": flt(item.get("sf_product_length_m")),
            "qty": int(wo.qty),
        })

    return demands


def _get_available_coils():
    """Get available coil inventory from steel_fabrication."""
    try:
        from steel_fabrication.api.coil import suggest_coils  # noqa: F401
    except ImportError:
        return []

    # Get all NVL items with steel dimensions
    items = frappe.get_all(
        "Item",
        filters={"sf_steel_type": ["is", "set"], "has_batch_no": 1, "disabled": 0},
        fields=["name", "sf_steel_type", "sf_thickness_mm", "sf_unfolded_width_mm"],
    )

    coils = []
    for item in items:
        batches = frappe.db.sql(
            """
            SELECT
                b.name as batch, b.item, b.sf_steel_type as steel_type,
                b.sf_thickness_mm as thickness_mm, b.sf_width_mm as width_mm,
                b.sf_original_length_m as length_m,
                SUM(sbe.qty) as weight_kg, sbe.warehouse
            FROM `tabBatch` b
            INNER JOIN `tabSerial and Batch Entry` sbe
                ON sbe.batch_no = b.name AND sbe.is_cancelled = 0
            WHERE b.item = %s AND b.disabled = 0
            GROUP BY b.name, sbe.warehouse
            HAVING weight_kg > 5
            """,
            item.name,
            as_dict=True,
        )
        coils.extend(batches)

    return coils


def _get_config(settings):
    """Convert Optimizer Settings to config dict."""
    return {
        "coil_priority": settings.coil_priority or "best_fit",
        "wo_priority": settings.wo_priority or "deadline",
        "max_trim_pct": flt(settings.max_trim_pct) or 5,
        "min_remnant_length_m": flt(settings.min_remnant_length_m) or 2,
        "min_remnant_weight_kg": flt(settings.min_remnant_weight_kg) or 5,
        "allow_cross_wo": bool(settings.allow_cross_wo),
        "max_slit_knives": int(settings.max_slit_knives or 10),
        "slit_kerf_mm": flt(settings.slit_kerf_mm) or 2,
    }


def _format_suggestion(s):
    """Format a Suggestion object for API response."""
    return {
        "input_batch": s.input_batch,
        "slit_pattern": {
            "strips": [{"width_mm": st.width_mm} for st in (s.slit_pattern.strips if s.slit_pattern else [])],
            "trim_pct": s.slit_pattern.trim_pct if s.slit_pattern else 0,
        },
        "cut_plans": [
            {
                "strip_width_mm": cp.strip.width_mm,
                "cuts": cp.cuts,
                "remnant_m": cp.remnant_m,
            }
            for cp in s.cut_plans
        ],
        "metrics": s.metrics,
    }


def _log_run(demand_count, coil_count, suggestion_count, suggestions):
    """Log an optimization run."""
    try:
        log = frappe.new_doc("Optimizer Run Log")
        log.demand_count = demand_count
        log.coil_count = coil_count
        log.suggestion_count = suggestion_count
        log.total_utilization_pct = (
            sum(s.metrics.get("utilization_pct", 0) for s in suggestions) / len(suggestions)
            if suggestions else 0
        )
        log.status = "Success"
        log.flags.ignore_permissions = True
        log.insert()
    except Exception:
        pass

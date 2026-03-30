"""Greedy heuristic for coil cutting optimization.

Phase 2 algorithm -- fast, simple, good enough for most cases.
Follows the 5-step process from spec section 11.3.

No external dependencies. Pure Python.
"""

from .common import (
    Demand, Coil, SlitPattern, SlitStrip, CutPlan, Suggestion,
    calc_weight, group_demands_by_material, first_fit_decreasing,
)
from frappe.utils import flt


def optimize(demands, inventory, config):
    """Run greedy optimization.

    Args:
        demands: list of Demand objects
        inventory: list of Coil objects
        config: dict with algorithm knobs (from Optimizer Settings)

    Returns:
        list of Suggestion objects
    """
    suggestions = []
    max_trim_pct = flt(config.get("max_trim_pct", 5))
    min_remnant_m = flt(config.get("min_remnant_length_m", 2))
    kerf_mm = flt(config.get("slit_kerf_mm", 2))
    max_knives = int(config.get("max_slit_knives", 10))
    allow_cross = config.get("allow_cross_wo", True)

    # Step 1-2: Group demands by material
    groups = group_demands_by_material(demands)

    for (steel_type, thickness), group_demands in groups.items():
        # Sort demands by width descending (FFD)
        group_demands.sort(key=lambda d: d.unfolded_width_mm, reverse=True)

        # Filter matching coils
        matching_coils = [
            c for c in inventory
            if c.steel_type == steel_type and c.thickness_mm == thickness
        ]
        matching_coils.sort(key=lambda c: c.width_mm)  # best_fit default

        remaining_demands = list(group_demands)

        for coil in matching_coils:
            if not remaining_demands:
                break

            # Step 3: Optimize slit (width packing)
            slit = _optimize_slit(
                coil, remaining_demands, kerf_mm, max_knives, max_trim_pct
            )
            if not slit or not slit.strips:
                continue

            # Step 4: Optimize cut (length packing) for each strip
            cut_plans = []
            for strip in slit.strips:
                plan = _optimize_cut(
                    strip, coil.length_m, remaining_demands, min_remnant_m
                )
                cut_plans.append(plan)

            # Step 5: Create suggestion
            suggestion = Suggestion(
                input_batch=coil.batch,
                slit_pattern=slit,
                cut_plans=cut_plans,
                metrics=_calculate_metrics(coil, slit, cut_plans),
            )
            suggestions.append(suggestion)

            # Remove fulfilled demands
            for plan in cut_plans:
                for cut in plan.cuts:
                    _remove_demand(remaining_demands, cut["wo"], cut["qty"])

    return suggestions


def _optimize_slit(coil, demands, kerf_mm, max_knives, max_trim_pct):
    """Pack demand widths into coil width using FFD."""
    # Get unique widths needed
    width_items = []
    for d in demands:
        if d.unfolded_width_mm <= coil.width_mm:
            width_items.append((d.unfolded_width_mm, d))

    if not width_items:
        return None

    # FFD pack widths into the coil width
    bins = first_fit_decreasing(width_items, coil.width_mm, kerf_mm)

    if not bins:
        return None

    # Use the first bin (best utilization)
    best_bin = bins[0]
    if len(best_bin) > max_knives:
        best_bin = best_bin[:max_knives]

    total_width = sum(w for w, _ in best_bin) + kerf_mm * len(best_bin)
    trim_mm = coil.width_mm - total_width
    trim_pct = (trim_mm / coil.width_mm) * 100

    if trim_pct > max_trim_pct:
        return None  # Too much waste, skip this coil

    strips = [SlitStrip(width_mm=w, assigned_demands=[d]) for w, d in best_bin]

    return SlitPattern(
        coil=coil,
        strips=strips,
        trim_mm=trim_mm,
        trim_pct=trim_pct,
    )


def _optimize_cut(strip, coil_length_m, demands, min_remnant_m):
    """Pack demand lengths into strip length using greedy."""
    cuts = []
    remaining_length = coil_length_m

    # Filter demands matching this strip width
    matching = [
        d for d in demands
        if d.unfolded_width_mm == strip.width_mm and d.qty > 0
    ]

    for d in matching:
        available_qty = int(remaining_length / d.product_length_m) if d.product_length_m > 0 else 0
        qty_to_cut = min(available_qty, d.qty)

        if qty_to_cut > 0:
            cuts.append({
                "wo": d.wo,
                "item": d.item,
                "length_m": d.product_length_m,
                "qty": qty_to_cut,
            })
            remaining_length -= qty_to_cut * d.product_length_m

    remnant = remaining_length if remaining_length >= min_remnant_m else 0

    return CutPlan(strip=strip, cuts=cuts, remnant_m=remnant)


def _calculate_metrics(coil, slit, cut_plans):
    """Calculate optimization metrics."""
    total_used = sum(
        sum(c["length_m"] * c["qty"] for c in plan.cuts)
        for plan in cut_plans
    )
    total_remnant = sum(plan.remnant_m for plan in cut_plans)

    return {
        "trim_pct": flt(slit.trim_pct, 2),
        "utilization_pct": flt(total_used / coil.length_m * 100, 2) if coil.length_m > 0 else 0,
        "remnant_m": flt(total_remnant, 2),
        "wo_served": len(set(c["wo"] for plan in cut_plans for c in plan.cuts)),
    }


def _remove_demand(demands, wo, qty_fulfilled):
    """Remove or reduce fulfilled demand."""
    for d in demands:
        if d.wo == wo and d.qty > 0:
            d.qty = max(0, d.qty - qty_fulfilled)
            break

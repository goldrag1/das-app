"""Common types and utilities for cutting optimization algorithms.

All algorithms operate on these data structures. No external dependencies.
"""

from dataclasses import dataclass, field
from typing import List, Optional
from frappe.utils import flt


@dataclass
class Demand:
    """A single WO demand for material."""
    wo: str
    item: str
    steel_type: str
    thickness_mm: float
    unfolded_width_mm: float
    product_length_m: float
    qty: int
    priority: int = 0  # lower = higher priority


@dataclass
class Coil:
    """An available coil in inventory."""
    batch: str
    item: str
    steel_type: str
    thickness_mm: float
    width_mm: float
    length_m: float
    weight_kg: float
    warehouse: str


@dataclass
class SlitStrip:
    """A strip resulting from a slit operation."""
    width_mm: float
    assigned_demands: List[Demand] = field(default_factory=list)


@dataclass
class SlitPattern:
    """A slit pattern for one coil -- how to divide the width."""
    coil: Coil
    strips: List[SlitStrip] = field(default_factory=list)
    trim_mm: float = 0
    trim_pct: float = 0


@dataclass
class CutPlan:
    """A cut plan for one strip -- how to divide the length."""
    strip: SlitStrip
    cuts: List[dict] = field(default_factory=list)  # [{wo, length_m, qty}]
    remnant_m: float = 0


@dataclass
class Suggestion:
    """A complete cutting plan suggestion."""
    input_batch: str
    slit_pattern: Optional[SlitPattern] = None
    cut_plans: List[CutPlan] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


def calc_weight(width_mm, length_m, thickness_mm, density):
    """Calculate weight from rectangle dimensions."""
    return flt((width_mm / 1000) * length_m * thickness_mm * density, 2)


def group_demands_by_material(demands):
    """Group demands by (steel_type, thickness_mm). Only same-group can share a coil."""
    groups = {}
    for d in demands:
        key = (d.steel_type, d.thickness_mm)
        groups.setdefault(key, []).append(d)
    return groups


def first_fit_decreasing(items, bin_capacity, kerf=0):
    """Classic FFD bin packing for 1D items into bins.

    Args:
        items: list of (size, data) tuples, where size is the dimension to pack
        bin_capacity: maximum size per bin
        kerf: material lost per cut (e.g. slit kerf)

    Returns:
        list of bins, each bin is a list of (size, data) tuples
    """
    sorted_items = sorted(items, key=lambda x: x[0], reverse=True)
    bins = []

    for size, data in sorted_items:
        placed = False
        for b in bins:
            current = sum(s for s, _ in b) + kerf * len(b)
            if current + size + kerf <= bin_capacity:
                b.append((size, data))
                placed = True
                break
        if not placed:
            bins.append([(size, data)])

    return bins

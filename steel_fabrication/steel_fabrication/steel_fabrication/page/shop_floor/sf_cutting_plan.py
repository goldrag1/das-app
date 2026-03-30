"""Shop Floor Cutting Plan API — thin wrapper around cutting_plan API.

Re-exports whitelisted functions so they're accessible via the shop floor
API path: shop_floor.shop_floor.<fn>
"""

import frappe
from frappe import _

from steel_fabrication.api.cutting_plan import (
    get_cutting_plans,
    get_cutting_plan_detail,
    start_cutting_plan,
    complete_cutting_plan,
    create_next_cutting_plan,
    create_cutting_plan,
    search_batch_for_cp,
)

# Re-export all (used by shop_floor.py facade)
__all__ = [
    "get_cutting_plans",
    "get_cutting_plan_detail",
    "start_cutting_plan",
    "complete_cutting_plan",
    "create_next_cutting_plan",
    "create_cutting_plan",
    "search_batch_for_cp",
]

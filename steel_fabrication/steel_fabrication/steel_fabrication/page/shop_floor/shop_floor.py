"""Shop Floor API — facade module.

All logic lives in sf_*.py submodules. This file re-exports every
@frappe.whitelist() function so the API path
steel_fabrication.steel_fabrication.page.shop_floor.shop_floor.<fn>
remains unchanged.
"""

# ── Dashboard ───────────────────────────────────────────────────────
from .sf_dashboard import get_dashboard_data, get_work_orders  # noqa: F401

# ── Job Card ────────────────────────────────────────────────────────
from .sf_job_card import (  # noqa: F401
    get_job_cards,
    get_job_card_detail,
    start_job_card,
    save_job_card_progress,
    complete_job_card,
    create_custom_job_card,
)

# ── Input Material ──────────────────────────────────────────────────
from .sf_input_material import (  # noqa: F401
    add_input_material,
    remove_input_material,
    scan_coil_for_job_card,
)

# ── BOM ─────────────────────────────────────────────────────────────
from .sf_bom import (  # noqa: F401
    get_available_boms,
    get_bom_outputs,
    create_bom_from_job_card,
)

# ── Post-Operation ──────────────────────────────────────────────────
from .sf_post_operation import (  # noqa: F401
    transfer_to_next_operation,
    get_post_operation_data,
    process_post_operation,
)

# ── Print / Labels ──────────────────────────────────────────────────
from .sf_print import (  # noqa: F401
    get_print_data_batch,
    print_batch_labels,
    search_serial_for_print,
    get_serial_info,
)

# ── Search ──────────────────────────────────────────────────────────
from .sf_search import (  # noqa: F401
    search_nvl_input,
    search_serial_no,
    search_items,
    search_scrap_items,
    search_operations,
    search_workstations,
)

# ── Cutting Plan ───────────────────────────────────────────────────
from .sf_cutting_plan import (  # noqa: F401
    get_cutting_plans,
    get_cutting_plan_detail,
    start_cutting_plan,
    complete_cutting_plan,
    create_next_cutting_plan,
    create_cutting_plan,
    search_batch_for_cp,
)

# ── Legacy ──────────────────────────────────────────────────────────
from .sf_legacy import get_job_card_data, save_progress, swap_coil  # noqa: F401

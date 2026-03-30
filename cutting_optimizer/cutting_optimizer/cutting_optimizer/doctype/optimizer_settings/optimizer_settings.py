# Copyright (c) 2026, Nextstar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class OptimizerSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		enabled: DF.Check
		mode: DF.Literal["", "shadow", "active"]
		coil_priority: DF.Literal["", "best_fit", "smallest_first", "fifo"]
		wo_priority: DF.Literal["", "deadline", "largest_first", "smallest_first"]
		allow_cross_wo: DF.Check
		max_slit_knives: DF.Int
		max_trim_pct: DF.Float
		min_remnant_length_m: DF.Float
		min_remnant_weight_kg: DF.Float
		slit_kerf_mm: DF.Float
	# end: auto-generated types

	pass

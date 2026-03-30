# Copyright (c) 2026, Nextstar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class OptimizerRunLog(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		demand_count: DF.Int
		coil_count: DF.Int
		suggestion_count: DF.Int
		total_utilization_pct: DF.Float
		status: DF.Literal["", "Success", "Error", "No Data"]
		error: DF.SmallText
	# end: auto-generated types

	pass

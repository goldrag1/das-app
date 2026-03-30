"""Steel Barem controller — density lookup table for steel types."""

import frappe
from frappe.model.document import Document


class SteelBarem(Document):
	def validate(self):
		if self.density and self.density <= 0:
			frappe.throw("Density must be a positive number.")

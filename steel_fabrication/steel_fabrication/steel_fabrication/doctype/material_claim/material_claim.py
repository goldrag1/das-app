"""Material Claim controller — supplier quality claims tracking."""

import frappe
from frappe.model.document import Document


class MaterialClaim(Document):
	def validate(self):
		if self.status == "Resolved" and not self.resolution:
			frappe.throw("Please provide a resolution before marking as Resolved.")

		if self.claim_amount and self.claim_amount < 0:
			frappe.throw("Claim amount cannot be negative.")

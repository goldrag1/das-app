"""Barem weight calculation API."""

import frappe
from frappe import _


@frappe.whitelist()
def calculate_weight(length_m, width_m, thickness_mm, steel_type=None, density=None):
	"""Calculate theoretical weight: L x W x T x density.

	If density not provided, look up from Steel Barem by steel_type.
	Returns dict with weight_kg and density used.
	"""
	# Validate and convert inputs
	try:
		length_m = float(length_m)
		width_m = float(width_m)
		thickness_mm = float(thickness_mm)
	except (TypeError, ValueError):
		frappe.throw(_("Length, width, and thickness must be valid numbers."))

	if length_m <= 0 or width_m <= 0 or thickness_mm <= 0:
		frappe.throw(_("Length, width, and thickness must be positive numbers."))

	# Resolve density
	if density:
		try:
			density = float(density)
		except (TypeError, ValueError):
			frappe.throw(_("Density must be a valid number."))
		if density <= 0:
			frappe.throw(_("Density must be a positive number."))
	else:
		if not steel_type:
			frappe.throw(_("Either density or steel_type must be provided."))

		# Look up density from Steel Barem
		barem_density = frappe.db.get_value(
			"Steel Barem",
			{"steel_type": steel_type},
			"density",
		)
		if not barem_density:
			frappe.throw(
				_("No barem density found for steel type: {0}").format(steel_type)
			)
		density = float(barem_density)
		steel_type = steel_type

	# Calculate: weight = length(m) * width(m) * thickness(mm) * density(kg/m^2/mm)
	weight_kg = length_m * width_m * thickness_mm * density

	return {
		"weight_kg": round(weight_kg, 3),
		"density": density,
		"steel_type": steel_type or "",
	}

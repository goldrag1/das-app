"""Server-side validate hook for Quotation — barem weight recalculation + tracking token."""

import uuid

import frappe
from frappe import _


def validate(doc, method=None):
	"""Run all Quotation validate hooks."""
	_recalculate_barem_weights(doc)
	generate_tracking_token(doc)


def generate_tracking_token(doc):
	"""Generate a UUID tracking token for the Quotation if not already set.

	Called on validate. Token stored in sf_tracking_token custom field.
	The token is used to build the public order-status URL for QR codes.
	"""
	if not doc.get("sf_tracking_token"):
		doc.sf_tracking_token = str(uuid.uuid4())


def _recalculate_barem_weights(doc):
	"""Recalculate barem weight server-side for each Quotation Item.

	Looks up density from Steel Barem by the item's Item Group.
	"""
	for item in doc.get("items", []):
		length_m = item.get("sf_length_m")
		width_m = item.get("sf_width_m")
		thickness_mm = item.get("sf_thickness_mm")

		if not (length_m and width_m and thickness_mm):
			continue

		# Validate positive values
		try:
			length_m = float(length_m)
			width_m = float(width_m)
			thickness_mm = float(thickness_mm)
		except (TypeError, ValueError):
			continue

		if length_m <= 0 or width_m <= 0 or thickness_mm <= 0:
			continue

		# Look up density from Steel Barem using Item Group as steel_type
		steel_type = frappe.db.get_value("Item", item.item_code, "item_group") if item.item_code else None

		density = None
		if steel_type:
			density = frappe.db.get_value(
				"Steel Barem",
				{"steel_type": steel_type},
				"density",
			)

		if not density:
			# Try a default density for common steel
			density = 7.85

		density = float(density)
		weight_kg = round(length_m * width_m * thickness_mm * density, 3)

		item.sf_barem_density = density
		item.sf_barem_weight_kg = weight_kg

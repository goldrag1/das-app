"""Server-side validate hook for Sales Invoice — weight deviation calculation."""

import frappe
from frappe import _


def validate(doc, method=None):
	"""Calculate weight deviation for each Sales Invoice Item.

	deviation = (actual - barem) / barem * 100
	"""
	settings = frappe.get_cached_doc("Steel Fabrication Settings")
	alert_threshold = settings.deviation_alert_threshold_pct or 5.0

	has_alert = False

	for item in doc.get("items", []):
		actual = item.get("sf_actual_weight_kg")
		barem = item.get("sf_barem_weight_kg")

		if not actual or not barem or barem <= 0:
			item.sf_weight_deviation_pct = 0
			continue

		try:
			actual = float(actual)
			barem = float(barem)
		except (TypeError, ValueError):
			item.sf_weight_deviation_pct = 0
			continue

		deviation = round((actual - barem) / barem * 100, 2)
		item.sf_weight_deviation_pct = deviation

		if abs(deviation) > alert_threshold:
			has_alert = True
			frappe.msgprint(
				_("Row {0}: Weight deviation {1}% exceeds threshold {2}% for item {3}").format(
					item.idx, deviation, alert_threshold, item.item_code
				),
				indicator="orange",
				alert=True,
			)

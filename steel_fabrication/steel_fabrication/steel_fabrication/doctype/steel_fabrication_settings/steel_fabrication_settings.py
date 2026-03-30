"""Steel Fabrication Settings controller."""

import frappe
from frappe.model.document import Document


class SteelFabricationSettings(Document):
	pass


def get_settings():
	"""Return the cached Steel Fabrication Settings singleton."""
	return frappe.get_cached_doc("Steel Fabrication Settings")


@frappe.whitelist()
def generate_demo_data():
	"""Generate full demo data (called from Settings page button)."""
	frappe.only_for("System Manager")

	frappe.enqueue(
		"steel_fabrication.demo_full.setup_full_demo",
		queue="long",
		timeout=1800,
	)

	frappe.db.set_single_value(
		"Steel Fabrication Settings", "demo_data_status", "Đang tạo... (chạy nền)"
	)
	frappe.db.commit()

	return {"status": "queued", "message": "Đang tạo dữ liệu mẫu trong nền. Vui lòng đợi vài phút."}


@frappe.whitelist()
def cleanup_demo_data():
	"""Clean up demo data (called from Settings page button)."""
	frappe.only_for("System Manager")

	frappe.enqueue(
		"steel_fabrication.demo_full.cleanup_demo_data",
		queue="long",
		timeout=1800,
	)

	frappe.db.set_single_value(
		"Steel Fabrication Settings", "demo_data_status", "Đang xóa... (chạy nền)"
	)
	frappe.db.commit()

	return {"status": "queued", "message": "Đang xóa dữ liệu mẫu trong nền. Vui lòng đợi vài phút."}

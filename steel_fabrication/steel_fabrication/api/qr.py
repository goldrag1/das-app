"""QR code generation utilities for order tracking."""

import base64
import io

import frappe
import qrcode


@frappe.whitelist(allow_guest=True)
def get_qr_base64(token):
	"""Generate a QR code as base64 PNG.

	The QR code encodes the URL: {site_url}/order-status/{token}
	Returns base64 string for embedding in <img src="data:image/png;base64,...">
	"""
	if not token:
		frappe.throw("Token is required")

	site_url = frappe.utils.get_url()
	url = f"{site_url}/order-status/{token}"

	qr = qrcode.QRCode(
		version=1,
		error_correction=qrcode.constants.ERROR_CORRECT_M,
		box_size=6,
		border=2,
	)
	qr.add_data(url)
	qr.make(fit=True)

	img = qr.make_image(fill_color="black", back_color="white")

	buffer = io.BytesIO()
	img.save(buffer, format="PNG")
	buffer.seek(0)

	return base64.b64encode(buffer.read()).decode("utf-8")


def get_qr_for_print(quotation_name):
	"""Generate QR code for a Quotation's print format.

	Looks up the sf_tracking_token and generates the QR.
	Returns base64 string or empty string if no token.
	"""
	token = frappe.db.get_value("Quotation", quotation_name, "sf_tracking_token")

	if not token:
		return ""

	return get_qr_base64(token)

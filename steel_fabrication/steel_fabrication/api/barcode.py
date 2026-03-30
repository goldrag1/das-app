"""Barcode generation utilities for label printing."""

import io

import frappe
import barcode
from barcode.writer import SVGWriter


@frappe.whitelist()
def get_code128_svg(code):
	"""Generate a Code128 barcode as inline SVG markup.

	Args:
		code: The string to encode in the barcode.

	Returns:
		SVG markup string (no XML declaration) for embedding in HTML templates.
	"""
	if not code:
		return ""

	code128 = barcode.get_barcode_class("code128")
	writer = SVGWriter()

	# Configure writer for compact label output
	writer.set_options({
		"module_width": 0.25,
		"module_height": 6.0,
		"quiet_zone": 1.0,
		"font_size": 0,  # Hide text below barcode (we render it separately)
		"text_distance": 0,
		"write_text": False,
	})

	bc = code128(str(code), writer=writer)

	buffer = io.BytesIO()
	bc.write(buffer)
	buffer.seek(0)

	svg_content = buffer.read().decode("utf-8")

	# Strip XML declaration and doctype for inline embedding
	lines = svg_content.split("\n")
	svg_lines = []
	in_svg = False
	for line in lines:
		if "<svg" in line:
			in_svg = True
		if in_svg:
			svg_lines.append(line)

	return "\n".join(svg_lines)

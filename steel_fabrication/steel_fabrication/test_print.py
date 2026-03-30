import frappe

def run():
    try:
        html = frappe.get_print("Serial No", "DA-NVL-2026-08665", "Barcode Label")
        print(f"OK: {len(html)} chars")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

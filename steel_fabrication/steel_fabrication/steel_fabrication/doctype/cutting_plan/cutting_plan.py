"""Cutting Plan (Lệnh Xả) controller.

One rectangle in → N rectangles out. Each Cutting Plan represents
a single splitting operation on a steel coil or sheet.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime


class CuttingPlan(Document):
    def validate(self):
        self._set_input_dimensions()
        self._calculate_output_weights()
        self._calculate_totals()
        self._set_chain_id()

    def before_submit(self):
        self._validate_output_types()
        self.status = "Submitted"

    def on_submit(self):
        pass  # Submitted = ready for factory floor. No stock movement yet.

    def on_cancel(self):
        self._validate_can_cancel()
        self.status = "Cancelled"

    def _set_input_dimensions(self):
        """Auto-fill input dimensions from batch metadata."""
        if not self.input_batch:
            return

        batch = frappe.get_cached_doc("Batch", self.input_batch)
        self.input_item = batch.item
        self.steel_type = batch.get("sf_steel_type")
        self.thickness_mm = flt(batch.get("sf_thickness_mm"))
        self.input_width_mm = flt(batch.get("sf_width_mm"))
        self.input_length_m = flt(batch.get("sf_original_length_m"))

        if self.steel_type:
            density = frappe.db.get_value("Steel Barem", self.steel_type, "density")
            self.barem_density = flt(density)

        # Get actual remaining weight from stock
        from steel_fabrication.api.coil import get_batch_remaining_weight

        warehouse = self.input_warehouse
        if warehouse:
            self.input_weight_kg = flt(
                get_batch_remaining_weight(self.input_batch, warehouse)
            )

    def _calculate_output_weights(self):
        """Calculate theoretical weight for each output line.

        weight_kg = width_mm/1000 × length_m × thickness_mm × density × qty
        For Phế vụn and Hao hụt without dimensions, weight_kg is entered manually.
        """
        density = flt(self.barem_density)
        thickness = flt(self.thickness_mm)

        for row in self.items:
            if row.output_type in ("Phế vụn", "Hao hụt"):
                # No dimensions — weight entered manually or left as-is
                continue

            w_mm = flt(row.width_mm)
            l_m = flt(row.length_m)
            qty = max(row.qty or 1, 1)

            if w_mm > 0 and l_m > 0 and thickness > 0 and density > 0:
                row.weight_kg = flt(
                    (w_mm / 1000) * l_m * thickness * density * qty, 2
                )

    def _calculate_totals(self):
        """Calculate total output weight, hao hụt, waste %, and balance."""
        total_output = 0
        total_waste = 0

        for row in self.items:
            w = flt(row.actual_weight_kg) or flt(row.weight_kg)
            if row.output_type == "Hao hụt":
                total_waste += w
            else:
                total_output += w

        self.total_output_weight_kg = flt(total_output, 2)
        self.waste_weight_kg = flt(total_waste, 2)

        input_wt = flt(self.input_weight_kg)
        if input_wt > 0:
            self.waste_pct = flt(total_waste / input_wt * 100, 2)
        else:
            self.waste_pct = 0

        self.weight_balance_kg = flt(
            input_wt - total_output - total_waste, 2
        )

    def _validate_output_types(self):
        """Ensure at least one non-hao-hut output line exists."""
        has_output = any(
            row.output_type != "Hao hụt" for row in self.items
        )
        if not has_output:
            frappe.throw(_("Lệnh Xả phải có ít nhất 1 dòng đầu ra (ngoài Hao hụt)"))

    def _set_chain_id(self):
        """Set chain_id for linked Cutting Plans."""
        if self.parent_cutting_plan and not self.chain_id:
            parent_chain = frappe.db.get_value(
                "Cutting Plan", self.parent_cutting_plan, "chain_id"
            )
            self.chain_id = parent_chain or self.parent_cutting_plan

        if not self.chain_id and not self.parent_cutting_plan:
            # Will be set to self.name after insert (autoname not yet assigned on validate)
            pass

    def after_insert(self):
        """Set chain_id to own name if this is a root CP."""
        if not self.chain_id:
            self.db_set("chain_id", self.name)

    def _validate_can_cancel(self):
        """Prevent cancel if stock entries already created."""
        if self.status == "Completed":
            frappe.throw(
                _("Không thể hủy Lệnh Xả đã hoàn thành. Hãy hủy các Stock Entry trước.")
            )

    @frappe.whitelist()
    def start_cutting(self):
        """Transition: Submitted → In Progress."""
        if self.status != "Submitted":
            frappe.throw(_("Chỉ có thể bắt đầu Lệnh Xả đã được duyệt (Submitted)"))
        self.db_set("status", "In Progress")

    @frappe.whitelist()
    def complete_cutting(self):
        """Transition: In Progress → Completed. Creates stock entries."""
        if self.status != "In Progress":
            frappe.throw(_("Chỉ có thể hoàn thành Lệnh Xả đang thực hiện (In Progress)"))

        self._validate_weight_balance()

        from .stock_entry_utils import create_cutting_plan_stock_entries

        create_cutting_plan_stock_entries(self)

        self.db_set("status", "Completed")
        self.reload()

    def _validate_weight_balance(self):
        """Ensure input = output + waste before completing."""
        self._calculate_totals()
        balance = flt(self.weight_balance_kg, 1)

        settings = frappe.get_cached_doc("Steel Fabrication Settings")
        threshold = flt(settings.get("cp_balance_threshold_kg")) or 0.5

        if abs(balance) > threshold:
            frappe.throw(
                _("Chênh lệch trọng lượng {0} kg vượt ngưỡng cho phép ({1} kg). "
                  "Input: {2} kg, Output: {3} kg, Hao hụt: {4} kg").format(
                    balance,
                    threshold,
                    self.input_weight_kg,
                    self.total_output_weight_kg,
                    self.waste_weight_kg,
                )
            )

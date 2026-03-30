import frappe
from frappe.model.document import Document


class AppStoreSettings(Document):
    def before_save(self):
        if not self.bench_path:
            self.bench_path = frappe.utils.get_bench_path()

    def validate(self):
        pass

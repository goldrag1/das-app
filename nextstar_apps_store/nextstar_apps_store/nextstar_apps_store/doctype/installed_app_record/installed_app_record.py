import frappe
from frappe.model.document import Document


class InstalledAppRecord(Document):
    def before_save(self):
        if not self.site:
            self.site = frappe.local.site
        if self.latest_available and self.installed_version:
            self.update_available = 1 if self.latest_available != self.installed_version else 0
        else:
            self.update_available = 0

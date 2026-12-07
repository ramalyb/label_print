import frappe
from frappe import _
from frappe.model.document import Document


class LabelPrintSettings(Document):
	def validate(self):
		seen = set()
		defaults = {}
		for row in self.label_sizes:
			if (row.width or 0) <= 0 or (row.height or 0) <= 0:
				frappe.throw(_("Row {0}: width and height must be greater than 0 mm.").format(row.idx))
			key = (row.label_type, (row.size_name or "").strip().lower())
			if key in seen:
				frappe.throw(_("Row {0}: {1} size \"{2}\" is listed twice.").format(row.idx, row.label_type, row.size_name))
			seen.add(key)
			if row.is_default:
				if row.label_type in defaults:
					frappe.throw(_("Only one Default size is allowed for {0} labels.").format(row.label_type))
				defaults[row.label_type] = row.size_name

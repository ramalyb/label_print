import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def after_install():
	create_custom_fields(
		{
			"Item": [
				{
					"fieldname": "label_per_unit",
					"label": "Print One Label Per Unit",
					"fieldtype": "Check",
					"default": "0",
					"insert_after": "is_stock_item",
					"description": "On Delivery Note labels, print one label for every unit instead of one per row.",
				}
			]
		},
		update=True,
	)

	_seed_label_sizes()


def _seed_label_sizes():
	"""First install only: one default size per label type."""
	settings = frappe.get_single("Label Print Settings")
	if settings.get("label_sizes"):
		return
	settings.append("label_sizes", {"label_type": "Item", "size_name": "100 x 50", "width": 100, "height": 50, "font_size": 9, "layout": "Standard", "is_default": 1})
	settings.append("label_sizes", {"label_type": "Box", "size_name": "100 x 100", "width": 100, "height": 100, "font_size": 10, "layout": "Standard", "is_default": 1})
	settings.flags.ignore_permissions = True
	settings.save()

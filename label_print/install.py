import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

STANDARD_SIZES = [
	# Item labels
	{"label_type": "Item", "size_name": "4 x 3 in (102 x 76)", "width": 102, "height": 76, "font_size": 8, "layout": "Standard", "is_default": 1},
	{"label_type": "Item", "size_name": "4 x 2 in (102 x 51)", "width": 102, "height": 51, "font_size": 7, "layout": "Compact"},
	{"label_type": "Item", "size_name": "3 x 2 in (76 x 51)", "width": 76, "height": 51, "font_size": 6.5, "layout": "Compact"},
	{"label_type": "Item", "size_name": "2 x 1 in (51 x 25)", "width": 51, "height": 25, "font_size": 6, "layout": "Mini"},
	# Box labels
	{"label_type": "Box", "size_name": "4 x 6 in (102 x 152)", "width": 102, "height": 152, "font_size": 11, "layout": "Standard", "is_default": 1},
	{"label_type": "Box", "size_name": "4 x 5 in (102 x 127)", "width": 102, "height": 127, "font_size": 10, "layout": "Standard"},
	{"label_type": "Box", "size_name": "4 x 3 in (102 x 76)", "width": 102, "height": 76, "font_size": 7.5, "layout": "Compact"},
]

PO_LINE_FIELD = {
	"fieldname": "po_line_no",
	"label": "PO Line No",
	"fieldtype": "Int",
	"insert_after": "customer_item_code",
	"description": "Customer PO line number, printed on item labels.",
}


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
			],
			# Same fieldname on both, so it carries from Sales Order to Delivery Note
			"Sales Order Item": [dict(PO_LINE_FIELD)],
			"Delivery Note Item": [dict(PO_LINE_FIELD, allow_on_submit=1)],
		},
		update=True,
	)

	_seed_label_sizes(only_if_empty=True)


def _seed_label_sizes(only_if_empty=False):
	settings = frappe.get_single("Label Print Settings")
	existing = {(r.label_type, r.size_name) for r in settings.get("label_sizes") or []}
	if only_if_empty and existing:
		return
	has_default = {r.label_type for r in settings.get("label_sizes") or [] if r.is_default}

	for size in STANDARD_SIZES:
		if (size["label_type"], size["size_name"]) in existing:
			continue
		row = dict(size)
		if row.get("is_default") and row["label_type"] in has_default:
			row["is_default"] = 0
		settings.append("label_sizes", row)

	settings.flags.ignore_permissions = True
	settings.save()

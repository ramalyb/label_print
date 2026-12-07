import json
import math
import re

import frappe
from frappe import _
from frappe.utils import cint, flt, formatdate, strip_html_tags

from label_print.code128 import svg as code128_svg


def _get_delivery_note(delivery_note):
	doc = frappe.get_doc("Delivery Note", delivery_note)
	doc.check_permission("print")
	return doc


DEFAULT_SIZES = {
	"Item": dict(size_name="4 x 3 in (102 x 76)", width=102, height=76, font_size=8, layout="Standard"),
	"Box": dict(size_name="4 x 6 in (102 x 152)", width=102, height=152, font_size=11, layout="Standard"),
}


def _size_rows(settings, label_type):
	return [r for r in (settings.get("label_sizes") or []) if r.label_type == label_type]


def _settings(label_type="Item", size=None):
	"""Global options + the chosen size profile (by name, else default, else first)."""
	s = frappe.get_single("Label Print Settings")
	rows = _size_rows(s, label_type)
	row = (
		next((r for r in rows if size and r.size_name == size), None)
		or next((r for r in rows if r.is_default), None)
		or (rows[0] if rows else None)
	)
	p = frappe._dict(DEFAULT_SIZES[label_type])
	if row:
		p.update(
			size_name=row.size_name,
			width=flt(row.width) or p.width,
			height=flt(row.height) or p.height,
			font_size=flt(row.font_size) or p.font_size,
			layout=row.layout or "Standard",
		)

	p.update(
		show_company=cint(s.show_company) if s.show_company is not None else 1,
		company_label=s.company_label,
		show_customer=cint(s.show_customer),
		show_sender=cint(s.show_sender) if s.show_sender is not None else 1,
		max_labels=cint(s.max_labels) or 500,
		show_po_barcode=cint(s.show_po_barcode) if s.show_po_barcode is not None else 1,
		part_no_field=(s.part_no_field or "").strip(),
		model_no_field=(s.model_no_field or "").strip(),
	)
	return p


@frappe.whitelist()
def get_label_sizes(label_type="Item"):
	"""Sizes for the dialog's dropdown; default first."""
	s = frappe.get_single("Label Print Settings")
	rows = sorted(_size_rows(s, label_type), key=lambda r: (not r.is_default, r.idx))
	sizes = [r.size_name for r in rows]
	return sizes or [DEFAULT_SIZES[label_type]["size_name"]]


def _fmt_qty(qty):
	qty = flt(qty, 3)
	return str(int(qty)) if qty == int(qty) else str(qty).rstrip("0").rstrip(".")


def _serials_and_batches(row):
	serials, batches = [], []

	# v15+: Serial and Batch Bundle
	bundle = row.get("serial_and_batch_bundle")
	if bundle:
		for e in frappe.get_all(
			"Serial and Batch Entry",
			filters={"parent": bundle},
			fields=["serial_no", "batch_no"],
			order_by="idx asc",
		):
			if e.serial_no:
				serials.append(e.serial_no)
			if e.batch_no and e.batch_no not in batches:
				batches.append(e.batch_no)

	# Legacy fields (v14, or "use serial/batch fields" setting)
	if not serials and row.get("serial_no"):
		serials = [s.strip() for s in row.serial_no.splitlines() if s.strip()]
	if not batches and row.get("batch_no"):
		batches = [row.batch_no]

	return serials, batches


def _short_list(values, limit=3):
	if len(values) <= limit:
		return ", ".join(values)
	return ", ".join(values[:limit]) + f" +{len(values) - limit} more"

PART_NO_FIELDS = ["default_manufacturer_part_no", "manufacturer_part_no", "custom_part_no", "part_no"]
MODEL_NO_FIELDS = ["custom_model_no", "model_no", "custom_model_number", "model_number"]


def _clean_description(html):
	"""HTML description -> plain lines, keeping its line breaks."""
	if not html:
		return []
	text = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", html)
	text = strip_html_tags(text).replace("&nbsp;", " ").replace("&amp;", "&")
	return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]


def _first_field(meta, doc, candidates, override=None):
	fields = ([override] if override else []) + candidates
	for f in fields:
		if f and meta.has_field(f) and doc.get(f):
			return str(doc.get(f))
	return ""


def _item_details(item_codes, s):
	"""Part no, model no, manufacturer and country of origin per item."""
	meta = frappe.get_meta("Item")
	out = {}
	for code in item_codes:
		item = frappe.get_cached_doc("Item", code)
		manufacturer = item.get("default_item_manufacturer") or ""
		mfr_name, mfr_country = manufacturer, ""
		if manufacturer and frappe.db.exists("Manufacturer", manufacturer):
			m = frappe.db.get_value("Manufacturer", manufacturer, ["full_name", "country"], as_dict=True)
			mfr_name = m.full_name or manufacturer
			mfr_country = m.country or ""
		out[code] = frappe._dict(
			part_no=_first_field(meta, item, PART_NO_FIELDS, s.part_no_field),
			model_no=_first_field(meta, item, MODEL_NO_FIELDS, s.model_no_field),
			manufacturer=mfr_name,
			country_of_origin=item.get("country_of_origin") or mfr_country,
		)
	return out


def _line_no(row):
	"""Customer PO line: PO Line No field, else Sales Order row no., else DN row no."""
	if cint(row.get("po_line_no")):
		return cint(row.po_line_no)
	if row.get("so_detail"):
		idx = frappe.db.get_value("Sales Order Item", row.so_detail, "idx")
		if idx:
			return cint(idx)
	return row.idx


@frappe.whitelist()
def get_label_rows(delivery_note):
	"""Rows shown in the dialog, with the per-unit default taken from the Item."""
	doc = _get_delivery_note(delivery_note)
	item_codes = list({d.item_code for d in doc.items if d.item_code})
	per_unit = {}
	if item_codes and frappe.get_meta("Item").has_field("label_per_unit"):
		per_unit = {
			r.name: cint(r.label_per_unit)
			for r in frappe.get_all(
				"Item", filters={"name": ["in", item_codes]}, fields=["name", "label_per_unit"]
			)
		}

	return [
		{
			"row_name": d.name,
			"item_code": d.item_code,
			"item_name": d.item_name,
			"qty": d.qty,
			"uom": d.uom,
			"per_unit": per_unit.get(d.item_code, 0),
			"copies": 1,
		}
		for d in doc.items
	]


def _build_labels(doc, rows, s):
	max_labels = s.max_labels
	if isinstance(rows, str):
		rows = json.loads(rows or "[]")

	# No selection sent -> every row, using Item defaults
	if not rows:
		rows = get_label_rows(doc.name)

	options = {r.get("row_name"): r for r in rows}
	details = _item_details({d.item_code for d in doc.items if d.item_code and d.name in options}, s)
	labels = []

	for d in doc.items:
		opt = options.get(d.name)
		if not opt:
			continue
		copies = cint(opt.get("copies"))
		if copies <= 0:
			continue

		serials, batches = _serials_and_batches(d)
		desc = [
			line for line in _clean_description(d.description)
			if line not in (d.item_name, d.item_code)
		]
		base = frappe._dict(
			item_code=d.item_code,
			item_name=d.item_name if d.item_name != d.item_code else "",
			description=desc,
			line_no=_line_no(d),
			uom=d.uom,
			batch=_short_list(batches),
			**details.get(d.item_code, {}),
		)

		row_labels = []
		if cint(opt.get("per_unit")):
			total = int(math.ceil(flt(d.qty)))
			for i in range(total):
				qty = 1 if i < total - 1 else flt(d.qty) - (total - 1)
				label = base.copy()
				label.update(
					qty=_fmt_qty(qty),
					seq=i + 1,
					total=total,
					serial=serials[i] if i < len(serials) else "",
				)
				row_labels.append(label)
		else:
			label = base.copy()
			label.update(qty=_fmt_qty(d.qty), seq=None, total=None, serial=_short_list(serials))
			row_labels.append(label)

		for label in row_labels:
			labels.extend([label] * copies)

		if len(labels) > max_labels:
			frappe.throw(
				_("This would print {0}+ labels, above the limit of {1} set in Label Print Settings.").format(
					len(labels), max_labels
				)
			)

	if not labels:
		frappe.throw(_("No labels to print. Set Copies to 1 or more on at least one row."))

	return labels


def _po_barcode(doc, s):
	if not (s.show_po_barcode and doc.get("po_no")):
		return ""
	height = {"Standard": 9, "Compact": 7, "Mini": 6}.get(s.layout, 8)
	return code128_svg(doc.po_no, height_mm=height, max_width_mm=s.width - 6)


def _render(doc, rows, size=None, auto_print=False):
	s = _settings("Item", size)
	labels = _build_labels(doc, rows, s)
	path = frappe.get_app_path("label_print", "label_templates", "labels.html")
	with open(path, encoding="utf-8") as f:
		template = f.read()

	html = frappe.render_template(
		template,
		{
			"doc": doc,
			"labels": labels,
			"s": s,
			"posting_date": formatdate(doc.posting_date),
			"po_date": formatdate(doc.po_date) if doc.get("po_date") else "",
			"po_barcode": _po_barcode(doc, s),
			"auto_print": auto_print,
		},
	)
	return html, s


@frappe.whitelist()
def get_labels_html(delivery_note, rows=None, size=None):
	"""HTML sized to the label, auto-opens the browser print dialog."""
	doc = _get_delivery_note(delivery_note)
	html, _s = _render(doc, rows, size, auto_print=True)
	return html


def _send_pdf(html, width, height, filename):
	import pdfkit

	options = {
		"page-width": f"{width}mm",
		"page-height": f"{height}mm",
		"margin-top": "0",
		"margin-bottom": "0",
		"margin-left": "0",
		"margin-right": "0",
		"encoding": "UTF-8",
		"disable-smart-shrinking": None,
		"print-media-type": None,
		"quiet": None,
	}
	frappe.local.response.filename = filename
	frappe.local.response.filecontent = pdfkit.from_string(html, False, options=options)
	frappe.local.response.type = "pdf"


@frappe.whitelist()
def download_labels_pdf(delivery_note, rows=None, size=None):
	"""PDF with one page per label, page size = label size."""
	doc = _get_delivery_note(delivery_note)
	html, s = _render(doc, rows, size)
	_send_pdf(html, s.width, s.height, f"{doc.name}-labels.pdf")


# ---------------------------------------------------------------------------
# Box / carton address labels
# ---------------------------------------------------------------------------


def _address_lines(address_name):
	if not address_name or not frappe.db.exists("Address", address_name):
		return frappe._dict(lines=[], phone="")
	a = frappe.get_doc("Address", address_name)
	city_line = " ".join(x for x in [a.city, a.state, a.pincode] if x)
	lines = [x for x in [a.address_line1, a.address_line2, city_line, a.country] if x]
	return frappe._dict(lines=lines, phone=a.phone or "")


def _sender_address(doc):
	name = doc.get("company_address")
	if not name:
		try:
			from erpnext.setup.doctype.company.company import get_default_company_address

			name = get_default_company_address(doc.company)
		except Exception:
			name = None
	return _address_lines(name)


@frappe.whitelist()
def get_box_defaults(delivery_note):
	"""Suggested box count: highest case no. on submitted Packing Slips, else 1."""
	doc = _get_delivery_note(delivery_note)
	cases = frappe.get_all(
		"Packing Slip",
		filters={"delivery_note": doc.name, "docstatus": 1},
		pluck="to_case_no",
	)
	return {"boxes": max([cint(c) for c in cases] or [0]) or 1}


def _render_box(doc, boxes, note=None, size=None, auto_print=False):
	s = _settings("Box", size)
	boxes = cint(boxes)
	if boxes < 1:
		frappe.throw(_("Number of boxes must be at least 1."))
	if boxes > s.max_labels:
		frappe.throw(_("Number of boxes is above the limit of {0}.").format(s.max_labels))

	ship_to = _address_lines(doc.get("shipping_address_name") or doc.get("customer_address"))
	phone = doc.get("contact_mobile") or doc.get("contact_phone") or ship_to.phone

	path = frappe.get_app_path("label_print", "label_templates", "box_labels.html")
	with open(path, encoding="utf-8") as f:
		template = f.read()

	html = frappe.render_template(
		template,
		{
			"doc": doc,
			"s": s,
			"boxes": boxes,
			"note": (note or "").strip(),
			"ship_to": ship_to,
			"attn": doc.get("contact_display") or "",
			"phone": phone or "",
			"sender": _sender_address(doc),
			"po_date": formatdate(doc.po_date) if doc.get("po_date") else "",
			"po_barcode": _po_barcode(doc, s),
			"posting_date": formatdate(doc.posting_date),
			"auto_print": auto_print,
		},
	)
	return html, s


@frappe.whitelist()
def get_box_labels_html(delivery_note, boxes, note=None, size=None):
	doc = _get_delivery_note(delivery_note)
	html, _s = _render_box(doc, boxes, note, size, auto_print=True)
	return html


@frappe.whitelist()
def download_box_labels_pdf(delivery_note, boxes, note=None, size=None):
	doc = _get_delivery_note(delivery_note)
	html, s = _render_box(doc, boxes, note, size)
	_send_pdf(html, s.width, s.height, f"{doc.name}-box-labels.pdf")

frappe.ui.form.on("Delivery Note", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Item Labels"), () => label_print_open_dialog(frm), __("Print Labels"));
		frm.add_custom_button(__("Box Labels"), () => label_print_box_dialog(frm), __("Print Labels"));
	},
});

function label_print_open_dialog(frm) {
	Promise.all([
		frappe.call({ method: "label_print.api.get_label_rows", args: { delivery_note: frm.doc.name } }),
		frappe.call({ method: "label_print.api.get_label_sizes", args: { label_type: "Item" } }),
	]).then(([r, sz]) => {
			const rows = r.message || [];
			const sizes = sz.message || [];

			const d = new frappe.ui.Dialog({
				title: __("Print Item Labels — {0}", [frm.doc.name]),
				size: "large",
				fields: [
					{
						fieldname: "size",
						fieldtype: "Select",
						label: __("Label Size"),
						options: sizes.join("\n"),
						default: sizes[0],
						reqd: 1,
					},
					{
						fieldtype: "HTML",
						fieldname: "help",
						options: `<p class="text-muted small">${__(
							"Tick <b>Per Unit</b> to print one label for every unit (e.g. 1 of 10). Set <b>Copies</b> to 0 to skip a row."
						)}</p>`,
					},
					{
						fieldname: "rows",
						fieldtype: "Table",
						label: __("Items"),
						cannot_add_rows: true,
						in_place_edit: true,
						data: rows,
						fields: [
							{ fieldname: "row_name", fieldtype: "Data", hidden: 1 },
							{
								fieldname: "item_code",
								label: __("Item Code"),
								fieldtype: "Data",
								read_only: 1,
								in_list_view: 1,
								columns: 4,
							},
							{
								fieldname: "qty",
								label: __("Qty"),
								fieldtype: "Float",
								read_only: 1,
								in_list_view: 1,
								columns: 2,
							},
							{
								fieldname: "per_unit",
								label: __("Per Unit"),
								fieldtype: "Check",
								in_list_view: 1,
								columns: 2,
							},
							{
								fieldname: "copies",
								label: __("Copies"),
								fieldtype: "Int",
								in_list_view: 1,
								columns: 2,
							},
						],
					},
				],
				primary_action_label: __("Download PDF"),
				primary_action() {
					const sel = selection();
					const url =
						"/api/method/label_print.api.download_labels_pdf" +
						"?delivery_note=" + encodeURIComponent(frm.doc.name) +
						"&rows=" + encodeURIComponent(JSON.stringify(sel)) +
						"&size=" + encodeURIComponent(d.get_value("size") || "");
					window.open(frappe.urllib.get_full_url(url));
				},
				secondary_action_label: __("Browser Print"),
				secondary_action() {
					const sel = selection();
					// Open the window now so pop-up blockers allow it
					const w = window.open("", "_blank");
					if (!w) {
						frappe.msgprint(__("Please allow pop-ups for this site."));
						return;
					}
					frappe
						.call({
							method: "label_print.api.get_labels_html",
							args: { delivery_note: frm.doc.name, rows: sel, size: d.get_value("size") },
						})
						.then((res) => {
							w.document.open();
							w.document.write(res.message);
							w.document.close();
						})
						.catch(() => w.close());
				},
			});

			function selection() {
				return (d.get_value("rows") || []).map((row) => ({
					row_name: row.row_name,
					per_unit: row.per_unit ? 1 : 0,
					copies: cint(row.copies),
				}));
			}

			d.show();
		});
}

function label_print_box_dialog(frm) {
	Promise.all([
		frappe.call({ method: "label_print.api.get_box_defaults", args: { delivery_note: frm.doc.name } }),
		frappe.call({ method: "label_print.api.get_label_sizes", args: { label_type: "Box" } }),
	]).then(([r, sz]) => {
			const sizes = sz.message || [];
			const d = new frappe.ui.Dialog({
				title: __("Print Box Labels — {0}", [frm.doc.name]),
				fields: [
					{
						fieldname: "size",
						fieldtype: "Select",
						label: __("Label Size"),
						options: sizes.join("\n"),
						default: sizes[0],
						reqd: 1,
					},
					{
						fieldname: "boxes",
						fieldtype: "Int",
						label: __("Number of Boxes"),
						reqd: 1,
						default: (r.message && r.message.boxes) || 1,
					},
					{
						fieldname: "note",
						fieldtype: "Data",
						label: __("Handling Note"),
						description: __("Optional, e.g. FRAGILE or THIS SIDE UP"),
					},
				],
				primary_action_label: __("Download PDF"),
				primary_action(values) {
					const url =
						"/api/method/label_print.api.download_box_labels_pdf" +
						"?delivery_note=" + encodeURIComponent(frm.doc.name) +
						"&boxes=" + encodeURIComponent(values.boxes) +
						"&note=" + encodeURIComponent(values.note || "") +
						"&size=" + encodeURIComponent(values.size || "");
					window.open(frappe.urllib.get_full_url(url));
				},
				secondary_action_label: __("Browser Print"),
				secondary_action() {
					const values = d.get_values();
					if (!values) return;
					const w = window.open("", "_blank");
					if (!w) {
						frappe.msgprint(__("Please allow pop-ups for this site."));
						return;
					}
					frappe
						.call({
							method: "label_print.api.get_box_labels_html",
							args: { delivery_note: frm.doc.name, boxes: values.boxes, note: values.note, size: values.size },
						})
						.then((res) => {
							w.document.open();
							w.document.write(res.message);
							w.document.close();
						})
						.catch(() => w.close());
				},
			});
			d.show();
		});
}

app_name = "label_print"
app_title = "Label Print"
app_publisher = "Al Omda Technical Company"
app_description = "Thermal item labels from Delivery Notes"
app_email = "info@alomdatech.com"
app_license = "mit"

required_apps = ["erpnext"]

# Adds the "Print Labels" button to Delivery Note
doctype_js = {"Delivery Note": "public/js/delivery_note.js"}

# Creates the Item checkbox "Print One Label Per Unit"
after_install = "label_print.install.after_install"
after_migrate = "label_print.install.after_install"

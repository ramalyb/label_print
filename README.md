# Label Print

Thermal item labels from **Delivery Note** in ERPNext (v15/v16).

## What it does

- Adds a **Print Labels** menu to every saved Delivery Note with **Item Labels** and **Box Labels**.
- The dialog lists the items with two settings per row:
  - **Per Unit**: one label per unit (shows `1 / 10`, `2 / 10` …). The default comes from the Item.
  - **Copies**: how many of each label. Set it to 0 to skip that row.
- Each label shows the company, DN no., customer PO no., date, item code, item name, qty + UOM, and the batch and serial no.
  - On per-unit labels, each label gets its own serial number, in order.
- Two outputs:
  - **Download PDF**: one page per label, page size = label size. This is the most reliable option.
  - **Browser Print**: opens the print dialog straight away.

## Box labels

One address label per box/carton, in any Box size you define:
- **From**: the DN's company address, or the company's default address.
- **Ship to**: customer, shipping address, contact and phone.
- **Refs**: DN no., PO no., date.
- **Box number**: "Box 2/5" in large type.
- **Handling note**: optional, e.g. FRAGILE.

The box count defaults to the highest case no. on the DN's submitted Packing Slips, or 1 if there are none.

## Settings

- **Item → "Print One Label Per Unit"**: tick this on items that need a label for each unit.
- **Label Print Settings** (search the awesome bar):
  - **Label Sizes** table: add one row per size you use. Each row sets:
    - Type (Item or Box)
    - Size Name
    - width and height in mm
    - font size
    - Layout
    - Default
  - **Layout = Compact** is for small labels. Item labels drop the company, item name and date. Box labels drop the sender and contact lines.
  - Mark one Default per type. The print dialogs show a **Label Size** dropdown, so users can pick another size.
  - Other options: short company name, show customer, show sender address, max labels per print job.
  - First install creates Item 100 x 50 and Box 100 x 100.

## Install

### Frappe Cloud
1. Push this folder to GitHub (e.g. `ramalyb/label_print`).
2. Bench Group → **Apps** → **Add App** → choose the repo/branch.
3. **Deploy**, then go to Site → **Apps** → **Install App** → Label Print.

### Self-hosted bench
```bash
bench get-app https://github.com/ramalyb/label_print
bench --site yoursite install-app label_print
bench --site yoursite migrate
bench build --app label_print && bench restart
```

## Printer setup (Zebra / TSC / Godex)

- In the printer driver, create a paper size that matches the label (e.g. 100 × 50 mm) and set it as the default.
- In the PDF viewer or browser print dialog:
  - set scale to **Actual size / 100%** (not "Fit")
  - set margins to **None**
  - turn headers/footers **off**
- If a label size changes, update it in **Label Print Settings** and in the driver.

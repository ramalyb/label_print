# Label Print

Thermal item labels from **Delivery Note** in ERPNext (v15/v16).

## What it does

- Adds a **Print Labels** menu to every saved Delivery Note with **Item Labels** and **Box Labels**.
- The dialog lists the items with two settings per row:
  - **Per Unit**: one label per unit (shows `1 / 10`, `2 / 10` …). The default comes from the Item.
  - **Copies**: how many of each label. Set it to 0 to skip that row.
- Each item label shows:
  - item code and item name
  - description, with its line breaks kept, so part no. and model no. text stays readable
  - Part No, Model No, manufacturer and country of origin
  - PO no., PO date and PO line no.
  - qty + UOM, with "2 of 6" on per-unit labels
  - DN no. and date
  - batch / serial no.
  - a **Code-128 barcode of the PO no.** (no extra library needed)
- Where each field comes from:
  - **Part No**: the Item's Default Manufacturer Part No. Set a different fieldname in settings if you use your own.
  - **Model No**: an Item custom field such as `custom_model_no`. It's found automatically, or you can set it in settings.
  - **Manufacturer**: the Item's Default Item Manufacturer (full name).
  - **Origin**: the Item's Country of Origin, or else the Manufacturer's country.
  - **Line No**: the new **PO Line No** field on Sales Order Item / Delivery Note Item. It carries over from SO to DN and can still be edited after submit. If it's blank, the Sales Order row no. is used, then the DN row no.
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
  - **Layout** sets which fields fit on the label:
    - **Standard** (4x3 in and larger): everything.
    - **Compact** (4x2, 3x2): one description line, no company name.
    - **Mini** (2x1): item code, part no., PO + line, qty and barcode.
  - Mark one Default per type. The print dialogs show a **Label Size** dropdown, so users can pick another size.
  - Other options: short company name, show customer, show sender address, max labels per print job.
  - Standard Zebra sizes are pre-loaded:
    - **Item**: 4x3 (default), 4x2, 3x2, 2x1 in
    - **Box**: 4x6 (default), 4x5, 4x3 in
  - Edit or delete any of these to suit your printers.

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

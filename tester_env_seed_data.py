"""Deterministic dataset for the Baserow ``Inventory`` seed.

Theme: a small Nordic company's office / IT-operations inventory in workspace
``Operations``, database ``Inventory``, four related tables:

  Table            office/IT assets (baseline Name / Notes / Active plus
                   category, status, purchase date, price, quantity, tags)
  Suppliers        vendors with email, phone, contract dates and lead times
  Purchase Orders  orders linking suppliers to assets; Baserow auto-creates
                   the reverse columns ("Purchase Orders", "Maintenance Log")
  Maintenance Log  service entries per asset with outcome and cost

Every value is a fixed literal: no randomness, no wall clock, no network.
Rows are identified by their primary field, so seeding is create-or-update by
name and verify can assert exact names, counts, statuses and dates.
"""

WORKSPACE_NAME = "Operations"
DATABASE_NAME = "Inventory"

# The baseline table keeps its original name (browser smoke evidence names it)
# and its original rows: Ergonomic chair / Standing desk / Monitor arm.
BASE_TABLE_NAME = "Table"

# Field helpers: bodies accepted by POST /api/database/fields/table/<id>/.


def _text(name):
    return {"name": name, "type": "text"}


def _long_text(name):
    return {"name": name, "type": "long_text"}


def _email(name):
    return {"name": name, "type": "email"}


def _phone(name):
    return {"name": name, "type": "phone_number"}


def _boolean(name):
    return {"name": name, "type": "boolean"}


def _date(name):
    return {"name": name, "type": "date", "date_format": "ISO", "date_include_time": False}


def _number(name, places=0, suffix=""):
    return {"name": name, "type": "number", "number_decimal_places": places,
            "number_negative": False, "number_prefix": "", "number_suffix": suffix}


def _select(kind, name, options):
    return {"name": name, "type": kind,
            "select_options": [{"value": v, "color": c} for v, c in options]}


def _single(name, options):
    return _select("single_select", name, options)

def _multiple(name, options):
    return _select("multiple_select", name, options)

def _link(name, target):
    """Link-to-table field; ``target`` is the target table's name."""
    return {"name": name, "type": "link_row", "target": target}


# --- Table: office / IT assets (baseline table, sensibly extended) ----------

CATEGORY_OPTIONS = [("Furniture", "blue"), ("Computing", "green"),
                    ("Displays", "purple"), ("Networking", "orange"),
                    ("Peripherals", "yellow"), ("Audio & video", "red"),
                    ("Appliance", "gray")]
STATUS_OPTIONS = [("In stock", "green"), ("Deployed", "blue"),
                  ("Under repair", "orange"), ("Retired", "gray")]
TAG_OPTIONS = [("warranty", "blue"), ("high-value", "purple"),
               ("meeting-room", "green"), ("remote-kit", "yellow"),
               ("shared", "cyan"), ("low-stock", "red")]

# Row keys are user field names; link fields hold lists of target row names.
# The first three rows keep their original baseline Notes / Active values.
ASSETS = [
    {"Name": "Ergonomic chair", "Notes": "Adjustable lumbar support", "Active": True,
     "Category": "Furniture", "Status": "Deployed", "Purchase date": "2024-02-12",
     "Unit price": 549.00, "Quantity": 14, "Tags": ["warranty", "high-value"]},
    {"Name": "Standing desk", "Notes": "Height range 70-120 cm", "Active": True,
     "Category": "Furniture", "Status": "Deployed", "Purchase date": "2024-03-04",
     "Unit price": 720.00, "Quantity": 8, "Tags": ["warranty", "high-value"]},
    {"Name": "Monitor arm", "Notes": "Single 27 inch display", "Active": False,
     "Category": "Displays", "Status": "In stock", "Purchase date": "2024-03-18",
     "Unit price": 89.50, "Quantity": 6, "Tags": []},
    {"Name": "Docking station", "Notes": "USB-C dual HDMI dock for laptops", "Active": True,
     "Category": "Computing", "Status": "Deployed", "Purchase date": "2024-05-06",
     "Unit price": 189.00, "Quantity": 22, "Tags": ["warranty", "remote-kit"]},
    {"Name": "Laptop 14\"", "Notes": "Standard developer laptop", "Active": True,
     "Category": "Computing", "Status": "Deployed", "Purchase date": "2024-06-11",
     "Unit price": 1450.00, "Quantity": 18, "Tags": ["warranty", "high-value"]},
    {"Name": "Laptop 16\"", "Notes": "Design team workstation laptop", "Active": True,
     "Category": "Computing", "Status": "Deployed", "Purchase date": "2025-01-14",
     "Unit price": 1980.00, "Quantity": 9, "Tags": ["warranty", "high-value"]},
    {"Name": "27\" 4K monitor", "Notes": "IPS panel, height adjustable stand", "Active": True,
     "Category": "Displays", "Status": "Deployed", "Purchase date": "2024-09-02",
     "Unit price": 415.00, "Quantity": 20, "Tags": ["warranty"]},
    {"Name": "34\" ultrawide monitor", "Notes": "Curved screen for design reviews",
     "Active": True, "Category": "Displays", "Status": "In stock",
     "Purchase date": "2025-02-20", "Unit price": 749.00, "Quantity": 4,
     "Tags": ["high-value"]},
    {"Name": "Wireless keyboard", "Notes": "Low-profile scissor switches", "Active": True,
     "Category": "Peripherals", "Status": "In stock", "Purchase date": "2024-07-23",
     "Unit price": 75.00, "Quantity": 30, "Tags": ["shared"]},
    {"Name": "Wireless mouse", "Notes": "Vertical ergonomic grip", "Active": True,
     "Category": "Peripherals", "Status": "In stock", "Purchase date": "2024-07-23",
     "Unit price": 65.00, "Quantity": 28, "Tags": ["shared"]},
    {"Name": "Video conferencing camera", "Notes": "Room kit for meeting room A",
     "Active": True, "Category": "Audio & video", "Status": "Deployed",
     "Purchase date": "2024-10-09", "Unit price": 899.00, "Quantity": 3,
     "Tags": ["high-value", "meeting-room"]},
    {"Name": "Ceiling microphone", "Notes": "Beamforming array for meeting room B",
     "Active": True, "Category": "Audio & video", "Status": "Under repair",
     "Purchase date": "2025-03-03", "Unit price": 625.00, "Quantity": 2,
     "Tags": ["meeting-room", "low-stock"]},
    {"Name": "Gigabit switch", "Notes": "24-port, rack mounted", "Active": True,
     "Category": "Networking", "Status": "Deployed", "Purchase date": "2024-04-15",
     "Unit price": 380.00, "Quantity": 5, "Tags": ["warranty"]},
    {"Name": "Wifi access point", "Notes": "Wi-Fi 6 ceiling unit", "Active": True,
     "Category": "Networking", "Status": "Deployed", "Purchase date": "2025-01-27",
     "Unit price": 210.00, "Quantity": 12, "Tags": ["warranty"]},
    {"Name": "Office coffee machine", "Notes": "Bean-to-cup, kitchen area", "Active": True,
     "Category": "Appliance", "Status": "Deployed", "Purchase date": "2023-11-08",
     "Unit price": 1250.00, "Quantity": 1, "Tags": ["high-value"]},
    {"Name": "Filing cabinet", "Notes": "Four drawers, lockable", "Active": False,
     "Category": "Furniture", "Status": "Retired", "Purchase date": "2021-05-19",
     "Unit price": 240.00, "Quantity": 6, "Tags": []},
]

# --- Suppliers ---------------------------------------------------------------

SUPPLIERS = [
    {"Name": "Nordform Möbler AB", "Email": "orders@nordform.se",
     "Phone": "+46 8 555 012 30", "City": "Stockholm", "Preferred": True,
     "Contract start": "2023-02-01", "Lead time days": 14,
     "Notes": "Furniture frames and seating; annual price list in January."},
    {"Name": "Tech Nordic ApS", "Email": "sales@technordic.dk",
     "Phone": "+45 33 55 01 44", "City": "Copenhagen", "Preferred": True,
     "Contract start": "2023-04-15", "Lead time days": 10,
     "Notes": "Laptops and docks; settles warranty claims within five days."},
    {"Name": "Pixel & Panel BV", "Email": "info@pixelandpanel.nl",
     "Phone": "+31 20 444 88 90", "City": "Amsterdam", "Preferred": False,
     "Contract start": "2024-01-20", "Lead time days": 12,
     "Notes": "Displays and monitor arms."},
    {"Name": "ErgoDirect GmbH", "Email": "bestellungen@ergodirect.de",
     "Phone": "+49 30 901 820 55", "City": "Berlin", "Preferred": True,
     "Contract start": "2023-09-01", "Lead time days": 18,
     "Notes": "Ergonomic accessories; bulk discount from ten units."},
    {"Name": "Kabelkraft GmbH", "Email": "verkauf@kabelkraft.de",
     "Phone": "+49 40 778 12 340", "City": "Hamburg", "Preferred": False,
     "Contract start": "2024-06-10", "Lead time days": 7,
     "Notes": "Network cables, patch panels and small switches."},
    {"Name": "BrightLight Supply", "Email": "orders@brightlight.no",
     "Phone": "+47 22 88 91 20", "City": "Oslo", "Preferred": True,
     "Contract start": "2024-03-05", "Lead time days": 9,
     "Notes": "Conference room lighting and AV fixtures."},
    {"Name": "SoundFrame Europe", "Email": "contact@soundframe.eu",
     "Phone": "+32 2 774 55 01", "City": "Brussels", "Preferred": False,
     "Contract start": "2024-08-19", "Lead time days": 15,
     "Notes": "Beamforming microphones and speakers."},
    {"Name": "Grid & Rack Ltd", "Email": "sales@gridandrack.co.uk",
     "Phone": "+44 20 7946 1120", "City": "London", "Preferred": True,
     "Contract start": "2023-11-12", "Lead time days": 21,
     "Notes": "Racks, PDUs and rack accessories; ships on pallets."},
    {"Name": "SafeStore Systems", "Email": "info@safestore.pl",
     "Phone": "+48 22 610 44 55", "City": "Warsaw", "Preferred": False,
     "Contract start": "2025-01-08", "Lead time days": 11,
     "Notes": "Lockable cabinets and storage."},
    {"Name": "LicenseLine Oy", "Email": "orders@licenseline.fi",
     "Phone": "+358 9 4242 010", "City": "Helsinki", "Preferred": True,
     "Contract start": "2024-05-02", "Lead time days": 3,
     "Notes": "Software license reseller; digital delivery only."},
    {"Name": "PanelPro Sp. z o.o.", "Email": "biuro@panelpro.pl",
     "Phone": "+48 61 223 88 10", "City": "Poznań", "Preferred": False,
     "Contract start": "2024-10-01", "Lead time days": 13,
     "Notes": "Replacement panels and spare parts."},
    {"Name": "ErgoWorks AB", "Email": "hello@ergoworks.se",
     "Phone": "+46 31 779 55 40", "City": "Gothenburg", "Preferred": True,
     "Contract start": "2025-02-03", "Lead time days": 16,
     "Notes": "Second furniture vendor, used for pilot orders."},
]

# --- Purchase Orders ----------------------------------------------------------

PO_STATUS_OPTIONS = [("Draft", "gray"), ("Sent", "blue"),
                     ("Received", "green"), ("Cancelled", "red")]

PURCHASE_ORDERS = [
    {"PO number": "PO-2024-001", "Supplier": ["Nordform Möbler AB"],
     "Items": ["Ergonomic chair"], "Order date": "2024-02-01",
     "Expected delivery": "2024-02-15", "Total amount": 7686.00,
     "Status": "Received", "Paid": True,
     "Notes": "Initial seating rollout for the second floor."},
    {"PO number": "PO-2024-002", "Supplier": ["Nordform Möbler AB"],
     "Items": ["Standing desk"], "Order date": "2024-03-01",
     "Expected delivery": "2024-03-18", "Total amount": 5760.00,
     "Status": "Received", "Paid": True, "Notes": ""},
    {"PO number": "PO-2024-003", "Supplier": ["Pixel & Panel BV"],
     "Items": ["Monitor arm"], "Order date": "2024-03-11",
     "Expected delivery": "2024-03-25", "Total amount": 537.00,
     "Status": "Received", "Paid": True, "Notes": ""},
    {"PO number": "PO-2024-004", "Supplier": ["Grid & Rack Ltd"],
     "Items": ["Gigabit switch"], "Order date": "2024-04-08",
     "Expected delivery": "2024-05-02", "Total amount": 1900.00,
     "Status": "Received", "Paid": True, "Notes": "Includes rack rails and screws."},
    {"PO number": "PO-2024-005", "Supplier": ["Tech Nordic ApS"],
     "Items": ["Docking station"], "Order date": "2024-04-29",
     "Expected delivery": "2024-05-10", "Total amount": 4158.00,
     "Status": "Received", "Paid": True, "Notes": "Bundle discount applied."},
    {"PO number": "PO-2024-006", "Supplier": ["Tech Nordic ApS"],
     "Items": ["Laptop 14\""], "Order date": "2024-06-03",
     "Expected delivery": "2024-06-14", "Total amount": 26100.00,
     "Status": "Received", "Paid": True, "Notes": "Developer refresh cycle, batch 1."},
    {"PO number": "PO-2024-007", "Supplier": ["ErgoDirect GmbH"],
     "Items": ["Wireless keyboard", "Wireless mouse"], "Order date": "2024-07-15",
     "Expected delivery": "2024-07-25", "Total amount": 4070.00,
     "Status": "Received", "Paid": True, "Notes": "Onboarding packs for new hires."},
    {"PO number": "PO-2024-008", "Supplier": ["Pixel & Panel BV"],
     "Items": ["27\" 4K monitor"], "Order date": "2024-08-26",
     "Expected delivery": "2024-09-09", "Total amount": 8300.00,
     "Status": "Received", "Paid": True, "Notes": ""},
    {"PO number": "PO-2024-009", "Supplier": ["BrightLight Supply"],
     "Items": ["Video conferencing camera", "Ceiling microphone"],
     "Order date": "2024-10-01", "Expected delivery": "2024-10-16",
     "Total amount": 3947.00, "Status": "Received", "Paid": True,
     "Notes": "Meeting room A and B AV upgrade."},
    {"PO number": "PO-2024-010", "Supplier": ["BrightLight Supply"], "Items": [],
     "Order date": "2024-12-02", "Expected delivery": "2024-12-16",
     "Total amount": 2145.00, "Status": "Cancelled", "Paid": False,
     "Notes": "Lighting maintenance service; no hardware items."},
    {"PO number": "PO-2025-011", "Supplier": ["Tech Nordic ApS"],
     "Items": ["Laptop 16\""], "Order date": "2025-01-13",
     "Expected delivery": "2025-01-24", "Total amount": 17820.00,
     "Status": "Received", "Paid": True, "Notes": "Design team refresh."},
    {"PO number": "PO-2025-012", "Supplier": ["Kabelkraft GmbH"],
     "Items": ["Wifi access point"], "Order date": "2025-01-20",
     "Expected delivery": "2025-01-31", "Total amount": 2520.00,
     "Status": "Received", "Paid": True, "Notes": ""},
    {"PO number": "PO-2025-013", "Supplier": ["Pixel & Panel BV"],
     "Items": ["34\" ultrawide monitor"], "Order date": "2025-02-17",
     "Expected delivery": "2025-03-04", "Total amount": 2996.00,
     "Status": "Sent", "Paid": False, "Notes": "Awaiting delivery confirmation."},
    {"PO number": "PO-2025-014", "Supplier": ["ErgoWorks AB"],
     "Items": ["Standing desk"], "Order date": "2025-03-10",
     "Expected delivery": "2025-03-27", "Total amount": 2160.00,
     "Status": "Sent", "Paid": False, "Notes": "Pilot order for the second vendor."},
    {"PO number": "PO-2025-015", "Supplier": ["SafeStore Systems"],
     "Items": ["Filing cabinet"], "Order date": "2025-03-24",
     "Expected delivery": "2025-04-07", "Total amount": 720.00,
     "Status": "Cancelled", "Paid": False,
     "Notes": "Cancelled in favour of digitising the archives."},
    {"PO number": "PO-2025-016", "Supplier": ["LicenseLine Oy"], "Items": [],
     "Order date": "2025-04-02", "Expected delivery": "2025-04-10",
     "Total amount": 3600.00, "Status": "Draft", "Paid": False,
     "Notes": "Annual license renewal, awaiting approval."},
]

# --- Maintenance Log ---------------------------------------------------------

OUTCOME_OPTIONS = [("Completed", "green"), ("Partial", "orange"), ("Failed", "red")]

MAINTENANCE_LOG = [
    {"Entry": "Chair gas lift replacement", "Asset": ["Ergonomic chair"],
     "Date": "2024-09-10", "Technician": "Malin Ek", "Duration hours": 0.5,
     "Cost": 24.00, "Outcome": "Completed", "Recurring": True,
     "Notes": "Replaced two gas lifts; spare lifts kept in storage."},
    {"Entry": "Desk motor calibration", "Asset": ["Standing desk"],
     "Date": "2024-11-21", "Technician": "Malin Ek", "Duration hours": 1.0,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": False,
     "Notes": "Recalibrated height sensors after drift reports."},
    {"Entry": "Monitor arm clamp inspection", "Asset": ["Monitor arm"],
     "Date": "2025-01-08", "Technician": "Jonas Falk", "Duration hours": 1.5,
     "Cost": 12.50, "Outcome": "Partial", "Recurring": True,
     "Notes": "Two clamps need replacement washers."},
    {"Entry": "Docking station firmware update", "Asset": ["Docking station"],
     "Date": "2024-08-14", "Technician": "Jonas Falk", "Duration hours": 2.0,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": False,
     "Notes": "Flashed firmware 2.4.1 on all 22 docks."},
    {"Entry": "Laptop keyboard swap", "Asset": ["Laptop 14\""], "Date": "2025-02-05",
     "Technician": "Malin Ek", "Duration hours": 1.0, "Cost": 85.00,
     "Outcome": "Completed", "Recurring": False,
     "Notes": "Keyboard replaced under warranty."},
    {"Entry": "Monitor pixel check", "Asset": ["27\" 4K monitor"],
     "Date": "2025-03-12", "Technician": "Jonas Falk", "Duration hours": 0.5,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": True,
     "Notes": "No dead pixels found in the March sweep."},
    {"Entry": "Camera lens cleaning", "Asset": ["Video conferencing camera"],
     "Date": "2025-03-19", "Technician": "Sofia Lund", "Duration hours": 0.5,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": True, "Notes": ""},
    {"Entry": "Ceiling microphone RMA", "Asset": ["Ceiling microphone"],
     "Date": "2025-04-02", "Technician": "Sofia Lund", "Duration hours": 1.0,
     "Cost": 0.00, "Outcome": "Partial", "Recurring": False,
     "Notes": "RMA opened with SoundFrame Europe; awaiting replacement unit."},
    {"Entry": "Switch port replacement", "Asset": ["Gigabit switch"],
     "Date": "2025-02-18", "Technician": "Jonas Falk", "Duration hours": 2.5,
     "Cost": 130.00, "Outcome": "Completed", "Recurring": False,
     "Notes": "Replaced a failed transceiver module."},
    {"Entry": "Access point channel rescan", "Asset": ["Wifi access point"],
     "Date": "2025-03-27", "Technician": "Sofia Lund", "Duration hours": 1.5,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": True,
     "Notes": "Moved to less congested channels."},
    {"Entry": "Coffee machine descaling", "Asset": ["Office coffee machine"],
     "Date": "2025-01-15", "Technician": "Malin Ek", "Duration hours": 0.5,
     "Cost": 18.00, "Outcome": "Completed", "Recurring": True,
     "Notes": "Monthly descaling schedule."},
    {"Entry": "Filing cabinet lock oiling", "Asset": ["Filing cabinet"],
     "Date": "2024-12-03", "Technician": "Malin Ek", "Duration hours": 1.0,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": False,
     "Notes": "Done before the retirement decision."},
    {"Entry": "Ultrawide stand assembly", "Asset": ["34\" ultrawide monitor"],
     "Date": "2025-03-04", "Technician": "Jonas Falk", "Duration hours": 1.0,
     "Cost": 0.00, "Outcome": "Completed", "Recurring": False,
     "Notes": "Assembled stands for the four units in storage."},
    {"Entry": "Chair castor replacement", "Asset": ["Ergonomic chair"],
     "Date": "2025-04-08", "Technician": "Malin Ek", "Duration hours": 1.0,
     "Cost": 45.00, "Outcome": "Failed", "Recurring": False,
     "Notes": "Wrong castor size ordered; retry scheduled."},
    {"Entry": "Desk cable tray install", "Asset": ["Standing desk"],
     "Date": "2025-04-15", "Technician": "Sofia Lund", "Duration hours": 2.0,
     "Cost": 60.00, "Outcome": "Completed", "Recurring": False,
     "Notes": "Under-desk trays for eight desks."},
]

# --- Table specs consumed by tester-env-fixtures.py ---------------------------
# Order matters: link targets are seeded before the tables that reference them.

TABLES = [
    {
        "name": BASE_TABLE_NAME,
        "primary": "Name",
        "fields": [
            _long_text("Notes"),
            _boolean("Active"),
            _single("Category", CATEGORY_OPTIONS),
            _single("Status", STATUS_OPTIONS),
            _date("Purchase date"),
            _number("Unit price", places=2, suffix=" €"),
            _number("Quantity"),
            _multiple("Tags", TAG_OPTIONS),
        ],
        "rows": ASSETS,
    },
    {
        "name": "Suppliers",
        "primary": "Name",
        "fields": [
            _email("Email"),
            _phone("Phone"),
            _text("City"),
            _boolean("Preferred"),
            _date("Contract start"),
            _number("Lead time days"),
            _long_text("Notes"),
        ],
        "rows": SUPPLIERS,
    },
    {
        "name": "Purchase Orders",
        "primary": "PO number",
        "fields": [
            _link("Supplier", "Suppliers"),
            _link("Items", BASE_TABLE_NAME),
            _date("Order date"),
            _date("Expected delivery"),
            _number("Total amount", places=2, suffix=" €"),
            _single("Status", PO_STATUS_OPTIONS),
            _boolean("Paid"),
            _long_text("Notes"),
        ],
        "rows": PURCHASE_ORDERS,
    },
    {
        "name": "Maintenance Log",
        "primary": "Entry",
        "fields": [
            _link("Asset", BASE_TABLE_NAME),
            _date("Date"),
            _text("Technician"),
            _number("Duration hours", places=1),
            _number("Cost", places=2, suffix=" €"),
            _single("Outcome", OUTCOME_OPTIONS),
            _boolean("Recurring"),
            _long_text("Notes"),
        ],
        "rows": MAINTENANCE_LOG,
    },
]

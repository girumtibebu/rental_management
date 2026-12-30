"""Rental stock on native ERPNext stock.

A serial's warehouse is the single source of truth for where it is. Every
movement is a submitted Stock Entry, so the stock ledger is the history.
"""

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, now_datetime

WORKSPACE = "Rental Workspace"
NOT_IN_STOCK = "Not In Stock"

WAREHOUSE_FIELDS = {
    "Warehouse": "store_warehouse",
    "At Event": "event_warehouse",
    "In Maintenance": "repair_warehouse",
    "Missing": "missing_warehouse",
}
STATUSES = tuple(WAREHOUSE_FIELDS)

TARGET_STATUS = {
    "CHECK_OUT": "At Event",
    "CHECK_IN": "Warehouse",
    "MAINTENANCE_OUT": "In Maintenance",
    "MAINTENANCE_IN": "Warehouse",
    "LOST": "Missing",
    "PURCHASE": "Warehouse",
    "DISPOSE": None,
}
MOVEMENT_TYPES = tuple(TARGET_STATUS)
BULK_SOURCE_STATUS = {
    "CHECK_OUT": "Warehouse",
    "CHECK_IN": "At Event",
    "DISPOSE": "Warehouse",
    "MAINTENANCE_OUT": "Warehouse",
    "MAINTENANCE_IN": "In Maintenance",
}

PLACE_LABELS = {"Warehouse": "Warehouse", "At Event": "At event", "In Maintenance": "Repair Shop", "Missing": "Missing"}


def get_workspace_name(name=None):
    """The workspace to work in: the one asked for, the one set for this request, else the default."""
    name = name or frappe.flags.get("rental_workspace")
    if name:
        return name
    if "rental_workspace_requested" in frappe.flags:
        # A rental screen call: use the workspace the screen chose, if this user may open it.
        from rental_management.ui.workspaces import resolve_workspace

        frappe.flags.rental_workspace = resolve_workspace(frappe.flags.rental_workspace_requested or None)
        return frappe.flags.rental_workspace
    default = frappe.db.get_value(WORKSPACE, {"is_default": 1, "enabled": 1}, "name")
    if not default:
        frappe.throw(_("Create a Rental Workspace and mark it as the default first"))
    return default


def get_settings(workspace=None):
    """The Rental Workspace in use. Callers read company and the four warehouses from it."""
    settings = frappe.get_cached_doc(WORKSPACE, get_workspace_name(workspace))
    if not settings.enabled:
        frappe.throw(_("Rental Workspace {0} is disabled").format(settings.name))
    missing = [field for field in ("company", *WAREHOUSE_FIELDS.values()) if not settings.get(field)]
    if missing:
        frappe.throw(_("Complete Rental Workspace {0} first: {1} is not set").format(settings.name, ", ".join(missing)))
    return settings


def get_warehouse(status):
    return get_settings().get(WAREHOUSE_FIELDS[status])


def get_warehouse_statuses():
    """{warehouse: rental status} for the four rental warehouses."""
    settings = get_settings()
    return {settings.get(field): status for status, field in WAREHOUSE_FIELDS.items()}


def get_cost_center(workspace=None):
    """The workspace's cost center, else its company's default one."""
    settings = get_settings(workspace)
    return settings.get("cost_center") or frappe.get_cached_value("Company", settings.company, "cost_center")


def get_item_scope(workspace=None):
    """Item filters for this workspace.

    A workspace with an item group works on every item in that
    group tree, flagged as a rental item or not. Without one, it works on the
    items flagged as rental items.
    """
    root = get_settings(workspace).get("item_group")
    if root:
        # Services (decor design and the like) stay in ERPNext; only stock items are rented.
        return {"item_group": ["descendants of (inclusive)", root], "is_stock_item": 1}
    return {"is_rental_item": 1}


def get_workspace_warehouses():
    """Every warehouse this workspace owns: the four status warehouses and its main store."""
    settings = get_settings()
    return [w for w in (*(settings.get(f) for f in WAREHOUSE_FIELDS.values()), settings.get("main_store_warehouse")) if w]


def check_in_workspace(warehouse, label):
    """Refuse a record held in another workspace's warehouse. Stock that is in no warehouse (sold, written off) is open to all."""
    if warehouse and warehouse not in get_workspace_warehouses():
        frappe.throw(
            _("{0} is not in rental workspace {1}").format(label, get_settings().name), frappe.PermissionError
        )


def get_status(warehouse):
    return get_warehouse_statuses().get(warehouse) or NOT_IN_STOCK


def get_venues(serials):
    """{serial: venue} from the Stock Entry that moved each serial into its current warehouse."""
    serials = list({serial for serial in serials if serial})
    if not serials:
        return {}
    rows = frappe.db.sql(
        """
        select entry.serial_no, stock_entry.rental_venue
        from `tabSerial and Batch Entry` entry
        join `tabSerial and Batch Bundle` bundle on bundle.name = entry.parent
        join `tabSerial No` serial on serial.name = entry.serial_no and serial.warehouse = bundle.warehouse
        join `tabStock Entry` stock_entry on stock_entry.name = bundle.voucher_no
        where entry.serial_no in %(serials)s
            and bundle.docstatus = 1 and bundle.is_cancelled = 0
            and bundle.voucher_type = 'Stock Entry' and bundle.type_of_transaction = 'Inward'
        order by stock_entry.posting_date desc, stock_entry.posting_time desc, stock_entry.name desc
        """,
        {"serials": serials},
        as_dict=True,
    )
    venues = {}
    for row in rows:
        venues.setdefault(row.serial_no, row.rental_venue)
    return venues


def get_place(status, venue=None):
    """A readable place: the venue for equipment that is out, the warehouse status otherwise."""
    if status in ("At Event", "In Maintenance") and venue:
        return venue
    return PLACE_LABELS.get(status, "")


def get_bulk_quantities(item_codes=None):
    """{item_code: {status: qty}} from the bins of the rental warehouses."""
    statuses = get_warehouse_statuses()
    filters = {"warehouse": ["in", list(statuses)], "actual_qty": ["!=", 0]}
    if item_codes is not None:
        if not item_codes:
            return {}
        filters["item_code"] = ["in", list(item_codes)]
    quantities = {}
    for bin_row in frappe.get_all("Bin", filters=filters, fields=["item_code", "warehouse", "actual_qty"]):
        entry = quantities.setdefault(bin_row.item_code, dict.fromkeys(STATUSES, 0))
        entry[statuses[bin_row.warehouse]] += flt(bin_row.actual_qty)
    return quantities


def get_purpose(movement_type, from_main_store=False):
    if movement_type == "PURCHASE" and from_main_store:
        return "Material Transfer"
    return {"PURCHASE": "Material Receipt", "DISPOSE": "Material Issue"}.get(movement_type, "Material Transfer")


def build_serial_rows(movement_type, serials, sources=None):
    """One Stock Entry row per item and source warehouse, carrying its serial numbers.

    `sources` ({serial: warehouse}) overrides where a serial is taken from.
    """
    target = TARGET_STATUS[movement_type]
    groups = {}
    for serial in frappe.get_all("Serial No", filters={"name": ["in", serials]}, fields=["name", "item_code", "warehouse"]):
        source = None if movement_type == "PURCHASE" else (sources or {}).get(serial.name, serial.warehouse)
        groups.setdefault((serial.item_code, source), []).append(serial.name)
    rows = []
    for (item_code, source), names in groups.items():
        rows.append(
            {
                "item_code": item_code,
                "qty": len(names),
                "s_warehouse": source,
                "t_warehouse": get_warehouse(target) if target else None,
                "use_serial_batch_fields": 1,
                "serial_no": "\n".join(sorted(names)),
                "allow_zero_valuation_rate": 1,
                "cost_center": get_cost_center(),
            }
        )
    return rows


def build_bulk_rows(movement_type, bulk):
    source_status = BULK_SOURCE_STATUS.get(movement_type)
    target = TARGET_STATUS[movement_type]
    if movement_type != "PURCHASE" and not source_status:
        frappe.throw(_("{0} movements cannot carry bulk items").format(movement_type))
    source = get_warehouse(source_status) if source_status else None
    if movement_type == "PURCHASE":
        source = get_settings().get("main_store_warehouse")  # None: new stock is received
        wanted = {}
        for item_code, qty in bulk:
            wanted[item_code] = wanted.get(item_code, 0) + flt(qty)
        for item_code, qty in wanted.items():
            in_store = flt(frappe.db.get_value("Bin", {"warehouse": source, "item_code": item_code}, "actual_qty")) if source else 0
            if source and qty > in_store:
                frappe.throw(_("Only {0} of {1} are in {2}").format(in_store, item_code, source))
    on_hand = get_bulk_quantities([item_code for item_code, _qty in bulk])
    rows = []
    for item_code, qty in bulk:
        if source_status and flt(qty) > on_hand.get(item_code, {}).get(source_status, 0):
            frappe.throw(
                _("Only {0} of {1} are {2}").format(
                    flt(on_hand.get(item_code, {}).get(source_status, 0)), item_code, PLACE_LABELS[source_status].lower()
                )
            )
        rows.append(
            {
                "item_code": item_code,
                "qty": flt(qty),
                "s_warehouse": source,
                "t_warehouse": get_warehouse(target) if target else None,
                "allow_zero_valuation_rate": 1,
                "cost_center": get_cost_center(),
            }
        )
    return rows


def post_movement(
    movement_type,
    serials=(),
    bulk=(),
    venue=None,
    issued_to=None,
    received_by=None,
    remarks=None,
    posting_datetime=None,
    sources=None,
    item_request=None,
):
    """Submit one Stock Entry for a rental movement and return its name."""
    if movement_type not in MOVEMENT_TYPES:
        frappe.throw(_("Unknown movement type {0}").format(movement_type))
    if movement_type == "PURCHASE" and serials and bulk and get_settings().get("main_store_warehouse"):
        frappe.throw(_("Add serial units and counted stock in separate movements"))
    rows = build_serial_rows(movement_type, list(serials), sources) if serials else []
    rows += build_bulk_rows(movement_type, list(bulk)) if bulk else []
    if not rows:
        frappe.throw(_("Add at least one unit or bulk item"))
    purpose = get_purpose(movement_type, from_main_store=bool(bulk) and not serials and bool(get_settings().get("main_store_warehouse")))
    # Header warehouses let ERPNext's Warehouse User Permissions filter rental movements in lists.
    sources, targets = ({row.get(f) for row in rows} for f in ("s_warehouse", "t_warehouse"))
    stock_entry = frappe.get_doc(
        {
            "doctype": "Stock Entry",
            "company": get_settings().company,
            "stock_entry_type": purpose,
            "purpose": purpose,
            "rental_movement_type": movement_type,
            "rental_workspace": get_settings().name,
            "rental_venue": venue,
            "rental_issued_to": issued_to,
            "rental_received_by": received_by,
            "rental_item_request": item_request,
            "remarks": remarks,
            "from_warehouse": sources.pop() if len(sources) == 1 else None,
            "to_warehouse": targets.pop() if len(targets) == 1 else None,
            "items": rows,
        }
    )
    posting_datetime = posting_datetime or get_latest_posting({row["item_code"] for row in rows})
    if posting_datetime:
        stock_entry.set_posting_time = 1
        stock_entry.posting_date, stock_entry.posting_time = str(posting_datetime).split(" ")
    stock_entry.insert()
    stock_entry.submit()
    return stock_entry.name


def get_latest_posting(item_codes):
    """A second after the items' last stock entry when that is not before now, else None.

    ERPNext only counts stock posted strictly earlier, and refuses a serial
    move dated before an existing entry. Both bite after a WSL clock jump or
    when two moves land in the same instant.
    """
    latest = frappe.db.sql(
        "select max(posting_datetime) from `tabStock Ledger Entry` where item_code in %(items)s and is_cancelled = 0",
        {"items": list(item_codes)},
    )[0][0]
    return add_to_date(latest, seconds=1) if latest and latest >= now_datetime() else None


def set_series_counter(prefix, value):
    """Move a naming series forward so new serials continue after existing ones."""
    current = frappe.db.sql("select current from `tabSeries` where name = %s", prefix)
    if not current:
        frappe.db.sql("insert into `tabSeries` (name, current) values (%s, %s)", (prefix, value))
    elif cint(current[0][0]) < value:
        frappe.db.sql("update `tabSeries` set current = %s where name = %s", (value, prefix))

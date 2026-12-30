"""Shared helpers for the rental interface API."""

import frappe

from rental_management.rental.stock import WORKSPACE, get_place, get_status, get_venues

MAINTENANCE = "Rental Item Maintenance"
STOCK_ENTRY = "Stock Entry"
CONDITIONS = ("OK", "Need Cleaning", "Damaged", "Partially Ok", "Scrapped")
ITEM_FIELDS = [
    "name",
    "item_name",
    "item_group",
    "brand",
    "rental_item_type",
    "rental_model",
    "rental_tracking",
    "rental_size",
    "stock_uom",
    "image",
    "has_serial_no",
    "serial_no_series",
    "rental_serial_preview",
    "disabled",
    "modified",
]


WORKSPACE_HEADER = "X-Rental-Workspace"
API_PREFIX = "/api/method/rental_management.ui."


def set_request_workspace():
    """before_request hook: run every rental API call inside the workspace the screen asked for.

    The screen sends the workspace name in the X-Rental-Workspace header (or a
    `workspace` argument). Without one, the user's first allowed workspace is
    used. A workspace the user may not open is refused. All
    stock helpers read the choice through get_settings(), so no API needs a
    workspace argument of its own.
    """
    request = getattr(frappe.local, "request", None)
    if not request or not (request.path or "").startswith(API_PREFIX):
        return
    # Checked on first use (get_workspace_name), once the user is fully logged in, token logins included.
    frappe.flags.rental_workspace_requested = (
        request.headers.get(WORKSPACE_HEADER) or frappe.form_dict.pop("workspace", None) or ""
    )


def has_app_permission():
    return bool(frappe.has_permission("Serial No", "read") and frappe.has_permission("Item", "read"))


def paging(page=1, page_length=25):
    length = max(1, min(int(page_length or 25), 200))
    return (max(1, int(page or 1)) - 1) * length, length


def count_rows(doctype, filters=None, or_filters=None):
    """Matching rows the user may read, counted in SQL instead of loading every name."""
    rows = frappe.get_list(doctype, filters=filters, or_filters=or_filters, fields=[{"COUNT": "name", "as": "total"}])
    return rows[0].total if rows else 0


def like(text):
    return f"%{(text or '').strip()}%"


def item_index(names):
    """{item_code: summary} for the rental items in `names`."""
    names = [name for name in set(names) if name]
    if not names:
        return {}
    return {row.name: row for row in frappe.get_all("Item", filters={"name": ["in", names]}, fields=ITEM_FIELDS)}


def get_tracking(item):
    """Unit, Box or Bulk. Items that were never set up as rental equipment (decor stock that is not serialised) are Bulk unless serialised."""
    return item.get("rental_tracking") or ("Unit" if item.get("has_serial_no") else "Bulk")


def describe_item(item):
    return {**item, "item_code": item.name, "category": item.item_group, "kind": get_tracking(item)}


def describe_units(units):
    """Add status, place, storage and item details to Serial No rows."""
    items = item_index([unit.item_code for unit in units])
    venues = get_venues([unit.name for unit in units])
    described = []
    for unit in units:
        item = items.get(unit.item_code) or {}
        status = get_status(unit.warehouse)
        described.append(
            {
                **unit,
                "serial_no": unit.name,
                "status": status,
                "condition": unit.rental_condition,
                "location": get_place(status, venues.get(unit.name)),
                "storage": unit.location_code if unit.location_code not in (None, "", "-") else "",
                "category": item.get("item_group"),
                "kind": item.get("rental_tracking"),
                "image": item.get("image"),
            }
        )
    return described

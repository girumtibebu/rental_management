"""Damage reports: several damaged units or counted items reported together, for example after a check-in."""

import frappe
from frappe import _

from rental_management.rental.stock import get_settings
from rental_management.ui.common import count_rows, paging

REPORT = "Rental Damage Report"
ROW_FIELDS = ("serial_no", "item_code", "qty", "condition", "description", "photo", "chargeable", "estimated_cost")


@frappe.whitelist(methods=["POST"])
def create_report(items, venue=None, source_movement=None, item_request=None, note=None):
    """Create and submit a report in the current workspace. Units get repair tickets; counted stock moves to repair."""
    frappe.has_permission(REPORT, "submit", throw=True)
    rows = frappe.parse_json(items) or []
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        frappe.throw(_("Items must be a list of rows"))
    if source_movement:
        frappe.get_doc("Stock Entry", source_movement).check_permission("read")
        venue = venue or frappe.db.get_value("Stock Entry", source_movement, "rental_venue")
    doc = frappe.get_doc(
        {
            "doctype": REPORT,
            "rental_workspace": get_settings().name,
            "venue": venue,
            "source_movement": source_movement,
            "item_request": item_request,
            "note": note,
            "items": [{field: row.get(field) for field in ROW_FIELDS if row.get(field) not in (None, "")} for row in rows],
        }
    )
    doc.insert()
    doc.submit()
    return doc.name


@frappe.whitelist()
def list_reports(page=1, page_length=20):
    start, length = paging(page, page_length)
    filters = {"rental_workspace": get_settings().name, "docstatus": ["<", 2]}
    rows = frappe.get_list(
        REPORT,
        filters=filters,
        fields=["name", "posting_date", "venue", "reported_by", "docstatus", "source_movement"],
        order_by="creation desc",
        limit_start=start,
        limit_page_length=length,
    )
    counts = {}
    for row in frappe.get_all(
        "Rental Damage Report Item",
        filters={"parent": ["in", [r.name for r in rows] or ["-"]], "parenttype": REPORT},
        fields=["parent", {"COUNT": "name", "as": "lines"}],
        group_by="parent",
    ):
        counts[row.parent] = row.lines
    for row in rows:
        row["lines"] = counts.get(row.name, 0)
    return {"rows": rows, "total": count_rows(REPORT, filters)}


@frappe.whitelist()
def get_report(name):
    doc = frappe.get_doc(REPORT, name)
    doc.check_permission("read")
    if doc.rental_workspace != get_settings().name:
        frappe.throw(_("{0} belongs to rental workspace {1}").format(name, doc.rental_workspace), frappe.PermissionError)
    return {
        "report": {f: doc.get(f) for f in ("name", "posting_date", "venue", "source_movement", "item_request", "reported_by", "note", "repair_movement", "docstatus")},
        "items": [{f: row.get(f) for f in (*ROW_FIELDS, "item_name", "maintenance")} for row in doc.items],
    }

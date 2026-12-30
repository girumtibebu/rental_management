"""Keep Rental Warehouse Operators inside the workspaces that list them, also through the REST API.

Other users are left to ERPNext's own rules (roles and Company User Permissions).
"""

import frappe

from rental_management.rental.setup.roles import OPERATOR
from rental_management.rental.stock import WAREHOUSE_FIELDS, WORKSPACE

# Doctypes limited by the warehouse a record sits in; the others carry rental_workspace.
BY_WAREHOUSE = ("Serial No", "Serial and Batch Bundle")


def operator_workspaces(user=None):
    """The workspaces of an operator, or None when the user is not limited this way."""
    from rental_management.ui.workspaces import allowed_workspaces

    user = user or frappe.session.user
    if user == "Administrator" or OPERATOR not in frappe.get_roles(user):
        return None
    return [row.name for row in allowed_workspaces(user)]


def operator_warehouses(workspaces):
    fields = [*WAREHOUSE_FIELDS.values(), "main_store_warehouse"]
    rows = frappe.get_all(WORKSPACE, filters={"name": ["in", workspaces or [""]]}, fields=fields)
    return {row[f] for row in rows for f in fields if row[f]}


def sql_in(values):
    return ", ".join(frappe.db.escape(v) for v in values) or "''"


def query_conditions(user=None, doctype=None):
    workspaces = operator_workspaces(user)
    if workspaces is None:
        return ""
    if doctype in BY_WAREHOUSE:
        return f"`tab{doctype}`.`warehouse` in ({sql_in(operator_warehouses(workspaces))})"
    return f"`tab{doctype}`.`rental_workspace` in ({sql_in(workspaces)})"


def has_permission(doc, ptype=None, user=None, debug=False):
    workspaces = operator_workspaces(user)
    if workspaces is None:
        return True
    if doc.doctype in BY_WAREHOUSE:
        return not doc.warehouse or doc.warehouse in operator_warehouses(workspaces)
    return doc.get("rental_workspace") in workspaces


def stock_entry_conditions(user=None, doctype=None):
    return query_conditions(user, "Stock Entry")


def serial_no_conditions(user=None, doctype=None):
    return query_conditions(user, "Serial No")


def bundle_conditions(user=None, doctype=None):
    return query_conditions(user, "Serial and Batch Bundle")


def maintenance_conditions(user=None, doctype=None):
    return query_conditions(user, "Rental Item Maintenance")


def damage_report_conditions(user=None, doctype=None):
    return query_conditions(user, "Rental Damage Report")

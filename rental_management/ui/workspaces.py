"""The rental workspaces a user can switch between, and who may open which."""

import frappe
from frappe import _

from rental_management.rental.stock import WORKSPACE

# These roles can open every workspace, so managers can switch between companies.
MANAGER_ROLES = {"System Manager", "Stock Manager"}
FIELDS = ["name", "company", "mode", "hold_days", "is_default", "item_group", "cost_center"]


def allowed_workspaces(user=None):
    """Enabled workspaces this user may work in, default first.

    A workspace with no users listed is open to every rental user; one with
    users listed is open to those users only. Managers see them all.
    """
    user = user or frappe.session.user
    rows = frappe.get_all(WORKSPACE, filters={"enabled": 1}, fields=FIELDS, order_by="is_default desc, name asc")
    if user == "Administrator" or MANAGER_ROLES & set(frappe.get_roles(user)):
        return rows
    members = {}
    for link in frappe.get_all(
        "Rental Workspace User", filters={"parenttype": WORKSPACE}, fields=["parent", "user"]
    ):
        members.setdefault(link.parent, set()).add(link.user)
    return [row for row in rows if row.name not in members or user in members[row.name]]


def resolve_workspace(name=None, user=None):
    """The workspace to use for this user: the one asked for if allowed, else their first one."""
    allowed = [row.name for row in allowed_workspaces(user)]
    if name:
        if name not in allowed:
            frappe.throw(_("You cannot work in rental workspace {0}").format(name), frappe.PermissionError)
        return name
    if not allowed:
        frappe.throw(_("You have not been given a rental workspace"), frappe.PermissionError)
    return allowed[0]


@frappe.whitelist()
def list_workspaces():
    """The workspaces this user can switch between, default first, and whether they may edit them."""
    can_manage = bool(frappe.has_permission(WORKSPACE, "write"))
    return [{**row, "can_manage": can_manage} for row in allowed_workspaces()]


# What the in-app Settings dialog may change. Company is fixed once stock has moved, so it stays in Desk.
SETTINGS_FIELDS = (
    "mode",
    "hold_days",
    "item_group",
    "cost_center",
    "store_warehouse",
    "event_warehouse",
    "repair_warehouse",
    "missing_warehouse",
    "main_store_warehouse",
)


@frappe.whitelist()
def get_workspace_settings(name):
    doc = frappe.get_doc(WORKSPACE, resolve_workspace(name))
    doc.check_permission("write")
    return {
        "name": doc.name,
        "company": doc.company,
        **{field: doc.get(field) for field in SETTINGS_FIELDS},
        "users": [row.user for row in doc.users],
    }


@frappe.whitelist(methods=["POST"])
def save_workspace_settings(name, values):
    """Save the Settings dialog. The Rental Workspace controller validates warehouses and company."""
    doc = frappe.get_doc(WORKSPACE, resolve_workspace(name))
    doc.check_permission("write")
    values = frappe.parse_json(values) or {}
    if not isinstance(values, dict):
        frappe.throw(_("Settings must be sent as an object"))
    doc.update({field: values[field] for field in SETTINGS_FIELDS if field in values})
    if "users" in values:
        doc.set("users", [{"user": user} for user in values["users"] or [] if isinstance(user, str)])
    doc.save()
    return get_workspace_settings(doc.name)

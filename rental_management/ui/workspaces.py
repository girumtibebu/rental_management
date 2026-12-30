"""The rental workspaces a user can switch between, and who may open which."""

import frappe
from frappe import _

from rental_management.rental.setup.roles import MANAGER, OPERATOR
from rental_management.rental.stock import WORKSPACE

# These roles open every workspace of the companies they may see, whatever its user list says.
LIST_BYPASS_ROLES = {"System Manager", MANAGER}
FIELDS = ["name", "company", "mode", "hold_days", "is_default", "item_group", "cost_center"]


def allowed_companies(user):
    """Companies the user may see: their Company User Permissions, or every company when they have none.

    The same rule as ERPNext lists and the company switcher, so one User Permission limits Desk and the rental app.
    """
    from frappe.permissions import get_user_permissions

    permitted = get_user_permissions(user).get("Company")
    return {row.get("doc") for row in permitted} if permitted else None


def allowed_workspaces(user=None):
    """Enabled workspaces this user may work in, their default company's first.

    A user opens a workspace when they may see its company. A workspace that lists
    users narrows that further to those users. A Rental Warehouse Operator must be
    listed: an empty list does not open a workspace to operators.
    """
    user = user or frappe.session.user
    rows = frappe.get_all(WORKSPACE, filters={"enabled": 1}, fields=FIELDS, order_by="is_default desc, name asc")
    if user != "Administrator":
        companies = allowed_companies(user)
        roles = set(frappe.get_roles(user))
        skip_lists = bool(LIST_BYPASS_ROLES & roles)
        listed_only = OPERATOR in roles and not skip_lists
        members = {}
        for link in frappe.get_all("Rental Workspace User", filters={"parenttype": WORKSPACE}, fields=["parent", "user"]):
            members.setdefault(link.parent, set()).add(link.user)
        rows = [
            row
            for row in rows
            if (companies is None or row.company in companies)
            and (skip_lists or user in members.get(row.name, ()) or (row.name not in members and not listed_only))
        ]
    # The company the user works in (the company switcher sets it) comes first, so they land there.
    default_company = frappe.defaults.get_user_default("Company", user)
    return sorted(rows, key=lambda row: row.company != default_company)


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
    return [frappe._dict(row, can_manage=can_manage) for row in allowed_workspaces()]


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

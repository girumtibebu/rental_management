"""Rental roles for warehouse staff who work only in /rental, never in Desk.

Neither role has Desk access, so its users sign in straight to /rental. They get
only the ERPNext permissions a rental movement needs, as Custom DocPerms, and none
in Selling, Projects or Accounts.
"""

import frappe
from frappe.permissions import add_permission, update_permission_property

MANAGER = "Rental Warehouse Manager"
OPERATOR = "Rental Warehouse Operator"
ROLES = (MANAGER, OPERATOR)

READ = ("read",)
MOVE = ("read", "write", "create", "submit", "cancel")
# ERPNext doctypes a rental movement reads or writes, and what each role may do there.
ERPNEXT_RIGHTS = {
    "Item": {MANAGER: ("read", "write", "create"), OPERATOR: READ},
    "Item Group": {MANAGER: READ, OPERATOR: READ},
    "Serial No": {MANAGER: ("read", "write", "create"), OPERATOR: ("read", "write")},
    "Stock Entry": {MANAGER: MOVE, OPERATOR: MOVE},
    "Serial and Batch Bundle": {MANAGER: MOVE, OPERATOR: MOVE},
    "Warehouse": {MANAGER: READ, OPERATOR: READ},
    "Company": {MANAGER: READ, OPERATOR: READ},
    "UOM": {MANAGER: READ, OPERATOR: READ},
    "Cost Center": {MANAGER: READ, OPERATOR: READ},
}


def setup_roles():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role}).insert(ignore_permissions=True)
        frappe.db.set_value("Role", role, {"desk_access": 0, "home_page": "/rental"})
    for doctype, rights in ERPNEXT_RIGHTS.items():
        for role, ptypes in rights.items():
            if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}):
                add_permission(doctype, role, 0)
            for ptype in ptypes:
                update_permission_property(doctype, role, 0, ptype, 1, validate=False)

import frappe

from rental_management.rental.setup.custom_fields import setup_custom_fields
from rental_management.rental.stock import WAREHOUSE_FIELDS, WORKSPACE


def execute():
	"""Stamp each rental movement and maintenance ticket with the workspace whose warehouses it used.

	Records that touched no workspace warehouse go to the default workspace. Re-running only fills empty ones.
	"""
	setup_custom_fields()  # the Stock Entry field is created in after_migrate, which runs after patches
	fields = [*WAREHOUSE_FIELDS.values(), "main_store_warehouse"]
	workspaces = frappe.get_all(WORKSPACE, fields=["name", "is_default", *fields], order_by="is_default desc, creation asc")
	for workspace in workspaces:
		warehouses = [workspace.get(field) for field in fields if workspace.get(field)]
		if not warehouses:
			continue
		frappe.db.sql(
			"""update `tabStock Entry` entry set entry.rental_workspace = %(ws)s
			where ifnull(entry.rental_movement_type, '') != '' and ifnull(entry.rental_workspace, '') = ''
				and exists (select 1 from `tabStock Entry Detail` detail where detail.parent = entry.name
					and (detail.s_warehouse in %(wh)s or detail.t_warehouse in %(wh)s))""",
			{"ws": workspace.name, "wh": warehouses},
		)
		frappe.db.sql(
			"""update `tabRental Item Maintenance` ticket join `tabSerial No` serial on serial.name = ticket.serial_no
			set ticket.rental_workspace = %(ws)s
			where ifnull(ticket.rental_workspace, '') = '' and serial.warehouse in %(wh)s""",
			{"ws": workspace.name, "wh": warehouses},
		)
	if workspaces:
		default = workspaces[0].name
		frappe.db.sql(
			"""update `tabStock Entry` set rental_workspace = %s
			where ifnull(rental_movement_type, '') != '' and ifnull(rental_workspace, '') = ''""",
			default,
		)
		frappe.db.sql("update `tabRental Item Maintenance` set rental_workspace = %s where ifnull(rental_workspace, '') = ''", default)

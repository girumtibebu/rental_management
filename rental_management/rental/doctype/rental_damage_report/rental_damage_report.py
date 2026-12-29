from contextlib import contextmanager

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from rental_management.rental.stock import check_in_workspace, post_movement

MAINTENANCE = "Rental Item Maintenance"


@contextmanager
def in_workspace(name):
	"""Run stock helpers in this report's workspace, whatever screen or Desk form submitted it."""
	previous = frappe.flags.get("rental_workspace")
	frappe.flags.rental_workspace = name
	try:
		yield
	finally:
		frappe.flags.rental_workspace = previous


class RentalDamageReport(Document):
	"""Several damaged units or counted items in one report.

	On submit each unit gets a repair ticket (its own repair workflow), and counted stock moves
	from the store to the repair warehouse in one Stock Entry.
	"""

	def validate(self):
		from rental_management.ui.workspaces import resolve_workspace

		resolve_workspace(self.rental_workspace)  # refuses a workspace this user may not open
		if not self.items:
			frappe.throw(_("Add at least one damaged item"))
		seen = set()
		with in_workspace(self.rental_workspace):
			for row in self.items:
				self.validate_row(row, seen)

	def validate_row(self, row, seen):
		if row.serial_no:
			serial = frappe.db.get_value("Serial No", row.serial_no, ["item_code", "warehouse"], as_dict=True)
			if not serial:
				frappe.throw(_("Row {0}: no unit with serial {1}").format(row.idx, row.serial_no))
			if row.serial_no in seen:
				frappe.throw(_("Row {0}: {1} is listed twice").format(row.idx, row.serial_no))
			seen.add(row.serial_no)
			check_in_workspace(serial.warehouse, row.serial_no)
			row.item_code, row.qty = serial.item_code, 1
		elif not row.item_code:
			frappe.throw(_("Row {0}: choose a unit or an item").format(row.idx))
		elif frappe.db.get_value("Item", row.item_code, "has_serial_no"):
			frappe.throw(_("Row {0}: {1} is tracked by serial: choose the unit").format(row.idx, row.item_code))
		elif flt(row.qty) <= 0:
			frappe.throw(_("Row {0}: the quantity must be above zero").format(row.idx))
		row.item_name = frappe.db.get_value("Item", row.item_code, "item_name")

	def on_submit(self):
		with in_workspace(self.rental_workspace):
			for row in self.items:
				if row.serial_no:
					row.db_set("maintenance", self.open_ticket(row))
			bulk = [(row.item_code, flt(row.qty)) for row in self.items if not row.serial_no]
			if bulk:
				name = post_movement(
					"MAINTENANCE_OUT", bulk=bulk, venue=self.venue, remarks=_("Damage report {0}").format(self.name)
				)
				self.db_set("repair_movement", name)

	def open_ticket(self, row):
		"""A new repair ticket for the unit, or the one it already has."""
		existing = frappe.db.get_value(MAINTENANCE, {"serial_no": row.serial_no, "docstatus": 0}, "name")
		if existing:
			return existing
		ticket = frappe.get_doc(
			{
				"doctype": MAINTENANCE,
				"serial_no": row.serial_no,
				"rental_workspace": self.rental_workspace,
				"unit_condition": row.condition,
				"issue_description": row.description or _("Reported in {0}").format(self.name),
				"attach_image_mnzn": row.photo,
			}
		)
		ticket.insert()
		return ticket.name

	def on_cancel(self):
		"""Counted stock goes back to the store. Repair tickets stay open: the repair team closes them on the board."""
		if self.repair_movement:
			frappe.get_doc("Stock Entry", self.repair_movement).cancel()

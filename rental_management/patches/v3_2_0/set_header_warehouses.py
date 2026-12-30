import frappe


def execute():
    """Fill the header warehouses of rental movements, so ERPNext's Warehouse User Permissions filter them in lists."""
    entries = frappe.get_all(
        "Stock Entry",
        filters={"rental_movement_type": ["is", "set"], "from_warehouse": ["is", "not set"], "to_warehouse": ["is", "not set"]},
        pluck="name",
    )
    rows = frappe.get_all("Stock Entry Detail", filters={"parent": ["in", entries or [""]]}, fields=["parent", "s_warehouse", "t_warehouse"])
    found = {}
    for row in rows:
        sources, targets = found.setdefault(row.parent, (set(), set()))
        sources.add(row.s_warehouse)
        targets.add(row.t_warehouse)
    for name, (sources, targets) in found.items():
        values = {"from_warehouse": sources.pop() if len(sources) == 1 else None, "to_warehouse": targets.pop() if len(targets) == 1 else None}
        frappe.db.set_value("Stock Entry", name, values, update_modified=False)

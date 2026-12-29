import { call as frappeCall } from 'frappe-ui'
import { workspaceHeaders } from './workspace'

const P = 'rental_management.ui.'
// Rental calls run in the chosen workspace (see workspace.js and ui/common.py).
const call = (method, args) => frappeCall(method, args, { headers: workspaceHeaders() })
const json = (value) => (value == null ? undefined : JSON.stringify(value))

export const api = {
  dashboard: () => call(P + 'dashboard.get_dashboard'),
  badges: () => call(P + 'dashboard.get_badges'),

  listUnits: (params) => call(P + 'units.list_units', params),
  findUnit: (code) => call(P + 'units.find_unit', { code }),
  getUnit: (name) => call(P + 'units.get_unit', { name }),
  updateStorage: (name, place) => call(P + 'units.update_storage', { name, ...place }),
  pack: (box, units) => call(P + 'units.pack', { box, units: json(units) }),

  facets: () => call(P + 'catalog.facets'),
  listItems: (params) => call(P + 'catalog.list_items', params),
  getItem: (name) => call(P + 'catalog.get_item', { name }),
  createItem: (values) => call(P + 'catalog.create_item', values),
  createDecorItem: (values) => call(P + 'catalog.create_decor_item', values),
  generateUnits: (itemCode, count) => call(P + 'catalog.generate_units', { item_code: itemCode, count }),
  receiveStock: (itemCode, qty) => call(P + 'catalog.receive_stock', { item_code: itemCode, qty }),

  checkScan: (code, transactionType) => call(P + 'movements.check_scan', { code, transaction_type: transactionType }),
  createMovement: (values) =>
    call(P + 'movements.create_movement', { ...values, units: json(values.units), bulk: json(values.bulk) }),
  listMovements: (params) => call(P + 'movements.list_movements', params),
  eligibleItems: (transactionType, txt) => call(P + 'movements.eligible_items', { transaction_type: transactionType, txt }),
  eligibleUnits: (transactionType, params) => call(P + 'movements.eligible_units', { transaction_type: transactionType, ...params }),
  getMovement: (name) => call(P + 'movements.get_movement', { name }),

  listRequests: (params) => call(P + 'requests.list_requests', params),
  getRequest: (name) => call(P + 'requests.get_request', { name }),
  setRequestStatus: (name, status, note) => call(P + 'requests.set_status', { name, status, note }),
  answerList: (name, section, status, reason) => call(P + 'requests.answer', { name, section, status, reason }),
  acceptAll: (name) => call(P + 'requests.accept_all', { name }),
  requestsForMovement: (transactionType) => call(P + 'requests.requests_for_movement', { transaction_type: transactionType }),

  createDamageReport: (values) => call(P + 'damage.create_report', { ...values, items: json(values.items) }),
  listDamageReports: (params) => call(P + 'damage.list_reports', params),
  getDamageReport: (name) => call(P + 'damage.get_report', { name }),

  board: () => call(P + 'maintenance.board'),
  createTicket: (values) => call(P + 'maintenance.create_ticket', values),
  getTicket: (name) => call(P + 'maintenance.get_ticket', { name }),
  startRepair: (name) => call(P + 'maintenance.start_repair', { name }),
  completeTicket: (values) => call(P + 'maintenance.complete', values),

  getWorkspaceSettings: (name) => call(P + 'workspaces.get_workspace_settings', { name }),
  saveWorkspaceSettings: (name, values) => call(P + 'workspaces.save_workspace_settings', { name, values: json(values) }),

  quickCreate: (doctype, value) => call(P + 'links.quick_create', { doctype, value }),
  searchLink: (doctype, txt, filters) =>
    call('frappe.desk.search.search_link', { doctype, txt: txt || '', page_length: 10, filters: json(filters) }),
}

export function readError(err) {
  const raw = err?.messages?.[0] || err?.message || String(err)
  return String(raw).replace(/<[^>]+>/g, '').slice(0, 300)
}

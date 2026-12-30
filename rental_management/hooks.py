app_name = "rental_management"
app_title = "Rental Management"
app_publisher = "emc"
app_description = "Rental Management app by emc"
app_email = "girum@eternal-media.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["erpnext"]

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "rental_management",
		"logo": "/assets/rental_management/images/rental.svg",
		"title": "Rental",
		"route": "/rental",
		"has_permission": "rental_management.ui.common.has_app_permission",
	}
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/rental_management/css/rental_management.css"
# app_include_js = "/assets/rental_management/js/rental_management.js"
app_include_js = ["/assets/rental_management/js/rental_launcher.js"]

website_route_rules = [
	{"from_route": "/rental/<path:app_path>", "to_route": "rental"},
]

# include js, css files in header of web template
# web_include_css = "/assets/rental_management/css/rental_management.css"
# web_include_js = "/assets/rental_management/js/rental_management.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "rental_management/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
page_js = {"warehouse_dashboard": "public/js/warehouse_dashboard.js"}

# include js in doctype views
doctype_js = {
	"Item": "public/js/item.js",
	"Serial No": "public/js/serial_no.js",
}
doctype_list_js = {
    "Ops Entry": "public/js/ops_entry_list.js",
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "rental_management/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "rental_management.utils.jinja_methods",
# 	"filters": "rental_management.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "rental_management.install.before_install"
before_request = ["rental_management.ui.common.set_request_workspace"]

after_install = "rental_management.rental.setup.install.after_install"
after_migrate = "rental_management.rental.setup.install.after_migrate"

# Uninstallation
# ------------

# before_uninstall = "rental_management.uninstall.before_uninstall"
# after_uninstall = "rental_management.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "rental_management.utils.before_app_install"
# after_app_install = "rental_management.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "rental_management.utils.before_app_uninstall"
# after_app_uninstall = "rental_management.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "rental_management.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
    "Stock Entry": "rental_management.rental.permissions.stock_entry_conditions",
    "Serial No": "rental_management.rental.permissions.serial_no_conditions",
    "Serial and Batch Bundle": "rental_management.rental.permissions.bundle_conditions",
    "Rental Item Maintenance": "rental_management.rental.permissions.maintenance_conditions",
    "Rental Damage Report": "rental_management.rental.permissions.damage_report_conditions",
}
has_permission = {
    doctype: "rental_management.rental.permissions.has_permission"
    for doctype in ("Stock Entry", "Serial No", "Serial and Batch Bundle", "Rental Item Maintenance", "Rental Damage Report")
}

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Item": {"validate": "rental_management.rental.item.validate_item"},
	"Serial No": {
		"validate": "rental_management.rental.item.validate_serial_no",
		"on_update": "rental_management.rental.item.on_update_serial_no",
	},
}

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"rental_management.tasks.all"
# 	],
# 	"daily": [
# 		"rental_management.tasks.daily"
# 	],
# 	"hourly": [
# 		"rental_management.tasks.hourly"
# 	],
# 	"weekly": [
# 		"rental_management.tasks.weekly"
# 	],
# 	"monthly": [
# 		"rental_management.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "rental_management.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "rental_management.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "rental_management.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "rental_management.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["rental_management.utils.before_request"]
# after_request = ["rental_management.utils.after_request"]

# Job Events
# ----------
# before_job = ["rental_management.utils.before_job"]
# after_job = ["rental_management.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"rental_management.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

fixtures = [
    {"dt": "Custom Field", "filters": [["module", "=", "Rental"]]},
    {"dt": "Property Setter", "filters": [["module", "=", "Rental"]]},
    {"dt": "Workflow", "filters": [["document_type", "in", ["Rental Item Maintenance"]]]},
    {"dt": "Workflow State", "filters": [["name", "in", ["Attention Required", "In Repair", "Complete"]]]},
    {"dt": "Workflow Action Master", "filters": [["name", "in", ["Send To Maintenance", "Complete"]]]}
]

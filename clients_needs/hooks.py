app_name = "clients_needs"
app_title = "Clients needs"
app_publisher = "SamiDev016"
app_description = "App for Halfware Clients"
app_email = "adelim0555@gmail.com"
app_license = "mit"



def get_data():
    return [
        {
            "module_name": "Custom",
            "color": "blue",
            "icon": "octicon octicon-mail",
            "type": "external-link",
            "label": "Needs Form",
            "link": "https://demo.halfware.info/fichier-des-besions/new"
        }
    ]


# Signature numérique / vérification d'authenticité
# -------------------------------------------------
jinja = {
	"methods": "clients_needs.jinja",
}

doctype_js = {
	"Sales Invoice": "public/js/document_signature.js",
	"Quotation": "public/js/document_signature.js",
	"Travel Request": "public/js/document_signature.js",
}

doc_events = {
	"Sales Invoice": {
		"on_submit": "clients_needs.signature.on_submit",
		"before_print": "clients_needs.signature.before_print",
		"on_trash": "clients_needs.signature.on_trash",
	},
	"Quotation": {
		"on_submit": "clients_needs.signature.on_submit",
		"before_print": "clients_needs.signature.before_print",
		"on_trash": "clients_needs.signature.on_trash",
	},
	"Travel Request": {
		"on_submit": "clients_needs.signature.on_submit",
		"before_print": "clients_needs.signature.before_print",
		"on_trash": "clients_needs.signature.on_trash",
	},
}

after_install = "clients_needs.install.after_install"
after_migrate = "clients_needs.install.after_migrate"


# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "clients_needs",
# 		"logo": "/assets/clients_needs/logo.png",
# 		"title": "Clients needs",
# 		"route": "/clients_needs",
# 		"has_permission": "clients_needs.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = ["/assets/clients_needs/css/hw_projects.css"]
# app_include_js = "/assets/clients_needs/js/clients_needs.js"
# include js, css files in header of web template
# web_include_css = "/assets/clients_needs/css/clients_needs.css"
# web_include_js = "/assets/clients_needs/js/clients_needs.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "clients_needs/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "clients_needs/public/icons.svg"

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
# 	"methods": "clients_needs.utils.jinja_methods",
# 	"filters": "clients_needs.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "clients_needs.install.before_install"
# after_install = "clients_needs.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "clients_needs.uninstall.before_uninstall"
# after_uninstall = "clients_needs.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "clients_needs.utils.before_app_install"
# after_app_install = "clients_needs.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "clients_needs.utils.before_app_uninstall"
# after_app_uninstall = "clients_needs.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "clients_needs.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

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
# 		"clients_needs.tasks.all"
# 	],
# 	"daily": [
# 		"clients_needs.tasks.daily"
# 	],
# 	"hourly": [
# 		"clients_needs.tasks.hourly"
# 	],
# 	"weekly": [
# 		"clients_needs.tasks.weekly"
# 	],
# 	"monthly": [
# 		"clients_needs.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "clients_needs.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "clients_needs.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "clients_needs.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["clients_needs.utils.before_request"]
# after_request = ["clients_needs.utils.after_request"]

# Job Events
# ----------
# before_job = ["clients_needs.utils.before_job"]
# after_job = ["clients_needs.utils.after_job"]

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
# 	"clients_needs.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }


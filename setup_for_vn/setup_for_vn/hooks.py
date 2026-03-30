app_name = "setup_for_vn"
app_title = "Setup for Vietnam SaaS"
app_publisher = "Frappe Technologies Pvt. Ltd."
app_description = "Setup for Vietnam SaaS"
app_email = "hello@frappe.io"
app_license = "mit"

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/setup_for_vn/css/setup_for_vn.css"
# app_include_js = "/assets/setup_for_vn/js/setup_for_vn.js"

# include js, css files in header of web template
# web_include_css = "/assets/setup_for_vn/css/setup_for_vn.css"
# web_include_js = "/assets/setup_for_vn/js/setup_for_vn.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "setup_for_vn/public/scss/website"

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
# app_include_icons = "setup_for_vn/public/icons.svg"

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

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "setup_for_vn.utils.jinja_methods",
# 	"filters": "setup_for_vn.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "setup_for_vn.install.before_install"
after_install = "setup_for_vn.localize_vn.setup.install.run_setup"

# Uninstallation
# ------------

# before_uninstall = "setup_for_vn.uninstall.before_uninstall"
# after_uninstall = "setup_for_vn.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "setup_for_vn.utils.before_app_install"
# after_app_install = "setup_for_vn.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# Integation with other apps
# ...

fixtures = [
    {"dt": "Print Format", "filters": [["module", "=", "localize_vn"]]}
]

doc_events = {
    "Company": {
        "before_insert": "setup_for_vn.localize_vn.setup.company_setup.before_company_insert",
        "after_insert": "setup_for_vn.localize_vn.setup.company_setup.after_company_insert"
    }
}


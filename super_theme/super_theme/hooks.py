app_name = "super_theme"
app_title = "Super Theme"
app_publisher = "DCNet"
app_description = "Desk theming system with nation-inspired presets for ERPNext"
app_email = "info@dcnet.vn"
app_license = "MIT"

required_apps = ["frappe"]

app_include_css = ["/assets/super_theme/css/desktop_icon_theme.css"]
app_include_js = ["/assets/super_theme/js/theme_applicator.js"]

boot_session = "super_theme.super_theme.boot.boot_session"

after_install = "super_theme.super_theme.install.after_install"
after_migrate = "super_theme.super_theme.install.after_migrate"

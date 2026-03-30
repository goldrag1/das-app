"""Super Theme CSS generation engine — converts preset data to CSS file."""

import json
import math
import frappe


# Component → CSS selector mapping (data-driven, all in one place)
# NOTE: Selectors must be specific enough to override dcnet_theme.css which uses
# .body-sidebar .standard-sidebar-item with !important. We use equally specific
# selectors + !important where needed to win the cascade.
COMPONENT_SELECTORS = {
    "sidebar": {
        # Target only the LEFT sidebar (not .layout-side-section.right which is the form sidebar)
        "bg": (".layout-side-section:not(.right)", "background"),
        "text": (".body-sidebar .standard-sidebar-item .item-anchor", "color !important"),
        "active_bg": (".body-sidebar .standard-sidebar-item.selected", "background !important"),
        "active_text": (".body-sidebar .standard-sidebar-item.selected .item-anchor", "color !important"),
        "hover_bg": (".body-sidebar .standard-sidebar-item:hover", "background !important"),
        "border_radius": (".body-sidebar .standard-sidebar-item", "border-radius"),
        "width": (".layout-side-section:not(.right)", "width"),
        "font_size": (".body-sidebar .standard-sidebar-item", "font-size"),
        "item_padding": (".body-sidebar .standard-sidebar-item", "padding"),
        "shadow": (".layout-side-section:not(.right)", "box-shadow"),
    },
    "navbar": {
        "bg": ("header.navbar", "background"),
        "text": ("header.navbar .navbar-nav .nav-link", "color"),
        "height": ("header.navbar", "height"),
        "shadow": ("header.navbar", "box-shadow"),
        "border_bottom": ("header.navbar", "border-bottom"),
        "font_weight": ("header.navbar .navbar-nav .nav-link", "font-weight"),
    },
    "buttons_primary": {
        "bg": (".btn-primary, .btn-primary-dark", "background-color"),
        "text": (".btn-primary, .btn-primary-dark", "color"),
        "border_radius": (".btn-primary, .btn-primary-dark", "border-radius"),
        "shadow": (".btn-primary, .btn-primary-dark", "box-shadow"),
        "hover_bg": (".btn-primary:hover, .btn-primary-dark:hover", "background-color"),
        "padding": (".btn-primary, .btn-primary-dark", "padding"),
        "font_weight": (".btn-primary, .btn-primary-dark", "font-weight"),
    },
    "buttons_default": {
        "bg": (".btn-default", "background-color"),
        "text": (".btn-default", "color"),
        "border_color": (".btn-default", "border-color"),
        "border_radius": (".btn-default", "border-radius"),
        "shadow": (".btn-default", "box-shadow"),
        "hover_bg": (".btn-default:hover", "background-color"),
    },
    "cards": {
        "bg": (".widget-box, .frappe-card", "background"),
        "border_radius": (".widget-box, .frappe-card", "border-radius"),
        "shadow": (".widget-box, .frappe-card, .widget[class*='-widget-box']", "box-shadow !important"),
        "border_color": (".widget-box, .frappe-card", "border-color !important"),
        "padding": (".widget-box, .frappe-card", "padding"),
        "hover_shadow": (".widget-box:hover, .frappe-card:hover", "box-shadow !important"),
    },
    "inputs": {
        "bg": (".form-control, .frappe-control input, .frappe-control select", "background-color"),
        "border_color": (".form-control, .frappe-control input, .frappe-control select", "border-color"),
        "border_radius": (".form-control, .frappe-control input, .frappe-control select", "border-radius"),
        "height": (".form-control, .frappe-control input, .frappe-control select", "height"),
        "focus_border": (".form-control:focus, .frappe-control input:focus", "border-color"),
        "focus_shadow": (".form-control:focus, .frappe-control input:focus", "box-shadow"),
        "padding": (".form-control, .frappe-control input, .frappe-control select", "padding"),
    },
    "page_head": {
        "bg": (".page-head", "background"),
        "height": (".page-head", "height"),
        "border_bottom": (".page-head", "border-bottom"),
        "title_font_size": (".page-head .page-title .title-text", "font-size"),
        "title_font_weight": (".page-head .page-title .title-text", "font-weight"),
    },
    "lists": {
        "row_hover_bg": (".list-row:hover", "background"),
        "row_border": (".list-row", "border-bottom-color"),
        "row_padding": (".list-row .list-row-container", "padding"),
        "header_bg": (".list-row-head", "background"),
        "header_font_weight": (".list-row-head .list-header-subject", "font-weight"),
    },
    "modals": {
        "bg": (".modal-content", "background"),
        "border_radius": (".modal-content", "border-radius"),
        "shadow": (".modal-content", "box-shadow"),
        "overlay_color": (".modal-backdrop", "background-color"),
        "header_bg": (".modal-header", "background"),
    },
}

# Quick-edit field → CSS variable mapping
QUICK_EDIT_VARS = {
    "primary_color": "--st-primary",
    "accent_color": "--st-accent",
    "secondary_color": "--st-secondary",
    "dark_color": "--st-dark",
    "light_bg_color": "--st-light-bg",
    "text_color": "--st-text",
    "muted_text_color": "--st-muted-text",
    "link_color": "--st-link",
    "border_color": "--st-border",
    "highlight_color": "--st-highlight",
    "font_family": "--st-font-family",
    "heading_font_family": "--st-heading-font",
    "font_size_base": "--st-font-size-base",
    "heading_weight": "--st-heading-weight",
    "line_height": "--st-line-height",
    "border_radius": "--st-border-radius",
    "card_shadow": "--st-card-shadow",
    "spacing_unit": "--st-spacing",
}

# Scoped transition selectors — only animate during active theme switch
# Each is prefixed with .theme-transitioning so transitions only fire
# when theme_applicator.js adds that class to <body>
TRANSITION_SELECTORS = [
    "header.navbar",
    ".layout-side-section",
    ".standard-sidebar-item",
    ".btn-primary",
    ".btn-default",
    ".widget-box",
    ".frappe-card",
    ".form-control",
    ".page-head",
    ".modal-content",
]


def generate_theme_css(preset_doc, settings_doc):
    """Generate complete CSS string from preset + settings.

    Args:
        preset_doc: Super Theme Preset document
        settings_doc: Super Theme Settings document

    Returns:
        str: Complete CSS string

    Raises:
        frappe.ValidationError: If component_styles JSON is malformed
    """
    from datetime import datetime

    lines = []
    lines.append(f"/* === Super Theme: {preset_doc.preset_name} === */")
    lines.append(f"/* Generated: {datetime.now().isoformat()} — DO NOT EDIT */")
    lines.append("")

    # 1. Google Font import
    google_font_url = getattr(preset_doc, "google_font_url", None)
    if google_font_url:
        lines.append(f'@import url("{google_font_url}");')
        lines.append("")

    # 2. CSS variables from quick-edit fields
    lines.append(":root {")
    for field_name, css_var in QUICK_EDIT_VARS.items():
        value = getattr(preset_doc, field_name, None)
        if value and str(value).strip():
            # Wrap font families in quotes if they contain spaces
            if "font" in css_var and "," not in str(value) and " " in str(value):
                value = f"'{value}'"
            lines.append(f"  {css_var}: {value};")

    # Bridge: override Frappe's built-in CSS variables with our values
    # This ensures dcnet_theme.css and Frappe's own styles pick up our colors
    bridges = {
        "--primary": getattr(preset_doc, "primary_color", None),
        "--brand-color": getattr(preset_doc, "primary_color", None),
        "--sidebar-active-color": None,  # set from component_styles below
        "--sidebar-active-text": None,
        "--highlight-color": getattr(preset_doc, "highlight_color", None),
        "--text-color": getattr(preset_doc, "text_color", None),
        "--text-muted": getattr(preset_doc, "muted_text_color", None),
        "--border-color": getattr(preset_doc, "border_color", None),
        "--bg-color": getattr(preset_doc, "light_bg_color", None),
        "--control-bg": "#ffffff",
    }

    # Extract sidebar active color from component_styles for bridge
    component_styles = _parse_component_json(preset_doc, "component_styles")
    if component_styles:
        sidebar = component_styles.get("sidebar", {})
        if sidebar.get("active_bg"):
            bridges["--sidebar-active-color"] = sidebar["active_bg"]
        if sidebar.get("active_text"):
            bridges["--sidebar-active-text"] = sidebar["active_text"]

    for var_name, value in bridges.items():
        if value and str(value).strip():
            lines.append(f"  {var_name}: {value};")

    # Desktop icon recolor filter — computed from primary_color
    primary = getattr(preset_doc, "primary_color", None)
    if primary:
        icon_filter = _hex_to_css_filter(primary)
        if icon_filter:
            lines.append(f"  --st-icon-filter: {icon_filter};")

    lines.append("}")
    lines.append("")

    # 3. Component CSS from JSON (reuse already-parsed component_styles)
    if component_styles:
        lines.extend(_generate_component_css(component_styles))

    # 4. Dark mode variant (if enabled)
    is_dark = getattr(settings_doc, "dark_mode", 0)
    if is_dark:
        dark_styles = _parse_component_json(preset_doc, "dark_component_styles")
        if dark_styles:
            lines.append("")
            lines.append("/* === Dark Mode === */")
            lines.extend(_generate_component_css(dark_styles))

        # Dark mode: override control-bg to a dark surface color
        # so inputs remain visible against dark backgrounds
        lines.append("")
        lines.append("/* Dark mode input controls */" )
        lines.append("[data-theme='dark'] { --control-bg: #1f2937; }")
        lines.append("html.dark { --control-bg: #1f2937; }")
        lines.append("@media (prefers-color-scheme: dark) {")
        lines.append("  :root { --control-bg: #1f2937; }")
        lines.append("}")

    # 5. Hardening: fix right sidebar + input visibility + solid sidebar items
    lines.append("")
    lines.append("/* Fix right form sidebar — must not inherit left sidebar colors */")
    lines.append(".layout-side-section.right { background: var(--fg-color, #fff) !important; }")
    lines.append(".layout-side-section.right .form-sidebar { color: var(--text-color, #333); }")
    lines.append("")
    lines.append("/* Ensure ALL input controls have visible borders and white background */")
    lines.append("/* Exclude checkboxes — they have their own styling */")
    lines.append(".frappe-control:not([data-fieldtype='Check']) .control-input input:not([type='checkbox']),")
    lines.append(".frappe-control .control-input select,")
    lines.append(".frappe-control .control-input textarea,")
    lines.append(".frappe-control .control-input .link-field .input-with-feedback,")
    lines.append(".frappe-control .control-input .ql-editor,")
    lines.append(".frappe-control .like-disabled-input {")
    lines.append("  background-color: var(--control-bg, #ffffff) !important;")
    lines.append("  border: 1px solid var(--border-color, #e5e7eb) !important;")
    lines.append("  border-radius: var(--st-border-radius, 6px);")
    lines.append("}")
    lines.append(".frappe-control:not([data-fieldtype='Check']) .control-input input:not([type='checkbox']):focus,")
    lines.append(".frappe-control .control-input select:focus,")
    lines.append(".frappe-control .control-input textarea:focus {")
    lines.append("  border-color: var(--st-accent, #3b82f6) !important;")
    lines.append("  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);")
    lines.append("}")
    lines.append("")
    lines.append("/* Checkbox — keep standard size, prevent height stretch */")
    lines.append(".frappe-control[data-fieldtype='Check'] .control-input .checkbox label {")
    lines.append("  display: flex; align-items: center; gap: 8px; cursor: pointer;")
    lines.append("}")
    lines.append(".frappe-control[data-fieldtype='Check'] .control-input .checkbox .input-area {")
    lines.append("  flex-shrink: 0; display: inline-flex; align-items: center;")
    lines.append("}")
    lines.append("input[type='checkbox'] {")
    lines.append("  width: 16px !important; height: 16px !important;")
    lines.append("  min-width: 16px !important; min-height: 16px !important;")
    lines.append("  max-width: 16px !important; max-height: 16px !important;")
    lines.append("  border-radius: 3px !important;")
    lines.append("  flex-shrink: 0;")
    lines.append("  appearance: auto;")
    lines.append("}")
    lines.append("/* Table row checkboxes */")
    lines.append(".row-check, .list-row-checkbox {")
    lines.append("  width: 16px !important; height: 16px !important;")
    lines.append("  min-width: 16px !important; min-height: 16px !important;")
    lines.append("}")
    lines.append("")
    lines.append("/* Sidebar items — compact spacing */")
    lines.append(".body-sidebar .standard-sidebar-item {")
    lines.append("  padding: 6px 12px !important;")
    lines.append("  margin-bottom: 1px !important;")
    lines.append("  font-size: 13px !important;")
    lines.append("  border-radius: 6px !important;")
    lines.append("}")
    lines.append("")
    lines.append("/* Solid sidebar items — icon color matches text, selected is bold */")
    lines.append(".body-sidebar .standard-sidebar-item .sidebar-item-icon { color: inherit !important; }")
    lines.append(".body-sidebar .standard-sidebar-item.selected .sidebar-item-icon { color: inherit !important; }")
    lines.append(".body-sidebar .standard-sidebar-item.selected { font-weight: 500; }")
    lines.append(".body-sidebar .standard-sidebar-item .item-anchor { display: flex; align-items: center; gap: 8px; width: 100%; }")
    lines.append("")

    # 6. Scoped transitions — only animate during active theme switching
    # The .theme-transitioning class is added/removed by theme_applicator.js
    lines.append("")
    lines.append("/* Scoped transitions — only during active theme switch */")
    scoped = ", ".join(f".theme-transitioning {s}" for s in TRANSITION_SELECTORS)
    lines.append(f"{scoped} {{")
    lines.append("  transition: background-color 0.3s ease, color 0.3s ease,")
    lines.append("    border-color 0.3s ease, box-shadow 0.3s ease;")
    lines.append("}")
    lines.append("")

    # 6. Preset custom CSS
    if preset_doc.custom_css:
        lines.append("/* Preset custom CSS */")
        lines.append(preset_doc.custom_css)
        lines.append("")

    # 7. Site-level custom CSS override
    if settings_doc.custom_css_override:
        lines.append("/* Site override CSS */")
        lines.append(settings_doc.custom_css_override)
        lines.append("")

    return "\n".join(lines)


def generate_and_write_css(settings_doc):
    """Generate CSS and write to sites/{site}/public/files/super_theme.css.

    Args:
        settings_doc: Super Theme Settings document

    Raises:
        frappe.ValidationError: If preset not found or JSON malformed
        IOError: If file write fails
    """
    if not settings_doc.active_preset:
        return

    preset_doc = frappe.get_doc("Super Theme Preset", settings_doc.active_preset)
    css_content = generate_theme_css(preset_doc, settings_doc)

    # Write to sites/{site}/public/files/
    site_path = frappe.get_site_path("public", "files")
    file_path = f"{site_path}/super_theme.css"

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(css_content)
        frappe.logger("super_theme").info(
            f"Theme CSS generated: preset={preset_doc.preset_name}, "
            f"dark_mode={settings_doc.dark_mode}, user={frappe.session.user}"
        )
    except (IOError, PermissionError) as e:
        frappe.throw(f"Cannot write theme CSS file: {e}")


def _parse_component_json(preset_doc, field_name):
    """Parse and validate component styles JSON field.

    Returns:
        dict or None
    """
    raw = getattr(preset_doc, field_name, None)
    if not raw:
        return None

    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(data, dict):
            frappe.throw(f"Invalid {field_name}: expected JSON object, got {type(data).__name__}")
        return data
    except json.JSONDecodeError as e:
        frappe.throw(f"Invalid {field_name} JSON: {e}")


def _generate_component_css(component_styles):
    """Generate CSS rules from component styles dict.

    Returns:
        list of CSS lines
    """
    lines = []
    # Group by selector to avoid duplicate rules
    selector_props = {}

    for component_name, props in component_styles.items():
        mapping = COMPONENT_SELECTORS.get(component_name)
        if not mapping:
            continue

        for prop_key, value in props.items():
            if not value or not str(value).strip():  # skip empty/None/whitespace values
                continue
            selector_info = mapping.get(prop_key)
            if not selector_info:
                continue

            selector, css_prop = selector_info
            if selector not in selector_props:
                selector_props[selector] = []
            selector_props[selector].append((css_prop, value))

    # Output grouped CSS
    for selector, props in selector_props.items():
        lines.append(f"{selector} {{")
        for css_prop, value in props:
            lines.append(f"  {css_prop}: {value};")
        lines.append("}")

    return lines


def _hex_to_css_filter(hex_color):
    """Convert a hex color to a CSS filter string that uniformly recolors any icon.

    The approach: grayscale → sepia (brown tint) → hue-rotate to target → saturate.
    This works regardless of the source icon color because grayscale removes all
    original hue information first.

    Returns:
        str: CSS filter value, or None if color is invalid
    """
    hex_color = hex_color.strip().lstrip("#")
    if len(hex_color) != 6:
        return None

    try:
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
    except ValueError:
        return None

    # Convert RGB to HSL
    r_norm, g_norm, b_norm = r / 255.0, g / 255.0, b / 255.0
    c_max = max(r_norm, g_norm, b_norm)
    c_min = min(r_norm, g_norm, b_norm)
    delta = c_max - c_min

    # Hue
    if delta == 0:
        hue = 0
    elif c_max == r_norm:
        hue = 60 * (((g_norm - b_norm) / delta) % 6)
    elif c_max == g_norm:
        hue = 60 * (((b_norm - r_norm) / delta) + 2)
    else:
        hue = 60 * (((r_norm - g_norm) / delta) + 4)

    # Lightness and saturation
    lightness = (c_max + c_min) / 2
    if delta == 0:
        saturation = 0
    else:
        saturation = delta / (1 - abs(2 * lightness - 1))

    # Sepia base hue is ~38°, rotate to target
    hue_rotate = hue - 38

    # Saturate to match target vibrancy (sepia starts at ~30% saturation)
    saturate_pct = int(max(100, saturation * 500))

    # Brightness adjustment based on target lightness
    # Grayscale + sepia produces ~50% lightness, adjust to target
    brightness = max(0.4, min(2.0, lightness * 2.2 + 0.1))

    return (
        f"grayscale(100%) sepia(100%) "
        f"hue-rotate({int(hue_rotate)}deg) "
        f"saturate({saturate_pct}%) "
        f"brightness({brightness:.2f})"
    )

    return lines

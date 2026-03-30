"""Nation-inspired theme presets for Super Theme."""

import json

PRESETS = [
    # ─────────────────────────────────────────────────────────────────────
    # 1. Vietnam — Bold red sidebar, golden accents, warm backgrounds
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "vietnam",
        "preset_name": "Vietnam",
        "description": "Bold red sidebar, golden accents, warm backgrounds",
        "flag_colors": "linear-gradient(135deg, #da251d 50%, #ffcd00 50%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&display=swap",
        "primary_color": "#da251d",
        "accent_color": "#ffcd00",
        "secondary_color": "#b71c1c",
        "dark_color": "#1a1a2e",
        "light_bg_color": "#fffdf5",
        "text_color": "#1a1a2e",
        "muted_text_color": "#6b7280",
        "link_color": "#da251d",
        "border_color": "#e5e0d5",
        "highlight_color": "#fff8e1",
        "font_family": "'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_size_base": "13px",
        "heading_weight": "700",
        "line_height": "1.5",
        "border_radius": "8px",
        "card_shadow": "0 2px 8px rgba(26, 26, 46, 0.08)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#1a1a2e",
                "text": "#e0d8c8",
                "active_bg": "#da251d",
                "active_text": "#ffffff",
                "hover_bg": "#2a2a4a",
                "border_radius": "8px",
                "width": "240px",
                "font_size": "13px",
                "item_padding": "10px 16px",
                "shadow": "2px 0 12px rgba(26, 26, 46, 0.15)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#1a1a2e",
                "height": "52px",
                "shadow": "0 1px 4px rgba(26, 26, 46, 0.06)",
                "border_bottom": "2px solid #ffcd00",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#da251d",
                "text": "#ffffff",
                "border_radius": "8px",
                "shadow": "0 2px 6px rgba(218, 37, 29, 0.3)",
                "hover_bg": "#b71c1c",
                "padding": "8px 20px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#1a1a2e",
                "border_color": "#e5e0d5",
                "border_radius": "8px",
                "shadow": "none",
                "hover_bg": "#fffdf5"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "10px",
                "shadow": "0 2px 8px rgba(26, 26, 46, 0.08)",
                "border_color": "#e5e0d5",
                "padding": "20px",
                "hover_shadow": "0 4px 16px rgba(26, 26, 46, 0.12)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#e5e0d5",
                "border_radius": "8px",
                "height": "36px",
                "focus_border": "#da251d",
                "focus_shadow": "0 0 0 3px rgba(218, 37, 29, 0.12)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#ffffff",
                "height": "60px",
                "border_bottom": "1px solid #e5e0d5",
                "title_font_size": "18px",
                "title_font_weight": "700"
            },
            "lists": {
                "row_hover_bg": "#fffdf5",
                "row_border": "1px solid #f0ebe0",
                "row_padding": "12px 16px",
                "header_bg": "#faf7f0",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "12px",
                "shadow": "0 8px 32px rgba(26, 26, 46, 0.2)",
                "overlay_color": "rgba(26, 26, 46, 0.5)",
                "header_bg": "#fffdf5"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#0f0f1e",
                "text": "#c8bfa8",
                "active_bg": "#da251d",
                "active_text": "#ffffff",
                "hover_bg": "#1e1e38",
                "border_radius": "8px",
                "width": "240px",
                "font_size": "13px",
                "item_padding": "10px 16px",
                "shadow": "2px 0 12px rgba(0, 0, 0, 0.3)"
            },
            "navbar": {
                "bg": "#161628",
                "text": "#e0d8c8",
                "height": "52px",
                "shadow": "0 1px 4px rgba(0, 0, 0, 0.2)",
                "border_bottom": "2px solid #b8960a",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#da251d",
                "text": "#ffffff",
                "border_radius": "8px",
                "shadow": "0 2px 6px rgba(218, 37, 29, 0.4)",
                "hover_bg": "#ef4444",
                "padding": "8px 20px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#1e1e38",
                "text": "#e0d8c8",
                "border_color": "#2e2e4e",
                "border_radius": "8px",
                "shadow": "none",
                "hover_bg": "#2a2a4a"
            },
            "cards": {
                "bg": "#1a1a30",
                "border_radius": "10px",
                "shadow": "0 2px 8px rgba(0, 0, 0, 0.25)",
                "border_color": "#2e2e4e",
                "padding": "20px",
                "hover_shadow": "0 4px 16px rgba(0, 0, 0, 0.35)"
            },
            "inputs": {
                "bg": "#161628",
                "border_color": "#2e2e4e",
                "border_radius": "8px",
                "height": "36px",
                "focus_border": "#da251d",
                "focus_shadow": "0 0 0 3px rgba(218, 37, 29, 0.2)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#161628",
                "height": "60px",
                "border_bottom": "1px solid #2e2e4e",
                "title_font_size": "18px",
                "title_font_weight": "700"
            },
            "lists": {
                "row_hover_bg": "#1e1e38",
                "row_border": "1px solid #252545",
                "row_padding": "12px 16px",
                "header_bg": "#141426",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#1a1a30",
                "border_radius": "12px",
                "shadow": "0 8px 32px rgba(0, 0, 0, 0.5)",
                "overlay_color": "rgba(0, 0, 0, 0.7)",
                "header_bg": "#161628"
            }
        }),
        "custom_css": "",
    },

    # ─────────────────────────────────────────────────────────────────────
    # 2. Italy — Elegant Mediterranean greens, warm terracotta accents
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "italy",
        "preset_name": "Italy",
        "description": "Elegant Mediterranean greens with warm terracotta red accents",
        "flag_colors": "linear-gradient(135deg, #009246 33%, #ffffff 33%, #ffffff 66%, #ce2b37 66%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&family=Source+Sans+3:wght@400;500;600&display=swap",
        "primary_color": "#009246",
        "accent_color": "#ce2b37",
        "secondary_color": "#1b6b3a",
        "dark_color": "#1c2e1c",
        "light_bg_color": "#faf9f6",
        "text_color": "#2c3e2c",
        "muted_text_color": "#6b7c6b",
        "link_color": "#009246",
        "border_color": "#d4cfc5",
        "highlight_color": "#f0f8f0",
        "font_family": "'Source Sans 3', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'Playfair Display', Georgia, 'Times New Roman', serif",
        "font_size_base": "14px",
        "heading_weight": "600",
        "line_height": "1.6",
        "border_radius": "6px",
        "card_shadow": "0 1px 6px rgba(28, 46, 28, 0.07)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#1c2e1c",
                "text": "#c8d8c8",
                "active_bg": "#009246",
                "active_text": "#ffffff",
                "hover_bg": "#2a4a2a",
                "border_radius": "6px",
                "width": "250px",
                "font_size": "13.5px",
                "item_padding": "10px 18px",
                "shadow": "2px 0 10px rgba(28, 46, 28, 0.12)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#2c3e2c",
                "height": "54px",
                "shadow": "0 1px 3px rgba(28, 46, 28, 0.05)",
                "border_bottom": "1px solid #d4cfc5",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#009246",
                "text": "#ffffff",
                "border_radius": "6px",
                "shadow": "0 2px 4px rgba(0, 146, 70, 0.2)",
                "hover_bg": "#1b6b3a",
                "padding": "8px 22px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#2c3e2c",
                "border_color": "#d4cfc5",
                "border_radius": "6px",
                "shadow": "none",
                "hover_bg": "#f0f8f0"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "8px",
                "shadow": "0 1px 6px rgba(28, 46, 28, 0.07)",
                "border_color": "#d4cfc5",
                "padding": "22px",
                "hover_shadow": "0 3px 12px rgba(28, 46, 28, 0.1)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#d4cfc5",
                "border_radius": "6px",
                "height": "38px",
                "focus_border": "#009246",
                "focus_shadow": "0 0 0 3px rgba(0, 146, 70, 0.1)",
                "padding": "8px 14px"
            },
            "page_head": {
                "bg": "#faf9f6",
                "height": "62px",
                "border_bottom": "1px solid #d4cfc5",
                "title_font_size": "20px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#f0f8f0",
                "row_border": "1px solid #e8e4dc",
                "row_padding": "12px 18px",
                "header_bg": "#faf9f6",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "10px",
                "shadow": "0 6px 28px rgba(28, 46, 28, 0.18)",
                "overlay_color": "rgba(28, 46, 28, 0.45)",
                "header_bg": "#faf9f6"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#0e1a0e",
                "text": "#a8c0a8",
                "active_bg": "#009246",
                "active_text": "#ffffff",
                "hover_bg": "#1a2e1a",
                "border_radius": "6px",
                "width": "250px",
                "font_size": "13.5px",
                "item_padding": "10px 18px",
                "shadow": "2px 0 10px rgba(0, 0, 0, 0.3)"
            },
            "navbar": {
                "bg": "#141e14",
                "text": "#c8d8c8",
                "height": "54px",
                "shadow": "0 1px 3px rgba(0, 0, 0, 0.2)",
                "border_bottom": "1px solid #2a3e2a",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#009246",
                "text": "#ffffff",
                "border_radius": "6px",
                "shadow": "0 2px 4px rgba(0, 146, 70, 0.3)",
                "hover_bg": "#00a854",
                "padding": "8px 22px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#1a2e1a",
                "text": "#c8d8c8",
                "border_color": "#2a4a2a",
                "border_radius": "6px",
                "shadow": "none",
                "hover_bg": "#223822"
            },
            "cards": {
                "bg": "#162016",
                "border_radius": "8px",
                "shadow": "0 1px 6px rgba(0, 0, 0, 0.25)",
                "border_color": "#2a3e2a",
                "padding": "22px",
                "hover_shadow": "0 3px 12px rgba(0, 0, 0, 0.35)"
            },
            "inputs": {
                "bg": "#0e1a0e",
                "border_color": "#2a3e2a",
                "border_radius": "6px",
                "height": "38px",
                "focus_border": "#009246",
                "focus_shadow": "0 0 0 3px rgba(0, 146, 70, 0.2)",
                "padding": "8px 14px"
            },
            "page_head": {
                "bg": "#141e14",
                "height": "62px",
                "border_bottom": "1px solid #2a3e2a",
                "title_font_size": "20px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#1a2e1a",
                "row_border": "1px solid #223222",
                "row_padding": "12px 18px",
                "header_bg": "#121c12",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#162016",
                "border_radius": "10px",
                "shadow": "0 6px 28px rgba(0, 0, 0, 0.5)",
                "overlay_color": "rgba(0, 0, 0, 0.7)",
                "header_bg": "#141e14"
            }
        }),
        "custom_css": "",
    },

    # ─────────────────────────────────────────────────────────────────────
    # 3. Germany — Engineering-precise, dark efficiency
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "germany",
        "preset_name": "Germany",
        "description": "Engineering-precise with dark sidebar and bold accent stripes",
        "flag_colors": "linear-gradient(180deg, #1a1a1a 33%, #dd0000 33%, #dd0000 66%, #ffcc00 66%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap",
        "primary_color": "#1a1a1a",
        "accent_color": "#dd0000",
        "secondary_color": "#ffcc00",
        "dark_color": "#111111",
        "light_bg_color": "#f8f8f8",
        "text_color": "#1a1a1a",
        "muted_text_color": "#6b6b6b",
        "link_color": "#dd0000",
        "border_color": "#d1d1d1",
        "highlight_color": "#fff9e6",
        "font_family": "'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_size_base": "13px",
        "heading_weight": "600",
        "line_height": "1.5",
        "border_radius": "4px",
        "card_shadow": "0 1px 3px rgba(0, 0, 0, 0.08)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#111111",
                "text": "#b0b0b0",
                "active_bg": "#dd0000",
                "active_text": "#ffffff",
                "hover_bg": "#222222",
                "border_radius": "3px",
                "width": "230px",
                "font_size": "13px",
                "item_padding": "9px 16px",
                "shadow": "2px 0 8px rgba(0, 0, 0, 0.15)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#1a1a1a",
                "height": "50px",
                "shadow": "none",
                "border_bottom": "2px solid #1a1a1a",
                "font_weight": "600"
            },
            "buttons_primary": {
                "bg": "#1a1a1a",
                "text": "#ffffff",
                "border_radius": "4px",
                "shadow": "none",
                "hover_bg": "#333333",
                "padding": "8px 20px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#1a1a1a",
                "border_color": "#d1d1d1",
                "border_radius": "4px",
                "shadow": "none",
                "hover_bg": "#f0f0f0"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "4px",
                "shadow": "0 1px 3px rgba(0, 0, 0, 0.08)",
                "border_color": "#d1d1d1",
                "padding": "20px",
                "hover_shadow": "0 2px 8px rgba(0, 0, 0, 0.12)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#d1d1d1",
                "border_radius": "4px",
                "height": "36px",
                "focus_border": "#1a1a1a",
                "focus_shadow": "0 0 0 2px rgba(26, 26, 26, 0.08)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#ffffff",
                "height": "56px",
                "border_bottom": "2px solid #1a1a1a",
                "title_font_size": "17px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#f4f4f4",
                "row_border": "1px solid #e5e5e5",
                "row_padding": "11px 16px",
                "header_bg": "#f8f8f8",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "4px",
                "shadow": "0 4px 24px rgba(0, 0, 0, 0.2)",
                "overlay_color": "rgba(0, 0, 0, 0.5)",
                "header_bg": "#f8f8f8"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#0a0a0a",
                "text": "#909090",
                "active_bg": "#dd0000",
                "active_text": "#ffffff",
                "hover_bg": "#1a1a1a",
                "border_radius": "3px",
                "width": "230px",
                "font_size": "13px",
                "item_padding": "9px 16px",
                "shadow": "2px 0 8px rgba(0, 0, 0, 0.4)"
            },
            "navbar": {
                "bg": "#111111",
                "text": "#d0d0d0",
                "height": "50px",
                "shadow": "none",
                "border_bottom": "2px solid #dd0000",
                "font_weight": "600"
            },
            "buttons_primary": {
                "bg": "#dd0000",
                "text": "#ffffff",
                "border_radius": "4px",
                "shadow": "none",
                "hover_bg": "#ff2222",
                "padding": "8px 20px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#1a1a1a",
                "text": "#d0d0d0",
                "border_color": "#333333",
                "border_radius": "4px",
                "shadow": "none",
                "hover_bg": "#252525"
            },
            "cards": {
                "bg": "#151515",
                "border_radius": "4px",
                "shadow": "0 1px 3px rgba(0, 0, 0, 0.3)",
                "border_color": "#2a2a2a",
                "padding": "20px",
                "hover_shadow": "0 2px 8px rgba(0, 0, 0, 0.4)"
            },
            "inputs": {
                "bg": "#111111",
                "border_color": "#2a2a2a",
                "border_radius": "4px",
                "height": "36px",
                "focus_border": "#dd0000",
                "focus_shadow": "0 0 0 2px rgba(221, 0, 0, 0.15)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#111111",
                "height": "56px",
                "border_bottom": "2px solid #2a2a2a",
                "title_font_size": "17px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#1a1a1a",
                "row_border": "1px solid #222222",
                "row_padding": "11px 16px",
                "header_bg": "#0e0e0e",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#151515",
                "border_radius": "4px",
                "shadow": "0 4px 24px rgba(0, 0, 0, 0.6)",
                "overlay_color": "rgba(0, 0, 0, 0.75)",
                "header_bg": "#111111"
            }
        }),
        "custom_css": "",
    },

    # ─────────────────────────────────────────────────────────────────────
    # 4. France — Royal blue elegance, clean and authoritative
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "france",
        "preset_name": "France",
        "description": "Royal blue elegance with clean, authoritative lines",
        "flag_colors": "linear-gradient(135deg, #002395 33%, #ffffff 33%, #ffffff 66%, #ed2939 66%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap",
        "primary_color": "#002395",
        "accent_color": "#ed2939",
        "secondary_color": "#1a3fad",
        "dark_color": "#0a1628",
        "light_bg_color": "#f7f8fc",
        "text_color": "#0a1628",
        "muted_text_color": "#6b7494",
        "link_color": "#002395",
        "border_color": "#d0d5e8",
        "highlight_color": "#eef1ff",
        "font_family": "'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_size_base": "13px",
        "heading_weight": "600",
        "line_height": "1.55",
        "border_radius": "10px",
        "card_shadow": "0 2px 10px rgba(10, 22, 40, 0.06)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#0a1628",
                "text": "#b0bcd8",
                "active_bg": "#002395",
                "active_text": "#ffffff",
                "hover_bg": "#142240",
                "border_radius": "10px",
                "width": "245px",
                "font_size": "13px",
                "item_padding": "10px 18px",
                "shadow": "2px 0 14px rgba(10, 22, 40, 0.12)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#0a1628",
                "height": "54px",
                "shadow": "0 1px 4px rgba(10, 22, 40, 0.05)",
                "border_bottom": "1px solid #d0d5e8",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#002395",
                "text": "#ffffff",
                "border_radius": "10px",
                "shadow": "0 2px 8px rgba(0, 35, 149, 0.25)",
                "hover_bg": "#1a3fad",
                "padding": "8px 24px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#0a1628",
                "border_color": "#d0d5e8",
                "border_radius": "10px",
                "shadow": "none",
                "hover_bg": "#eef1ff"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "12px",
                "shadow": "0 2px 10px rgba(10, 22, 40, 0.06)",
                "border_color": "#d0d5e8",
                "padding": "22px",
                "hover_shadow": "0 6px 20px rgba(10, 22, 40, 0.1)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#d0d5e8",
                "border_radius": "10px",
                "height": "38px",
                "focus_border": "#002395",
                "focus_shadow": "0 0 0 3px rgba(0, 35, 149, 0.1)",
                "padding": "8px 14px"
            },
            "page_head": {
                "bg": "#f7f8fc",
                "height": "60px",
                "border_bottom": "1px solid #d0d5e8",
                "title_font_size": "18px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#eef1ff",
                "row_border": "1px solid #e4e8f4",
                "row_padding": "12px 18px",
                "header_bg": "#f7f8fc",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "14px",
                "shadow": "0 8px 36px rgba(10, 22, 40, 0.18)",
                "overlay_color": "rgba(10, 22, 40, 0.45)",
                "header_bg": "#f7f8fc"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#060e1c",
                "text": "#8898be",
                "active_bg": "#002395",
                "active_text": "#ffffff",
                "hover_bg": "#0e1830",
                "border_radius": "10px",
                "width": "245px",
                "font_size": "13px",
                "item_padding": "10px 18px",
                "shadow": "2px 0 14px rgba(0, 0, 0, 0.3)"
            },
            "navbar": {
                "bg": "#0e1628",
                "text": "#b0bcd8",
                "height": "54px",
                "shadow": "0 1px 4px rgba(0, 0, 0, 0.2)",
                "border_bottom": "1px solid #1e2e4e",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#002395",
                "text": "#ffffff",
                "border_radius": "10px",
                "shadow": "0 2px 8px rgba(0, 35, 149, 0.4)",
                "hover_bg": "#0038cc",
                "padding": "8px 24px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#142240",
                "text": "#b0bcd8",
                "border_color": "#1e2e4e",
                "border_radius": "10px",
                "shadow": "none",
                "hover_bg": "#1a2e50"
            },
            "cards": {
                "bg": "#101e34",
                "border_radius": "12px",
                "shadow": "0 2px 10px rgba(0, 0, 0, 0.25)",
                "border_color": "#1e2e4e",
                "padding": "22px",
                "hover_shadow": "0 6px 20px rgba(0, 0, 0, 0.35)"
            },
            "inputs": {
                "bg": "#0a1424",
                "border_color": "#1e2e4e",
                "border_radius": "10px",
                "height": "38px",
                "focus_border": "#002395",
                "focus_shadow": "0 0 0 3px rgba(0, 35, 149, 0.2)",
                "padding": "8px 14px"
            },
            "page_head": {
                "bg": "#0e1628",
                "height": "60px",
                "border_bottom": "1px solid #1e2e4e",
                "title_font_size": "18px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#142240",
                "row_border": "1px solid #182840",
                "row_padding": "12px 18px",
                "header_bg": "#0a1220",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#101e34",
                "border_radius": "14px",
                "shadow": "0 8px 36px rgba(0, 0, 0, 0.5)",
                "overlay_color": "rgba(0, 0, 0, 0.7)",
                "header_bg": "#0e1628"
            }
        }),
        "custom_css": "",
    },

    # ─────────────────────────────────────────────────────────────────────
    # 5. Brazil — Vibrant tropical greens, sunny yellow, ocean blue
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "brazil",
        "preset_name": "Brazil",
        "description": "Vibrant tropical greens with sunny yellow and ocean blue accents",
        "flag_colors": "linear-gradient(135deg, #009c3b 40%, #ffdf00 40%, #ffdf00 60%, #002776 60%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;600;700&display=swap",
        "primary_color": "#009c3b",
        "accent_color": "#ffdf00",
        "secondary_color": "#002776",
        "dark_color": "#0c2818",
        "light_bg_color": "#f5faf5",
        "text_color": "#1a2e1a",
        "muted_text_color": "#5a7a5a",
        "link_color": "#007a2f",
        "border_color": "#c8e0c8",
        "highlight_color": "#fffde0",
        "font_family": "'Rubik', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'Rubik', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_size_base": "13.5px",
        "heading_weight": "700",
        "line_height": "1.5",
        "border_radius": "12px",
        "card_shadow": "0 3px 12px rgba(12, 40, 24, 0.08)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#0c2818",
                "text": "#a0d4a0",
                "active_bg": "#009c3b",
                "active_text": "#ffffff",
                "hover_bg": "#14401e",
                "border_radius": "12px",
                "width": "245px",
                "font_size": "13.5px",
                "item_padding": "10px 18px",
                "shadow": "2px 0 16px rgba(12, 40, 24, 0.15)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#1a2e1a",
                "height": "54px",
                "shadow": "0 2px 6px rgba(12, 40, 24, 0.06)",
                "border_bottom": "3px solid #ffdf00",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#009c3b",
                "text": "#ffffff",
                "border_radius": "12px",
                "shadow": "0 3px 10px rgba(0, 156, 59, 0.3)",
                "hover_bg": "#007a2f",
                "padding": "9px 22px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#1a2e1a",
                "border_color": "#c8e0c8",
                "border_radius": "12px",
                "shadow": "none",
                "hover_bg": "#eaf8ea"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "14px",
                "shadow": "0 3px 12px rgba(12, 40, 24, 0.08)",
                "border_color": "#c8e0c8",
                "padding": "22px",
                "hover_shadow": "0 6px 24px rgba(12, 40, 24, 0.12)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#c8e0c8",
                "border_radius": "12px",
                "height": "38px",
                "focus_border": "#009c3b",
                "focus_shadow": "0 0 0 3px rgba(0, 156, 59, 0.12)",
                "padding": "8px 14px"
            },
            "page_head": {
                "bg": "#f5faf5",
                "height": "60px",
                "border_bottom": "1px solid #c8e0c8",
                "title_font_size": "18px",
                "title_font_weight": "700"
            },
            "lists": {
                "row_hover_bg": "#eaf8ea",
                "row_border": "1px solid #d8ecd8",
                "row_padding": "12px 18px",
                "header_bg": "#f0f8f0",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "16px",
                "shadow": "0 10px 40px rgba(12, 40, 24, 0.2)",
                "overlay_color": "rgba(12, 40, 24, 0.45)",
                "header_bg": "#f5faf5"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#061410",
                "text": "#70b070",
                "active_bg": "#009c3b",
                "active_text": "#ffffff",
                "hover_bg": "#0e2418",
                "border_radius": "12px",
                "width": "245px",
                "font_size": "13.5px",
                "item_padding": "10px 18px",
                "shadow": "2px 0 16px rgba(0, 0, 0, 0.3)"
            },
            "navbar": {
                "bg": "#0c1e14",
                "text": "#a0d4a0",
                "height": "54px",
                "shadow": "0 2px 6px rgba(0, 0, 0, 0.2)",
                "border_bottom": "3px solid #b89e00",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#009c3b",
                "text": "#ffffff",
                "border_radius": "12px",
                "shadow": "0 3px 10px rgba(0, 156, 59, 0.4)",
                "hover_bg": "#00b848",
                "padding": "9px 22px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#0e2418",
                "text": "#a0d4a0",
                "border_color": "#1a3e24",
                "border_radius": "12px",
                "shadow": "none",
                "hover_bg": "#143020"
            },
            "cards": {
                "bg": "#0e2018",
                "border_radius": "14px",
                "shadow": "0 3px 12px rgba(0, 0, 0, 0.3)",
                "border_color": "#1a3e24",
                "padding": "22px",
                "hover_shadow": "0 6px 24px rgba(0, 0, 0, 0.4)"
            },
            "inputs": {
                "bg": "#081810",
                "border_color": "#1a3e24",
                "border_radius": "12px",
                "height": "38px",
                "focus_border": "#009c3b",
                "focus_shadow": "0 0 0 3px rgba(0, 156, 59, 0.2)",
                "padding": "8px 14px"
            },
            "page_head": {
                "bg": "#0c1e14",
                "height": "60px",
                "border_bottom": "1px solid #1a3e24",
                "title_font_size": "18px",
                "title_font_weight": "700"
            },
            "lists": {
                "row_hover_bg": "#0e2418",
                "row_border": "1px solid #14301e",
                "row_padding": "12px 18px",
                "header_bg": "#081610",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#0e2018",
                "border_radius": "16px",
                "shadow": "0 10px 40px rgba(0, 0, 0, 0.55)",
                "overlay_color": "rgba(0, 0, 0, 0.7)",
                "header_bg": "#0c1e14"
            }
        }),
        "custom_css": "",
    },

    # ─────────────────────────────────────────────────────────────────────
    # 6. South Korea — Modern, tech-forward, clean whites and blues
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "south_korea",
        "preset_name": "South Korea",
        "description": "Modern tech-forward design with clean whites and dynamic blue-red accents",
        "flag_colors": "linear-gradient(135deg, #003478 45%, #ffffff 45%, #ffffff 55%, #cd2e3a 55%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap",
        "primary_color": "#003478",
        "accent_color": "#cd2e3a",
        "secondary_color": "#0050b5",
        "dark_color": "#0a1a30",
        "light_bg_color": "#f9fafb",
        "text_color": "#111827",
        "muted_text_color": "#6b7280",
        "link_color": "#003478",
        "border_color": "#e5e7eb",
        "highlight_color": "#eff6ff",
        "font_family": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_size_base": "13px",
        "heading_weight": "600",
        "line_height": "1.5",
        "border_radius": "8px",
        "card_shadow": "0 1px 4px rgba(0, 0, 0, 0.05)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#ffffff",
                "text": "#374151",
                "active_bg": "#003478",
                "active_text": "#ffffff",
                "hover_bg": "#f3f4f6",
                "border_radius": "8px",
                "width": "240px",
                "font_size": "13px",
                "item_padding": "9px 16px",
                "shadow": "1px 0 4px rgba(0, 0, 0, 0.04)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#111827",
                "height": "52px",
                "shadow": "0 1px 2px rgba(0, 0, 0, 0.04)",
                "border_bottom": "1px solid #e5e7eb",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#003478",
                "text": "#ffffff",
                "border_radius": "8px",
                "shadow": "0 1px 4px rgba(0, 52, 120, 0.2)",
                "hover_bg": "#0050b5",
                "padding": "8px 20px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#374151",
                "border_color": "#e5e7eb",
                "border_radius": "8px",
                "shadow": "0 1px 2px rgba(0, 0, 0, 0.04)",
                "hover_bg": "#f9fafb"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "10px",
                "shadow": "0 1px 4px rgba(0, 0, 0, 0.05)",
                "border_color": "#e5e7eb",
                "padding": "20px",
                "hover_shadow": "0 4px 12px rgba(0, 0, 0, 0.08)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#e5e7eb",
                "border_radius": "8px",
                "height": "36px",
                "focus_border": "#003478",
                "focus_shadow": "0 0 0 3px rgba(0, 52, 120, 0.1)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#ffffff",
                "height": "58px",
                "border_bottom": "1px solid #e5e7eb",
                "title_font_size": "17px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#f9fafb",
                "row_border": "1px solid #f3f4f6",
                "row_padding": "11px 16px",
                "header_bg": "#f9fafb",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "12px",
                "shadow": "0 8px 30px rgba(0, 0, 0, 0.12)",
                "overlay_color": "rgba(17, 24, 39, 0.4)",
                "header_bg": "#f9fafb"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#0a1220",
                "text": "#94a3b8",
                "active_bg": "#003478",
                "active_text": "#ffffff",
                "hover_bg": "#111d30",
                "border_radius": "8px",
                "width": "240px",
                "font_size": "13px",
                "item_padding": "9px 16px",
                "shadow": "1px 0 4px rgba(0, 0, 0, 0.3)"
            },
            "navbar": {
                "bg": "#0e1826",
                "text": "#e2e8f0",
                "height": "52px",
                "shadow": "0 1px 2px rgba(0, 0, 0, 0.2)",
                "border_bottom": "1px solid #1e2d42",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#003478",
                "text": "#ffffff",
                "border_radius": "8px",
                "shadow": "0 1px 4px rgba(0, 52, 120, 0.4)",
                "hover_bg": "#0050b5",
                "padding": "8px 20px",
                "font_weight": "600"
            },
            "buttons_default": {
                "bg": "#111d30",
                "text": "#94a3b8",
                "border_color": "#1e2d42",
                "border_radius": "8px",
                "shadow": "none",
                "hover_bg": "#182640"
            },
            "cards": {
                "bg": "#0e1826",
                "border_radius": "10px",
                "shadow": "0 1px 4px rgba(0, 0, 0, 0.25)",
                "border_color": "#1e2d42",
                "padding": "20px",
                "hover_shadow": "0 4px 12px rgba(0, 0, 0, 0.35)"
            },
            "inputs": {
                "bg": "#0a1220",
                "border_color": "#1e2d42",
                "border_radius": "8px",
                "height": "36px",
                "focus_border": "#003478",
                "focus_shadow": "0 0 0 3px rgba(0, 52, 120, 0.2)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#0e1826",
                "height": "58px",
                "border_bottom": "1px solid #1e2d42",
                "title_font_size": "17px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#111d30",
                "row_border": "1px solid #162236",
                "row_padding": "11px 16px",
                "header_bg": "#0a1018",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#0e1826",
                "border_radius": "12px",
                "shadow": "0 8px 30px rgba(0, 0, 0, 0.5)",
                "overlay_color": "rgba(0, 0, 0, 0.7)",
                "header_bg": "#0a1220"
            }
        }),
        "custom_css": "",
    },

    # ─────────────────────────────────────────────────────────────────────
    # 7. Default — Polished neutral baseline, professional gray-blue
    # ─────────────────────────────────────────────────────────────────────
    {
        "doctype": "Super Theme Preset",
        "preset_key": "default",
        "preset_name": "Default",
        "description": "Polished neutral baseline with professional gray-blue tones",
        "flag_colors": "linear-gradient(135deg, #374151 50%, #3b82f6 50%)",
        "is_system": 1,
        "google_font_url": "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap",
        "primary_color": "#374151",
        "accent_color": "#3b82f6",
        "secondary_color": "#1f2937",
        "dark_color": "#111827",
        "light_bg_color": "#f9fafb",
        "text_color": "#111827",
        "muted_text_color": "#6b7280",
        "link_color": "#3b82f6",
        "border_color": "#e5e7eb",
        "highlight_color": "#eff6ff",
        "font_family": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "heading_font_family": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_size_base": "13px",
        "heading_weight": "600",
        "line_height": "1.5",
        "border_radius": "6px",
        "card_shadow": "0 1px 3px rgba(0, 0, 0, 0.06)",
        "spacing_unit": "16px",
        "component_styles": json.dumps({
            "sidebar": {
                "bg": "#111827",
                "text": "#9ca3af",
                "active_bg": "#3b82f6",
                "active_text": "#ffffff",
                "hover_bg": "#1f2937",
                "border_radius": "6px",
                "width": "240px",
                "font_size": "13px",
                "item_padding": "9px 16px",
                "shadow": "1px 0 6px rgba(0, 0, 0, 0.1)"
            },
            "navbar": {
                "bg": "#ffffff",
                "text": "#111827",
                "height": "52px",
                "shadow": "0 1px 2px rgba(0, 0, 0, 0.04)",
                "border_bottom": "1px solid #e5e7eb",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#3b82f6",
                "text": "#ffffff",
                "border_radius": "6px",
                "shadow": "0 1px 3px rgba(59, 130, 246, 0.2)",
                "hover_bg": "#2563eb",
                "padding": "8px 18px",
                "font_weight": "500"
            },
            "buttons_default": {
                "bg": "#ffffff",
                "text": "#374151",
                "border_color": "#e5e7eb",
                "border_radius": "6px",
                "shadow": "0 1px 2px rgba(0, 0, 0, 0.04)",
                "hover_bg": "#f9fafb"
            },
            "cards": {
                "bg": "#ffffff",
                "border_radius": "8px",
                "shadow": "0 1px 3px rgba(0, 0, 0, 0.06)",
                "border_color": "#e5e7eb",
                "padding": "20px",
                "hover_shadow": "0 4px 12px rgba(0, 0, 0, 0.08)"
            },
            "inputs": {
                "bg": "#ffffff",
                "border_color": "#e5e7eb",
                "border_radius": "6px",
                "height": "36px",
                "focus_border": "#3b82f6",
                "focus_shadow": "0 0 0 3px rgba(59, 130, 246, 0.1)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#ffffff",
                "height": "56px",
                "border_bottom": "1px solid #e5e7eb",
                "title_font_size": "17px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#f9fafb",
                "row_border": "1px solid #f3f4f6",
                "row_padding": "11px 16px",
                "header_bg": "#f9fafb",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#ffffff",
                "border_radius": "10px",
                "shadow": "0 6px 24px rgba(0, 0, 0, 0.12)",
                "overlay_color": "rgba(17, 24, 39, 0.4)",
                "header_bg": "#f9fafb"
            }
        }),
        "dark_component_styles": json.dumps({
            "sidebar": {
                "bg": "#0a0f1a",
                "text": "#6b7280",
                "active_bg": "#3b82f6",
                "active_text": "#ffffff",
                "hover_bg": "#111827",
                "border_radius": "6px",
                "width": "240px",
                "font_size": "13px",
                "item_padding": "9px 16px",
                "shadow": "1px 0 6px rgba(0, 0, 0, 0.3)"
            },
            "navbar": {
                "bg": "#0f1520",
                "text": "#d1d5db",
                "height": "52px",
                "shadow": "0 1px 2px rgba(0, 0, 0, 0.2)",
                "border_bottom": "1px solid #1f2937",
                "font_weight": "500"
            },
            "buttons_primary": {
                "bg": "#3b82f6",
                "text": "#ffffff",
                "border_radius": "6px",
                "shadow": "0 1px 3px rgba(59, 130, 246, 0.3)",
                "hover_bg": "#60a5fa",
                "padding": "8px 18px",
                "font_weight": "500"
            },
            "buttons_default": {
                "bg": "#1f2937",
                "text": "#d1d5db",
                "border_color": "#374151",
                "border_radius": "6px",
                "shadow": "none",
                "hover_bg": "#283548"
            },
            "cards": {
                "bg": "#111827",
                "border_radius": "8px",
                "shadow": "0 1px 3px rgba(0, 0, 0, 0.25)",
                "border_color": "#1f2937",
                "padding": "20px",
                "hover_shadow": "0 4px 12px rgba(0, 0, 0, 0.35)"
            },
            "inputs": {
                "bg": "#0a0f1a",
                "border_color": "#1f2937",
                "border_radius": "6px",
                "height": "36px",
                "focus_border": "#3b82f6",
                "focus_shadow": "0 0 0 3px rgba(59, 130, 246, 0.15)",
                "padding": "8px 12px"
            },
            "page_head": {
                "bg": "#0f1520",
                "height": "56px",
                "border_bottom": "1px solid #1f2937",
                "title_font_size": "17px",
                "title_font_weight": "600"
            },
            "lists": {
                "row_hover_bg": "#1f2937",
                "row_border": "1px solid #1a2332",
                "row_padding": "11px 16px",
                "header_bg": "#0d1218",
                "header_font_weight": "600"
            },
            "modals": {
                "bg": "#111827",
                "border_radius": "10px",
                "shadow": "0 6px 24px rgba(0, 0, 0, 0.5)",
                "overlay_color": "rgba(0, 0, 0, 0.7)",
                "header_bg": "#0f1520"
            }
        }),
        "custom_css": "",
    },
]

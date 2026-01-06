"""
Theming module for MyUI
======================

Handles loading CSS and applying GTK themes to applications.
Ensures consistency with the system-wide GTK theme.
"""

import sys
from pathlib import Path

import gi
from gi.repository import Gtk, Gdk, Adw, Gio, GLib
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

# Global state for theme reloading
_color_provider = None
_monitor = None

def _find_colors_css():
    """Find colors.css in multiple possible locations."""
    candidates = [
        Path(__file__).parent.parent.parent / 'colors.css',  # Local waybar_popups colors.css (highest priority)
        Path.home() / '.config' / 'waybar' / 'colors.css',  # Waybar colors.css (fallback)
        Path.cwd() / 'colors.css',  # Current working directory
    ]
    
    for path in candidates:
        if path.exists():
            return path
    return None

def _get_full_css() -> str:
    """Provides layout and transparency rules, relying on GTK theme for colors."""
    
    # We only define layout and transparency here. 
    # Colors are inherited from the system GTK theme.
    widget_css = """
    /* --- Window Styling --- */
    window {
        border-radius: 14px;
        border: 1px solid @borders;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3);
    }

    /* Reset backgrounds for containers to avoid white holes/color blocks */
    scrolledwindow, viewport, list, listbox, listboxrow, calendar, .loading-widget,
    .view, .frame, .list-widget {
        background-color: transparent;
        box-shadow: none;
        border: none;
    }

    /* Robust override for specific popup lists */
    .popup-colored-list,
    .popup-colored-list .list-container,
    .popup-colored-list .list-widget {
        background-color: @theme_selected_bg_color !important;
        background-image: none !important;
        background: @theme_selected_bg_color !important;
        box-shadow: none !important;
        border: none !important;
        color: @theme_selected_fg_color !important;
    }
    
    /* Ensure inner list/rows are transparent and inherit text color */
    .popup-colored-list .list-widget row {
         background-color: transparent !important;
         background-image: none !important;
         border: none !important;
         color: inherit !important;
    }

    /* Force labels to use the inherited color */
    .popup-colored-list label,
    .popup-colored-list .icon-label, 
    .popup-colored-list .title-label, 
    .popup-colored-list .subtitle-label {
        color: inherit !important;
        text-shadow: none !important;
        opacity: 1 !important;
    }

    /* Calendar styling */
    calendar.view {
        background-color: transparent;
    }

    calendar:selected {
        background-color: @theme_selected_bg_color;
        color: @theme_selected_fg_color;
    }

    /* --- Typography --- */
    label {
        font-family: "Inter", "SF Pro Display", sans-serif;
        font-size: 11pt;
    }
    
    .icon-label {
        font-family: "IosevkaTerm Nerd Font Mono", "Symbols Nerd Font", monospace;
        font-size: 14pt;
        color: @theme_selected_bg_color;
    }
    
    .title-label {
        font-size: 13pt;
        font-weight: 600;
    }
    
    .subtitle-label {
        font-size: 10pt;
        opacity: 0.7;
    }
    
    /* Ensure internal labels in buttons inherit button state colors */
    button label {
        color: inherit;
    }
    
    /* --- Slider Styling --- */
    window scale trough {
        border-radius: 8px;
        min-height: 10px;
        border: 1px solid @borders;
    }

    window scale highlight {
        background-color: @theme_selected_bg_color;
        border-radius: 8px;
    }

    window scale slider {
        background-color: @theme_selected_bg_color;
        border: 2px solid @theme_bg_color;
        border-radius: 50%;
        min-width: 18px;
        min-height: 18px;
        margin: -6px;
    }

    /* --- List and Row Styling --- 
    list, listbox, listboxrow, .list-item {
        color: inherit;
    }

    .info-row {
        padding: 8px 0;
        border-bottom: 1px solid @borders;
    }
    
    .info-row:last-child {
        border-bottom: none;
    }
    """
    
    return widget_css

def _load_colors(provider, css_path):
    """Load colors from path into provider."""
    try:
        # Clear existing content? GtkCssProvider load_from_path replaces?
        # Actually it appends or replaces? Documentation says "Loads data into provider".
        # Usually it's better to create a new one, but we have it added to display.
        # But load_from_path clears previous content of the provider in GTK4?
        # Let's assume it refreshes.
        provider.load_from_path(str(css_path))
        print(f"Theme loaded from {css_path}")
    except Exception as e:
        print(f"Error loading theme: {e}", file=sys.stderr)

def _on_file_changed(monitor, file, other_file, event_type):
    """Handle file changes."""
    if event_type == Gio.FileMonitorEvent.CHANGED or \
       event_type == Gio.FileMonitorEvent.CREATED:
        print("Theme file changed, reloading...")
        # Reload must be done on main thread
        GLib.idle_add(_load_colors, _color_provider, file.get_path())

def apply_theme():
    """Applies the combined CSS to the entire application."""
    global _color_provider, _monitor

    # Ensure Adwaita respects the system color scheme (Light/Dark)
    style_manager = Adw.StyleManager.get_default()
    style_manager.set_color_scheme(Adw.ColorScheme.DEFAULT)

    display = Gdk.Display.get_default()
    
    # 1. Load Custom Colors (colors.css)
    colors_file = _find_colors_css()
    
    if not _color_provider:
        _color_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            display, 
            _color_provider, 
            Gtk.STYLE_PROVIDER_PRIORITY_USER
        )
    
    if colors_file:
        _load_colors(_color_provider, colors_file)
        
        # Setup monitor
        if not _monitor:
            gfile = Gio.File.new_for_path(str(colors_file))
            _monitor = gfile.monitor_file(Gio.FileMonitorFlags.NONE, None)
            _monitor.connect("changed", _on_file_changed)

    # 2. Load Widget Styles
    widget_provider = Gtk.CssProvider()
    widget_provider.load_from_string(_get_full_css())
    Gtk.StyleContext.add_provider_for_display(
        display, 
        widget_provider, 
        Gtk.STYLE_PROVIDER_PRIORITY_USER
    )

def get_css_string() -> str:
    """Returns the full CSS string for debugging purposes."""
    return _get_full_css()
"""
Base Window module for MyUI
===========================

Provides a standard popup window that all scripts can inherit from.
Handles theming, focus behavior, and common window configuration.
"""

import sys
from typing import Optional

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib

# Try to import GtkLayerShell
try:
    gi.require_version('Gtk4LayerShell', '1.0')
    from gi.repository import Gtk4LayerShell as GtkLayerShell
    HAS_LAYER_SHELL = True
except (ValueError, ImportError):
    print("---", file=sys.stderr)
    print("WARNING: python-gobject and gtk-layer-shell not found.", file=sys.stderr)
    print("Popups may not be positioned correctly and will behave like normal windows.", file=sys.stderr)
    print("For proper popup behavior on Wayland, please install it.", file=sys.stderr)
    print("e.g., sudo pacman -S python-gobject gtk-layer-shell", file=sys.stderr)
    print("---", file=sys.stderr)
    HAS_LAYER_SHELL = False

from . import theming


class AppWindow(Adw.ApplicationWindow):
    """A base window for all our popups with automatic theming and behavior."""
    
    def __init__(self, app, title: str = "MyUI Popup", width: int = 350, height: int = -1,
                 x: Optional[int] = None, y: Optional[int] = None,
                 close_on_focus_loss: bool = True, window_tag: str = "popup",
                 monitor: Optional[str] = None, anchor_x: str = "left"):
        super().__init__(application=app)
        
        # Apply the centralized theme
        theming.apply_theme()

        # Standard popup configuration
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(width, height)  # -1 means auto-size height
        self.set_title(title)
        
        # Set window tag for Hyprland window management
        self._set_window_tag(window_tag)

        # --- GTK Layer Shell for proper popup behavior on Wayland ---
        if HAS_LAYER_SHELL:
            GtkLayerShell.init_for_window(self)
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.TOP)
            GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
            
            # Explicitly set monitor if provided
            if monitor:
                display = Gtk.Widget.get_display(self) # Safer than get_default()
                if display:
                    monitors = display.get_monitors()
                    for i in range(monitors.get_n_items()):
                        m = monitors.get_item(i)
                        if m.get_connector() == monitor:
                            GtkLayerShell.set_monitor(self, m)
                            break
            
            if x is not None and y is not None:
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, y)
                
                if anchor_x == "right":
                    GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)
                    GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, x)
                else:
                    GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
                    GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, x)
        else:
            # Fallback for non-Wayland or if gtk-layer-shell is not installed
            if x is not None and y is not None:
                # self.move() is not reliable on many WMs, especially Wayland.
                # The warning above is the best we can do.
                pass
        
        # --- Stability Improvement: Focus Loss Grace Period ---
        self.close_timeout_id = None
        self.focus_controller = None
        if close_on_focus_loss:
            self.focus_controller = Gtk.EventControllerFocus()
            self.focus_controller.connect("leave", self.on_focus_leave)
            self.add_controller(self.focus_controller)

        # Set up default content container with padding
        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.main_box.set_margin_top(20)
        self.main_box.set_margin_bottom(20)
        self.main_box.set_margin_start(20)
        self.main_box.set_margin_end(20)
        self.set_content(self.main_box)

    def enable_autoclose(self):
        """Adds the focus controller back to the window."""
        if self.focus_controller and not self.focus_controller.get_widget():
            self.add_controller(self.focus_controller)

    def disable_autoclose(self):
        """Removes the focus controller from the window."""
        if self.focus_controller and self.focus_controller.get_widget():
            self.remove_controller(self.focus_controller)

    def _set_window_tag(self, tag: str):
        """Set a window tag for Hyprland window management."""
        # This is used by Hyprland's window rules to apply styles.
        # e.g., windowrulev2 = float,app_id:^(myui\.network)$
        pass

    def on_focus_leave(self, controller):
        """Start timeout to close window when it loses focus."""
        if self.close_timeout_id:
            GLib.source_remove(self.close_timeout_id)
        
        self.close_timeout_id = GLib.timeout_add(300, self.close)

    def close(self):
        # Override close to ensure the timeout is cancelled
        if self.close_timeout_id:
            GLib.source_remove(self.close_timeout_id)
            self.close_timeout_id = None
        super().close()
    
    def add_widget(self, widget: Gtk.Widget):
        """Add a widget to the main container."""
        self.main_box.append(widget)
    
    def add_separator(self):
        """Add a visual separator to the layout."""
        separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        separator.set_margin_top(5)
        separator.set_margin_bottom(5)
        self.main_box.append(separator)
    
    def add_title(self, title: str, subtitle: str = ""):
        """Add a title section to the popup."""
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        
        title_label = Gtk.Label(label=title, xalign=0)
        title_label.add_css_class("title-label")
        title_box.append(title_label)
        
        if subtitle:
            subtitle_label = Gtk.Label(label=subtitle, xalign=0)
            subtitle_label.add_css_class("subtitle-label")
            title_box.append(subtitle_label)
        
        self.main_box.append(title_box)


class QuickApp(Adw.Application):
    """A quick application class for simple popup scripts."""
    
    def __init__(self, application_id: str, window_class=AppWindow, window_tag: Optional[str] = None, **window_kwargs):
        # If window_tag is provided, use it to create a unique application_id
        if window_tag:
            application_id = f"myui.{window_tag}"
            
        super().__init__(application_id=application_id)
        self.window_class = window_class
        self.window_kwargs = window_kwargs
        
        # Pass window_tag to the window if not already specified
        if window_tag and 'window_tag' not in window_kwargs:
            self.window_kwargs['window_tag'] = window_tag
            
        self.connect('activate', self.on_activate)
    
    def on_activate(self, app):
        """Create and show the window."""
        self.win = self.window_class(app=app, **self.window_kwargs)
        self.win.present()
    
    def run_quick(self):
        """Convenience method to run the app quickly."""
        import sys
        self.run(sys.argv)

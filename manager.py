#!/usr/bin/env python3
"""
MyUI Popups Manager (Daemon Mode)
=================================
A dedicated background service that keeps popups ready for instant launch.
"""

import sys
import signal
import subprocess
import json
from pathlib import Path
import gi

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gdk

# Import theming
from widgets.myui import theming

# Import all popup window classes
from popups.brightness_popup import BrightnessPopup
from popups.volume_popup import VolumePopup  
from popups.battery_popup import BatteryPopup
from popups.bluetooth_popup import BluetoothPopup
from popups.network_popup import NetworkPopup
from popups.system_info_popup import SystemInfoPopup
from popups.widget_showcase import WidgetShowcase
from popups.notifications_popup import NotificationPopup
from popups.calendar_popup import CalendarPopup
from popups.processes_popup import ProcessesPopup
from popups.inactive_processes_popup import InactiveProcessesPopup

# Global registry for active windows
open_windows = {}

class PopupManager(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id="org.myui.PopupManager",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE
        )
        self.is_holding = False

    def do_startup(self):
        """Called once when the application starts."""
        print("DEBUG: do_startup")
        
        # Check for display
        display = Gdk.Display.get_default()
        if not display:
            print("ERROR: No display found. Daemon cannot start.")
            sys.exit(1)

        Adw.Application.do_startup(self)
        print("INFO: Daemon starting...")
        try:
            theming.apply_theme()
        except Exception as e:
            print(f"ERROR: Theme application failed: {e}")
        
        # Take a hold to keep the process alive without windows
        if not self.is_holding:
            self.hold()
            self.is_holding = True
        print("INFO: Daemon is now holding and ready.")

    def do_activate(self):
        print("DEBUG: do_activate")
        pass

    def do_command_line(self, command_line):
        args = command_line.get_arguments()
        
        if len(args) < 2:
            print("INFO: Daemon received ping (no args).")
            self.activate()
            return 0

        popup_name = args[1]
        
        # Dispatch to the UI thread
        GLib.idle_add(self.handle_popup_request, popup_name)
        return 0

    def get_smart_coords(self, width=350):
        """Calculate ideal x, y coordinates based on cursor position."""
        try:
            # Get cursor position
            cursor_res = subprocess.run(['hyprctl', 'cursorpos'], capture_output=True, text=True)
            if cursor_res.returncode != 0:
                return None, None
            cx, cy = map(int, cursor_res.stdout.strip().split(','))
            
            # Get monitors
            mon_res = subprocess.run(['hyprctl', 'monitors', '-j'], capture_output=True, text=True)
            if mon_res.returncode != 0:
                return None, None
            monitors = json.loads(mon_res.stdout)
            
            # Find monitor containing cursor
            target_mon = None
            for mon in monitors:
                mx, my = mon['x'], mon['y']
                mw, mh = mon['width'], mon['height']
                # Check if cursor is within this monitor
                # Note: Hyprland coordinates are global
                if mx <= cx < mx + mw and my <= cy < my + mh:
                    target_mon = mon
                    break
            
            if not target_mon:
                return None, None, None, "left"

            # Fixed margins (easily adjustable)
            final_x = 20
            # Fixed Y (top bar assumption)
            final_y = 9

            # Calculate relative X
            # Center the popup (width) around the cursor
            rel_x = (cx - target_mon['x']) - (width // 2)
            
            # Check right edge
            if rel_x + width > target_mon['width'] - final_x:
                # Snap to right
                return final_x, final_y, target_mon['name'], "right"
            
            # Check left edge
            if rel_x < final_x:
                # Snap to left
                return final_x, final_y, target_mon['name'], "left"
            
            # Default centered
            return int(rel_x), int(final_y), target_mon['name'], "left"
            
        except Exception as e:
            print(f"Error calculating coords: {e}")
            return None, None, None, "left"

    def handle_popup_request(self, name):
        """Logic to show or switch popups."""
        
        # 1. Check if requested popup is already visible
        if name in open_windows and open_windows[name].is_visible():
            print(f"IDEMPOTENT: '{name}' is already open.")
            return

        # 2. Close all other windows (Mutual Exclusion)
        for other_name in list(open_windows.keys()):
            if other_name != name:
                try:
                    open_windows[other_name].close()
                except: pass

        # 3. Create and show new window
        # Map name -> (Class, Width)
        # Widths must match POPUP_GEOMETRY in the respective files
        POPUP_CONFIG = {
            "brightness": (BrightnessPopup, 350),
            "volume": (VolumePopup, 320),
            "battery": (BatteryPopup, 350),
            "systeminfo": (SystemInfoPopup, 380),
            "bluetooth": (BluetoothPopup, 380),
            "network": (NetworkPopup, 380),
            "showcase": (WidgetShowcase, 450),
            "notifications": (NotificationPopup, 350),
            "calendar": (CalendarPopup, 300),
            "processes": (ProcessesPopup, 350),
            "inactive_processes": (InactiveProcessesPopup, 350)
        }

        if name in POPUP_CONFIG:
            try:
                window_class, width = POPUP_CONFIG[name]
                
                # Calculate smart coordinates
                smart_x, smart_y, monitor_name, anchor = self.get_smart_coords(width=width)
                
                kwargs = {'window_tag': name}
                if smart_x is not None:
                    kwargs['x'] = smart_x
                    kwargs['y'] = smart_y
                    kwargs['monitor'] = monitor_name
                    kwargs['anchor_x'] = anchor
                
                new_window = window_class(app=self, **kwargs)
                open_windows[name] = new_window
                
                # Cleanup on close
                new_window.connect('destroy', lambda w: open_windows.pop(name, None))
                new_window.present()
                print(f"SUCCESS: Opened '{name}' at {smart_x}, {smart_y} on {monitor_name} ({anchor})")
            except Exception as e:
                print(f"ERROR: Could not open '{name}': {e}")
        else:
            print(f"ERROR: Unknown popup name '{name}'")

if __name__ == "__main__":
    app = PopupManager()
    # Handle SIGTERM for clean shutdown
    signal.signal(signal.SIGTERM, lambda s, f: app.quit())
    sys.exit(app.run(sys.argv))
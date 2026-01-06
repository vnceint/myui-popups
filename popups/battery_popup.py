#!/usr/bin/env python3
"""
Battery Limit Popup using MyUI
===============================

A clean implementation of the battery limit control popup using
the MyUI toolkit. Includes Power Profile management.
"""

import sys
import subprocess
from pathlib import Path

# Add current directory to path so we can import myui
sys.path.insert(0, str(Path(__file__).parent.parent))

from widgets.myui.components.widgets import SliderRow, ButtonRow
from widgets.myui import AppWindow  
from widgets.myui.base_window import QuickApp

# --- Configuration ---
POPUP_GEOMETRY = {
    "width": 350,
    "height": -1,
    "x": 1200,
    "y": 56
}
# -------------------


class BatteryPopup(AppWindow):
    """Battery charging limit control popup using MyUI components."""
    
    def __init__(self, app, **kwargs):
        # Extract window_tag and pass other kwargs to parent
        window_tag = kwargs.pop('window_tag', 'battery')
        # Merge geometry with kwargs, letting kwargs override defaults
        init_kwargs = POPUP_GEOMETRY.copy()
        init_kwargs.update(kwargs)
        
        super().__init__(
            app=app, 
            title="Battery Manager",
            window_tag=window_tag,
            **init_kwargs
        )
        
        # Add title
        self.add_title("Battery Manager", "Charge limit & Performance")
        
        # Detect path dynamically
        self.battery_path = self.find_battery_path()
        
        # --- Battery Limit ---
        current_limit = self.get_current_limit()
        
        battery_slider = SliderRow(
            icon="󱊣",
            text="Charging Limit",
            initial_value=current_limit,
            min_val=50,
            max_val=100,
            step=5,
            callback=self.on_limit_change,
            on_release_callback=self.apply_limit, # Only apply on release to avoid spamming sudo
            show_value=True
        )
        self.add_widget(battery_slider)
        
        self.add_separator()
        
        # --- Power Profile ---
        self.current_profile = self.get_power_profile()
        
        profile_row = ButtonRow()
        self.profile_btn = profile_row.add_button(
            self.get_profile_label(self.current_profile),
            self.cycle_power_profile,
            icon=self.get_profile_icon(self.current_profile)
        )
        self.add_widget(profile_row)

    def find_battery_path(self):
        """Detect the correct path for battery charging limit control."""
        paths = [
            "/sys/class/power_supply/BAT0/charge_control_end_threshold",
            "/sys/class/power_supply/BAT0/charge_stop_threshold",
            "/sys/devices/platform/smapi/BAT0/stop_charge_thresh",
        ]
        for p in paths:
            if Path(p).exists():
                return p
        return paths[0]  # Fallback

    def get_current_limit(self):
        """Get the current battery charging limit."""
        try:
            with open(self.battery_path, 'r') as f:
                return int(f.read().strip())
        except Exception:
            return 100 # Default if not readable

    def on_limit_change(self, slider):
        """Update UI as slider moves (optional)."""
        pass # Limit applied on release

    def apply_limit(self, slider):
        """Apply the battery limit using pkexec in a detached session."""
        value = int(slider.get_value())
        print(f"INFO: Detaching pkexec to set battery limit to {value}%")
        
        try:
            # Use start_new_session=True to ensure it survives popup closure
            cmd = ["pkexec", "sh", "-c", f"echo {value} > {self.battery_path}"]
            subprocess.Popen(cmd, start_new_session=True)
        except Exception as e:
            print(f"ERROR: Failed to launch pkexec: {e}")

    # --- Power Profile Methods ---
    
    def get_power_profile(self):
        """Get current power profile."""
        try:
            res = subprocess.run(['powerprofilesctl', 'get'], capture_output=True, text=True)
            return res.stdout.strip()
        except:
            return "unknown"

    def cycle_power_profile(self, btn):
        """Cycle between performance, balanced, power-saver."""
        profiles = ['performance', 'balanced', 'power-saver']
        try:
            idx = profiles.index(self.current_profile)
            next_profile = profiles[(idx + 1) % len(profiles)]
        except ValueError:
            next_profile = 'balanced'
            
        print(f"INFO: Switching profile to {next_profile}")
        
        try:
            subprocess.run(['powerprofilesctl', 'set', next_profile], check=True)
            self.current_profile = next_profile
            
            # Update Button
            # Note: Gtk.Button doesn't expose label directly easily if customized, 
            # but ButtonRow.add_button returns the Gtk.Button.
            # We need to rebuild the child box or just update if we had access.
            # Since MyUI ButtonRow creates a complex child, updating text/icon is hard 
            # without helper methods.
            # I'll just refresh the whole window content? No.
            # I'll access the label/icon inside the button if possible.
            
            # Helper to find label inside button
            child = btn.get_child()
            if child and isinstance(child, type(sys.modules['gi.repository.Gtk'].Box())): # Gtk.Box
                # It has Icon and Label
                lbl = child.get_last_child()
                icon = child.get_first_child()
                if lbl: lbl.set_text(self.get_profile_label(next_profile))
                if icon: icon.set_text(self.get_profile_icon(next_profile))
                
        except Exception as e:
            print(f"ERROR: Failed to set profile: {e}")

    def get_profile_label(self, profile):
        mapping = {
            'performance': "Performance",
            'balanced': "Balanced",
            'power-saver': "Power Saver"
        }
        return mapping.get(profile, profile.capitalize())

    def get_profile_icon(self, profile):
        mapping = {
            'performance': "󰠠",
            'balanced': "",
            'power-saver': ""
        }
        return mapping.get(profile, "")


if __name__ == "__main__":
    app = QuickApp(
        application_id="com.myui.battery",
        window_class=BatteryPopup,
        window_tag="battery"
    )
    app.run_quick()

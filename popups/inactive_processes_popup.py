#!/usr/bin/env python3
"""
Inactive Processes Popup (Background Apps)
==========================================

Displays applications running in the background (no visible window),
such as Steam, Discord, or VPNs when minimized to tray.
"""

import sys
import subprocess
import json
from pathlib import Path

# Add current directory to path so we can import myui
sys.path.insert(0, str(Path(__file__).parent.parent))

from widgets.myui import AppWindow, QuickApp, ListWidget, ButtonRow

class InactiveProcessesPopup(AppWindow):
    """Popup showing background applications."""
    
    # List of apps interesting to the user
    # We filter for these to avoid listing system daemons
    INTERESTING_APPS = [
        "steam", "discord", "spotify", "slack", "telegram", "vlc", 
        "mpv", "obsidian", "code", "openvpn", "mullvad", "transmission",
        "qbittorrent", "thunderbird", "zoom", "teams", "skype", "lutris",
        "heroic", "nm-applet", "blueman", "kdeconnect"
    ]

    def __init__(self, app, **kwargs):
        window_tag = kwargs.pop('window_tag', 'inactive-processes')
        super().__init__(
            app=app,
            title="Background Apps",
            window_tag=window_tag,
            width=350,
            height=450,
            close_on_focus_loss=False,
            **kwargs
        )
        
        self.add_title("Background Apps", "Running but not visible")
        
        # App List
        self.app_list = ListWidget(height=300)
        self.app_list.add_css_class("popup-colored-list")
        self.add_widget(self.app_list)
        
        self.add_separator()
        
        # Controls
        controls = ButtonRow()
        controls.add_button("Refresh", self.refresh_apps, icon="󰑐 ")
        self.add_widget(controls)
        
        self.refresh_apps()

    def refresh_apps(self, btn=None):
        """Find apps running in background."""
        self.app_list.clear_items()
        
        try:
            # 1. Get Visible Windows
            res = subprocess.run(['hyprctl', 'clients', '-j'], capture_output=True, text=True)
            clients = json.loads(res.stdout)
            visible_classes = {c['class'].lower() for c in clients}
            
            # 2. Get Running Processes
            # ps -u $USER -o comm
            import os
            user = os.environ.get('USER', 'vin')
            res_ps = subprocess.run(['ps', '-u', user, '-o', 'comm'], capture_output=True, text=True)
            processes = set(res_ps.stdout.splitlines())
            
            found_any = False
            
            # 3. Check for Interesting Apps that are Running but NOT Visible
            # We iterate our curated list to find matches in running processes
            for app_name in self.INTERESTING_APPS:
                # Find matching process
                running_proc = None
                for proc in processes:
                    if app_name in proc.lower():
                        running_proc = proc
                        break
                
                if running_proc:
                    # Check if it has a window
                    # Simple heuristic: is app_name inside any visible class?
                    is_visible = False
                    for win_cls in visible_classes:
                        if app_name in win_cls or win_cls in app_name:
                            is_visible = True
                            break
                    
                    if not is_visible:
                        found_any = True
                        self.add_app_item(running_proc)

            if not found_any:
                self.app_list.add_item(" ", "No background apps", "All active apps have windows")
                
        except Exception as e:
            self.app_list.add_item(" ", "Error", f"Failed to scan: {e}")

    def add_app_item(self, proc_name):
        """Add an item for a background app."""
        icon = self.get_icon_for_proc(proc_name)
        
        self.app_list.add_item(
            icon,
            proc_name.capitalize(),
            "Click to open, right-click to kill",
            callback=self.open_app,
            right_click_callback=self.kill_process,
            data=proc_name
        )

    def open_app(self, row, proc_name):
        """Launch/Activate the application."""
        try:
            # Most apps bring their window to front if run again
            subprocess.Popen([proc_name], start_new_session=True)
            self.close()
        except Exception as e:
            print(f"Error launching {proc_name}: {e}")

    def get_icon_for_proc(self, proc):
        """Simple icon mapper."""
        p = proc.lower()
        if "steam" in p: return " "
        if "discord" in p: return "󰙯 "
        if "spotify" in p: return " "
        if "vpn" in p or "mullvad" in p: return "󰖂 "
        if "connect" in p: return " "
        return " "

    def kill_process(self, row, proc_name):
        """Kill the process."""
        try:
            subprocess.run(['pkill', proc_name])
            from gi.repository import GLib
            GLib.timeout_add(1000, self.refresh_apps)
        except: pass


if __name__ == "__main__":
    app = QuickApp(
        application_id="com.myui.inactive_processes",
        window_class=InactiveProcessesPopup,
        window_tag="inactive_processes"
    )
    app.run_quick()
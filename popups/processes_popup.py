#!/usr/bin/env python3
"""
Processes Popup
===============

Displays active applications (windows) from Hyprland.
Allows focusing and closing applications.
"""

import sys
import subprocess
import json
from pathlib import Path

# Add current directory to path so we can import myui
sys.path.insert(0, str(Path(__file__).parent.parent))

from widgets.myui import AppWindow, QuickApp, ListWidget, ButtonRow

class ProcessesPopup(AppWindow):
    """Popup showing active applications."""
    
    def __init__(self, app, **kwargs):
        window_tag = kwargs.pop('window_tag', 'processes')
        super().__init__(
            app=app,
            title="Active Apps",
            window_tag=window_tag,
            width=350,
            height=450,
            close_on_focus_loss=False,
            **kwargs
        )
        
        self.add_title("Active Apps", "Manage running windows")
        
        # Process List
        self.process_list = ListWidget(height=300)
        self.process_list.add_css_class("popup-colored-list")
        self.add_widget(self.process_list)
        
        self.add_separator()
        
        # Controls
        controls = ButtonRow()
        controls.add_button("Refresh", self.refresh_processes, icon="󰑐 ")
        self.add_widget(controls)
        
        self.refresh_processes()

    def refresh_processes(self, btn=None):
        """Fetch active clients from Hyprland."""
        self.process_list.clear_items()
        
        try:
            result = subprocess.run(['hyprctl', 'clients', '-j'], capture_output=True, text=True)
            clients = json.loads(result.stdout)
            
            if not clients:
                self.process_list.add_item(" ", "No apps found", "Desktop is clean")
                return

            # Sort by workspace then title
            clients.sort(key=lambda x: (x['workspace']['id'], x['class']))
            
            for client in clients:
                # Skip our own popups
                if "org.myui.PopupManager" in client['class']:
                    continue
                    
                icon = self.get_icon_for_class(client['class'])
                title = client['class']
                subtitle = f"Workspace {client['workspace']['id']} • {client['title'][:30]}"
                
                self.process_list.add_item(
                    icon, 
                    title, 
                    subtitle,
                    callback=self.focus_window,
                    right_click_callback=self.close_window,
                    data=client['address']
                )
                
        except Exception as e:
            self.process_list.add_item(" ", "Error", f"Failed to list apps: {e}")

    def get_icon_for_class(self, cls):
        """Simple icon mapper."""
        cls = cls.lower()
        if "firefox" in cls: return "󰈹 "
        if "chrome" in cls or "chromium" in cls: return " "
        if "terminal" in cls or "kitty" in cls: return " "
        if "code" in cls: return " "
        if "steam" in cls: return " "
        if "discord" in cls: return "󰙯 "
        if "spotify" in cls: return " "
        if "thunar" in cls or "nautilus" in cls: return " "
        return " "

    def focus_window(self, row, address):
        """Focus the selected window."""
        subprocess.run(['hyprctl', 'dispatch', 'focuswindow', f"address:{address}"])
        self.close()

    def close_window(self, row, address):
        """Close the selected window."""
        subprocess.run(['hyprctl', 'dispatch', 'closewindow', f"address:{address}"])
        # Refresh after a short delay
        from gi.repository import GLib
        GLib.timeout_add(500, self.refresh_processes)


if __name__ == "__main__":
    app = QuickApp(
        application_id="com.myui.processes",
        window_class=ProcessesPopup,
        window_tag="processes"
    )
    app.run_quick()

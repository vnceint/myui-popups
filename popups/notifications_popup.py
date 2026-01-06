#!/usr/bin/env python3
"""
Notification Popup using MyUI and SwayNC
========================================

Control Sway Notification Center (swaync) directly from a MyUI popup.
Features: DND Toggle, Clear Notifications, Open Control Center.
"""

import sys
import subprocess
from pathlib import Path

# Add current directory to path so we can import myui
sys.path.insert(0, str(Path(__file__).parent.parent))

from widgets.myui import AppWindow, QuickApp, ToggleRow, ButtonRow, InfoRow, ListWidget

# --- Configuration ---
POPUP_GEOMETRY = {
    "width": 350,
    "height": 500, # Increased height for list
    "x": 1200,
    "y": 40
}
# -------------------

class NotificationPopup(AppWindow):
    """Notification control popup."""
    
    def __init__(self, app, **kwargs):
        # Extract window_tag and pass other kwargs to parent
        window_tag = kwargs.pop('window_tag', 'notifications')
        # Merge geometry with kwargs, letting kwargs override defaults
        init_kwargs = POPUP_GEOMETRY.copy()
        init_kwargs.update(kwargs)
        
        super().__init__(
            app=app, 
            title="Notification Center",
            window_tag=window_tag,
            close_on_focus_loss=True,
            **init_kwargs
        )
        
        # Add title
        self.add_title("Notifications", "Sway Notification Center Control")
        
        # Check DND status
        dnd_state = self.get_dnd_state()
        
        # DND Toggle
        self.dnd_toggle = ToggleRow(
            icon="",
            title="Do Not Disturb",
            subtitle="Silence all incoming notifications",
            initial_state=dnd_state,
            callback=self.on_dnd_toggle
        )
        self.add_widget(self.dnd_toggle)
        
        self.add_separator()
        
        # Action Buttons
        actions = ButtonRow(spacing=8)
        actions.add_button("Clear All", self.clear_all, icon="")
        actions.add_button("Open Center", self.open_center, icon="")
        self.add_widget(actions)
        
        self.add_separator()
        
        # Notification List
        self.notification_list = ListWidget(height=300)
        self.notification_list.add_css_class("popup-colored-list")
        self.add_widget(self.notification_list)
        
        self.refresh_notifications()

    def refresh_notifications(self):
        """Refresh the notification list from the logger history."""
        self.notification_list.clear_items()
        
        history_file = Path("/tmp/notification_history.json")
        if history_file.exists():
            try:
                import json
                with open(history_file, 'r') as f:
                    history = json.load(f)
                
                if not history:
                    self.notification_list.add_item("", "No notifications", "History is empty")
                    return

                for notif in history:
                    icon = "" 
                    summary = notif.get("summary", "Unknown")
                    # Truncate body and remove newlines for compactness
                    body = notif.get('body', '').replace('\n', ' ').strip()
                    if len(body) > 40:
                        body = body[:37] + "..."
                    
                    subtitle = f"{notif.get('timestamp', '')} • {notif.get('app', 'System')}"
                    if body:
                        subtitle += f" • {body}"

                    self.notification_list.add_item(icon, summary, subtitle)
            except Exception as e:
                self.notification_list.add_item("", "Error", f"Could not load history: {e}")
        else:
            self.notification_list.add_item(
                "", 
                "No History Yet", 
                "Notifications will appear here as they arrive."
            )

    def get_dnd_state(self):
        """Check if DND is currently enabled."""
        try:
            # swaync-client -D returns 'true' or 'false'
            result = subprocess.run(
                ['swaync-client', '-D'], 
                capture_output=True, text=True, timeout=1
            )
            return 'true' in result.stdout.lower()
        except Exception:
            return False

    def on_dnd_toggle(self, switch, state):
        """Handle DND toggle change."""
        try:
            # swaync-client -d toggles DND.
            # We check current state to match desired state.
            current = self.get_dnd_state()
            if current != state:
                subprocess.run(['swaync-client', '-d'], check=False)
                print(f"DND set to {state}")
        except Exception as e:
            print(f"Error setting DND: {e}")

    def clear_all(self, button):
        """Clear all notifications from SwayNC and our local history."""
        print("Clearing all notifications...")
        try:
            # 1. Clear SwayNC
            subprocess.run(['swaync-client', '-C'], check=False) 
            
            # 2. Clear our local JSON history
            history_file = Path("/tmp/notification_history.json")
            if history_file.exists():
                with open(history_file, 'w') as f:
                    f.write("[]")
            
            # 3. Refresh UI
            self.refresh_notifications()
        except Exception as e:
            print(f"Error clearing notifications: {e}")

    def open_center(self, button):
        """Open the full notification center panel."""
        print("Opening control center...")
        try:
            # -t toggles the notification center
            subprocess.run(['swaync-client', '-t'], check=False)
            self.close() # Close this popup as the center opens
        except Exception as e:
            print(f"Error opening center: {e}")


if __name__ == "__main__":
    app = QuickApp(
        application_id="com.myui.notifications",
        window_class=NotificationPopup,
        window_tag="notifications"
    )
    app.run_quick()
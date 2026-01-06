#!/usr/bin/env python3
"""
Calendar Popup using MyUI
=========================

Displays the current time with seconds and a monthly calendar.
Features links to Google Calendar.
"""

import sys
import datetime
import subprocess
from pathlib import Path
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, GLib

# Add current directory to path so we can import myui
sys.path.insert(0, str(Path(__file__).parent.parent))

from widgets.myui import AppWindow, QuickApp, ButtonRow

# --- Configuration ---
POPUP_GEOMETRY = {
    "width": 300,
    "height": 450, # Increased height for buttons
    "x": 1200,
    "y": 40
}
# -------------------

class CalendarPopup(AppWindow):
    """Calendar and Clock popup."""
    
    def __init__(self, app, **kwargs):
        # Extract window_tag and pass other kwargs to parent
        window_tag = kwargs.pop('window_tag', 'calendar')
        # Merge geometry with kwargs, letting kwargs override defaults
        init_kwargs = POPUP_GEOMETRY.copy()
        init_kwargs.update(kwargs)
        
        super().__init__(
            app=app, 
            title="Calendar",
            window_tag=window_tag,
            **init_kwargs
        )
        
        # Clock Label
        self.time_label = Gtk.Label()
        self.time_label.add_css_class("title-1") 
        self.time_label.set_margin_top(10)
        self.time_label.set_margin_bottom(10)
        self.update_time()
        self.add_widget(self.time_label)
        
        # Date Label
        self.date_label = Gtk.Label()
        self.date_label.add_css_class("title-2")
        self.date_label.set_margin_bottom(20)
        self.update_date()
        self.add_widget(self.date_label)
        
        # Calendar Widget
        self.calendar = Gtk.Calendar()
        self.calendar.set_margin_start(10)
        self.calendar.set_margin_end(10)
        self.calendar.set_margin_bottom(10)
        self.add_widget(self.calendar)
        
        # Start timer
        GLib.timeout_add(1000, self.update_time)
        
        # Separator
        self.add_separator()
        
        # Action Buttons
        actions = ButtonRow(spacing=8)
        actions.add_button("GCalendar", self.open_google_calendar, icon="") # Calendar icon
        actions.add_button("Close", lambda btn: self.close(), icon="")
        self.add_widget(actions)

    def update_time(self):
        """Update the time label."""
        now = datetime.datetime.now()
        time_str = now.strftime("%H:%M:%S")
        self.time_label.set_text(time_str)
        return True 

    def update_date(self):
        """Update the date label."""
        now = datetime.datetime.now()
        date_str = now.strftime("%A, %B %d, %Y")
        self.date_label.set_text(date_str)
        
    def open_google_calendar(self, button):
        """Open Google Calendar in the default browser."""
        try:
            subprocess.Popen(['xdg-open', 'https://calendar.google.com'])
            self.close()
        except Exception as e:
            print(f"Error opening browser: {e}")


if __name__ == "__main__":
    app = QuickApp(
        application_id="com.myui.calendar",
        window_class=CalendarPopup,
        window_tag="calendar"
    )
    app.run_quick()
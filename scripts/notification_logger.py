#!/usr/bin/env python3
"""
Notification Logger
===================
Listens to DBus for notification events and logs them to a JSON file.
This serves as a history backend for the notification widget.
"""

import subprocess
import json
import os
import re
from pathlib import Path
from datetime import datetime

HISTORY_FILE = Path("/tmp/notification_history.json")
MAX_HISTORY = 50

def load_history():
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return []

def save_history(history):
    # Keep only recent
    history = history[:MAX_HISTORY]
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)

def clean_dbus_string(s):
    """Remove quotes and outer structure from dbus-monitor output strings."""
    s = s.strip()
    if s.startswith('string "') and s.endswith('"'):
        return s[8:-1].replace('\"', '"')
    return s

def run_logger():
    # Command to monitor notification calls
    cmd = [
        "dbus-monitor", 
        "interface='org.freedesktop.Notifications',member='Notify'"
    ]
    
    process = subprocess.Popen(
        cmd, 
        stdout=subprocess.PIPE, 
        universal_newlines=True
    )
    
    current_notification = {}
    arg_index = 0
    capture_mode = False
    
    print("Starting notification logger...")
    
    # We parse the output of dbus-monitor line by line.
    # Structure of Notify call:
    # 0: app_name (string)
    # 1: replaces_id (uint32)
    # 2: app_icon (string)
    # 3: summary (string)
    # 4: body (string)
    # ... others ignored for now
    
    for line in process.stdout:
        line = line.strip()
        
        if line.startswith("method call"):
            # New notification starting
            capture_mode = True
            current_notification = {
                "timestamp": datetime.now().strftime("%H:%M"),
                "app": "Unknown",
                "summary": "",
                "body": ""
            }
            arg_index = 0
            continue
            
        if not capture_mode:
            continue
            
        # Parse arguments based on position
        if line.startswith("string"):
            content = clean_dbus_string(line)
            
            if arg_index == 0:
                current_notification["app"] = content
            elif arg_index == 2:
                # Icon, ignore or store if we want
                pass
            elif arg_index == 3:
                current_notification["summary"] = content
            elif arg_index == 4:
                current_notification["body"] = content
                
                # After body, we have the core info. Save it.
                # (We ignore hints/actions for simple logging)
                history = load_history()
                
                # Deduplicate simplistic check (swaync might spam updates)
                if not history or history[0]["summary"] != current_notification["summary"] or \
                   history[0]["body"] != current_notification["body"]:
                    
                    history.insert(0, current_notification)
                    save_history(history)
                    print(f"Logged: {current_notification['summary']}")
                
                capture_mode = False
                
            arg_index += 1
            
        elif line.startswith("uint32"):
            arg_index += 1

if __name__ == "__main__":
    try:
        run_logger()
    except KeyboardInterrupt:
        pass

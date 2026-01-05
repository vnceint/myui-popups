#!/usr/bin/env python3
"""
MyUI Popups Manager
===================

A simple dispatcher that launches the popup using the 'only-one-active.sh'
script. This ensures mutual exclusion and auto-closing behavior are handled
reliably by the shell scripts.

Usage:
    ./manager.py brightness
    ./manager.py volume
    ./manager.py network
"""

import sys
import subprocess
from pathlib import Path

def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <popup_name>")
        print("Available: brightness, volume, battery, systeminfo, bluetooth, network, showcase")
        sys.exit(1)

    popup_name = sys.argv[1]
    
    # Get the directory of the manager script
    manager_dir = Path(__file__).parent.resolve()
    
    # Path to the shell script that handles launching
    launcher_script = manager_dir / "scripts/only-one-active.sh"

    # List of valid popups to prevent running arbitrary commands
    valid_popups = [
        "brightness", "volume", "battery", "systeminfo", 
        "bluetooth", "network", "showcase", "notifications",
        "calendar", "processes", "inactive_processes"
    ]

    if popup_name in valid_popups:
        if launcher_script.exists():
            # Launch the shell script
            # We use Popen so the manager can exit immediately without waiting.
            try:
                subprocess.Popen([str(launcher_script), popup_name], 
                                 stdout=subprocess.DEVNULL, 
                                 stderr=subprocess.DEVNULL)
            except Exception as e:
                print(f"Error launching script: {e}")
                sys.exit(1)
        else:
            print(f"Error: Launcher script not found at '{launcher_script}'")
            sys.exit(1)
    else:
        print(f"Error: Unknown popup '{popup_name}'")
        print(f"Available: {', '.join(valid_popups)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
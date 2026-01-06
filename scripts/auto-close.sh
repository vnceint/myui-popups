#!/bin/bash

# Script to auto-close a window when it loses focus, but only after it has been focused TWICE.
# Usage: ./auto-close.sh <app_id> <pid>
# Example: ./auto-close.sh myui.battery 1234

APP_ID=$1
PID=$2
TIMEOUT=0.6

if [ -z "$APP_ID" ] || [ -z "$PID" ]; then
    echo "Usage: $0 <app_id> <pid>"
    exit 1
fi

focus_count=0
last_was_focused=0

# Loop while the process is running
while kill -0 "$PID" 2>/dev/null; do
    # Get active window class using hyprctl and jq for reliability
    ACTIVE_CLASS=$(hyprctl activewindow -j 2>/dev/null | jq -r ".class" 2>/dev/null)
    
    if [[ "$ACTIVE_CLASS" == "$APP_ID" ]]; then
        # If we are transitioning from Not Focused -> Focused
        if [[ "$last_was_focused" -eq 0 ]]; then
            focus_count=$((focus_count + 1))
        fi
        last_was_focused=1
    else
        # Not focused
        last_was_focused=0
        
        # Only auto-close if we have been focused at least TWICE
        if [[ "$focus_count" -ge 2 ]]; then
            # Start the timeout.
            sleep "$TIMEOUT"
            
            # Check if process is still running
            if ! kill -0 "$PID" 2>/dev/null; then
                exit 0
            fi
            
            # Check focus again
            ACTIVE_CLASS_NOW=$(hyprctl activewindow -j 2>/dev/null | jq -r ".class" 2>/dev/null)
            
            if [[ "$ACTIVE_CLASS_NOW" != "$APP_ID" ]]; then
                # Still not focused. Close the application.
                kill "$PID"
                exit 0
            fi
        fi
    fi
    
    # Check frequency
    sleep 0.2
done
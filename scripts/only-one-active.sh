#!/bin/bash

# Script to ensure only one popup is active at a time.
# Usage: ./only-one-active.sh <widget_name>
# Example: ./only-one-active.sh battery

WIDGET=$1
SCRIPT_DIR="$HOME/.config/waybar_popups/popups"
POPUP_SCRIPT="${SCRIPT_DIR}/${WIDGET}_popup.py"
APP_ID="myui.${WIDGET}"
AUTO_CLOSE_SCRIPT="$HOME/.config/waybar_popups/scripts/auto-close.sh"

if [ -z "$WIDGET" ]; then
    echo "Usage: $0 <widget_name>"
    exit 1
fi

if [ ! -f "$POPUP_SCRIPT" ]; then
    echo "Error: Popup script not found: $POPUP_SCRIPT"
    exit 1
fi

# Ensure notification logger is running
LOGGER_SCRIPT="$HOME/.config/waybar_popups/scripts/notification_logger.py"
if ! pgrep -f "python $LOGGER_SCRIPT" > /dev/null; then
    if [ -f "$LOGGER_SCRIPT" ]; then
        python "$LOGGER_SCRIPT" > /dev/null 2>&1 &
    fi
fi

# Check if this specific widget is already running
# We match the full path to avoid false positives
if pgrep -f "python $POPUP_SCRIPT" > /dev/null; then
    echo "$WIDGET is already running. Ignoring request."
    exit 0
fi

# Mutual Exclusion: Kill ALL other running popups in the directory
# This ensures only one exists.
pkill -f "python $SCRIPT_DIR/"

# Start the requested widget
# We run it in background and detach
python "$POPUP_SCRIPT" > /dev/null 2>&1 &
PID=$!

# Start the auto-close monitor
if [ -f "$AUTO_CLOSE_SCRIPT" ]; then
    "$AUTO_CLOSE_SCRIPT" "$APP_ID" "$PID" > /dev/null 2>&1 &
fi

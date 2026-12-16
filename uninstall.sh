#!/bin/bash
# Stops the QFX watcher. Keeps ~/.qfx-watch (config + log); delete it manually if you want.
LABEL="com.qfxwatch.doomsday"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
echo "QFX watcher stopped and removed from launchd."

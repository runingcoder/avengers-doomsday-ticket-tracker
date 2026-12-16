#!/bin/bash
# Double-click to acknowledge the Avengers: Doomsday alert (stops the reminders).
python3 "$HOME/.qfx-watch/qfx_watch.py" ack
echo; read -n 1 -s -r -p "Press any key to close..."

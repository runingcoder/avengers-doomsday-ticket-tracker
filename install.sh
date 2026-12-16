#!/bin/bash
# Installs the QFX watcher: copies the script to ~/.qfx-watch and schedules it every 5 min via launchd.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.qfx-watch"
LABEL="com.qfxwatch.doomsday"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PY="$(command -v python3)"

mkdir -p "$DEST" "$HOME/Library/LaunchAgents"
cp "$SRC/qfx_watch.py" "$DEST/qfx_watch.py"

if ! grep -q '"telegram_chat_id": "[0-9-]' "$DEST/config.json" 2>/dev/null; then
  if [ -t 0 ]; then
    echo "Telegram setup. Create a bot first: message @BotFather -> /newbot -> copy the token."
    "$PY" "$DEST/qfx_watch.py" setup || echo "Setup skipped; run: $PY $DEST/qfx_watch.py setup"
  else
    echo "Telegram not set up yet; run: $PY $DEST/qfx_watch.py setup"
  fi
fi

cat > "$PLIST" <<PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>$PY</string><string>$DEST/qfx_watch.py</string><string>loop</string></array>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DEST/watch.log</string>
  <key>StandardErrorPath</key><string>$DEST/watch.log</string>
</dict>
</plist>
PLISTEOF

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed. Replies to Telegram instantly, checks QFX every 5 minutes. Log: $DEST/watch.log"

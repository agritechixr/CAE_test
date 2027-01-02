#!/bin/bash
# Install (or update) the daily "finish your test" email: LaunchAgent com.agriengg.unfinished runs
# app.unfinished_mail every day at 19:00. It takes the database address from the weekly email's LaunchAgent
# (com.agriengg.weekly), so that one must be installed first. Run again after changing the time.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
plist=$HOME/Library/LaunchAgents/com.agriengg.unfinished.plist
weekly=$HOME/Library/LaunchAgents/com.agriengg.weekly.plist
log=$HOME/agriengg-server/logs/unfinished.log
mkdir -p "$HOME/agriengg-server/logs"
db=$(/usr/libexec/PlistBuddy -c "Print :EnvironmentVariables:DATABASE_URL" "$weekly")
cat > "$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.agriengg.unfinished</string>
  <key>ProgramArguments</key><array><string>$root/backend/.venv/bin/python</string><string>-m</string><string>app.unfinished_mail</string></array>
  <key>WorkingDirectory</key><string>$root/backend</string>
  <key>EnvironmentVariables</key><dict><key>DATABASE_URL</key><string>$db</string><key>PYTHONPATH</key><string>$root/backend</string></dict>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>19</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$log</string>
  <key>StandardErrorPath</key><string>$log</string>
</dict>
</plist>
EOF
chmod 600 "$plist"
launchctl bootout "gui/$(id -u)/com.agriengg.unfinished" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$plist"
echo "installed: every day at 19:00 (log $log)"

#!/bin/bash
# Install (or update) the weekly website check: LaunchAgent com.agriengg.sitecheck runs tools.sitecheck every Saturday
# at 06:30 and emails the report to the site inbox. Run again after changing the time.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
plist=$HOME/Library/LaunchAgents/com.agriengg.sitecheck.plist
log=$HOME/agriengg-server/logs/sitecheck.log
mkdir -p "$HOME/agriengg-server/logs"
cat > "$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.agriengg.sitecheck</string>
  <key>ProgramArguments</key><array><string>$root/backend/.venv/bin/python</string><string>-m</string><string>tools.sitecheck</string><string>--email</string></array>
  <key>WorkingDirectory</key><string>$root/backend</string>
  <key>StartCalendarInterval</key><dict><key>Weekday</key><integer>6</integer><key>Hour</key><integer>6</integer><key>Minute</key><integer>30</integer></dict>
  <key>StandardOutPath</key><string>$log</string>
  <key>StandardErrorPath</key><string>$log</string>
</dict>
</plist>
EOF
launchctl bootout "gui/$(id -u)/com.agriengg.sitecheck" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$plist"
echo "installed: every Saturday at 06:30 (log $log)"

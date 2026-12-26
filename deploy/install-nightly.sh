#!/bin/bash
# Install (or update) the nightly release job: copies deploy/nightly-merge.sh to ~/agriengg-server/ and loads the
# LaunchAgent com.agriengg.nightly, which runs it every day at 01:00. Run again after changing the script.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
dest=$HOME/agriengg-server/nightly-merge.sh
plist=$HOME/Library/LaunchAgents/com.agriengg.nightly.plist
mkdir -p "$HOME/agriengg-server/logs"
cp "$here/nightly-merge.sh" "$dest"
chmod 755 "$dest"
cat > "$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.agriengg.nightly</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$dest</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>1</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$HOME/agriengg-server/logs/nightly.log</string>
  <key>StandardErrorPath</key><string>$HOME/agriengg-server/logs/nightly.log</string>
</dict>
</plist>
EOF
launchctl bootout "gui/$(id -u)/com.agriengg.nightly" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$plist"
echo "installed: runs $dest daily at 01:00 (log ~/agriengg-server/logs/nightly.log)"

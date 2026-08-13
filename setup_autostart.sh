#!/bin/bash
# ===================================================================
#               NOVA AUTO-START SERVICE SETUP (macOS)
# ===================================================================
# This script installs Nova as a background service on your Mac so it
# starts automatically on boot without needing to open a terminal.
# ===================================================================

PLIST_PATH="$HOME/Library/LaunchAgents/com.nova.ai.plist"
PROJECT_DIR="/Users/nitish/Developer/nova"

cat <<EOF > "$PLIST_PATH"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.nova.ai</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$PROJECT_DIR/start.sh</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>$PROJECT_DIR</string>
    <key>StandardOutPath</key>
    <string>$PROJECT_DIR/data/nova.log</string>
    <key>StandardErrorPath</key>
    <string>$PROJECT_DIR/data/nova.err</string>
</dict>
</plist>
EOF

launchctl unload "$PLIST_PATH" 2>/dev/null
launchctl load "$PLIST_PATH"

echo "========================================================="
echo "🟢 Nova is now configured to start automatically on Mac boot!"
echo "Service Plist installed at: $PLIST_PATH"
echo "========================================================="

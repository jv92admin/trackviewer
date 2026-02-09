#!/bin/bash
# Install TrackViewer as a boot-on-start kiosk appliance
# Run on the Pi: bash ~/trackviewer/deploy/install-kiosk.sh

set -e

echo "=== Installing TrackViewer Appliance Mode ==="

# 1. Install systemd service (auto-start backend)
echo "Installing systemd service..."
sudo cp ~/trackviewer/deploy/trackviewer.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable trackviewer.service
sudo systemctl start trackviewer.service

# 2. Install Chromium kiosk autostart (fullscreen UI on login)
echo "Installing Chromium kiosk autostart..."
mkdir -p ~/.config/autostart
cp ~/trackviewer/deploy/trackviewer-kiosk.desktop ~/.config/autostart/

# 3. Install unclutter to hide mouse cursor
echo "Installing unclutter (hides cursor)..."
sudo apt-get install -y unclutter

# 4. Add unclutter to autostart
cat > ~/.config/autostart/unclutter.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=Unclutter
Exec=unclutter -idle 0.5 -root
Hidden=false
NoDisplay=false
EOF

# 5. Disable screen blanking / screensaver
echo "Disabling screen blanking..."
mkdir -p ~/.config/lxsession/LXDE-pi
cat > ~/.config/lxsession/LXDE-pi/autostart << 'EOF'
@lxpanel --profile LXDE-pi
@pcmanfm --desktop --profile LXDE-pi
@unclutter -idle 0.5 -root
@xset s off
@xset -dpms
@xset s noblank
EOF

echo ""
echo "=== Done! ==="
echo "TrackViewer service: sudo systemctl status trackviewer"
echo "Reboot to see full kiosk mode: sudo reboot"

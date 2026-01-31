# Raspberry Pi Setup Guide — TrackViewer

First-time Pi setup for someone who's never used one before.

## What's in the Vilros Kit

- Raspberry Pi 4 board
- Power supply (USB-C)
- microSD card (may be pre-loaded with NOOBS/Pi OS)
- Case + heatsinks + fan (install these first — follow the included diagram)
- HDMI cable (micro-HDMI to HDMI)

## Step 1: Assemble the Pi

1. Stick the heatsinks on the chips (peel and press — there are usually 3)
2. Place the Pi in the case
3. Attach the fan to GPIO pins 4 (5V, red wire) and 6 (GND, black wire)
4. Close the case

## Step 2: Install Raspberry Pi OS

If the SD card is blank or you want a fresh start:

1. On your Windows PC, download **Raspberry Pi Imager** from https://www.raspberrypi.com/software/
2. Insert the microSD card into your PC (use an adapter if needed)
3. Open Pi Imager:
   - Choose OS → **Raspberry Pi OS (64-bit)** (the full desktop version)
   - Choose Storage → your microSD card
   - Click the gear icon to pre-configure:
     - Set hostname: `trackviewer`
     - Enable SSH (use password authentication)
     - Set username/password (e.g., `pi` / pick a password)
     - Configure Wi-Fi (enter your SSID and password)
     - Set locale/timezone
   - Click **Write**
4. When done, eject the SD card and insert it into the Pi

## Step 3: First Boot

1. Plug in HDMI cable to TV/monitor (use the micro-HDMI port closest to the USB-C power port)
2. Plug in USB keyboard and mouse
3. Plug in the USB lav mic
4. Plug in the power supply last — the Pi boots automatically when powered

The Pi will boot to the desktop. It may run a first-time setup wizard.

## Step 4: Connect and Update

Open a terminal (black icon in the top bar) and run:

```bash
sudo apt update && sudo apt upgrade -y
```

This may take a while on first run.

## Step 5: Verify the Mic

```bash
# List audio input devices
arecord -l

# Record a 10-second test
arecord -D plughw:1,0 -f cd -d 10 test.wav

# Play it back (plug in headphones or use HDMI audio)
aplay test.wav
```

If `plughw:1,0` doesn't work, check `arecord -l` output for the correct card/device number.

## Step 6: Install TrackViewer Dependencies

```bash
# Python should already be installed. Verify:
python3 --version  # should be 3.10+

# Install pip if not present
sudo apt install python3-pip python3-venv -y

# Install system audio libraries (needed by sounddevice)
sudo apt install libportaudio2 portaudio19-dev -y

# Create a project directory and virtual environment
mkdir ~/trackviewer && cd ~/trackviewer
python3 -m venv .venv
source .venv/bin/activate

# Copy the project files here (via git clone, scp, USB drive, etc.)
# Then install:
pip install -e .
```

## Step 7: Run TrackViewer

```bash
cd ~/trackviewer
source .venv/bin/activate
trackviewer
```

Open Chromium on the Pi and go to `http://localhost:8080`.

## Step 8: Kiosk Mode (Optional — Full-Screen Display)

To auto-start Chromium in full-screen kiosk mode pointing at TrackViewer:

```bash
# Create an autostart script
mkdir -p ~/.config/autostart

cat > ~/.config/autostart/trackviewer-ui.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=TrackViewer UI
Exec=chromium-browser --kiosk --noerrdialogs --disable-infobars http://localhost:8080
X-GNOME-Autostart-enabled=true
EOF
```

## Step 9: Auto-Start TrackViewer on Boot

Create a systemd service:

```bash
sudo tee /etc/systemd/system/trackviewer.service << 'EOF'
[Unit]
Description=TrackViewer Music Recognition
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/trackviewer
ExecStart=/home/pi/trackviewer/.venv/bin/trackviewer
Restart=on-failure
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable trackviewer
sudo systemctl start trackviewer
```

## Troubleshooting

**Mic not detected:**
- Unplug and replug the USB mic
- Run `lsusb` to check if it appears
- Run `arecord -l` to see audio devices

**No sound in test recording:**
- Make sure the mic is not muted: `alsamixer` (press F6 to select the USB device)
- Try a different USB port

**Can't connect to Wi-Fi:**
- Run `sudo raspi-config` → System Options → Wireless LAN

**Pi won't boot:**
- Re-flash the SD card with Pi Imager
- Make sure you're using a good power supply (the official one or the Vilros one)

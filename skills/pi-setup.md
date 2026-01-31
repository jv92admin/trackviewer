# Raspberry Pi Setup Guide — TrackViewer

First-time Pi setup for someone who's never used one before.

## What You Need

- Raspberry Pi 4 (Vilros kit)
- USB lav mic (MAONO)
- HDMI cable (micro-HDMI to HDMI) — included in kit
- TV or monitor
- USB keyboard + mouse (just for initial setup, can remove later)
- Your Wi-Fi name and password

## Step 1: Assemble the Pi

1. Stick the heatsinks on the chips (peel and press — there are usually 3)
2. Place the Pi in the case
3. Attach the fan to GPIO pins 4 (5V, red wire) and 6 (GND, black wire)
4. Close the case
5. Do NOT plug in power yet

## Step 2: Flash the SD Card (on your Windows PC)

1. Download **Raspberry Pi Imager** from https://www.raspberrypi.com/software/
2. Insert the microSD card into your PC (use an adapter if needed)
3. Open Pi Imager:
   - Choose OS → **Raspberry Pi OS (64-bit)** (the full desktop version)
   - Choose Storage → your microSD card
   - **Click the gear icon** (bottom right) to pre-configure — this saves a lot of time:
     - Set hostname: `trackviewer`
     - Enable SSH: **Yes** (use password authentication)
     - Set username: `pi`
     - Set password: (pick something you'll remember)
     - Configure Wi-Fi: enter your network name + password
     - Set locale/timezone to your region
   - Click **Write** and wait for it to finish
4. Eject the SD card and insert it into the Pi (slot is on the underside)

## Step 3: First Boot

Plug things in this order:

1. HDMI cable to TV/monitor (use the **micro-HDMI port closest to the USB-C power port**)
2. USB keyboard and mouse
3. USB lav mic
4. **Power supply last** — the Pi boots automatically when powered

You should see a desktop appear. It may run a first-time setup wizard — follow the prompts.

## Step 4: Open a Terminal and Update

Click the black terminal icon in the top bar, then run:

```bash
sudo apt update && sudo apt upgrade -y
```

This will download updates. Could take 5-15 minutes on first run. Let it finish.

## Step 5: Verify the Mic Works

```bash
# List audio input devices — look for your USB mic
arecord -l

# You should see something like:
# card 1: Microphone [USB Microphone], device 0: USB Audio [USB Audio]

# Record a 10-second test (adjust card number if needed)
arecord -D plughw:1,0 -f cd -d 10 test.wav

# Play it back through HDMI
aplay test.wav
```

If `plughw:1,0` doesn't work, check `arecord -l` output — the card number might be different. Use `plughw:CARD_NUMBER,0`.

**Important:** You should hear your recording clearly. If it's silent or very quiet:
- Run `alsamixer`, press F6, select the USB mic device, and turn up the capture volume
- Try a different USB port

## Step 6: Install TrackViewer

```bash
# Check Python version (Pi OS 64-bit should have 3.11)
python3 --version

# Install system dependencies
sudo apt install -y python3-pip python3-venv libportaudio2 portaudio19-dev git

# Clone the project (or use scp — see below)
git clone <YOUR_REPO_URL> ~/trackviewer
cd ~/trackviewer

# Create virtual environment and install
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Alternative: Copy from your PC via SCP

If you don't have a git remote yet, copy directly from your PC:

```bash
# Run this on your WINDOWS PC (in PowerShell/cmd):
# First, find the Pi's IP address. On the Pi, run: hostname -I
# Then from Windows:
scp -r C:\Projects\trackviewer pi@PI_IP_ADDRESS:~/trackviewer
```

Then on the Pi:
```bash
cd ~/trackviewer
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Step 7: Find the Right Mic Device

This is the step that tripped us up on Windows — we need to point TrackViewer at the correct mic.

```bash
cd ~/trackviewer
source .venv/bin/activate

# List audio devices as sounddevice sees them
python3 -c "
import sounddevice as sd
for i, d in enumerate(sd.query_devices()):
    if d['max_input_channels'] > 0:
        print(f'  Device {i}: {d[\"name\"]}')
"

# Test each one — play music from your phone near the mic during this:
python3 -c "
import sounddevice as sd
import numpy as np
import time

print('Testing mic devices — play music near the mic NOW...')
time.sleep(2)

for i, d in enumerate(sd.query_devices()):
    if d['max_input_channels'] > 0:
        try:
            rec = sd.rec(int(16000*2), samplerate=16000, channels=1, device=i, dtype='float32')
            sd.wait()
            rms = float(np.sqrt(np.mean(rec**2)))
            status = '<< USE THIS ONE' if rms > 0.005 else ''
            print(f'  Device {i}: {d[\"name\"][:40]:40s} RMS={rms:.6f} {status}')
        except:
            pass
"
```

Note the device number that shows signal. You'll use it in the next step.

## Step 8: Configure and Run

Create a `.env` file with your mic device:

```bash
cd ~/trackviewer

cat > .env << 'EOF'
MIC_DEVICE=1
VOLUME_THRESHOLD=0.005
RECOGNITION_INTERVAL=30
WEB_PORT=8080
EOF
```

Change `MIC_DEVICE=1` to whatever device number showed signal in Step 7.

Now run it:

```bash
source .venv/bin/activate
trackviewer
```

Open Chromium on the Pi and go to `http://localhost:8080`. Play music near the mic — you should see track identification within 30-60 seconds.

## Step 9: Auto-Start on Boot (do this once it's working)

### Start TrackViewer automatically:

```bash
sudo tee /etc/systemd/system/trackviewer.service << 'EOF'
[Unit]
Description=TrackViewer Music Recognition
After=network.target sound.target

[Service]
User=pi
WorkingDirectory=/home/pi/trackviewer
ExecStart=/home/pi/trackviewer/.venv/bin/trackviewer
Restart=on-failure
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable trackviewer
sudo systemctl start trackviewer
```

### Start the UI in full-screen kiosk mode:

```bash
mkdir -p ~/.config/autostart

cat > ~/.config/autostart/trackviewer-ui.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=TrackViewer UI
Exec=chromium-browser --kiosk --noerrdialogs --disable-infobars --disable-session-crashed-bubble http://localhost:8080
X-GNOME-Autostart-enabled=true
EOF
```

Now when you reboot, TrackViewer starts automatically and the browser opens full-screen.

### Check if it's running:

```bash
sudo systemctl status trackviewer
# or check the logs:
journalctl -u trackviewer -f
```

## Step 10: Place It Near Your Record Player

- Position the USB mic near your speakers (within a few feet works)
- The mic picks up room audio — it doesn't need to be touching the speaker
- Start a record, and within 30-60 seconds the display should show the track
- When the track changes (silence between songs), it auto-detects the drop and re-identifies faster

## Troubleshooting

**Mic not detected:**
- Unplug and replug the USB mic
- Run `lsusb` to check if it appears
- Run `arecord -l` to see audio devices
- Try a different USB port

**No sound in test recording:**
- Run `alsamixer` → press F6 → select USB mic → turn up capture volume
- Some USB mics need a specific USB port (try USB 2.0 vs 3.0)

**TrackViewer starts but never identifies tracks:**
- Check RMS values in the logs: `journalctl -u trackviewer -f`
- If RMS is always 0.0000, wrong mic device — go back to Step 7
- If RMS is above threshold but no matches, try moving mic closer to speakers
- Lower the threshold: edit `.env` and set `VOLUME_THRESHOLD=0.002`

**Can't connect to Wi-Fi:**
- Run `sudo raspi-config` → System Options → Wireless LAN
- Or edit directly: `sudo nano /etc/wpa_supplicant/wpa_supplicant.conf`

**Pi won't boot:**
- Re-flash the SD card with Pi Imager
- Make sure you're using the power supply from the kit (not a random USB-C cable)

**Want to SSH from your PC instead of using keyboard/mouse:**
- Find Pi IP: on the Pi run `hostname -I`, or check your router's device list
- From Windows: `ssh pi@PI_IP_ADDRESS`
- From then on you can do everything remotely

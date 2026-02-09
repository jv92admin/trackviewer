# Runtime & Pi Deployment

## Development (Windows/Mac)

```bash
git clone <repo>
cd trackviewer
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -e .
trackviewer
# Open http://localhost:8080
```

## Raspberry Pi Setup

### Hardware
- Raspberry Pi 4 (2GB+ RAM)
- USB lav mic (MAONO or similar)
- HDMI cable to TV/monitor
- Power supply (USB-C, 3A)
- MicroSD card (16GB+) with Raspberry Pi OS (Desktop version)

### Initial Setup
1. Flash Raspberry Pi OS (with Desktop) to SD card
2. Boot, connect keyboard/monitor, configure Wi-Fi
3. Enable SSH: `sudo raspi-config` → Interface Options → SSH

### Deploy from Dev Machine
```bash
scp -r pyproject.toml trackviewer/ .env.pi deploy/ pi@<PI_IP>:~/trackviewer/
ssh pi@<PI_IP>
```

### Install on Pi
```bash
cd ~/trackviewer
sudo apt update && sudo apt install -y python3-dev python3-venv libportaudio2
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install audioop-lts  # needed if Python 3.13+
cp .env.pi .env
```

### Configuration (.env)

| Variable               | Default | Pi Recommended | Description                        |
|------------------------|---------|----------------|------------------------------------|
| `SAMPLE_RATE`          | 16000   | 44100          | USB mics often only support 44100  |
| `VOLUME_THRESHOLD`     | 0.02    | 0.003          | Lower for quieter USB lav mics     |
| `WEB_PORT`             | 8080    | 8080           | Web UI port                        |
| `RECOGNITION_INTERVAL` | 30      | 30             | Seconds between recognition polls  |
| `SNIPPET_LENGTH`       | 8       | 8              | Seconds of audio per snippet       |
| `MIC_DEVICE`           | None    | None           | sounddevice device index (auto)    |

### Finding the Right Mic Device
```bash
# List ALSA devices
arecord -l

# List sounddevice devices (in Python)
python3 -c "import sounddevice; print(sounddevice.query_devices())"
```

If the wrong mic is selected, set `MIC_DEVICE=<index>` in `.env`.

### Appliance Mode (Auto-Start + Kiosk)

Run the install script:
```bash
bash ~/trackviewer/deploy/install-kiosk.sh
sudo reboot
```

This sets up:
- **systemd service** — `trackviewer` starts on boot, restarts on crash
- **Chromium kiosk** — fullscreen browser, no URL bar, no cursor
- **Screen blanking disabled** — display stays on

#### Managing the Service
```bash
sudo systemctl status trackviewer    # check status
sudo systemctl restart trackviewer   # restart
sudo systemctl stop trackviewer      # stop
journalctl -u trackviewer -f         # live logs
```

### Changing Wi-Fi
```bash
sudo raspi-config
# System Options → Wireless LAN → enter SSID + password

# Or via command line:
sudo nmcli dev wifi connect "WIFI_NAME" password "PASSWORD"
```

### Safe Shutdown
```bash
sudo shutdown now
# Wait for green LED to stop blinking, then unplug
```

## Files

```
deploy/
├── trackviewer.service         # systemd unit file
├── trackviewer-kiosk.desktop   # Chromium autostart entry
└── install-kiosk.sh            # One-command installer
.env.pi                         # Pi-specific env template
pi-setup.sh                     # Quick mic-test + start script
```

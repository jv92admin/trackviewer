#!/bin/bash
# Quick Pi setup - run this after scp'ing files over
cd ~/trackviewer

# Copy .env from example
cp .env.example .env

# List mic devices
echo "=== Mic devices ==="
.venv/bin/python3 -c "
import sounddevice as sd
for i, d in enumerate(sd.query_devices()):
    if d['max_input_channels'] > 0:
        print(f'  Device {i}: {d[\"name\"]}')
"

echo ""
echo "=== Starting TrackViewer with default mic ==="
echo "Open Chromium and go to http://localhost:8080"
echo "Press Ctrl+C to stop"
echo ""

.venv/bin/trackviewer

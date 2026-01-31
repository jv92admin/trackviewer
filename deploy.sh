#!/bin/bash
# Deploy TrackViewer to a Raspberry Pi over SSH.
# Usage: ./deploy.sh pi@192.168.1.XX
#
# Run this from your PC (Git Bash, WSL, or similar).
# Requires: ssh, scp

set -e

if [ -z "$1" ]; then
    echo "Usage: ./deploy.sh USER@PI_IP"
    echo "  e.g. ./deploy.sh pi@192.168.1.42"
    exit 1
fi

PI="$1"
REMOTE_DIR="~/trackviewer"

echo "=== Deploying TrackViewer to $PI ==="

# Sync project files (exclude dev/cache stuff)
echo ">> Copying files..."
rsync -avz --delete \
    --exclude '.venv' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude '.git' \
    --exclude 'cache' \
    --exclude '.env' \
    --exclude '*.egg-info' \
    ./ "$PI:$REMOTE_DIR/"

echo ">> Installing on Pi..."
ssh "$PI" << 'REMOTE'
cd ~/trackviewer

# Install system deps if missing
sudo apt install -y python3-pip python3-venv libportaudio2 portaudio19-dev 2>/dev/null || true

# Create venv if it doesn't exist
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install -e . --quiet

# Create .env from example if it doesn't exist
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo ">>> Created .env from template. Edit it to set MIC_DEVICE:"
    echo ">>>   nano ~/trackviewer/.env"
fi

echo ""
echo "=== Deploy complete! ==="
echo "To run:  cd ~/trackviewer && source .venv/bin/activate && trackviewer"
echo "To find mic device: python3 -c \"import sounddevice as sd; [print(f'  {i}: {d[\\\"name\\\"]}') for i,d in enumerate(sd.query_devices()) if d['max_input_channels']>0]\""
REMOTE

echo ""
echo "=== Done! SSH in and run TrackViewer: ==="
echo "  ssh $PI"
echo "  cd ~/trackviewer && source .venv/bin/activate && trackviewer"

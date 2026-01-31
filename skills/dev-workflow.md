# Development Workflow

## Local Development (Windows)

You can develop and test most of the app on Windows without the Pi.

### Setup

```bash
cd c:\Projects\trackviewer
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

### Running Locally

```bash
trackviewer
```

This will:
- Start capturing from your default mic (laptop mic works for testing)
- Start the web UI at http://localhost:8080
- Begin recognition every 30 seconds

Play music from your phone/speakers near the mic to test recognition.

### Testing Without a Mic

For development without audio hardware, you can modify `MIC_DEVICE` in `.env` or test individual components:

```python
# Test recognition with a WAV file
import asyncio
from trackviewer.recognition.shazam_recognizer import ShazamRecognizer

async def test():
    r = ShazamRecognizer()
    with open("test_audio.wav", "rb") as f:
        result = await r.recognize(f.read())
    print(result)

asyncio.run(test())
```

### Deploying to Pi

Option A — Git:
```bash
# On Pi:
git clone <your-repo-url> ~/trackviewer
cd ~/trackviewer && pip install -e .
```

Option B — SCP:
```bash
# From Windows (get Pi IP from router or `hostname -I` on Pi):
scp -r c:\Projects\trackviewer pi@<pi-ip>:~/trackviewer
```

## Key Files to Edit

- **Recognition logic**: `trackviewer/recognition/shazam_recognizer.py`
- **Timing/intervals**: `trackviewer/config.py` or `.env`
- **UI look & feel**: `trackviewer/web/static/index.html`
- **Main loop logic**: `trackviewer/main.py`

## Adding a New Recognizer

1. Create `trackviewer/recognition/my_recognizer.py`
2. Implement the `Recognizer` base class from `base.py`
3. Update `main.py` to use it based on `settings.recognizer`

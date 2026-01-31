# TrackViewer

Music recognition display for Raspberry Pi. Listens to music playing from speakers via a USB mic, identifies the track, and shows album art + metadata + QR code on a display.

## Architecture

Single Python async app with three concurrent loops:

1. **Audio Capture** — USB mic → rolling ring buffer (sounddevice)
2. **Recognition Loop** — every 30s, grab snippet → ShazamIO → deduplicate → update state
3. **Web UI** — FastAPI + WebSocket pushes NowPlayingState to browser at ~10 FPS

## Project Structure

```
trackviewer/
├── __init__.py
├── config.py            # Pydantic settings, env var overrides
├── models.py            # TrackMatch, NowPlayingState, AppState enum
├── main.py              # Orchestrator — wires everything, runs the loops
├── metadata.py          # Album art download/cache, QR code generation
├── audio/
│   ├── __init__.py
│   └── capture.py       # Mic capture, ring buffer, RMS gating, FFT
├── recognition/
│   ├── __init__.py
│   ├── base.py          # Abstract Recognizer interface
│   └── shazam_recognizer.py  # ShazamIO implementation
└── web/
    ├── __init__.py
    ├── server.py         # FastAPI app, WebSocket manager
    └── static/
        └── index.html    # Single-page UI (vanilla JS + CSS)
```

## Key Decisions

- **Recognition API**: ShazamIO (free, unofficial) as primary. Recognizer interface allows swapping to ACRCloud or AudD.
- **UI**: Web-based (FastAPI + vanilla JS). Full-screen Chromium kiosk on the Pi.
- **Audio**: `sounddevice` library, 16kHz mono, 1024-sample blocks into a ring buffer.
- **Deduplication**: Same track detected consecutively → no UI flash, just refresh timestamp. Low-confidence matches require 2+ consecutive hits.
- **QR code**: Generated in-memory as base64 PNG data URL. Links to Spotify > Apple Music > Shazam > any available.

## Running

```bash
pip install -e .
trackviewer
# or: python -m trackviewer.main
```

Open http://localhost:8080 in a browser. On Pi, use Chromium in kiosk mode.

## Configuration

All settings via environment variables or `.env` file. See `.env.example`. Key ones:

- `RECOGNITION_INTERVAL` — seconds between attempts (default 30)
- `SNIPPET_LENGTH` — seconds of audio per snippet (default 8)
- `VOLUME_THRESHOLD` — RMS below this skips recognition (default 0.02)
- `MIC_DEVICE` — sounddevice device index (default: system default)
- `WEB_PORT` — UI port (default 8080)

## Hardware

- Raspberry Pi 4 (Vilros kit)
- USB lav mic (MAONO)
- HDMI display (TV/monitor for now)
- Record player with speakers (the mic listens to the room audio)

## Dependencies

Core: `shazamio`, `sounddevice`, `numpy`, `fastapi`, `uvicorn`, `qrcode`, `Pillow`, `aiohttp`

Optional: `acrcloud-sdk-python` (for ACRCloud fallback)

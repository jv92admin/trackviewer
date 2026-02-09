# TrackViewer Roadmap

## ✅ Completed

### MVP (Done)
- [x] Audio capture via USB mic (sounddevice + ring buffer)
- [x] ShazamIO integration for music recognition
- [x] FastAPI + WebSocket real-time UI updates (~10 FPS)
- [x] Album art fetching and local caching
- [x] QR code generation (Spotify/Apple Music/Shazam links)
- [x] Volume-drop detection for faster track change recognition
- [x] Track history (last 20 tracks)
- [x] Basic visualizer (64 FFT bins)
- [x] RMS gating (skip recognition when silent)
- [x] Low-confidence filtering (require consecutive matches)

### Raspberry Pi Deployment (Done)
- [x] Tested on Pi 4 with MAONO USB lav mic
- [x] Sample rate configuration (44100 Hz for USB mics)
- [x] Tuned FFT divisor for quieter mics
- [x] SCP-based deployment workflow
- [x] `.env.pi` template for Pi-specific settings

### Appliance Mode (Ready to Deploy)
- [x] Systemd service file (`deploy/trackviewer.service`)
- [x] Chromium kiosk autostart (`deploy/trackviewer-kiosk.desktop`)
- [x] Install script (`deploy/install-kiosk.sh`)
- [x] Cursor hiding (unclutter)
- [x] Screen blanking disabled
- [ ] **TODO:** Test on Pi after next SCP

---

## 🚧 Phase 1: Smarter Detection

See [docs/01-track-detection.md](docs/01-track-detection.md) for full design.

### State Machine
- [ ] Implement states: IDLE → LISTENING → PLAYING → TRACK_CHANGE
- [ ] Adaptive recognition intervals (faster during changes, slower when stable)
- [ ] Silence timeout (2 min silence → IDLE, stop polling)

### Local Fingerprinting
- [ ] Integrate chromaprint (via pyacoustid)
- [ ] Compare fingerprints between polls
- [ ] Only call Shazam when audio actually changed

### Robustness
- [ ] Recognizer fallback chain (ShazamIO → ACRCloud → AudD)
- [ ] Retry logic with exponential backoff
- [ ] Offline queueing (recognize when connection returns)

---

## 🎨 Phase 2: UI & Experience

See [docs/03-ui-design.md](docs/03-ui-design.md) for full design.

### Transitions
- [ ] Smooth album art crossfade
- [ ] Staggered text animations (title → artist → album)
- [ ] Track history entrance animations

### UI Modes
- [ ] **Retro** — 8-bit aesthetic, pixel fonts, chunky bars, CRT scanlines
- [ ] **Flow** — Gradients, glow effects, colors from album art
- [ ] **Minimal** — Clean default (polish current UI)
- [ ] Mode switcher (settings or gesture)

### Idle State
- [ ] Screensaver after extended silence
- [ ] Dim display, ambient animation
- [ ] Wake on audio or touch

### Touchscreen
- [ ] Tap to wake from idle
- [ ] Swipe through history
- [ ] Settings panel

---

## 🔌 Phase 3: Integrations

See [docs/04-plugins-apis.md](docs/04-plugins-apis.md) for full design.

### Spotify
- [ ] OAuth2 PKCE flow (scan QR to authorize)
- [ ] "Add to Liked Songs" button
- [ ] "Add to Playlist" (select playlist)

### Persistence
- [ ] SQLite track history
- [ ] Export to JSON/CSV
- [ ] Query history ("what played last Friday?")

### Other Services
- [ ] YouTube Music links
- [ ] Last.fm scrobbling
- [ ] Home Assistant integration (MQTT sensor)

---

## 💡 Ideas / Maybe Later

- [ ] Multi-room support (multiple Pis, shared dashboard)
- [ ] "What was that song?" button (force immediate recognition)
- [ ] Album art color extraction for dynamic theming
- [ ] Lyrics display (Genius API or similar)
- [ ] Party mode — guests scan QR to see live track feed on phone
- [ ] Pi 3 compatibility testing
- [ ] Alternative displays (e-ink, LED matrix)

---

## Documentation

- [CLAUDE.md](CLAUDE.md) — Project overview and architecture
- [docs/01-track-detection.md](docs/01-track-detection.md) — Detection logic design
- [docs/02-runtime-setup.md](docs/02-runtime-setup.md) — Dev setup and Pi deployment
- [docs/03-ui-design.md](docs/03-ui-design.md) — UI modes and transitions
- [docs/04-plugins-apis.md](docs/04-plugins-apis.md) — APIs and integrations

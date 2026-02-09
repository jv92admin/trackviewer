# Plugins, APIs & Compatibility

## Recognition APIs

### ShazamIO (Current — Primary)
- **Cost:** Free (unofficial reverse-engineered API)
- **Reliability:** Good, but no SLA — could break if Shazam changes their API
- **Database:** Massive (Shazam's full catalog)
- **Returns:** Title, artist, album art URL, Shazam link, Apple Music link, Spotify URI
- **Latency:** ~1-3 seconds
- **Risk:** Could be rate-limited or blocked. No official support.

### ACRCloud (Planned — Fallback)
- **Cost:** Paid (free tier: 500 req/day)
- **Reliability:** High, official API with SLA
- **Database:** Large, includes TV/ads/custom audio
- **Returns:** Title, artist, album, release date, external links, duration, offset
- **Latency:** ~1-2 seconds
- **Setup:** Requires account, API key in `.env`

### AudD (Planned — Fallback)
- **Cost:** Paid (~$2/month for 300 req/day)
- **Reliability:** High
- **Database:** Good coverage, especially for newer releases
- **Returns:** Title, artist, album, links (Spotify, Apple Music, Deezer)
- **Latency:** ~1-3 seconds
- **Setup:** Requires API token in `.env`

### Fallback Strategy
```
ShazamIO → (3 consecutive failures) → ACRCloud → (3 failures) → AudD
                                                                   ↓
                                                              all failed → NO_MATCH
Reset back to ShazamIO after 5 minutes
```

The `Recognizer` abstract base class already supports this. Need orchestration in `main.py` to chain them.

---

## Streaming Service Integrations

### Spotify (Planned — Phase 4)
- **OAuth2 PKCE flow** — user authorizes on their phone
- **Capabilities:**
  - "Add to Liked Songs"
  - "Add to Playlist" (user selects which playlist)
  - Get Spotify URI from ShazamIO match → deep link
  - Fetch richer metadata (audio features, popularity, related artists)
- **API:** Spotify Web API (`spotipy` Python library)
- **Auth flow:**
  1. QR code on TV → user scans → Spotify login on phone
  2. Callback to TrackViewer → store refresh token
  3. Token refreshes automatically
- **Scopes needed:** `user-library-modify`, `playlist-modify-public`, `playlist-modify-private`

### YouTube Music (Planned — Phase 4)
- **Capabilities:**
  - Link to song on YouTube Music
  - "Add to Playlist" (if authenticated)
- **API:** YouTube Data API v3 (or `ytmusicapi` unofficial)
- **Note:** Official API is limited for YouTube Music specifically. `ytmusicapi` is more capable but unofficial.

### Apple Music
- **Capabilities:**
  - Deep link to song (already available from Shazam results)
  - MusicKit JS for web playback preview
- **No auth needed for links** — already working via ShazamIO

### Deezer
- **Capabilities:**
  - Deep link (already available from some results)
  - Free API for metadata enrichment
- **No auth needed for links**

---

## Export & Persistence

### Track History (Planned — Phase 4)
- **SQLite** for persistent storage (lightweight, no server needed)
- Schema:
  ```sql
  tracks (
    id INTEGER PRIMARY KEY,
    title TEXT,
    artist TEXT,
    album TEXT,
    recognized_at TIMESTAMP,
    confidence REAL,
    source TEXT,
    spotify_uri TEXT,
    album_art_url TEXT
  )
  ```
- Query: "What played last Friday?" "Most played artist?"

### Export Formats
- **JSON** — full track data, machine-readable
- **CSV** — spreadsheet-friendly (title, artist, album, time)
- **Playlist export** — generate Spotify/YouTube playlist from history

---

## Hardware Compatibility

### Microphones Tested
| Mic                  | Sample Rate | Notes                              |
|----------------------|-------------|------------------------------------|
| SteelSeries Arctis   | 16000 Hz    | Works great on Windows             |
| MAONO USB Lav        | 44100 Hz    | Quieter signal, needs lower FFT divisor |

### Platform Support
| Platform          | Status      | Notes                              |
|-------------------|-------------|------------------------------------|
| Windows 10/11     | Working     | Development environment            |
| Raspberry Pi OS   | Working     | Primary deployment target          |
| macOS             | Untested    | Should work (sounddevice supports) |
| Linux (desktop)   | Untested    | Should work                        |

---

## Future Plugin Ideas

### Local Fingerprinting (Chromaprint/AcoustID)
- Compute audio fingerprints locally without calling external APIs
- Compare fingerprints between polls to detect audio changes
- Only call recognition API when fingerprint changes
- Reduces API usage, faster change detection

### Last.fm Scrobbling
- Auto-scrobble identified tracks
- Build listening history on Last.fm profile
- Simple API, just needs API key + session key

### Home Assistant Integration
- Expose current track as a sensor
- Trigger automations ("when music starts, dim lights")
- MQTT or REST API

### Multi-Room
- Multiple Pis in different rooms
- Shared web dashboard showing all rooms
- Central server aggregates state (or peer-to-peer)

## Open Questions

- [ ] Should plugins be hot-loadable or compile-time configured?
- [ ] How do we handle auth tokens securely on the Pi? (encrypted file? env vars?)
- [ ] Rate limiting strategy for free APIs?
- [ ] Should we cache recognition results to avoid re-querying the same audio?

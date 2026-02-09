# UI & Design

## Current UI

Single-page vanilla JS + CSS, served by FastAPI. WebSocket pushes state at ~10 FPS.

**Elements:**
- Visualizer bars (64 FFT bins)
- Now Playing card (album art, title, artist, album)
- QR code (links to Spotify/Apple Music/etc.)
- Track history (last 20 tracks)
- Status indicator (listening/recognizing/matched)

## UI Modes (Planned)

### Retro Mode
- 8-bit / pixel art aesthetic
- Chunky, blocky visualizer bars with pixel edges
- Pixel font (e.g., Press Start 2P, VT323)
- Limited color palette (think NES/Game Boy)
- Album art rendered with pixelation filter
- CRT scanline overlay (CSS effect)
- Transitions: hard cuts, no smooth fades

### Flow Mode
- Smooth gradients, fluid animations
- Visualizer bars with rounded tops, glow effects
- Clean modern typography (Inter, SF Pro)
- Colors extracted from album art (dynamic palette)
- Transitions: crossfade album art, slide text
- Subtle particle effects or waveform background

### Minimal Mode (default?)
- What we have now, polished
- Clean dark theme
- Simple transitions
- Focus on readability

## Transitions Between Tracks

When a new track is identified:
1. Current album art fades/slides out
2. Brief "identifying..." state (optional pulse animation)
3. New album art fades/slides in
4. Text updates with staggered animation (title first, then artist, then album)
5. QR code regenerates

**Timing:** ~500ms total transition, fast enough to feel responsive

## Track History Panel

- Scrollable list below or beside the now-playing card
- Shows: album art thumbnail, title, artist, time identified
- Tap/click to expand (show QR code, links)
- Most recent at top
- Subtle entrance animation for new entries

## Idle / Screensaver State

When no music is playing for extended period:
- Dim the display slightly
- Show a subtle animation (floating logo, clock, ambient particles)
- Snap back to full brightness instantly when music detected

## Layout Considerations

### Landscape (TV/Monitor - primary)
```
┌─────────────────────────────────────────┐
│  ┌──────────┐  Track Title              │
│  │          │  Artist Name              │
│  │ Album Art│  Album • Year             │
│  │          │                           │
│  └──────────┘  [QR Code]               │
│                                         │
│  ▁▂▃▅▇▅▃▂▁▂▃▅▇▅▃▂▁  (visualizer)       │
│                                         │
│  History: Track B | Track A | ...       │
└─────────────────────────────────────────┘
```

### Portrait (Phone browser)
```
┌──────────────────┐
│    Album Art      │
│  (large, square)  │
│                   │
│  Track Title      │
│  Artist Name      │
│                   │
│  ▁▂▃▅▇▅▃▂▁       │
│                   │
│  [QR]  [Links]    │
│                   │
│  History          │
│  - Track B        │
│  - Track A        │
└──────────────────┘
```

## Color Extraction from Album Art

For Flow mode (and potentially others):
- Load album art into a canvas
- Extract dominant colors (2-3)
- Use as background gradient, accent colors, visualizer bar colors
- Fall back to default theme if extraction fails or art is missing

## Tech Stack

Current: Vanilla JS + CSS (no build step, single index.html)

Options for modes:
- **Stay vanilla** — CSS classes per mode, JS switches them. Simple, no deps.
- **Lit / Web Components** — lightweight, no build step needed, encapsulated components
- **Svelte** — small bundle, good animations, but adds build step

Recommendation: Stay vanilla for now. CSS custom properties for theming. JS class toggles for mode switching. Revisit if complexity demands it.

## Open Questions

- [ ] Should modes be switchable at runtime (button/gesture) or config-only?
- [ ] Do we want touch interaction on the Pi display, or pure display-only?
- [ ] Should the phone browser view be a "remote control" too? (skip recognition, switch modes)
- [ ] Party mode: guests scan QR → see live track feed on their phone?

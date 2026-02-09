# Track Detection Logic

## What We Have Today

The current detection is a simple polling loop:

```
Every 30s:
  1. Check RMS volume > threshold → skip if silent
  2. Grab 8s audio snippet from ring buffer
  3. Send to ShazamIO → get match or nothing
  4. Deduplicate (same artist+title = same track, just refresh timestamp)
  5. Low-confidence filter (need 2 consecutive matches if confidence < 0.3)
  6. Volume-drop monitor (separate fast loop, 2x/sec) → triggers early recognition
```

### Current States

```
IDLE → LISTENING → RECOGNIZING → MATCHED
                                → NO_MATCH
                                → ERROR
```

### Current Limitations

- **Fixed 30s polling** — doesn't adapt to what's happening
- **No concept of "a track is playing"** — just "did we match something?"
- **Volume drop is the only fast trigger** — no silence gap detection
- **No handling of continuous albums** — tracks blend together with no gap
- **No noise vs. music distinction** — conversation could trigger recognition
- **Single recognizer** — if Shazam fails, there's no fallback

---

## Proposed Detection State Machine

```
                    ┌──────────────┐
                    │     IDLE     │ No audio above threshold
                    └──────┬───────┘
                           │ audio detected
                           ▼
                    ┌──────────────┐
                    │  LISTENING   │ Audio present, no match yet
                    └──────┬───────┘
                           │ match found
                           ▼
                    ┌──────────────┐
          ┌────────│   PLAYING    │ Track identified, actively playing
          │        └──┬───────┬───┘
          │           │       │
     reconfirm     silence  volume drop / new audio fingerprint
     (same track)  detected   detected
          │           │       │
          │           ▼       ▼
          │    ┌────────────────────┐
          │    │   TRACK_CHANGE    │ Something changed, recognize ASAP
          │    └────────┬──────────┘
          │             │ new match / timeout
          │             ▼
          └────────► PLAYING (new track)
                    or LISTENING (lost track)
```

### Key Scenarios

#### 1. Album playing continuously (no silence)
- Track A is PLAYING
- ShazamIO returns Track B on a regular poll
- Transition: PLAYING → TRACK_CHANGE → PLAYING (Track B)
- The regular poll interval handles this — no silence gap needed

#### 2. Silence gap between songs
- Track A is PLAYING
- RMS drops below threshold for >2 seconds
- Transition: PLAYING → TRACK_CHANGE (immediate recognition attempt)
- If new match → PLAYING (Track B)
- If no match after X seconds → LISTENING

#### 3. Someone skips a track
- Track A is PLAYING
- Volume drops briefly, then rises with different audio
- Volume-drop detector fires → TRACK_CHANGE
- Immediate recognition attempt → PLAYING (Track B)

#### 4. Music stops
- Track A is PLAYING
- RMS drops below threshold
- After a cooldown (e.g., 10s of silence) → IDLE
- Previous track stays in history

#### 5. Conversation over music
- Track A is PLAYING
- Audio is present but recognition fails (voice, not music)
- Stay in PLAYING — don't drop the current track just because one poll failed
- Only transition to LISTENING after N consecutive no-matches

#### 6. Low-confidence match
- Same as today: require 2+ consecutive matches before accepting
- But also: if we're in PLAYING state, a low-confidence match for a *different* track should need higher confirmation than usual (don't jump away from a confirmed track)

---

## Adaptive Recognition Interval

Instead of fixed 30s, the interval should depend on state:

| State         | Interval | Rationale                                    |
|---------------|----------|----------------------------------------------|
| IDLE          | 10s      | Quick to pick up when music starts           |
| LISTENING     | 15s      | Actively trying to get a first match         |
| PLAYING       | 45s      | We know what's playing, just reconfirm       |
| TRACK_CHANGE  | 5s       | Something changed, identify quickly          |
| After failure | 15s      | Back off slightly but keep trying            |

## Track Duration Awareness

ShazamIO sometimes returns `track_duration_s` and `snippet_offset_s`. We could use this:

- If we know a 3:30 song was recognized at 1:00 offset, expect ~2:30 remaining
- Schedule a recognition attempt near the expected end time
- Not reliable (offset isn't always accurate) but useful as a hint

## Recognizer Fallback Chain

```
Primary:   ShazamIO (free, fast)
Fallback:  ACRCloud (paid, more reliable)
Fallback:  AudD (paid, different database)
```

If primary fails 3x in a row, try the next recognizer. The `Recognizer` abstract class already supports this — just need orchestration logic.

## Decisions

### Local Fingerprinting — YES
Use chromaprint (or similar) to compute a short audio fingerprint each poll cycle.
Compare to the previous fingerprint. Only call Shazam when the fingerprint changes.

Benefits:
- Fewer API calls (don't re-query the same song every 30s)
- Faster change detection (fingerprint comparison is instant)
- Works even without internet (detects that audio changed, queues recognition for when online)

Implementation:
- Compute fingerprint from the same snippet we'd send to Shazam
- Store last N fingerprints for comparison
- Threshold for "different enough" — needs tuning, but chromaprint has a match score

### Silence Timeout — 2 Minutes → IDLE

```
Music playing → silence starts
  0-10s:    TRACK_CHANGE — check frequently, could be a gap between songs
  10s-30s:  LISTENING — still polling but at slower rate, could be a record flip
  30s-2min: LISTENING — polling every 15s, waiting for audio to return
  2min+:    IDLE — stop polling, display idle/screensaver state
```

Wake from IDLE:
- **Audio detected** — RMS rises above threshold → back to LISTENING immediately
- **Touchscreen tap** — manual wake (future: touchscreen integration)
- **Web UI button** — "Start Listening" button on the page

This handles the record-flip scenario (~30-60s) without going fully idle.

### Confidence Boost from Multiple Recognizers — NO
Not user-facing value. A high-confidence match from one recognizer is sufficient.
Multiple recognizers are for fallback reliability, not confidence stacking.

## Open Questions

- [ ] Which fingerprinting library? chromaprint (via pyacoustid) vs. dejavu vs. custom FFT hash
- [ ] Fingerprint comparison threshold — how different is "different enough" to trigger re-recognition?
- [ ] Touchscreen interaction model — tap to wake, swipe for history, long-press for settings?

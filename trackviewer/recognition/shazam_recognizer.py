"""ShazamIO-based music recognition (free, unofficial)."""

from __future__ import annotations

import logging
import tempfile
import os

from shazamio import Shazam

from trackviewer.models import ExternalLinks, TrackMatch
from trackviewer.recognition.base import Recognizer

logger = logging.getLogger(__name__)


class ShazamRecognizer(Recognizer):
    """Recognizes music using the ShazamIO library (reverse-engineered Shazam API)."""

    def __init__(self):
        self._shazam = Shazam()

    @property
    def name(self) -> str:
        return "shazam"

    async def recognize(self, audio_wav: bytes) -> TrackMatch | None:
        """Send WAV audio to Shazam and parse the response."""
        # ShazamIO needs a file path, so write to a temp file
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_wav)
                tmp_path = tmp.name

            result = await self._shazam.recognize(tmp_path)
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

        # Parse Shazam response
        matches = result.get("matches", [])
        if not matches:
            logger.debug("Shazam: no matches found")
            return None

        track_data = result.get("track", {})
        if not track_data:
            logger.debug("Shazam: matches found but no track data")
            return None

        # Extract fields
        title = track_data.get("title", "Unknown")
        artist = track_data.get("subtitle", "Unknown")

        # Album info from sections
        album = ""
        release_year = ""
        genre = ""
        for section in track_data.get("sections", []):
            if section.get("type") == "SONG":
                for meta in section.get("metadata", []):
                    meta_title = meta.get("title", "").lower()
                    if "album" in meta_title:
                        album = meta.get("text", "")
                    elif "released" in meta_title or "year" in meta_title:
                        release_year = meta.get("text", "")
                    elif "genre" in meta_title:
                        genre = meta.get("text", "")

        # External links
        links = ExternalLinks()
        # Shazam provides Apple Music and Shazam links
        share = track_data.get("share", {})
        if share.get("href"):
            links.shazam = share["href"]

        # Hub has Apple Music / provider links
        hub = track_data.get("hub", {})
        for option in hub.get("options", []):
            actions = option.get("actions", [])
            for action in actions:
                uri = action.get("uri", "")
                if "apple" in option.get("caption", "").lower() or "apple" in uri:
                    links.apple_music = uri

        # Also check url field
        if track_data.get("url"):
            links.shazam = track_data["url"]

        # Album art — Shazam provides images at various sizes
        images = track_data.get("images", {})
        album_art_url = (
            images.get("coverarthq")
            or images.get("coverart")
            or images.get("background")
            or ""
        )

        # Confidence — Shazam matches are typically high-confidence binary
        # Use the match frequency offset as a rough proxy
        confidence = 1.0 if matches else 0.0
        freq_skew = matches[0].get("frequencyskew", 0) if matches else 0
        if abs(freq_skew) > 0.01:
            confidence = 0.7  # slightly lower if there's frequency skew

        # Snippet offset (how far into the track)
        offset_s = matches[0].get("offset", None) if matches else None

        return TrackMatch(
            track_title=title,
            artist_name=artist,
            album_title=album,
            release_year=release_year,
            genre=genre,
            confidence=confidence,
            external_links=links,
            album_art_url=album_art_url,
            source="shazam",
            snippet_offset_s=offset_s,
        )

"""Data models for track matches and app state."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class AppState(str, Enum):
    IDLE = "idle"
    LISTENING = "listening"
    RECOGNIZING = "recognizing"
    MATCHED = "matched"
    NO_MATCH = "no_match"
    ERROR = "error"


class ExternalLinks(BaseModel):
    spotify: str | None = None
    apple_music: str | None = None
    deezer: str | None = None
    shazam: str | None = None
    youtube: str | None = None


class TrackMatch(BaseModel):
    track_title: str
    artist_name: str
    album_title: str = ""
    release_year: str = ""
    genre: str = ""
    confidence: float = 1.0  # 0.0 to 1.0
    recognized_at: datetime = Field(default_factory=datetime.now)
    external_links: ExternalLinks = Field(default_factory=ExternalLinks)
    album_art_url: str = ""
    album_art_local: str = ""  # local cached path
    source: str = ""  # "shazam" | "acr" | "audd"
    track_duration_s: float | None = None  # if known
    snippet_offset_s: float | None = None  # how far into the track the snippet was

    @property
    def display_key(self) -> str:
        """Unique-ish key for deduplication."""
        return f"{self.artist_name.lower()}::{self.track_title.lower()}"

    @property
    def best_link(self) -> str | None:
        """Return the best available external link for QR code."""
        links = self.external_links
        for url in [links.spotify, links.apple_music, links.deezer, links.shazam, links.youtube]:
            if url:
                return url
        return None

    @property
    def confidence_label(self) -> str:
        if self.confidence >= 0.7:
            return "High"
        elif self.confidence >= 0.4:
            return "Medium"
        return "Low"


class NowPlayingState(BaseModel):
    """Full state pushed to the UI via WebSocket."""

    state: AppState = AppState.IDLE
    current_track: TrackMatch | None = None
    volume_level: float = 0.0  # current RMS for visualizer
    fft_data: list[float] = Field(default_factory=list)  # for visualizer bars
    qr_data_url: str = ""  # base64 QR image or data URL
    track_history: list[TrackMatch] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.now)
    error_message: str = ""

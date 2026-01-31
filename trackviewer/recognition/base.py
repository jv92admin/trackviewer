"""Abstract recognizer interface — swap implementations without changing the app."""

from __future__ import annotations

import abc

from trackviewer.models import TrackMatch


class Recognizer(abc.ABC):
    """Base class for music recognition backends."""

    @abc.abstractmethod
    async def recognize(self, audio_wav: bytes) -> TrackMatch | None:
        """Recognize a track from WAV audio bytes.

        Returns a TrackMatch on success, None if no match found.
        Raises on transient errors (caller handles retry).
        """
        ...

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Human-readable name of this recognizer."""
        ...

"""Audio capture from USB mic with ring buffer, RMS gating, and FFT."""

from __future__ import annotations

import asyncio
import io
import logging
import struct
import wave
from collections import deque

import numpy as np

logger = logging.getLogger(__name__)


class AudioCapture:
    """Captures audio from a microphone into a rolling ring buffer.

    Provides snippets for recognition and real-time RMS/FFT for the UI.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        buffer_seconds: int = 30,
        device: int | None = None,
        fft_divisor: float = 256.0,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.buffer_seconds = buffer_seconds
        self.device = device
        self.fft_divisor = fft_divisor

        self._buffer: deque[np.ndarray] = deque(
            maxlen=int(buffer_seconds * sample_rate / 1024)  # chunks of 1024 samples
        )
        self._stream = None
        self._running = False
        self._current_rms: float = 0.0
        self._current_fft: list[float] = []
        self._lock = asyncio.Lock()

        # Volume-drop detection: track rolling RMS to detect track endings
        self._rms_history: deque[float] = deque(maxlen=50)  # ~3 seconds of RMS values
        self._volume_drop_detected = False

    async def start(self) -> None:
        """Start capturing audio from the mic."""
        import sounddevice as sd

        if self._running:
            return

        self._running = True

        def _audio_callback(indata: np.ndarray, frames: int, time_info, status):
            if status:
                logger.warning(f"Audio status: {status}")
            # indata shape: (frames, channels) — flatten to mono
            mono = indata[:, 0].copy()
            self._buffer.append(mono)
            # Compute RMS
            self._current_rms = float(np.sqrt(np.mean(mono**2)))
            self._rms_history.append(self._current_rms)
            # Compute FFT (for visualizer)
            if len(mono) >= 512:
                fft = np.abs(np.fft.rfft(mono[:1024]))
                # Scale by absolute reference so quiet rooms stay flat
                # and loud music shows big bars
                fft = fft[:64] / self.fft_divisor
                fft = np.clip(fft, 0.0, 1.0)
                self._current_fft = fft.tolist()

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="float32",
            blocksize=1024,
            device=self.device,
            callback=_audio_callback,
        )
        self._stream.start()
        logger.info(
            f"Audio capture started (rate={self.sample_rate}, device={self.device})"
        )

    async def stop(self) -> None:
        """Stop capturing."""
        self._running = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        logger.info("Audio capture stopped")

    @property
    def rms(self) -> float:
        """Current RMS volume level."""
        return self._current_rms

    @property
    def fft(self) -> list[float]:
        """Current FFT bins (64 values, 0.0–1.0) for visualizer."""
        return self._current_fft

    def get_snippet_wav(self, seconds: int = 8) -> bytes | None:
        """Extract the last N seconds of audio as WAV bytes.

        Returns None if not enough audio is buffered.
        """
        chunks_needed = int(seconds * self.sample_rate / 1024)
        available = list(self._buffer)

        if len(available) < chunks_needed:
            logger.warning(
                f"Not enough audio buffered ({len(available)}/{chunks_needed} chunks)"
            )
            return None

        # Take the last N chunks
        recent = available[-chunks_needed:]
        audio = np.concatenate(recent)

        # Encode as WAV
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.sample_rate)
            # Convert float32 [-1, 1] to int16
            audio_int16 = (audio * 32767).astype(np.int16)
            wf.writeframes(audio_int16.tobytes())
        return buf.getvalue()

    def check_volume_drop(self, drop_ratio: float = 0.3) -> bool:
        """Detect if volume recently dropped significantly (track ending/changing).

        Returns True once per drop event, then resets.
        Compares recent RMS average to the previous rolling average.
        """
        history = list(self._rms_history)
        if len(history) < 20:
            return False

        # Compare the older half vs the recent half
        midpoint = len(history) // 2
        older_avg = float(np.mean(history[:midpoint]))
        recent_avg = float(np.mean(history[midpoint:]))

        # Drop detected: was loud, now quiet
        if older_avg > 0.005 and recent_avg < older_avg * drop_ratio:
            if not self._volume_drop_detected:
                self._volume_drop_detected = True
                logger.info(
                    f"Volume drop detected (avg {older_avg:.4f} → {recent_avg:.4f})"
                )
                return True
        else:
            self._volume_drop_detected = False

        return False

    def is_audio_active(self, threshold: float = 0.02, min_chunks: int = 2) -> bool:
        """Check if recent audio is above the volume threshold.

        Used for silence gating — skip recognition when nothing is playing.
        """
        recent = list(self._buffer)[-min_chunks:] if self._buffer else []
        if len(recent) < min_chunks:
            return False
        for chunk in recent:
            rms = float(np.sqrt(np.mean(chunk**2)))
            if rms < threshold:
                return False
        return True

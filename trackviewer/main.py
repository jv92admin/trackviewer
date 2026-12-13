"""Main application — orchestrates audio capture, recognition, and UI updates."""

from __future__ import annotations

import asyncio
import logging
import signal
import sys

import uvicorn

from trackviewer.audio.capture import AudioCapture
from trackviewer.config import settings
from trackviewer.metadata import MetadataService
from trackviewer.models import AppState, NowPlayingState, TrackMatch
from trackviewer.recognition.shazam_recognizer import ShazamRecognizer
from trackviewer.web.server import app, manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("trackviewer")


class TrackViewerApp:
    """Main orchestrator — runs the capture/recognition/UI loop."""

    def __init__(self):
        self.audio = AudioCapture(
            sample_rate=settings.sample_rate,
            channels=settings.channels,
            device=settings.mic_device,
            fft_divisor=settings.fft_divisor,
        )
        self.recognizer = ShazamRecognizer()
        self.metadata = MetadataService()

        self._current_track: TrackMatch | None = None
        self._track_history: list[TrackMatch] = []
        self._last_display_key: str = ""
        self._consecutive_low: int = 0
        self._running = False
        self._force_recognize = False

    async def start(self):
        """Start the app: audio capture + recognition loop + web server."""
        self._running = True
        logger.info("TrackViewer starting up...")
        logger.info(f"  Recognition: {self.recognizer.name}")
        logger.info(f"  Interval: {settings.recognition_interval}s")
        logger.info(f"  Snippet: {settings.snippet_length}s")
        logger.info(f"  Volume threshold: {settings.volume_threshold}")
        logger.info(f"  Web UI: http://localhost:{settings.web_port}")

        # Start audio capture
        await self.audio.start()

        # Update UI to listening state
        await self._broadcast_state(AppState.LISTENING)

        # Run recognition loop, volume monitor, and web server concurrently
        await asyncio.gather(
            self._recognition_loop(),
            self._volume_monitor_loop(),
            self._ui_update_loop(),
            self._run_web_server(),
        )

    async def stop(self):
        """Gracefully shut down."""
        self._running = False
        await self.audio.stop()
        logger.info("TrackViewer stopped.")

    async def _recognition_loop(self):
        """Periodically capture a snippet and attempt recognition."""
        # Wait a few seconds for the audio buffer to fill
        await asyncio.sleep(settings.snippet_length + 2)

        while self._running:
            try:
                forced = self._force_recognize
                self._force_recognize = False

                # Check if there's enough audio activity
                rms = self.audio.rms
                if not forced and not self.audio.is_audio_active(threshold=settings.volume_threshold):
                    logger.info(f"Audio below threshold (RMS={rms:.4f}) — skipping")
                    if not self._current_track:
                        await self._broadcast_state(AppState.LISTENING)
                    await asyncio.sleep(settings.recognition_interval)
                    continue

                if forced:
                    logger.info("Volume drop detected — forcing immediate recognition")

                # Grab snippet
                wav_data = self.audio.get_snippet_wav(seconds=settings.snippet_length)
                if not wav_data:
                    await asyncio.sleep(5)
                    continue

                # Signal "recognizing" to UI
                await self._broadcast_state(AppState.RECOGNIZING)

                # Call recognition API
                match = await self.recognizer.recognize(wav_data)

                if match is None:
                    logger.info("No match found this cycle")
                    await self._broadcast_state(AppState.NO_MATCH)
                    await asyncio.sleep(settings.recognition_interval)
                    continue

                logger.info(
                    f"Match: {match.artist_name} — {match.track_title} "
                    f"(confidence={match.confidence:.2f})"
                )

                # Deduplication: is this the same track?
                if match.display_key == self._last_display_key:
                    # Same track — just refresh timestamp, don't flash UI
                    if self._current_track:
                        self._current_track.recognized_at = match.recognized_at
                    await asyncio.sleep(settings.recognition_interval)
                    continue

                # New track or changed track
                # Low-confidence filtering
                if match.confidence < settings.confidence_threshold:
                    self._consecutive_low += 1
                    if self._consecutive_low < settings.consecutive_matches_required:
                        logger.info(
                            f"Low confidence ({match.confidence:.2f}), "
                            f"waiting for confirmation ({self._consecutive_low}/"
                            f"{settings.consecutive_matches_required})"
                        )
                        await asyncio.sleep(settings.recognition_interval)
                        continue
                self._consecutive_low = 0

                # Enrich with metadata (album art, etc.)
                match = await self.metadata.enrich(match)

                # Add previous track to history
                if self._current_track:
                    self._track_history.append(self._current_track)
                    # Keep last 20 tracks
                    if len(self._track_history) > 20:
                        self._track_history = self._track_history[-20:]

                # Update state
                self._current_track = match
                self._last_display_key = match.display_key
                await self._broadcast_state(AppState.MATCHED)

            except Exception as e:
                logger.error(f"Recognition error: {e}", exc_info=True)
                await self._broadcast_state(AppState.ERROR, error=str(e))

            await asyncio.sleep(settings.recognition_interval)

    async def _volume_monitor_loop(self):
        """Fast loop that watches for volume drops to trigger early recognition."""
        await asyncio.sleep(settings.snippet_length + 5)  # let things stabilize

        while self._running:
            if self._current_track and self.audio.check_volume_drop():
                logger.info("Track may have changed — triggering early recognition")
                self._force_recognize = True
            await asyncio.sleep(0.5)  # check twice per second

    async def _ui_update_loop(self):
        """Push FFT/volume data to UI at a higher rate for smooth visualizer."""
        while self._running:
            state = NowPlayingState(
                state=AppState.MATCHED if self._current_track else AppState.LISTENING,
                current_track=self._current_track,
                volume_level=self.audio.rms,
                fft_data=self.audio.fft,
                track_history=self._track_history,
            )
            if self._current_track:
                state.qr_data_url = self.metadata.generate_qr_data_url(self._current_track)
            await manager.broadcast(state)
            await asyncio.sleep(0.1)  # ~10 FPS for visualizer

    async def _broadcast_state(
        self, state: AppState, error: str = ""
    ):
        """Helper to push a state update to all UI clients."""
        now_playing = NowPlayingState(
            state=state,
            current_track=self._current_track,
            volume_level=self.audio.rms,
            fft_data=self.audio.fft,
            track_history=self._track_history,
            error_message=error,
        )
        if self._current_track:
            now_playing.qr_data_url = self.metadata.generate_qr_data_url(self._current_track)
        await manager.broadcast(now_playing)

    async def _run_web_server(self):
        """Run the FastAPI/uvicorn web server."""
        config = uvicorn.Config(
            app,
            host=settings.web_host,
            port=settings.web_port,
            log_level="warning",
        )
        server = uvicorn.Server(config)
        await server.serve()


def main():
    """Entry point."""
    app_instance = TrackViewerApp()

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Handle graceful shutdown
    def _shutdown(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        loop.create_task(app_instance.stop())

    if sys.platform != "win32":
        signal.signal(signal.SIGINT, _shutdown)
        signal.signal(signal.SIGTERM, _shutdown)

    try:
        loop.run_until_complete(app_instance.start())
    except KeyboardInterrupt:
        logger.info("Interrupted, shutting down...")
        loop.run_until_complete(app_instance.stop())
    finally:
        loop.close()


if __name__ == "__main__":
    main()

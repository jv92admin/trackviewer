"""Metadata enrichment, album art caching, and QR code generation."""

from __future__ import annotations

import base64
import hashlib
import io
import logging
from pathlib import Path

import aiohttp
import qrcode
from PIL import Image

from trackviewer.config import settings
from trackviewer.models import TrackMatch

logger = logging.getLogger(__name__)


class MetadataService:
    """Downloads and caches album art, generates QR codes."""

    def __init__(self, cache_dir: str | None = None):
        self._cache_dir = Path(cache_dir or settings.cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._art_cache: dict[str, str] = {}  # url -> local path

    async def enrich(self, track: TrackMatch) -> TrackMatch:
        """Download album art and generate QR code data for a track match."""
        # Cache album art locally
        if track.album_art_url and not track.album_art_local:
            local_path = await self._download_art(track.album_art_url)
            if local_path:
                track.album_art_local = local_path

        return track

    def generate_qr_data_url(self, track: TrackMatch) -> str:
        """Generate a QR code as a base64 data URL for the track's best link."""
        link = track.best_link
        if not link:
            return ""

        qr = qrcode.QRCode(version=1, box_size=6, border=2)
        qr.add_data(link)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"

    async def _download_art(self, url: str) -> str | None:
        """Download album art to cache, return local file path."""
        if url in self._art_cache:
            cached = self._art_cache[url]
            if Path(cached).exists():
                return cached

        # Determine filename from URL hash
        url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
        ext = ".jpg"
        if ".png" in url.lower():
            ext = ".png"
        local_path = self._cache_dir / f"art_{url_hash}{ext}"

        if local_path.exists():
            self._art_cache[url] = str(local_path)
            return str(local_path)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        local_path.write_bytes(data)
                        self._art_cache[url] = str(local_path)
                        logger.info(f"Cached album art: {local_path}")
                        return str(local_path)
                    else:
                        logger.warning(f"Failed to download art: HTTP {resp.status}")
        except Exception as e:
            logger.warning(f"Failed to download album art: {e}")

        return None

    def get_art_as_data_url(self, track: TrackMatch) -> str:
        """Return album art as a base64 data URL for embedding in HTML."""
        if track.album_art_local and Path(track.album_art_local).exists():
            data = Path(track.album_art_local).read_bytes()
            ext = Path(track.album_art_local).suffix.lstrip(".")
            mime = f"image/{ext}" if ext != "jpg" else "image/jpeg"
            b64 = base64.b64encode(data).decode("ascii")
            return f"data:{mime};base64,{b64}"
        return ""

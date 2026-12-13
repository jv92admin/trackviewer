"""Application configuration with environment variable overrides."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Recognition
    recognition_interval: int = 30  # seconds between recognition attempts
    snippet_length: int = 8  # seconds of audio per snippet
    volume_threshold: float = 0.02  # RMS threshold — below this, skip recognition
    confidence_threshold: float = 0.3  # minimum confidence to accept a match
    consecutive_matches_required: int = 2  # low-confidence matches needed in a row

    # Audio
    sample_rate: int = 16000  # Hz (Shazam works fine with 16kHz)
    channels: int = 1  # mono
    mic_device: int | None = None  # None = system default
    fft_divisor: float = 256.0  # higher = smaller bars (loud mics), lower = bigger bars (quiet mics)

    # Recognition provider
    recognizer: str = "shazam"  # "shazam" | "acr" | "audd"

    # ACRCloud (optional fallback)
    acrcloud_host: str = ""
    acrcloud_access_key: str = ""
    acrcloud_access_secret: str = ""

    # AudD (optional fallback)
    audd_api_token: str = ""

    # QR code
    qr_preferred_link: str = "spotify"  # "spotify" | "apple" | "any"

    # Cache
    cache_dir: str = "cache"
    max_cache_size_mb: int = 100

    # Web UI
    web_host: str = "0.0.0.0"
    web_port: int = 8080

    model_config = {"env_file": ".env", "env_prefix": ""}


settings = Settings()

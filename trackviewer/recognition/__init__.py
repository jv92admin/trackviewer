"""Music recognition services."""

from trackviewer.recognition.base import Recognizer
from trackviewer.recognition.shazam_recognizer import ShazamRecognizer

__all__ = ["Recognizer", "ShazamRecognizer"]

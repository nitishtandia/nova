import logging
from typing import Dict, Any

logger = logging.getLogger("nova.voice.stt")

class SpeechToTextManager:
    """Helper manager for Speech-to-Text configuration and future Whisper integration."""
    def __init__(self):
        self.engine = "browser_web_speech"

    def get_status(self) -> Dict[str, Any]:
        """Return active STT status."""
        return {
            "engine": self.engine,
            "supported_wake_words": ["nova", "hey nova"],
            "status": "ready"
        }

stt_manager = SpeechToTextManager()

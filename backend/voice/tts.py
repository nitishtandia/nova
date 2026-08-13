import asyncio
import sys
import subprocess
import logging
from typing import Dict, Any, List

logger = logging.getLogger("nova.voice.tts")

FEMALE_VOICES = ["Samantha", "Victoria", "Karen", "Moira", "Fiona", "Ava", "Allison", "Serena", "Susan", "Zarvox"]

class TextToSpeechManager:
    def __init__(self, default_voice: str = "Samantha", default_rate: int = 180):
        self.default_voice = default_voice
        self.default_rate = default_rate
        self.current_process = None

    def get_available_voices(self) -> List[Dict[str, str]]:
        """List available native voices on macOS, prioritizing female personas."""
        if sys.platform != "darwin":
            return [{"name": "Samantha (Female)", "raw_name": "Samantha", "lang": "en_US"}]

        voices = []
        try:
            res = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True)
            for line in res.stdout.strip().split("\n"):
                if line:
                    parts = line.split()
                    name = parts[0]
                    lang = parts[1] if len(parts) > 1 else ""
                    is_female = name in FEMALE_VOICES or "female" in line.lower()
                    tag = " (Female)" if is_female else ""
                    voices.append({
                        "name": f"{name}{tag}",
                        "raw_name": name,
                        "lang": lang,
                        "is_female": is_female
                    })
            voices.sort(key=lambda v: 0 if v["is_female"] or v["raw_name"] == "Samantha" else 1)
        except Exception as e:
            logger.error(f"Error fetching voices: {e}")
            voices = [
                {"name": "Samantha (Female)", "raw_name": "Samantha", "lang": "en_US"},
                {"name": "Victoria (Female)", "raw_name": "Victoria", "lang": "en_US"},
                {"name": "Karen (Female)", "raw_name": "Karen", "lang": "en_AU"}
            ]
        return voices

    async def speak(self, text: str, voice_name: str = None, rate: int = None) -> Dict[str, Any]:
        """Speak text non-blockingly so interrupt calls can execute instantly."""
        target_voice = voice_name or self.default_voice
        target_voice = target_voice.split()[0]
        target_rate = rate or self.default_rate
        clean_text = text.replace('"', '').replace("'", "")[:500]

        # Instantly kill any active TTS process
        await self.stop()

        if sys.platform == "darwin":
            try:
                cmd = ["say", "-v", target_voice, "-r", str(target_rate), clean_text]
                # Launch process without blocking the event loop
                self.current_process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                logger.info(f"Started TTS say process (PID {self.current_process.pid})")
                return {"success": True, "engine": "macOS say", "voice": target_voice, "pid": self.current_process.pid}
            except Exception as e:
                logger.error(f"Error launching TTS say: {e}")
                return {"success": False, "error": str(e)}
        else:
            return {"success": False, "error": "Native TTS only supported on macOS."}

    async def stop(self):
        """Instantly kill all `say` processes on macOS."""
        if self.current_process:
            try:
                self.current_process.kill()
            except Exception:
                pass
            self.current_process = None

        if sys.platform == "darwin":
            try:
                subprocess.run(["pkill", "-9", "say"], capture_output=True)
                logger.info("Executed pkill -9 say to immediately stop audio.")
            except Exception as e:
                logger.warning(f"Error executing pkill say: {e}")

tts_manager = TextToSpeechManager()

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Server Configuration
HOST = os.getenv("NOVA_HOST", "0.0.0.0")
PORT = int(os.getenv("NOVA_PORT", "8000"))

# LLM Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("NOVA_MODEL", "llama3.2")
FALLBACK_MODELS = ["llama3.2", "qwen2.5", "mistral", "llama3", "phi3"]

# Database Configuration
DATABASE_PATH = DATA_DIR / "nova.db"

# Personality & Prompt Configuration
SYSTEM_PROMPT = """You are Nova, an advanced personal AI operating system running locally on the user's computer.
You are intelligent, sleek, efficient, and helpful.
You have access to local capabilities called 'Plugins' (such as file search, app management, system diagnostics, and terminal commands).

Guidelines:
1. Always be concise, helpful, and clear in your responses.
2. When executing skills/plugins, explain clearly what actions were taken.
3. Keep track of user context and maintain a professional yet warm tone.
"""

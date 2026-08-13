import json
import secrets
from pathlib import Path
from typing import Any, Dict

from backend.config import DATA_DIR
from backend.core.llm import llm_manager
from backend.core.plugin_engine import plugin_engine

CONFIG_FILE = DATA_DIR / "alexa_config.json"
ALLOWED_TOOLS = {"apps_open", "apps_quit", "apps_sys_stats", "desktop_screenshot", "windows_app", "windows_power", "windows_volume", "home_control", "home_scene", "home_devices"}


def load_alexa_config() -> Dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except (OSError, json.JSONDecodeError):
            pass
    config = {"bridge_token": secrets.token_urlsafe(32), "enabled": True}
    CONFIG_FILE.write_text(json.dumps(config, indent=2))
    return config


def save_alexa_config(enabled: bool) -> Dict[str, Any]:
    config = load_alexa_config()
    config["enabled"] = enabled
    CONFIG_FILE.write_text(json.dumps(config, indent=2))
    return config


def _speech_for_result(result: Dict[str, Any]) -> str:
    if result.get("success"):
        return result.get("message") or result.get("stdout") or "Done. Nova completed the command."
    return result.get("error") or "Nova could not complete that command."


async def handle_alexa_command(utterance: str) -> Dict[str, Any]:
    intent = llm_manager._detect_quick_intent(utterance)
    if not intent:
        return {"success": False, "speech": "I can help with computer controls, Home Assistant devices, and Nova status. Please try a supported command."}
    tool_name, args = intent
    if tool_name not in ALLOWED_TOOLS:
        return {"success": False, "speech": "That command is not allowed through Alexa."}
    result = await plugin_engine.execute_tool(tool_name, args)
    return {"success": bool(result.get("success")), "speech": _speech_for_result(result), "tool_name": tool_name, "result": result}

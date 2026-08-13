import asyncio
import httpx
import json
import logging
from pathlib import Path
from typing import Dict, Any, List
from backend.plugins.base import BasePlugin
from backend.config import DATA_DIR

CONFIG_FILE = DATA_DIR / "windows_config.json"
DEFAULT_IP = "192.168.29.203"
DEFAULT_TOKEN = "nova-secure-token-2026"
DEFAULT_SOUNDBAR = "lg_soundbar"

logger = logging.getLogger("nova.plugins.windows")

def load_windows_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                config = json.load(f)
            target_ip = config.get("target_ip")
            token = config.get("token")
            return {
                "target_ip": target_ip if target_ip and target_ip.lower() != "none" else DEFAULT_IP,
                "token": token if token and token.lower() != "none" else DEFAULT_TOKEN,
                "port": config.get("port", 9090),
            }
        except Exception as e:
            logger.warning(f"Failed to read windows_config.json: {e}")
    return {"target_ip": DEFAULT_IP, "token": DEFAULT_TOKEN, "port": 9090}

def save_windows_config(target_ip: str, token: str, port: int = 9090):
    try:
        if not target_ip or target_ip.strip().lower() == "none":
            raise ValueError("A valid Windows LAN IP address is required.")
        if not token or token.strip().lower() == "none":
            raise ValueError("A valid Windows Satellite token is required.")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump({"target_ip": target_ip, "token": token, "port": port}, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save windows_config.json: {e}")

class WindowsControlPlugin(BasePlugin):
    def __init__(self):
        cfg = load_windows_config()
        self.target_ip = cfg.get("target_ip", DEFAULT_IP)
        self.target_port = cfg.get("port", 9090)
        self.token = cfg.get("token", DEFAULT_TOKEN)

    @property
    def name(self) -> str:
        return "windows"

    @property
    def description(self) -> str:
        return "Remotely control Windows Desktop over Wi-Fi/LAN automatically with token persistence."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "windows_cmd",
                "description": "Execute a PowerShell or CMD command on your Windows PC safely.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "PowerShell command"},
                        "target_ip": {"type": "string", "description": "Windows PC IP address"},
                        "token": {"type": "string", "description": "Security token from Windows Satellite"}
                    },
                    "required": ["command"]
                }
            },
            {
                "name": "windows_app",
                "description": "Launch or quit an application on your Windows PC safely.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "app_name": {"type": "string", "description": "App name (e.g. 'brave', 'chrome', 'msedge', 'notepad', 'calc')"},
                        "action": {"type": "string", "enum": ["start", "quit"], "description": "Action"},
                        "target_ip": {"type": "string", "description": "Windows PC IP address"},
                        "token": {"type": "string", "description": "Security token"}
                    },
                    "required": ["app_name", "action"]
                }
            },
            {
                "name": "windows_power",
                "description": "Lock, sleep, or reboot your Windows PC safely.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["lock", "sleep", "reboot"], "description": "Power action"},
                        "target_ip": {"type": "string", "description": "Windows PC IP address"},
                        "token": {"type": "string", "description": "Security token"}
                    },
                    "required": ["action"]
                }
            },
            {
                "name": "windows_volume",
                "description": "Set the Windows master volume (0-100) or toggle mute on the remote PC.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["set", "mute", "unmute", "toggle_mute"]},
                        "level": {"type": "integer", "minimum": 0, "maximum": 100, "description": "Required for the set action"},
                        "target_ip": {"type": "string"},
                        "token": {"type": "string"}
                    },
                    "required": ["action"]
                }
            },
            {
                "name": "windows_audio_output",
                "description": "Select the configured Bluetooth soundbar as the default Windows audio output.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["use_soundbar"]},
                        "device": {"type": "string", "description": "Optional output device name"},
                        "target_ip": {"type": "string"},
                        "token": {"type": "string"}
                    },
                    "required": ["action"]
                }
            },
            {
                "name": "windows_audio_diagnostics",
                "description": "Diagnose whether the configured Windows soundbar is connected and available as an audio output.",
                "parameters": {"type": "object", "properties": {"target_ip": {"type": "string"}, "token": {"type": "string"}}}
            },
            {
                "name": "windows_type",
                "description": "Type text into the currently focused application window on the remote Windows desktop.",
                "parameters": {
                    "type": "object",
                    "properties": {"text": {"type": "string", "description": "Text to type into the active Windows window"}, "target_ip": {"type": "string"}, "token": {"type": "string"}},
                    "required": ["text"]
                }
            },
            {
                "name": "windows_key",
                "description": "Send one key or keyboard shortcut to the focused remote Windows application.",
                "parameters": {
                    "type": "object",
                    "properties": {"key": {"type": "string", "description": "Key name, e.g. Enter, Backspace, ArrowLeft, Ctrl+C"}, "target_ip": {"type": "string"}, "token": {"type": "string"}},
                    "required": ["key"]
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        cfg = load_windows_config()
        target_ip = args.get("target_ip") or cfg.get("target_ip") or self.target_ip
        token = args.get("token") or cfg.get("token") or self.token
        
        if args.get("target_ip") or args.get("token"):
            save_windows_config(target_ip, token)

        if not target_ip or str(target_ip).lower() == "none":
            return {"success": False, "error": "Windows IP is not configured. Enter the IPv4 address from Windows `ipconfig` in Nova's Windows panel."}
        if not token or str(token).lower() == "none":
            return {"success": False, "error": "Windows Satellite token is not configured. Copy the token printed when windows_satellite.py starts."}
        satellite_url = f"http://{target_ip}:{self.target_port}"

        try:
            if action == "windows_cmd":
                cmd = args.get("command", "").strip()
                if not cmd:
                    return {"success": False, "error": "Command string is required."}

                return await self._send_satellite_req(satellite_url, "/cmd", {"command": cmd}, token)

            elif action == "windows_app":
                app_name = args.get("app_name", "").strip()
                app_action = args.get("action", "start").lower()

                if app_action == "quit":
                    clean_name = app_name.replace('.exe', '')
                    cmd = f"taskkill /IM {clean_name}.exe /F"
                else:
                    app_lower = app_name.lower()
                    if "chrome" in app_lower:
                        cmd = "LAUNCH_APP:chrome"
                    elif "brave" in app_lower:
                        cmd = "LAUNCH_APP:brave"
                    elif "browser" in app_lower or "web" in app_lower:
                        cmd = "LAUNCH_APP:msedge"
                    elif "edge" in app_lower or "msedge" in app_lower:
                        cmd = "LAUNCH_APP:msedge"
                    elif "notepad" in app_lower:
                        cmd = "LAUNCH_APP:notepad"
                    elif "calc" in app_lower or "calculator" in app_lower:
                        cmd = "LAUNCH_APP:calc"
                    elif "code" in app_lower or "vscode" in app_lower:
                        cmd = "LAUNCH_APP:code"
                    else:
                        cmd = f"LAUNCH_APP:{app_name}"

                return await self._send_satellite_req(satellite_url, "/cmd", {"command": cmd}, token)

            elif action == "windows_power":
                power_act = args.get("action", "lock").lower()
                if power_act == "lock":
                    cmd = "rundll32.exe user32.dll,LockWorkStation"
                elif power_act == "sleep":
                    cmd = "rundll32.exe powrprof.dll,SetSuspendState 0,1,0"
                elif power_act == "reboot":
                    cmd = "shutdown /r /t 0"
                else:
                    cmd = "rundll32.exe user32.dll,LockWorkStation"

                return await self._send_satellite_req(satellite_url, "/cmd", {"command": cmd}, token)

            elif action == "windows_volume":
                volume_action = args.get("action", "").lower()
                if volume_action == "set":
                    try:
                        level = int(args.get("level"))
                    except (TypeError, ValueError):
                        return {"success": False, "error": "Choose a volume level between 0 and 100."}
                    if not 0 <= level <= 100:
                        return {"success": False, "error": "Volume level must be between 0 and 100."}
                    command = f"NOVA_VOLUME_SET:{level}"
                elif volume_action in {"mute", "unmute", "toggle_mute"}:
                    command = "NOVA_VOLUME_TOGGLE_MUTE"
                else:
                    return {"success": False, "error": "Volume action must be set, mute, unmute, or toggle_mute."}
                result = await self._send_satellite_req(satellite_url, "/cmd", {"command": command}, token)
                if volume_action in {"mute", "unmute"} and result.get("success"):
                    result["note"] = "The satellite toggles mute. Use it only when the current mute state is known; exact state readback is planned with the optional Core Audio adapter."
                return result

            elif action == "windows_audio_output":
                if args.get("action") != "use_soundbar":
                    return {"success": False, "error": "Only selecting the configured soundbar is supported."}
                device = args.get("device", DEFAULT_SOUNDBAR).strip() or DEFAULT_SOUNDBAR
                return await self._send_satellite_req(satellite_url, "/cmd", {"command": f"NOVA_AUDIO_OUTPUT:{device}"}, token)

            elif action == "windows_audio_diagnostics":
                return await self._send_satellite_req(satellite_url, "/cmd", {"command": "NOVA_AUDIO_DIAGNOSTICS"}, token)

            elif action == "windows_type":
                text = args.get("text", "")
                if not isinstance(text, str) or not text:
                    return {"success": False, "error": "Text to type is required."}
                if len(text) > 2_000:
                    return {"success": False, "error": "Typing is limited to 2,000 characters per request."}
                return await self._send_satellite_req(satellite_url, "/cmd", {"command": "NOVA_TYPE:" + text}, token)

            elif action == "windows_key":
                key = args.get("key", "").strip()
                if not key or len(key) > 40:
                    return {"success": False, "error": "A valid key name is required."}
                return await self._send_satellite_req(satellite_url, "/cmd", {"command": "NOVA_KEY:" + key}, token)

            else:
                return {"success": False, "error": f"Unknown action '{action}' for WindowsControlPlugin."}

        except Exception as e:
            return {"success": False, "error": f"Windows remote communication error: {str(e)}"}

    async def _send_satellite_req(self, base_url: str, endpoint: str, payload: dict, token: str) -> dict:
        """Send authenticated HTTP POST request to Windows Satellite Agent."""
        headers = {"X-Nova-Token": token} if token else {}
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(f"{base_url}{endpoint}", json=payload, headers=headers)
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 401:
                    return {
                        "success": False,
                        "error": "🔒 Security Authentication Failed: Invalid X-Nova-Token."
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Windows Satellite HTTP {resp.status_code}: {resp.text}"
                    }
        except httpx.ConnectTimeout:
            return {
                "success": False,
                "error": f"Timed out reaching {base_url}. Verify the Windows IP address, port 9090 firewall rule, and that both computers are on the same Wi-Fi."
            }
        except httpx.ConnectError as exc:
            return {
                "success": False,
                "error": f"Could not connect to {base_url} ({exc}). Check the IP address and allow inbound TCP port 9090 in Windows Firewall."
            }
        except httpx.HTTPError as exc:
            return {
                "success": False,
                "error": f"Windows Satellite communication failed: {exc}"
            }

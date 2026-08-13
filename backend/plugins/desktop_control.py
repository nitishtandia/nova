import asyncio
import subprocess
import os
import time
from pathlib import Path
from typing import Dict, Any, List
from backend.plugins.base import BasePlugin
from backend.config import DATA_DIR

SCREENSHOTS_DIR = DATA_DIR / "screenshots"
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

class DesktopControlPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "desktop"

    @property
    def description(self) -> str:
        return "Control macOS desktop, take screenshots, read/write clipboard, simulate typing/clicks, and manage windows."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "desktop_screenshot",
                "description": "Take a full screenshot of the macOS desktop.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "desktop_clipboard",
                "description": "Read or write text to the macOS system clipboard.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["read", "write"], "description": "Action: 'read' or 'write'"},
                        "text": {"type": "string", "description": "Text to write (required if action is 'write')"}
                    },
                    "required": ["action"]
                }
            },
            {
                "name": "desktop_type",
                "description": "Simulate keyboard typing or hotkey combinations (e.g. 'Command+Space', 'Return', 'hello world').",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to type or shortcut name (e.g. 'Cmd+Space', 'Return')"}
                    },
                    "required": ["text"]
                }
            },
            {
                "name": "desktop_window",
                "description": "Focus, minimize, or bring an application window to the front.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "app_name": {"type": "string", "description": "Application name (e.g. 'Finder', 'Visual Studio Code', 'Safari')"},
                        "action": {"type": "string", "enum": ["focus", "minimize", "activate"], "description": "Window action"}
                    },
                    "required": ["app_name"]
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "desktop_screenshot":
                filename = f"shot_{int(time.time())}.png"
                filepath = SCREENSHOTS_DIR / filename

                # Use macOS native screencapture (-x silences shutter sound)
                cmd = ["screencapture", "-x", str(filepath)]
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await proc.communicate()

                if filepath.exists():
                    return {
                        "success": True,
                        "action": action,
                        "filename": filename,
                        "filepath": str(filepath),
                        "url": f"/screenshots/{filename}",
                        "message": "Desktop screenshot captured successfully."
                    }
                else:
                    return {"success": False, "error": "Failed to generate screenshot file."}

            elif action == "desktop_clipboard":
                clip_action = args.get("action", "read").lower()
                if clip_action == "write":
                    text_to_write = args.get("text", "")
                    proc = await asyncio.create_subprocess_exec(
                        "pbcopy",
                        stdin=asyncio.subprocess.PIPE,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    await proc.communicate(input=text_to_write.encode('utf-8'))
                    return {"success": True, "action": action, "written_text": text_to_write}
                else:
                    proc = await asyncio.create_subprocess_exec(
                        "pbpaste",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    stdout, _ = await proc.communicate()
                    clipboard_text = stdout.decode('utf-8').strip()
                    return {"success": True, "action": action, "clipboard_text": clipboard_text}

            elif action == "desktop_type":
                raw_text = args.get("text", "").strip()
                if not raw_text:
                    return {"success": False, "error": "Text to type is required."}

                # Check for shortcuts
                if "cmd+space" in raw_text.lower() or "command+space" in raw_text.lower():
                    script = 'tell application "System Events" to key code 49 using command down'
                elif "return" in raw_text.lower() or "enter" in raw_text.lower():
                    script = 'tell application "System Events" to key code 36'
                else:
                    # Sanitize for AppleScript
                    safe_text = raw_text.replace('\\', '\\\\').replace('"', '\\"')
                    script = f'tell application "System Events" to keystroke "{safe_text}"'

                cmd = ["osascript", "-e", script]
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await proc.communicate()

                if proc.returncode == 0:
                    return {"success": True, "action": action, "typed": raw_text}
                else:
                    return {"success": False, "error": stderr.decode().strip() or "Failed to execute typing shortcut."}

            elif action == "desktop_window":
                app_name = args.get("app_name", "").strip()
                win_action = args.get("action", "activate").lower()

                if not app_name:
                    return {"success": False, "error": "Application name is required."}

                script = f'tell application "{app_name}" to activate'
                cmd = ["osascript", "-e", script]
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await proc.communicate()

                if proc.returncode == 0:
                    return {"success": True, "action": action, "app_name": app_name, "message": f"Window '{app_name}' activated."}
                else:
                    return {"success": False, "error": stderr.decode().strip() or f"Could not focus '{app_name}'."}

            else:
                return {"success": False, "error": f"Unknown action '{action}' for DesktopControlPlugin."}

        except Exception as e:
            return {"success": False, "error": str(e)}

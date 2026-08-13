import asyncio
import subprocess
import psutil
import sys
from typing import Dict, Any, List
from backend.plugins.base import BasePlugin

class AppsPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "apps"

    @property
    def description(self) -> str:
        return "Launch or quit macOS applications and check system diagnostics (CPU, Memory, Disk)."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "apps_open",
                "description": "Open a macOS application by name (e.g. 'Visual Studio Code', 'Safari', 'Finder', 'Terminal').",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "app_name": {"type": "string", "description": "Name of the macOS application to open"}
                    },
                    "required": ["app_name"]
                }
            },
            {
                "name": "apps_quit",
                "description": "Close or quit a running macOS application by name.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "app_name": {"type": "string", "description": "Name of the macOS application to quit"}
                    },
                    "required": ["app_name"]
                }
            },
            {
                "name": "apps_sys_stats",
                "description": "Get real-time system diagnostic metrics (CPU, RAM, Disk usage, uptime).",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "apps_open":
                app_name = args.get("app_name", "").strip()
                if not app_name:
                    return {"success": False, "error": "Application name is required."}

                if sys.platform != "darwin":
                    return {"success": False, "error": "macOS application control is only available when Nova runs on a Mac."}

                # The app bundle names are more reliable than the short names people say.
                app_aliases = {
                    "chrome": "Google Chrome",
                    "google chrome": "Google Chrome",
                    "edge": "Microsoft Edge",
                    "microsoft edge": "Microsoft Edge",
                    "vscode": "Visual Studio Code",
                    "code": "Visual Studio Code",
                }
                app_name = app_aliases.get(app_name.lower(), app_name)

                cmd = ["open", "-a", app_name]
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await proc.communicate()

                if proc.returncode == 0:
                    return {"success": True, "action": action, "message": f"Successfully launched '{app_name}'."}
                else:
                    return {"success": False, "error": stderr.decode().strip() or f"Could not launch '{app_name}'."}

            elif action == "apps_quit":
                app_name = args.get("app_name", "").strip()
                if not app_name:
                    return {"success": False, "error": "Application name is required."}

                script = f'tell application "{app_name}" to quit'
                cmd = ["osascript", "-e", script]
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await proc.communicate()

                if proc.returncode == 0:
                    return {"success": True, "action": action, "message": f"Closed application '{app_name}'."}
                else:
                    return {"success": False, "error": stderr.decode().strip() or f"Could not quit '{app_name}'."}

            elif action == "apps_sys_stats":
                cpu_percent = psutil.cpu_percent(interval=0.5)
                mem = psutil.virtual_memory()
                disk = psutil.disk_usage('/')

                return {
                    "success": True,
                    "action": action,
                    "cpu_usage_percent": cpu_percent,
                    "ram_total_gb": round(mem.total / (1024**3), 2),
                    "ram_used_gb": round(mem.used / (1024**3), 2),
                    "ram_usage_percent": mem.percent,
                    "disk_total_gb": round(disk.total / (1024**3), 2),
                    "disk_used_gb": round(disk.used / (1024**3), 2),
                    "disk_usage_percent": disk.percent
                }

            else:
                return {"success": False, "error": f"Unknown action '{action}' for AppsPlugin."}

        except Exception as e:
            return {"success": False, "error": str(e)}

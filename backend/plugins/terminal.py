import asyncio
import shlex
from typing import Dict, Any, List
from backend.plugins.base import BasePlugin

HIGH_RISK_COMMANDS = ["rm -rf", "sudo", "mkfs", "dd", "chmod -R 777", "> /dev/"]

class TerminalPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "terminal"

    @property
    def description(self) -> str:
        return "Run terminal commands safely on macOS with risk check."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "terminal_run",
                "description": "Execute a shell command in the terminal.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "The exact shell command to run"},
                        "cwd": {"type": "string", "description": "Working directory for the command"}
                    },
                    "required": ["command"]
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "terminal_run":
                command = args.get("command", "").strip()
                cwd = args.get("cwd")

                if not command:
                    return {"success": False, "error": "Command string cannot be empty."}

                # Check for high-risk flags
                for danger in HIGH_RISK_COMMANDS:
                    if danger in command:
                        return {
                            "success": False,
                            "requires_confirmation": True,
                            "risk_level": "HIGH",
                            "command": command,
                            "error": f"Command contains high-risk operation pattern '{danger}'. Execution blocked unless confirmed by user."
                        }

                proc = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=cwd
                )
                stdout, stderr = await proc.communicate()

                out_str = stdout.decode().strip()
                err_str = stderr.decode().strip()

                return {
                    "success": proc.returncode == 0,
                    "action": action,
                    "command": command,
                    "exit_code": proc.returncode,
                    "stdout": out_str[:3000],  # cap output size
                    "stderr": err_str[:1000]
                }
            else:
                return {"success": False, "error": f"Unknown action '{action}' for TerminalPlugin."}

        except Exception as e:
            return {"success": False, "error": str(e)}

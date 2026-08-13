import os
import glob
from pathlib import Path
from typing import Dict, Any, List
from backend.plugins.base import BasePlugin

class FilesPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "files"

    @property
    def description(self) -> str:
        return "Search files, list directories, and read local text/markdown documents."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "files_search",
                "description": "Search for files by pattern or keyword in a directory.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "pattern": {"type": "string", "description": "Search glob pattern, e.g., '*.pdf' or '*report*'"},
                        "directory": {"type": "string", "description": "Directory to search in (defaults to user home)"}
                    },
                    "required": ["pattern"]
                }
            },
            {
                "name": "files_read",
                "description": "Read content of a text or markdown file.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filepath": {"type": "string", "description": "Absolute or relative file path to read"},
                        "max_lines": {"type": "integer", "description": "Maximum lines to read (default 100)"}
                    },
                    "required": ["filepath"]
                }
            },
            {
                "name": "files_list",
                "description": "List files and folders in a specified directory.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "directory": {"type": "string", "description": "Directory path to list"}
                    },
                    "required": []
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "files_search":
                pattern = args.get("pattern", "*")
                directory = args.get("directory") or str(Path.home())
                target_dir = Path(directory).expanduser().resolve()

                if not target_dir.exists():
                    return {"success": False, "error": f"Directory '{directory}' does not exist."}

                matches = []
                for p in target_dir.rglob(pattern):
                    if len(matches) >= 30:  # limit results
                        break
                    matches.append(str(p))

                return {"success": True, "action": action, "matches": matches, "count": len(matches)}

            elif action == "files_read":
                filepath = Path(args.get("filepath", "")).expanduser().resolve()
                max_lines = int(args.get("max_lines", 100))

                if not filepath.exists() or not filepath.is_file():
                    return {"success": False, "error": f"File '{filepath}' not found or is not a file."}

                lines = []
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    for i, line in enumerate(f):
                        if i >= max_lines:
                            break
                        lines.append(line)

                return {
                    "success": True,
                    "action": action,
                    "filepath": str(filepath),
                    "lines_read": len(lines),
                    "content": "".join(lines)
                }

            elif action == "files_list":
                directory = args.get("directory") or str(Path.home())
                target_dir = Path(directory).expanduser().resolve()

                if not target_dir.exists() or not target_dir.is_dir():
                    return {"success": False, "error": f"Directory '{directory}' invalid."}

                items = []
                for child in target_dir.iterdir():
                    items.append({
                        "name": child.name,
                        "is_dir": child.is_dir(),
                        "size_bytes": child.stat().st_size if child.is_file() else None
                    })

                return {"success": True, "action": action, "directory": str(target_dir), "items": items[:50]}

            else:
                return {"success": False, "error": f"Unknown action '{action}' for FilesPlugin."}

        except Exception as e:
            return {"success": False, "error": str(e)}

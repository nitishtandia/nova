from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

class BasePlugin(ABC):
    """Abstract base class for all Nova plugins / skills."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Plugin unique identifier name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Short description of what this plugin does."""
        pass

    @property
    def version(self) -> str:
        """Plugin version."""
        return "1.0.0"

    @abstractmethod
    def get_tools(self) -> List[Dict[str, Any]]:
        """
        Return OpenAPI / Ollama compatible tool definitions.
        Example format:
        [
            {
                "name": "search_files",
                "description": "Search files in a directory by keyword",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Target directory path"},
                        "query": {"type": "string", "description": "Search keyword"}
                    },
                    "required": ["query"]
                }
            }
        ]
        """
        pass

    @abstractmethod
    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a plugin action with given parameters.
        Returns a dict containing success status, output, or error details.
        """
        pass

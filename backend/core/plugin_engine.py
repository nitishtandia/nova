import logging
from typing import Dict, Any, List, Optional
from backend.plugins.base import BasePlugin
from backend.plugins import FilesPlugin, AppsPlugin, TerminalPlugin, WeatherPlugin, MemorySkillPlugin, DesktopControlPlugin, WindowsControlPlugin, KnowledgePlugin, HomeAutomationPlugin

logger = logging.getLogger("nova.plugins")

class PluginEngine:
    def __init__(self):
        self.plugins: Dict[str, BasePlugin] = {}
        self.tool_map: Dict[str, BasePlugin] = {}
        self._register_default_plugins()

    def _register_default_plugins(self):
        default_plugins = [
            FilesPlugin(),
            AppsPlugin(),
            TerminalPlugin(),
            WeatherPlugin(),
            MemorySkillPlugin(),
            DesktopControlPlugin(),
            WindowsControlPlugin(),
            KnowledgePlugin(),
            HomeAutomationPlugin(),
        ]
        for plugin in default_plugins:
            self.register_plugin(plugin)

    def register_plugin(self, plugin: BasePlugin):
        """Register a new plugin instance."""
        self.plugins[plugin.name] = plugin
        for tool in plugin.get_tools():
            tool_name = tool.get("name")
            if tool_name:
                self.tool_map[tool_name] = plugin
        logger.info(f"Registered plugin '{plugin.name}' (v{plugin.version}) with {len(plugin.get_tools())} tools.")

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """Return combined list of tool specifications from all registered plugins."""
        all_tools = []
        for plugin in self.plugins.values():
            all_tools.extend(plugin.get_tools())
        return all_tools

    def get_runtime_tool_definitions(self) -> List[Dict[str, Any]]:
        """Expose registered skills to tool-calling models in Ollama's function schema."""
        blocked_for_autonomy = {"terminal_run", "windows_cmd"}
        return [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get("parameters", {"type": "object", "properties": {}}),
                },
            }
            for tool in self.get_all_tools()
            if tool.get("name") not in blocked_for_autonomy
        ]

    def get_plugins_metadata(self) -> List[Dict[str, Any]]:
        """Return human-readable metadata for all registered plugins."""
        return [
            {
                "name": p.name,
                "description": p.description,
                "version": p.version,
                "tools": [t["name"] for t in p.get_tools()]
            }
            for p in self.plugins.values()
        ]

    async def execute_tool(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Route tool execution request to appropriate plugin."""
        plugin = self.tool_map.get(tool_name)
        if not plugin:
            return {"success": False, "error": f"Tool '{tool_name}' is not registered."}
        
        logger.info(f"Executing tool '{tool_name}' with args {args}")
        return await plugin.execute(tool_name, args)

# Single engine instance
plugin_engine = PluginEngine()

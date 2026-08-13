from typing import Any, Dict, List

from backend.knowledge.engine import knowledge_engine
from backend.plugins.base import BasePlugin


class KnowledgePlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "knowledge"

    @property
    def description(self) -> str:
        return "Index local documents and search them for relevant passages."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "knowledge_index",
                "description": "Index a local PDF, Markdown, or text document for private local search.",
                "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
            },
            {
                "name": "knowledge_search",
                "description": "Search indexed local documents and notes for relevant passages.",
                "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            },
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "knowledge_index":
                return await knowledge_engine.index_file(args.get("path", ""))
            if action == "knowledge_search":
                query = args.get("query", "").strip()
                if not query:
                    return {"success": False, "error": "A search query is required."}
                results = await knowledge_engine.search(query)
                return {"success": True, "query": query, "results_found": len(results), "results": results}
            return {"success": False, "error": f"Unknown action '{action}' for KnowledgePlugin."}
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

from typing import Dict, Any, List
from backend.plugins.base import BasePlugin
from backend.memory.vector_memory import vector_memory
from backend.memory.database import memory_db

class MemorySkillPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "memory"

    @property
    def description(self) -> str:
        return "Store long-term project context, recall past notes, and perform semantic vector search."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "memory_remember",
                "description": "Store explicit notes, project ideas, or work details into long-term semantic memory.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Short memory title or topic"},
                        "content": {"type": "string", "description": "Detailed text content or project notes"},
                        "category": {"type": "string", "description": "Category (e.g. 'project', 'work', 'preference', 'idea')"}
                    },
                    "required": ["title", "content"]
                }
            },
            {
                "name": "memory_recall",
                "description": "Search long-term semantic memory for relevant past context, notes, or work details.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search prompt or question (e.g., 'What was I working on yesterday?')"}
                    },
                    "required": ["query"]
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "memory_remember":
                title = args.get("title", "").strip()
                content = args.get("content", "").strip()
                category = args.get("category", "general").strip()

                if not title or not content:
                    return {"success": False, "error": "Both title and content are required."}

                result = await vector_memory.store_memory(title, content, category)
                return result

            elif action == "memory_recall":
                query = args.get("query", "").strip()
                if not query:
                    return {"success": False, "error": "Search query is required."}

                memories = await vector_memory.search_semantic(query, limit=5)
                facts = await memory_db.get_facts()

                return {
                    "success": True,
                    "action": action,
                    "query": query,
                    "memories_found": len(memories),
                    "memories": memories,
                    "relevant_facts": [f for f in facts if any(w in f['key'].lower() or w in f['value'].lower() for w in query.lower().split())]
                }
            else:
                return {"success": False, "error": f"Unknown action '{action}' for MemorySkillPlugin."}

        except Exception as e:
            return {"success": False, "error": str(e)}

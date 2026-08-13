import httpx
import json
import logging
import re
from typing import AsyncGenerator, Dict, Any, List, Optional
from backend.config import OLLAMA_BASE_URL, DEFAULT_MODEL, FALLBACK_MODELS, SYSTEM_PROMPT
from backend.core.plugin_engine import plugin_engine

logger = logging.getLogger("nova.llm")

class LLMManager:
    def __init__(self, base_url: str = OLLAMA_BASE_URL, default_model: str = DEFAULT_MODEL):
        self.base_url = base_url
        self.default_model = default_model
        self.current_model = default_model

    async def get_available_models(self) -> List[str]:
        """Fetch available models from local Ollama instance."""
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    return [m["name"] for m in models]
        except Exception as e:
            logger.warning(f"Ollama server not reachable at {self.base_url}: {e}")
        return []

    async def select_best_model(self) -> str:
        """Select best available model on local machine."""
        available = await self.get_available_models()
        if available:
            for m in available:
                if self.default_model in m:
                    self.current_model = m
                    return m
            for candidate in FALLBACK_MODELS:
                for m in available:
                    if candidate in m:
                        self.current_model = m
                        return m
            self.current_model = available[0]
            return available[0]
        return self.default_model

    async def generate_response(
        self,
        user_message: str,
        history: List[Dict[str, Any]],
        system_prompt: str = SYSTEM_PROMPT
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate streaming response. Performs tool matching & execution when appropriate.
        Yields status dictionaries containing text chunks or execution events.
        """
        intent = self._detect_quick_intent(user_message)
        if not intent:
            intent = await self._select_runtime_tool(user_message, history, system_prompt)
        if intent:
            tool_name, tool_args = intent
            yield {"type": "status", "content": f"⚡ Executing skill '{tool_name}'..."}
            tool_result = await plugin_engine.execute_tool(tool_name, tool_args)
            yield {"type": "tool_result", "tool_name": tool_name, "result": tool_result}
            
            user_message = f"User request: '{user_message}'. Skill execution result: {json.dumps(tool_result)}. Provide a clear, natural response to the user summarizing what happened."

        messages = [{"role": "system", "content": system_prompt}]
        for h in history[-10:]:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": user_message})

        model = await self.select_best_model()
        
        ollama_worked = False
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                req_payload = {
                    "model": model,
                    "messages": messages,
                    "stream": True
                }
                async with client.stream("POST", f"{self.base_url}/api/chat", json=req_payload) as response:
                    if response.status_code == 200:
                        ollama_worked = True
                        async for line in response.aiter_lines():
                            if line.strip():
                                data = json.loads(line)
                                msg_chunk = data.get("message", {}).get("content", "")
                                if msg_chunk:
                                    yield {"type": "chunk", "content": msg_chunk}
                                if data.get("done", False):
                                    yield {"type": "done"}
                                    break
        except Exception as e:
            logger.warning(f"Ollama stream exception: {e}")

        if not ollama_worked:
            fallback_text = self._generate_fallback_reply(user_message)
            for chunk in fallback_text.split(" "):
                yield {"type": "chunk", "content": chunk + " "}
            yield {"type": "done", "note": "Generated via Nova local fallback engine (Ollama offline)."}

    async def _select_runtime_tool(self, user_message: str, history: List[Dict[str, Any]], system_prompt: str) -> Optional[tuple]:
        """Ask a tool-capable local model to choose from skills registered right now.

        Plugins are discovered from PluginEngine every request. A new plugin therefore
        becomes available to Nova without adding another keyword rule here. Risky raw
        shell/PowerShell tools are deliberately excluded from autonomous selection.
        """
        runtime_tools = plugin_engine.get_runtime_tool_definitions()
        if not runtime_tools:
            return None
        messages = [{"role": "system", "content": system_prompt + " Use a tool only when it directly fulfils the user's request."}]
        for entry in history[-4:]:
            messages.append({"role": entry["role"], "content": entry["content"]})
        messages.append({"role": "user", "content": user_message})
        try:
            model = await self.select_best_model()
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(f"{self.base_url}/api/chat", json={"model": model, "messages": messages, "tools": runtime_tools, "stream": False})
                if response.status_code != 200:
                    return None
                tool_calls = response.json().get("message", {}).get("tool_calls", [])
                if not tool_calls:
                    return None
                function = tool_calls[0].get("function", {})
                tool_name = function.get("name")
                tool_args = function.get("arguments", {})
                if tool_name not in plugin_engine.tool_map or not isinstance(tool_args, dict):
                    return None
                return tool_name, tool_args
        except Exception as exc:
            logger.debug("Runtime tool selection unavailable: %s", exc)
            return None

    def _detect_quick_intent(self, query: str) -> Optional[tuple]:
        """Quick keyword intent matching for fast skill execution."""
        q = query.lower()
        
        # 1. WINDOWS CONTROLS FIRST (Priority matching for remote Windows commands)
        if any(w in q for w in ["windows", "win pc", "on my pc", "on pc", "win"]):
            match_type = re.search(r"(?:type|write)\s+[\"'](.+)[\"']\s+(?:on\s+)?(?:windows|win pc|my pc)", query, flags=re.IGNORECASE)
            if match_type:
                return ("windows_type", {"text": match_type.group(1)})
            if any(word in q for word in ["soundbar", "lg sq75tr", "lg speaker", "lg_soundbar"]):
                return ("windows_audio_output", {"action": "use_soundbar", "device": "lg_soundbar"})
            match_volume = re.search(r"(?:set|change|put)\s+(?:the\s+)?(?:windows\s+)?volume\s+(?:to\s+)?(\d{1,3})", q)
            if match_volume:
                return ("windows_volume", {"action": "set", "level": int(match_volume.group(1))})
            if "mute" in q and "unmute" not in q:
                return ("windows_volume", {"action": "mute"})
            if "unmute" in q:
                return ("windows_volume", {"action": "unmute"})
            if "lock" in q:
                return ("windows_power", {"action": "lock"})
            if "chrome" in q:
                return ("windows_app", {"app_name": "chrome", "action": "start"})
            if "brave" in q:
                return ("windows_app", {"app_name": "brave", "action": "start"})
            if any(b in q for b in ["browser", "edge", "internet"]):
                return ("windows_app", {"app_name": "edge", "action": "start"})
            if "notepad" in q:
                return ("windows_app", {"app_name": "notepad", "action": "start"})
            if "calc" in q or "calculator" in q:
                return ("windows_app", {"app_name": "calc", "action": "start"})
            match_win_app = re.search(r"(?:open|launch|start)\s+([a-zA-Z0-9]+)", q)
            if match_win_app:
                target_app = match_win_app.group(1).strip()
                if target_app not in ["file", "terminal", "folder", "on", "my"]:
                    return ("windows_app", {"app_name": target_app, "action": "start"})

        match_win_app = re.search(r"(?:open|launch)\s+([a-zA-Z0-9\s]+)\s+on\s+(?:windows|pc)", q)
        if match_win_app:
            raw_app = match_win_app.group(1).replace("my", "").strip()
            return ("windows_app", {"app_name": raw_app, "action": "start"})

        match_ps = re.search(r"powershell\s+(.+)", q)
        if match_ps:
            return ("windows_cmd", {"command": match_ps.group(1).strip()})

        # 2. LOCAL MAC & SYSTEM CONTROLS
        if any(w in q for w in ["system stats", "cpu usage", "ram usage", "battery", "system status"]):
            return ("apps_sys_stats", {})

        if "screenshot" in q or "screen shot" in q or "capture screen" in q:
            return ("desktop_screenshot", {})

        if "read clipboard" in q or "get clipboard" in q or "pasteboard" in q:
            return ("desktop_clipboard", {"action": "read"})

        match_weather = re.search(r"weather\s+(?:in|for)?\s*([a-zA-Z\s]+)?", q)
        if match_weather:
            city = match_weather.group(1).strip() if match_weather.group(1) else "San Francisco"
            return ("weather_get", {"city": city})

        match_home_control = re.search(r"(?:turn|switch)\s+(on|off)\s+(.+)", q)
        if match_home_control:
            return ("home_control", {"action": match_home_control.group(1), "device": match_home_control.group(2).strip()})

        match_scene = re.search(r"(?:activate|run|start)\s+(?:the\s+)?scene\s+(.+)", q)
        if match_scene:
            return ("home_scene", {"scene": match_scene.group(1).strip()})

        if "find file" in q or "search file" in q:
            match_file = re.search(r"(?:find|search)\s+file\w*\s+([^\s]+)", q)
            pattern = match_file.group(1) if match_file else "*"
            return ("files_search", {"pattern": f"*{pattern}*"})

        match_knowledge = re.search(r"(?:search|find|look up)\s+(?:my\s+)?(?:documents|notes|knowledge)\s+(?:for\s+)?(.+)", q)
        if match_knowledge:
            return ("knowledge_search", {"query": match_knowledge.group(1).strip()})

        match_remember = re.search(r"remember\s+(?:that\s+)?(.+)", q)
        if match_remember:
            text_to_remember = match_remember.group(1).strip()
            return ("memory_remember", {"title": text_to_remember[:40], "content": text_to_remember})

        if any(w in q for w in ["what was i working on", "recall", "what did i say about", "search memory"]):
            return ("memory_recall", {"query": q})

        # 3. MAC APPLICATION OPENER (Fallback if no Windows keywords present)
        match_open = re.search(r"(?:open|launch)\s+(.+?)(?:\s+on\s+(?:this\s+)?(?:mac|macbook|macos))?$", q)
        if match_open:
            app_name = match_open.group(1).strip()
            if app_name and app_name not in ["file", "terminal", "folder"]:
                return ("apps_open", {"app_name": app_name})

        return None

    def _generate_fallback_reply(self, query: str) -> str:
        """Intelligent offline fallback response generator."""
        q = query.lower()
        if "hello" in q or "hi" in q or "hey" in q:
            return "Greetings! I am Nova, your local AI personal operating system. How can I assist you today?"
        elif "who are you" in q or "what can you do" in q:
            return "I am Nova—an intelligent, local personal AI system. I can search files, launch applications, execute terminal commands, check system diagnostics, and track memory."
        else:
            return f"I have processed your query: '{query}'. Nova core engine is active and ready to assist!"

# Single instance
llm_manager = LLMManager()

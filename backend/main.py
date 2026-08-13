import asyncio
import json
import logging
import secrets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Body, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List

from backend.config import SYSTEM_PROMPT
from backend.memory.database import memory_db
from backend.core.plugin_engine import plugin_engine
from backend.core.llm import llm_manager
from backend.voice.tts import tts_manager
from backend.voice.stt import stt_manager
from backend.knowledge.engine import knowledge_engine
from backend.plugins.home_automation import load_home_config, save_home_config
from backend.alexa.bridge import handle_alexa_command, load_alexa_config, save_alexa_config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("nova.main")

from fastapi.staticfiles import StaticFiles
from backend.plugins.desktop_control import SCREENSHOTS_DIR

app = FastAPI(title="Nova Core API", description="Local AI Personal Operating System Backend", version="2.0.0")

# Serve screenshots
app.mount("/screenshots", StaticFiles(directory=str(SCREENSHOTS_DIR)), name="screenshots")

# Enable CORS for frontend interface
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    await memory_db.init_db()
    logger.info("Nova core server Phase 2 initialized and ready.")

@app.get("/health")
async def health_check():
    active_model = await llm_manager.select_best_model()
    available_models = await llm_manager.get_available_models()
    return {
        "status": "online",
        "system": "Nova OS Phase 2",
        "active_model": active_model,
        "ollama_connected": len(available_models) > 0,
        "available_models": available_models,
        "plugin_count": len(plugin_engine.plugins)
    }

@app.get("/api/plugins")
async def get_plugins():
    return {
        "plugins": plugin_engine.get_plugins_metadata(),
        "tools": plugin_engine.get_all_tools()
    }

class ExecuteToolRequest(BaseModel):
    tool_name: str
    args: Dict[str, Any] = {}

@app.post("/api/plugins/execute")
async def execute_plugin_tool(request: ExecuteToolRequest):
    result = await plugin_engine.execute_tool(request.tool_name, request.args)
    return result

@app.get("/api/memory")
async def get_memory(session_id: str = "default"):
    history = await memory_db.get_recent_history(session_id=session_id, limit=30)
    facts = await memory_db.get_facts()
    return {"history": history, "facts": facts}

@app.get("/api/memory/search")
async def search_memory(query: str = ""):
    from backend.memory.vector_memory import vector_memory
    if not query.strip():
        return {"results": []}
    results = await vector_memory.search_semantic(query.strip(), limit=5)
    return {"query": query, "results": results}

class KnowledgeIndexRequest(BaseModel):
    path: str

@app.get("/api/knowledge")
async def list_knowledge_documents():
    return {"documents": await knowledge_engine.list_documents()}

@app.post("/api/knowledge/index")
async def index_knowledge_document(request: KnowledgeIndexRequest):
    try:
        return await knowledge_engine.index_file(request.path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/api/knowledge/search")
async def search_knowledge(query: str = ""):
    return {"query": query, "results": await knowledge_engine.search(query)}

class FactRequest(BaseModel):
    key: str
    value: str
    category: str = "general"

@app.post("/api/memory/facts")
async def save_fact(fact: FactRequest):
    await memory_db.save_fact(fact.key, fact.value, fact.category)
    return {"success": True, "message": f"Fact '{fact.key}' saved successfully."}

class WindowsConfigRequest(BaseModel):
    target_ip: str
    token: str

@app.get("/api/windows/config")
async def get_windows_config():
    from backend.plugins.windows_control import load_windows_config
    return load_windows_config()

@app.post("/api/windows/config")
async def update_windows_config(req: WindowsConfigRequest):
    from backend.plugins.windows_control import save_windows_config
    save_windows_config(req.target_ip, req.token)
    return {"success": True, "message": "Windows config saved successfully."}

# --- Home Assistant & Alexa Bridge ---

class HomeAssistantConfigRequest(BaseModel):
    base_url: str
    token: str

@app.get("/api/home/config")
async def get_home_config():
    return load_home_config()

@app.post("/api/home/config")
async def update_home_config(request: HomeAssistantConfigRequest):
    save_home_config(request.base_url, request.token)
    return {"success": True, "message": "Home Assistant configuration saved."}

@app.get("/api/home/devices")
async def get_home_devices():
    return await plugin_engine.execute_tool("home_devices", {})

@app.get("/api/alexa/config")
async def get_alexa_config():
    return load_alexa_config()

class AlexaConfigRequest(BaseModel):
    enabled: bool = True

@app.post("/api/alexa/config")
async def update_alexa_config(request: AlexaConfigRequest):
    config = save_alexa_config(request.enabled)
    return {"success": True, "enabled": config["enabled"]}

class AlexaCommandRequest(BaseModel):
    utterance: str

@app.post("/api/alexa/command")
async def alexa_command(request: AlexaCommandRequest, x_nova_bridge_token: str = Header(default="")):
    config = load_alexa_config()
    if not config.get("enabled") or not secrets.compare_digest(x_nova_bridge_token, config["bridge_token"]):
        raise HTTPException(status_code=401, detail="Invalid Alexa bridge token.")
    return await handle_alexa_command(request.utterance.strip())

# --- Voice API Endpoints ---

@app.get("/api/voice/voices")
async def list_voices():
    voices = tts_manager.get_available_voices()
    return {"voices": voices, "stt": stt_manager.get_status()}

class SpeakRequest(BaseModel):
    text: str
    voice: Optional[str] = None
    rate: Optional[int] = 180

@app.post("/api/voice/speak")
async def speak_text(request: SpeakRequest):
    result = await tts_manager.speak(request.text, voice_name=request.voice, rate=request.rate)
    return result

@app.post("/api/voice/stop")
async def stop_speaking():
    await tts_manager.stop()
    return {"success": True, "message": "TTS speech synthesis interrupted."}

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket chat connection opened.")
    try:
        while True:
            raw_data = await websocket.receive_text()
            data = json.loads(raw_data)
            msg_type = data.get("type", "message")
            
            if msg_type == "interrupt":
                await tts_manager.stop()
                continue

            user_msg = data.get("message", "").strip()
            session_id = data.get("session_id", "default")
            
            if not user_msg:
                continue

            # Save user message to database
            await memory_db.add_message(session_id, "user", user_msg)
            
            # Fetch recent history
            history = await memory_db.get_recent_history(session_id, limit=10)
            
            # Stream response back
            full_response = ""
            async for event in llm_manager.generate_response(user_msg, history[:-1]):
                await websocket.send_text(json.dumps(event))
                if event.get("type") == "chunk":
                    full_response += event.get("content", "")

            # Save assistant response to database
            if full_response:
                await memory_db.add_message(session_id, "assistant", full_response)

    except WebSocketDisconnect:
        logger.info("WebSocket chat connection closed.")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_text(json.dumps({"type": "error", "error": str(e)}))
        except:
            pass

if __name__ == "__main__":
    import uvicorn
    from backend.config import HOST, PORT
    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=True)

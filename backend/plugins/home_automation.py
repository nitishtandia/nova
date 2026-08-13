import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from backend.config import DATA_DIR
from backend.plugins.base import BasePlugin

logger = logging.getLogger("nova.plugins.home")
CONFIG_FILE = DATA_DIR / "home_assistant_config.json"


def load_home_config() -> Dict[str, str]:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not read Home Assistant configuration: %s", exc)
    return {"base_url": "", "token": ""}


def save_home_config(base_url: str, token: str) -> None:
    CONFIG_FILE.write_text(json.dumps({"base_url": base_url.rstrip("/"), "token": token}, indent=2))


class HomeAutomationPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "home"

    @property
    def description(self) -> str:
        return "Control Home Assistant lights, switches, scenes, media players, and other local smart-home devices."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {"name": "home_devices", "description": "List available Home Assistant devices and their current states.", "parameters": {"type": "object", "properties": {}}},
            {"name": "home_control", "description": "Turn a Home Assistant device on or off by entity ID or friendly name.", "parameters": {"type": "object", "properties": {"device": {"type": "string"}, "action": {"type": "string", "enum": ["on", "off", "toggle"]}}, "required": ["device", "action"]}},
            {"name": "home_scene", "description": "Activate a Home Assistant scene by entity ID or friendly name.", "parameters": {"type": "object", "properties": {"scene": {"type": "string"}}, "required": ["scene"]}},
        ]

    def _connection(self) -> Tuple[str, Dict[str, str]]:
        config = load_home_config()
        base_url, token = config.get("base_url", ""), config.get("token", "")
        if not base_url or not token:
            raise ValueError("Connect Home Assistant first in Nova's Home Automation panel.")
        return base_url.rstrip("/"), {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    async def _states(self) -> List[Dict[str, Any]]:
        base_url, headers = self._connection()
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(f"{base_url}/api/states", headers=headers)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _resolve_device(devices: List[Dict[str, Any]], reference: str, expected_domain: Optional[str] = None) -> Optional[Dict[str, Any]]:
        query = reference.lower().strip()
        for device in devices:
            entity_id = device.get("entity_id", "")
            friendly_name = device.get("attributes", {}).get("friendly_name", "")
            if expected_domain and not entity_id.startswith(f"{expected_domain}."):
                continue
            if query == entity_id.lower() or query == friendly_name.lower():
                return device
        for device in devices:
            entity_id = device.get("entity_id", "")
            friendly_name = device.get("attributes", {}).get("friendly_name", "")
            if expected_domain and not entity_id.startswith(f"{expected_domain}."):
                continue
            if query in entity_id.lower() or query in friendly_name.lower():
                return device
        return None

    async def _call_service(self, domain: str, service: str, entity_id: str) -> Dict[str, Any]:
        base_url, headers = self._connection()
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.post(f"{base_url}/api/services/{domain}/{service}", headers=headers, json={"entity_id": entity_id})
            response.raise_for_status()
        return {"success": True, "entity_id": entity_id, "message": f"Sent {service.replace('_', ' ')} to {entity_id}."}

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "home_devices":
                supported = ("light.", "switch.", "scene.", "media_player.", "fan.", "climate.")
                devices = [device for device in await self._states() if device.get("entity_id", "").startswith(supported)]
                return {"success": True, "devices": devices, "count": len(devices)}

            if action == "home_control":
                requested_action = args.get("action", "").lower()
                if requested_action not in {"on", "off", "toggle"}:
                    return {"success": False, "error": "Action must be on, off, or toggle."}
                device = self._resolve_device(await self._states(), args.get("device", ""))
                if not device:
                    return {"success": False, "error": "No matching Home Assistant device was found."}
                domain = device["entity_id"].split(".", 1)[0]
                if domain not in {"light", "switch", "media_player", "fan", "climate"}:
                    return {"success": False, "error": f"Nova cannot use {requested_action} on {domain} devices yet."}
                return await self._call_service(domain, f"turn_{requested_action}", device["entity_id"])

            if action == "home_scene":
                scene = self._resolve_device(await self._states(), args.get("scene", ""), "scene")
                if not scene:
                    return {"success": False, "error": "No matching scene was found."}
                return await self._call_service("scene", "turn_on", scene["entity_id"])

            return {"success": False, "error": f"Unknown Home Automation action '{action}'."}
        except ValueError as exc:
            return {"success": False, "error": str(exc)}
        except httpx.HTTPStatusError as exc:
            return {"success": False, "error": f"Home Assistant returned HTTP {exc.response.status_code}. Check the URL and access token."}
        except httpx.HTTPError:
            return {"success": False, "error": "Could not reach Home Assistant. Check that it is running and reachable from this Mac."}

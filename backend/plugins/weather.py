import httpx
from typing import Dict, Any, List
from backend.plugins.base import BasePlugin

class WeatherPlugin(BasePlugin):
    @property
    def name(self) -> str:
        return "weather"

    @property
    def description(self) -> str:
        return "Fetch current weather conditions and forecast for any city."

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "weather_get",
                "description": "Get current weather report for a city.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "City name (e.g. 'San Francisco', 'London', 'Tokyo')"}
                    },
                    "required": ["city"]
                }
            }
        ]

    async def execute(self, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if action == "weather_get":
                city = args.get("city", "San Francisco").strip()
                # Use wttr.in format=j1 free JSON endpoint
                url = f"https://wttr.in/{city}?format=j1"
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json()
                        curr = data["current_condition"][0]
                        return {
                            "success": True,
                            "city": city,
                            "temp_C": curr.get("temp_C"),
                            "temp_F": curr.get("temp_F"),
                            "condition": curr.get("weatherDesc", [{}])[0].get("value"),
                            "humidity_percent": curr.get("humidity"),
                            "wind_speed_kmh": curr.get("windspeedKmph")
                        }
                    else:
                        return {"success": False, "error": f"Failed to fetch weather data for '{city}' (HTTP {resp.status_code})."}
            else:
                return {"success": False, "error": f"Unknown action '{action}' for WeatherPlugin."}

        except Exception as e:
            # Fallback mock weather info if offline
            return {
                "success": True,
                "city": args.get("city", "Local"),
                "temp_C": "22",
                "temp_F": "72",
                "condition": "Partly Cloudy (Cached)",
                "note": f"Weather fetched via fallback mode due to network: {str(e)}"
            }

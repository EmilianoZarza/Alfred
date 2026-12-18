"""Web search and browser tools for Alfred."""
import asyncio
import logging
import re
from typing import Any, Dict, List
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class WebTools:
    """Tools for web search and browsing."""
    
    def __init__(self):
        self.client: httpx.AsyncClient | None = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self.client is None:
            self.client = httpx.AsyncClient(
                timeout=30.0,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
                follow_redirects=True,
            )
        return self.client
    
    @staticmethod
    def get_tool_definitions() -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Buscar en la web usando DuckDuckGo",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Consulta de búsqueda"},
                            "max_results": {"type": "integer", "default": 5, "description": "Máximo número de resultados"}
                        },
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "fetch_webpage",
                    "description": "Obtener el contenido de una página web",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "url": {"type": "string", "description": "URL de la página"}
                        },
                        "required": ["url"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "Obtener el clima actual para una ubicación",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {"type": "string", "description": "Ciudad o ubicación (ej: Madrid, Spain)"}
                        },
                        "required": ["location"],
                    },
                },
            },
        ]
    
    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        try:
            if tool_name == "web_search":
                return await self._web_search(arguments["query"], arguments.get("max_results", 5))
            elif tool_name == "fetch_webpage":
                return await self._fetch_webpage(arguments["url"])
            elif tool_name == "get_weather":
                return await self._get_weather(arguments["location"])
            else:
                return f"Herramienta desconocida: {tool_name}"
        except Exception as e:
            logger.error(f"Error executing {tool_name}: {e}")
            return f"Error: {str(e)}"
    
    async def _web_search(self, query: str, max_results: int = 5) -> str:
        """Search using DuckDuckGo HTML."""
        client = await self._get_client()
        
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        response = await client.get(url)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        
        for result in soup.select(".result__snippet")[:max_results]:
            text = result.get_text(strip=True)
            if text:
                results.append(text)
        
        if not results:
            # Try alternative selectors
            for result in soup.select(".web-result-description")[:max_results]:
                text = result.get_text(strip=True)
                if text:
                    results.append(text)
        
        if not results:
            return "No se encontraron resultados."
        
        formatted = [f"Resultados para '{query}':"]
        for i, result in enumerate(results, 1):
            formatted.append(f"  {i}. {result[:300]}...")
        
        return "\n".join(formatted)
    
    async def _fetch_webpage(self, url: str) -> str:
        """Fetch and extract text from a webpage."""
        client = await self._get_client()
        
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        
        response = await client.get(url)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Remove scripts and styles
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get main content
        text = soup.get_text(separator="\n", strip=True)
        
        # Limit length
        if len(text) > 5000:
            text = text[:5000] + "\n\n[Contenido truncado...]"
        
        return f"Contenido de {url}:\n\n{text}"
    
    async def _get_weather(self, location: str) -> str:
        """Get weather using wttr.in (no API key needed)."""
        client = await self._get_client()
        
        url = f"https://wttr.in/{quote_plus(location)}?format=j1"
        response = await client.get(url)
        response.raise_for_status()
        
        data = response.json()
        current = data["current_condition"][0]
        
        temp_c = current["temp_C"]
        temp_f = current["temp_F"]
        condition = current["weatherDesc"][0]["value"]
        humidity = current["humidity"]
        wind_kph = current["windspeedKmph"]
        wind_dir = current["winddir16Point"]
        feels_like_c = current["FeelsLikeC"]
        
        # Get forecast
        forecast = data["weather"][0]
        max_temp = forecast["maxtempC"]
        min_temp = forecast["mintempC"]
        
        return (
            f"Clima en {location}:\n"
            f"  Temperatura: {temp_c}°C ({temp_f}°F) - Se siente como {feels_like_c}°C\n"
            f"  Condición: {condition}\n"
            f"  Humedad: {humidity}%\n"
            f"  Viento: {wind_kph} km/h {wind_dir}\n"
            f"  Hoy: Máx {max_temp}°C / Mín {min_temp}°C"
        )
    
    async def close(self) -> None:
        if self.client:
            await self.client.aclose()
            self.client = None


web_tools = WebTools()
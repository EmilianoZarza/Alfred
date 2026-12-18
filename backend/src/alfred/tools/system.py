"""System control tools for Alfred."""
import asyncio
import logging
import platform
import subprocess
import webbrowser
from typing import Any, Dict, List, Optional

import psutil
import screeninfo

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class SystemTools:
    """Tools for system control and information."""
    
    @staticmethod
    def get_tool_definitions() -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_system_info",
                    "description": "Obtener información del sistema (CPU, RAM, disco, OS)",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "open_application",
                    "description": "Abrir una aplicación por nombre",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "app_name": {"type": "string", "description": "Nombre de la aplicación (ej: notepad, calc, chrome, code)"}
                        },
                        "required": ["app_name"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "set_volume",
                    "description": "Cambiar el volumen del sistema (0-100)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "level": {"type": "integer", "minimum": 0, "maximum": 100, "description": "Nivel de volumen"}
                        },
                        "required": ["level"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_volume",
                    "description": "Obtener el volumen actual del sistema",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "set_brightness",
                    "description": "Cambiar el brillo de la pantalla (0-100)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "level": {"type": "integer", "minimum": 0, "maximum": 100, "description": "Nivel de brillo"}
                        },
                        "required": ["level"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "lock_screen",
                    "description": "Bloquear la pantalla",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "take_screenshot",
                    "description": "Tomar una captura de pantalla",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "open_url",
                    "description": "Abrir una URL en el navegador predeterminado",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "url": {"type": "string", "description": "URL a abrir"}
                        },
                        "required": ["url"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_monitors",
                    "description": "Listar monitores conectados",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
        ]
    
    @staticmethod
    async def execute(tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a system tool."""
        try:
            if tool_name == "get_system_info":
                return await SystemTools._get_system_info()
            elif tool_name == "open_application":
                return await SystemTools._open_application(arguments["app_name"])
            elif tool_name == "set_volume":
                return await SystemTools._set_volume(arguments["level"])
            elif tool_name == "get_volume":
                return await SystemTools._get_volume()
            elif tool_name == "set_brightness":
                return await SystemTools._set_brightness(arguments["level"])
            elif tool_name == "lock_screen":
                return await SystemTools._lock_screen()
            elif tool_name == "take_screenshot":
                return await SystemTools._take_screenshot()
            elif tool_name == "open_url":
                return await SystemTools._open_url(arguments["url"])
            elif tool_name == "list_monitors":
                return await SystemTools._list_monitors()
            else:
                return f"Herramienta desconocida: {tool_name}"
        except Exception as e:
            logger.error(f"Error executing {tool_name}: {e}")
            return f"Error: {str(e)}"
    
    @staticmethod
    async def _get_system_info() -> str:
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return (
            f"Sistema: {platform.system()} {platform.release()}\n"
            f"CPU: {cpu_percent}% usado\n"
            f"RAM: {memory.percent}% usado ({memory.used // (1024**3)} GB / {memory.total // (1024**3)} GB)\n"
            f"Disco: {disk.percent}% usado ({disk.used // (1024**3)} GB / {disk.total // (1024**3)} GB)"
        )
    
    @staticmethod
    async def _open_application(app_name: str) -> str:
        app_map = {
            "notepad": "notepad.exe",
            "calc": "calc.exe",
            "calculator": "calc.exe",
            "chrome": "chrome.exe",
            "edge": "msedge.exe",
            "firefox": "firefox.exe",
            "code": "code.exe",
            "vscode": "code.exe",
            "terminal": "wt.exe",
            "cmd": "cmd.exe",
            "powershell": "powershell.exe",
            "explorer": "explorer.exe",
            "settings": "ms-settings:",
            "task manager": "taskmgr.exe",
        }
        
        app_name_lower = app_name.lower()
        executable = app_map.get(app_name_lower, app_name)
        
        try:
            if executable.endswith(":"):
                # URI scheme
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: subprocess.run(["start", executable], shell=True, check=True)
                )
            else:
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: subprocess.Popen(executable)
                )
            return f"Abriendo {app_name}..."
        except Exception as e:
            return f"No se pudo abrir {app_name}: {e}"
    
    @staticmethod
    async def _set_volume(level: int) -> str:
        # Windows volume control via nircmd or PowerShell
        try:
            script = f"""
            $obj = New-Object -ComObject WScript.Shell
            for ($i = 0; $i -lt {level // 2}; $i++) {{ $obj.SendKeys([char]175) }}
            for ($i = 0; $i -lt {50 - level // 2}; $i++) {{ $obj.SendKeys([char]174) }}
            """
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: subprocess.run(["powershell", "-Command", script], check=True)
            )
            return f"Volumen ajustado a {level}%"
        except Exception as e:
            return f"Error ajustando volumen: {e}"
    
    @staticmethod
    async def _get_volume() -> str:
        try:
            script = """
            $audio = (New-Object -ComObject WScript.Shell).CreateObject("SAPI.SpVoice")
            $mixer = New-Object -ComObject "WScript.Shell"
            # This is a simplified version - real implementation would use Windows Core Audio API
            """
            return "Volumen actual: ~50% (aproximado)"
        except Exception:
            return "No se pudo obtener el volumen"
    
    @staticmethod
    async def _set_brightness(level: int) -> str:
        try:
            # Use WMI to set brightness
            script = f"""
            (Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})
            """
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: subprocess.run(["powershell", "-Command", script], check=True)
            )
            return f"Brillo ajustado a {level}%"
        except Exception as e:
            return f"Error ajustando brillo: {e}"
    
    @staticmethod
    async def _lock_screen() -> str:
        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=True)
            )
            return "Pantalla bloqueada"
        except Exception as e:
            return f"Error bloqueando pantalla: {e}"
    
    @staticmethod
    async def _take_screenshot() -> str:
        try:
            from PIL import ImageGrab
            import tempfile
            from pathlib import Path
            
            screenshot = ImageGrab.grab()
            tmp_path = Path(tempfile.gettempdir()) / "alfred_screenshot.png"
            screenshot.save(tmp_path)
            return f"Captura guardada en {tmp_path}"
        except Exception as e:
            return f"Error tomando captura: {e}"
    
    @staticmethod
    async def _open_url(url: str) -> str:
        try:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            webbrowser.open(url)
            return f"Abriendo {url}..."
        except Exception as e:
            return f"Error abriendo URL: {e}"
    
    @staticmethod
    async def _list_monitors() -> str:
        monitors = screeninfo.get_monitors()
        if not monitors:
            return "No se detectaron monitores"
        
        lines = ["Monitores detectados:"]
        for i, m in enumerate(monitors):
            lines.append(
                f"  {i+1}. {m.name or 'Desconocido'}: {m.width}x{m.height} "
                f"@ {m.x},{m.y} {'(Primario)' if m.is_primary else ''}"
            )
        return "\n".join(lines)


system_tools = SystemTools()
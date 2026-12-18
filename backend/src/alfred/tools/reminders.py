"""Reminders and scheduling tools for Alfred."""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class RemindersTools:
    """Tools for managing reminders and simple scheduling."""
    
    def __init__(self):
        self.reminders_file = settings.data_dir / "reminders.json"
        self._reminders: List[Dict] = []
        self._loaded = False
        self._check_task: Optional[asyncio.Task] = None
    
    async def initialize(self) -> None:
        """Load reminders and start background checker."""
        await self._load()
        self._check_task = asyncio.create_task(self._check_reminders_loop())
        logger.info("Reminders initialized")
    
    async def _load(self) -> None:
        if self.reminders_file.exists():
            try:
                content = self.reminders_file.read_text(encoding="utf-8")
                self._reminders = json.loads(content)
            except Exception as e:
                logger.error(f"Error loading reminders: {e}")
                self._reminders = []
        self._loaded = True
    
    async def _save(self) -> None:
        try:
            self.reminders_file.write_text(
                json.dumps(self._reminders, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
        except Exception as e:
            logger.error(f"Error saving reminders: {e}")
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "set_reminder",
                    "description": "Crear un recordatorio para una fecha/hora específica",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "message": {"type": "string", "description": "Mensaje del recordatorio"},
                            "when": {"type": "string", "description": "Cuándo (ej: 'en 10 minutos', 'mañana a las 9', '2024-12-25 10:00')"},
                        },
                        "required": ["message", "when"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_reminders",
                    "description": "Listar todos los recordatorios pendientes",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "cancel_reminder",
                    "description": "Cancelar un recordatorio por su ID",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "reminder_id": {"type": "string", "description": "ID del recordatorio a cancelar"}
                        },
                        "required": ["reminder_id"],
                    },
                },
            },
        ]
    
    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        try:
            if tool_name == "set_reminder":
                return await self._set_reminder(arguments["message"], arguments["when"])
            elif tool_name == "list_reminders":
                return await self._list_reminders()
            elif tool_name == "cancel_reminder":
                return await self._cancel_reminder(arguments["reminder_id"])
            else:
                return f"Herramienta desconocida: {tool_name}"
        except Exception as e:
            logger.error(f"Error executing {tool_name}: {e}")
            return f"Error: {str(e)}"
    
    def _parse_time(self, when: str) -> Optional[datetime]:
        """Parse natural language time expressions (Spanish)."""
        now = datetime.now()
        when_lower = when.lower().strip()
        
        # Relative times
        if "ahora" in when_lower:
            return now
        
        # "en X minutos/horas/días"
        match = re.search(r'en\s+(\d+)\s*(minuto|minutos|hora|horas|día|días)', when_lower)
        if match:
            value = int(match.group(1))
            unit = match.group(2)
            if "minuto" in unit:
                return now + timedelta(minutes=value)
            elif "hora" in unit:
                return now + timedelta(hours=value)
            elif "día" in unit:
                return now + timedelta(days=value)
        
        # "mañana a las HH:MM"
        match = re.search(r'mañana\s+a\s+las?\s+(\d{1,2}):?(\d{2})?', when_lower)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2)) if match.group(2) else 0
            tomorrow = now + timedelta(days=1)
            return tomorrow.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        # "hoy a las HH:MM"
        match = re.search(r'hoy\s+a\s+las?\s+(\d{1,2}):?(\d{2})?', when_lower)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2)) if match.group(2) else 0
            return now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        # "a las HH:MM" (today or tomorrow if passed)
        match = re.search(r'a\s+las?\s+(\d{1,2}):?(\d{2})?', when_lower)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2)) if match.group(2) else 0
            target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if target <= now:
                target += timedelta(days=1)
            return target
        
        # ISO format: YYYY-MM-DD HH:MM
        try:
            return datetime.fromisoformat(when)
        except ValueError:
            pass
        
        # DD/MM/YYYY HH:MM
        try:
            return datetime.strptime(when, "%d/%m/%Y %H:%M")
        except ValueError:
            pass
        
        # DD/MM/YYYY
        try:
            return datetime.strptime(when, "%d/%m/%Y")
        except ValueError:
            pass
        
        return None
    
    async def _set_reminder(self, message: str, when: str) -> str:
        target_time = self._parse_time(when)
        
        if not target_time:
            return f"No entendí la fecha/hora: '{when}'. Usa formatos como 'en 10 minutos', 'mañana a las 9', '2024-12-25 10:00'."
        
        if target_time <= datetime.now():
            return "La hora debe ser en el futuro."
        
        reminder = {
            "id": f"rem_{len(self._reminders) + 1}_{int(datetime.now().timestamp())}",
            "message": message,
            "when": target_time.isoformat(),
            "created": datetime.now().isoformat(),
            "notified": False,
        }
        
        self._reminders.append(reminder)
        await self._save()
        
        time_str = target_time.strftime("%d/%m/%Y a las %H:%M")
        return f"Recordatorio creado: '{message}' para el {time_str} (ID: {reminder['id']})"
    
    async def _list_reminders(self) -> str:
        if not self._reminders:
            return "No hay recordatorios pendientes."
        
        pending = [r for r in self._reminders if not r["notified"]]
        if not pending:
            return "No hay recordatorios pendientes."
        
        lines = ["Recordatorios pendientes:"]
        for r in sorted(pending, key=lambda x: x["when"]):
            when_dt = datetime.fromisoformat(r["when"])
            time_str = when_dt.strftime("%d/%m/%Y %H:%M")
            lines.append(f"  • [{r['id']}] {time_str} - {r['message']}")
        
        return "\n".join(lines)
    
    async def _cancel_reminder(self, reminder_id: str) -> str:
        for i, r in enumerate(self._reminders):
            if r["id"] == reminder_id:
                self._reminders.pop(i)
                await self._save()
                return f"Recordatorio {reminder_id} cancelado."
        return f"Recordatorio {reminder_id} no encontrado."
    
    async def _check_reminders_loop(self) -> None:
        """Background task to check and fire reminders."""
        while True:
            try:
                now = datetime.now()
                for reminder in self._reminders:
                    if reminder["notified"]:
                        continue
                    
                    reminder_time = datetime.fromisoformat(reminder["when"])
                    if reminder_time <= now:
                        # Fire reminder
                        reminder["notified"] = True
                        await self._save()
                        
                        # Notify via callback (will be set by main app)
                        if hasattr(self, "_on_reminder_fired") and self._on_reminder_fired:
                            await self._on_reminder_fired(reminder)
                        
                        logger.info(f"Reminder fired: {reminder['message']}")
                
                await asyncio.sleep(10)  # Check every 10 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in reminder checker: {e}")
                await asyncio.sleep(10)
    
    def set_reminder_callback(self, callback) -> None:
        """Set callback for when reminder fires."""
        self._on_reminder_fired = callback
    
    async def shutdown(self) -> None:
        if self._check_task:
            self._check_task.cancel()
            try:
                await self._check_task
            except asyncio.CancelledError:
                pass


reminders_tools = RemindersTools()
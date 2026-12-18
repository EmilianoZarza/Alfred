"""Pilot Mode - AI-driven computer control via Windows UI Automation."""
import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import psutil
from pydantic import BaseModel

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


# Try to import UI Automation
try:
    import uiautomation as auto
    HAS_UIA = True
except ImportError:
    HAS_UIA = False
    logger.warning("uiautomation not installed. Pilot mode disabled. Install with: pip install uiautomation")


class PilotAction(BaseModel):
    """Represents a single pilot action."""
    action: str  # click, type, key, scroll, wait, find
    target: Optional[str] = None  # element name, selector, or text
    value: Optional[str] = None  # text to type, key to press
    coordinates: Optional[Tuple[int, int]] = None
    description: str = ""


class PilotPlan(BaseModel):
    """A sequence of pilot actions."""
    actions: List[PilotAction]
    reasoning: str = ""


@dataclass
class UIElement:
    """Represents a UI element found via UI Automation."""
    name: str
    control_type: str
    bounding_rect: Tuple[int, int, int, int]  # left, top, right, bottom
    element: Any = None  # uiautomation element
    depth: int = 0
    children: List['UIElement'] = field(default_factory=list)


class PilotMode:
    """Pilot mode for controlling Windows applications via voice."""
    
    def __init__(self):
        self._running = False
        self._current_plan: Optional[PilotPlan] = None
        self._action_index = 0
        self._stop_event = asyncio.Event()
        self._paused = False
        
    @staticmethod
    def get_tool_definitions() -> List[Dict[str, Any]]:
        if not HAS_UIA:
            return []
        return [
            {
                "type": "function",
                "function": {
                    "name": "pilot_mode_start",
                    "description": "Iniciar modo piloto - Alfred controla el PC por voz",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instruction": {"type": "string", "description": "Instrucción en lenguaje natural (ej: 'Abre calculadora y suma 12 + 30')"}
                        },
                        "required": ["instruction"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_mode_stop",
                    "description": "Detener modo piloto inmediatamente",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_mode_pause",
                    "description": "Pausar modo piloto (reanudar con pilot_mode_resume)",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_mode_resume",
                    "description": "Reanudar modo piloto pausado",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_get_screen_tree",
                    "description": "Obtener árbol de elementos UI visibles en pantalla activa",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "max_depth": {"type": "integer", "default": 3, "description": "Profundidad máxima del árbol"}
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_click_element",
                    "description": "Hacer clic en un elemento por nombre o coordenadas",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "element_name": {"type": "string", "description": "Nombre del elemento a clicar"},
                            "x": {"type": "integer", "description": "Coordenada X (alternativa)"},
                            "y": {"type": "integer", "description": "Coordenada Y (alternativa)"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_type_text",
                    "description": "Escribir texto en el elemento enfocado",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "Texto a escribir"}
                        },
                        "required": ["text"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "pilot_press_key",
                    "description": "Presionar una tecla o combinación",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "key": {"type": "string", "description": "Tecla (enter, tab, escape, ctrl+c, alt+f4, etc.)"}
                        },
                        "required": ["key"],
                    },
                },
            },
        ]
    
    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        if not HAS_UIA:
            return "Pilot mode no disponible: uiautomation no instalado"
        
        try:
            if tool_name == "pilot_mode_start":
                return await self._start_pilot(arguments["instruction"])
            elif tool_name == "pilot_mode_stop":
                return await self._stop_pilot()
            elif tool_name == "pilot_mode_pause":
                return await self._pause_pilot()
            elif tool_name == "pilot_mode_resume":
                return await self._resume_pilot()
            elif tool_name == "pilot_get_screen_tree":
                return await self._get_screen_tree(arguments.get("max_depth", 3))
            elif tool_name == "pilot_click_element":
                return await self._click_element(arguments.get("element_name"), arguments.get("x"), arguments.get("y"))
            elif tool_name == "pilot_type_text":
                return await self._type_text(arguments["text"])
            elif tool_name == "pilot_press_key":
                return await self._press_key(arguments["key"])
            else:
                return f"Herramienta piloto desconocida: {tool_name}"
        except Exception as e:
            logger.error(f"Pilot error in {tool_name}: {e}")
            return f"Error en pilot: {str(e)}"
    
    async def _start_pilot(self, instruction: str) -> str:
        """Start pilot mode with a natural language instruction."""
        if self._running:
            return "Pilot mode ya está ejecutándose. Usa pilot_mode_stop primero."
        
        # Generate plan using LLM (would be done by the agent)
        # For now, return a message that pilot mode is ready
        self._running = True
        self._stop_event.clear()
        self._paused = False
        
        # Parse instruction into basic actions (simplified)
        actions = self._parse_instruction(instruction)
        self._current_plan = PilotPlan(actions=actions, reasoning=f"Plan para: {instruction}")
        self._action_index = 0
        
        # Execute plan in background
        asyncio.create_task(self._execute_plan())
        
        return f"Pilot mode iniciado: {instruction}. Ejecutando {len(actions)} acciones..."
    
    def _parse_instruction(self, instruction: str) -> List[PilotAction]:
        """Parse natural language instruction into pilot actions (simplified)."""
        instruction_lower = instruction.lower()
        actions = []
        
        # Simple keyword-based parsing (in real implementation, LLM would do this)
        if "calculadora" in instruction_lower or "calc" in instruction_lower:
            actions.append(PilotAction(action="key", value="win", description="Abrir menú inicio"))
            actions.append(PilotAction(action="wait", value="0.5"))
            actions.append(PilotAction(action="type", value="calc", description="Escribir calc"))
            actions.append(PilotAction(action="key", value="enter", description="Abrir calculadora"))
            actions.append(PilotAction(action="wait", value="1.0"))
        
        if "suma" in instruction_lower or "+" in instruction_lower:
            # Extract numbers - simplified
            import re
            numbers = re.findall(r'\d+', instruction)
            if len(numbers) >= 2:
                for num in numbers:
                    actions.append(PilotAction(action="type", value=num, description=f"Escribir {num}"))
                    actions.append(PilotAction(action="key", value="add", description="Presionar +"))
                actions.append(PilotAction(action="key", value="enter", description="Calcular resultado"))
        
        if not actions:
            # Default: just show screen tree
            actions.append(PilotAction(action="find", target="screen", description="Analizar pantalla"))
        
        return actions
    
    async def _execute_plan(self) -> None:
        """Execute the current pilot plan."""
        if not self._current_plan:
            return
        
        for i, action in enumerate(self._current_plan.actions):
            if self._stop_event.is_set():
                break
            
            while self._paused and not self._stop_event.is_set():
                await asyncio.sleep(0.1)
            
            if self._stop_event.is_set():
                break
            
            self._action_index = i
            logger.info(f"Pilot executing action {i+1}/{len(self._current_plan.actions)}: {action.action}")
            
            try:
                await self._execute_action(action)
            except Exception as e:
                logger.error(f"Pilot action failed: {e}")
                # Continue with next action
            
            await asyncio.sleep(0.2)  # Small delay between actions
        
        self._running = False
        logger.info("Pilot plan completed")
    
    async def _execute_action(self, action: PilotAction) -> None:
        """Execute a single pilot action."""
        loop = asyncio.get_event_loop()
        
        if action.action == "click":
            if action.coordinates:
                await loop.run_in_executor(None, lambda: auto.Click(action.coordinates[0], action.coordinates[1]))
            elif action.target:
                await self._click_by_name(action.target)
        
        elif action.action == "type":
            if action.value:
                await loop.run_in_executor(None, lambda: auto.SendKeys(action.value))
        
        elif action.action == "key":
            if action.value:
                await loop.run_in_executor(None, lambda: auto.SendKeys(self._normalize_key(action.value)))
        
        elif action.action == "wait":
            wait_time = float(action.value) if action.value else 0.5
            await asyncio.sleep(wait_time)
        
        elif action.action == "scroll":
            # Scroll at current mouse position
            await loop.run_in_executor(None, lambda: auto.WheelDown(100) if action.value == "down" else auto.WheelUp(100))
        
        elif action.action == "find":
            # Just log screen tree
            tree = await self._get_screen_tree(2)
            logger.info(f"Screen tree: {tree[:500]}...")
    
    def _normalize_key(self, key: str) -> str:
        """Normalize key name for SendKeys."""
        key_map = {
            "enter": "{ENTER}",
            "tab": "{TAB}",
            "escape": "{ESC}",
            "esc": "{ESC}",
            "space": " ",
            "up": "{UP}",
            "down": "{DOWN}",
            "left": "{LEFT}",
            "right": "{RIGHT}",
            "add": "{ADD}",
            "subtract": "{SUBTRACT}",
            "multiply": "{MULTIPLY}",
            "divide": "{DIVIDE}",
            "win": "{LWIN}",
            "ctrl": "^",
            "alt": "%",
            "shift": "+",
        }
        key_lower = key.lower()
        
        # Handle combinations like ctrl+c
        if "+" in key:
            parts = key.split("+")
            modifiers = ""
            for p in parts[:-1]:
                modifiers += key_map.get(p.strip(), p.strip())
            main_key = key_map.get(parts[-1].strip(), parts[-1].strip())
            return modifiers + main_key
        
        return key_map.get(key_lower, key_lower)
    
    async def _click_by_name(self, name: str) -> bool:
        """Find and click element by name."""
        try:
            # Get desktop
            desktop = auto.GetRootControl()
            
            # Search for element with matching name
            def find_element(control, target_name):
                if target_name.lower() in (control.Name or "").lower():
                    return control
                for child in control.GetChildren():
                    result = find_element(child, target_name)
                    if result:
                        return result
                return None
            
            element = await asyncio.get_event_loop().run_in_executor(
                None, lambda: find_element(desktop, name)
            )
            
            if element and element.BoundingRectangle:
                rect = element.BoundingRectangle
                x = (rect.left + rect.right) // 2
                y = (rect.top + rect.bottom) // 2
                await asyncio.get_event_loop().run_in_executor(None, lambda: auto.Click(x, y))
                return True
            return False
        except Exception as e:
            logger.error(f"Click by name failed: {e}")
            return False
    
    async def _stop_pilot(self) -> str:
        """Stop pilot mode immediately."""
        self._stop_event.set()
        self._running = False
        self._current_plan = None
        return "Pilot mode detenido"
    
    async def _pause_pilot(self) -> str:
        """Pause pilot mode."""
        self._paused = True
        return "Pilot mode pausado"
    
    async def _resume_pilot(self) -> str:
        """Resume pilot mode."""
        self._paused = False
        return "Pilot mode reanudado"
    
    async def _get_screen_tree(self, max_depth: int = 3) -> str:
        """Get UI tree of active window."""
        try:
            desktop = auto.GetRootControl()
            
            def build_tree(control, depth=0):
                if depth > max_depth:
                    return None
                
                name = control.Name or control.ClassName or "Unknown"
                rect = control.BoundingRectangle
                rect_str = f"({rect.left},{rect.top},{rect.right},{rect.bottom})" if rect else "no rect"
                
                children = []
                for child in control.GetChildren():
                    child_tree = build_tree(child, depth + 1)
                    if child_tree:
                        children.append(child_tree)
                
                return {
                    "name": name[:100],
                    "type": control.ControlTypeName,
                    "rect": rect_str,
                    "children": children[:20]  # Limit children
                }
            
            tree = build_tree(desktop)
            import json
            return json.dumps(tree, ensure_ascii=False, indent=2)[:3000]
        except Exception as e:
            return f"Error obteniendo árbol UI: {e}"
    
    async def _click_element(self, element_name: Optional[str], x: Optional[int], y: Optional[int]) -> str:
        """Click element by name or coordinates."""
        if x is not None and y is not None:
            await asyncio.get_event_loop().run_in_executor(None, lambda: auto.Click(x, y))
            return f"Click en coordenadas ({x}, {y})"
        
        if element_name:
            success = await self._click_by_name(element_name)
            return f"Click en '{element_name}': {'OK' if success else 'No encontrado'}"
        
        return "Especifica element_name o coordenadas x,y"
    
    async def _type_text(self, text: str) -> str:
        """Type text at current focus."""
        await asyncio.get_event_loop().run_in_executor(None, lambda: auto.SendKeys(text))
        return f"Escrito: {text[:50]}..."
    
    async def _press_key(self, key: str) -> str:
        """Press a key."""
        normalized = self._normalize_key(key)
        await asyncio.get_event_loop().run_in_executor(None, lambda: auto.SendKeys(normalized))
        return f"Tecla presionada: {key}"


pilot_mode = PilotMode()
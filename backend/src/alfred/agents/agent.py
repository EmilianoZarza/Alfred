"""Main Alfred Agent - orchestrates voice, tools, and LLM."""
import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from alfred.agents.brain import (
    LLMProvider,
    Message,
    ALFRED_SYSTEM_PROMPT,
    get_llm_provider,
)
from alfred.tools.system import system_tools
from alfred.tools.web import web_tools
from alfred.tools.reminders import reminders_tools
from alfred.tools.pilot import pilot_mode
from alfred.tools.calendar import calendar_tools, gmail_tools
from alfred.voice.stt import stt_engine
from alfred.voice.tts import tts_engine
from alfred.voice.voice_id import voice_id
from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class AlfredAgent:
    """Main Alfred agent that handles conversations and tool use."""
    
    def __init__(self):
        self.llm: Optional[LLMProvider] = None
        self.conversation_history: List[Message] = []
        self._initialized = False
        self._tool_map = {
            "get_system_info": system_tools.execute,
            "open_application": system_tools.execute,
            "set_volume": system_tools.execute,
            "get_volume": system_tools.execute,
            "set_brightness": system_tools.execute,
            "lock_screen": system_tools.execute,
            "take_screenshot": system_tools.execute,
            "open_url": system_tools.execute,
            "list_monitors": system_tools.execute,
            "web_search": web_tools.execute,
            "fetch_webpage": web_tools.execute,
            "get_weather": web_tools.execute,
            "set_reminder": reminders_tools.execute,
            "list_reminders": reminders_tools.execute,
            "cancel_reminder": reminders_tools.execute,
            "pilot_mode_start": pilot_mode.execute,
            "pilot_mode_stop": pilot_mode.execute,
            "pilot_mode_pause": pilot_mode.execute,
            "pilot_mode_resume": pilot_mode.execute,
            "pilot_get_screen_tree": pilot_mode.execute,
            "pilot_click_element": pilot_mode.execute,
            "pilot_type_text": pilot_mode.execute,
            "pilot_press_key": pilot_mode.execute,
            "get_calendar_events": calendar_tools.execute,
            "get_today_events": calendar_tools.execute,
            "create_calendar_event": calendar_tools.execute,
            "get_gmail_messages": gmail_tools.execute,
            "send_gmail": gmail_tools.execute,
            "search_gmail": gmail_tools.execute,
        }
    
    async def initialize(self) -> None:
        """Initialize all components."""
        if self._initialized:
            return
        
        # Initialize LLM
        self.llm = get_llm_provider()
        
        # Initialize tools
        await reminders_tools.initialize()
        reminders_tools.set_reminder_callback(self._on_reminder_fired)
        
        # Initialize voice
        await stt_engine.initialize()
        await tts_engine.initialize()
        
        if settings.voice_id_enabled:
            await voice_id.initialize()
        
        # Load system prompt
        self.conversation_history = [
            Message(role="system", content=ALFRED_SYSTEM_PROMPT)
        ]
        
        self._initialized = True
        logger.info("Alfred agent initialized")
    
    def _get_all_tools(self) -> List[Dict]:
        """Get all tool definitions for the LLM."""
        tools = []
        tools.extend(system_tools.get_tool_definitions())
        tools.extend(web_tools.get_tool_definitions())
        tools.extend(reminders_tools.get_tool_definitions())
        if settings.enable_pilot_mode:
            tools.extend(pilot_mode.get_tool_definitions())
        if settings.enable_calendar:
            tools.extend(calendar_tools.get_tool_definitions())
        if settings.enable_gmail:
            tools.extend(gmail_tools.get_tool_definitions())
        return tools
    
    async def process_text(self, user_text: str, user_id: int = 0) -> str:
        """Process a text message from user."""
        if not self._initialized:
            await self.initialize()
        
        # Voice ID check (if enabled and not first message)
        if settings.voice_id_enabled and voice_id.is_enrolled():
            # In a real implementation, we'd verify the speaker here
            # For text messages, we skip this
            pass
        
        # Add user message to history
        self.conversation_history.append(Message(role="user", content=user_text))
        
        # Get response from LLM with tools
        response = await self._chat_with_tools()
        
        # Add assistant response to history
        self.conversation_history.append(Message(role="assistant", content=response))
        
        # Trim history if too long
        self._trim_history()
        
        return response
    
    async def process_voice(self, audio_data: bytes, user_id: int = 0) -> Tuple[str, bytes]:
        """Process voice input: STT -> LLM -> TTS."""
        if not self._initialized:
            await self.initialize()
        
        # Convert bytes to numpy array for STT
        import numpy as np
        import soundfile as sf
        import io
        
        # Load audio
        audio_array, sample_rate = sf.read(io.BytesIO(audio_data))
        
        # Voice ID verification
        if settings.voice_id_enabled and voice_id.is_enrolled():
            verified, similarity = await voice_id.verify(audio_array, sample_rate)
            if not verified:
                return (
                    "Lo siento, no te he reconocido. Por favor, repite la frase de activación.",
                    await tts_engine.speak("Lo siento, no te he reconocido.")
                )
        
        # Transcribe
        text = await stt_engine.transcribe(audio_array, sample_rate)
        
        if not text.strip():
            return ("No te he entendido. ¿Podrías repetirlo?", 
                   await tts_engine.speak("No te he entendido. ¿Podrías repetirlo?"))
        
        logger.info(f"Transcribed: {text}")
        
        # Process text
        response_text = await self.process_text(text, user_id)
        
        # Synthesize response
        response_voice = await tts_engine.speak(response_text)
        
        return response_text, response_voice
    
    async def _chat_with_tools(self, max_iterations: int = 3) -> str:
        """Chat with LLM using tools, handling tool calls."""
        tools = self._get_all_tools()
        
        for _ in range(max_iterations):
            response = await self.llm.chat(
                self.conversation_history,
                tools=tools,
                stream=False,
            )
            
            if response.tool_calls:
                # Execute tool calls
                self.conversation_history.append(
                    Message(role="assistant", content="", tool_calls=response.tool_calls)
                )
                
                for tool_call in response.tool_calls:
                    tool_name = tool_call["function"]["name"]
                    tool_args = json.loads(tool_call["function"]["arguments"])
                    
                    logger.info(f"Calling tool: {tool_name} with {tool_args}")
                    
                    if tool_name in self._tool_map:
                        result = await self._tool_map[tool_name](tool_name, tool_args)
                    else:
                        result = f"Herramienta no encontrada: {tool_name}"
                    
                    # Add tool result to history
                    self.conversation_history.append(
                        Message(
                            role="tool",
                            content=str(result),
                            tool_call_id=tool_call["id"],
                        )
                    )
                
                # Continue loop to let LLM process tool results
                continue
            
            # No tool calls, return final response
            return response.content or "Lo siento, no pude generar una respuesta."
        
        return "Se alcanzó el límite de iteraciones. Intenta reformular tu petición."
    
    def _trim_history(self, max_messages: int = 20) -> None:
        """Trim conversation history to prevent token overflow."""
        if len(self.conversation_history) > max_messages:
            # Keep system prompt + recent messages
            system_msg = self.conversation_history[0]
            recent = self.conversation_history[-(max_messages - 1):]
            self.conversation_history = [system_msg] + recent
    
    async def _on_reminder_fired(self, reminder: Dict) -> None:
        """Callback when a reminder fires."""
        message = f"⏰ Recordatorio: {reminder['message']}"
        logger.info(f"Reminder fired: {message}")
        
        # In a real implementation, this would send a notification
        # via WebSocket to the frontend, Telegram, etc.
        # For now, we'll speak it if TTS is available
        try:
            await tts_engine.speak(message)
        except Exception as e:
            logger.error(f"Error speaking reminder: {e}")
    
    async def enroll_voice(self, audio_data: bytes) -> bool:
        """Enroll user's voice for Voice ID."""
        import numpy as np
        import soundfile as sf
        import io
        
        audio_array, sample_rate = sf.read(io.BytesIO(audio_data))
        return await voice_id.enroll(audio_array, sample_rate)
    
    async def shutdown(self) -> None:
        """Clean shutdown."""
        await reminders_tools.shutdown()
        await web_tools.close()
        if self.llm:
            await self.llm.close()
        logger.info("Alfred agent shut down")


# Global agent instance
alfred_agent = AlfredAgent()
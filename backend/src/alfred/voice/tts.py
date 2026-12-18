"""Text-to-Speech engine with multiple backends."""
import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Optional

import pyttsx3

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class TTSEngine:
    """Text-to-speech engine supporting multiple backends."""
    
    def __init__(self):
        self._engine: Optional[pyttsx3.Engine] = None
        self._kokoro_available = False
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize TTS engine."""
        if self._initialized:
            return
        
        if settings.tts_engine == "pyttsx3":
            await self._init_pyttsx3()
        elif settings.tts_engine == "kokoro":
            await self._init_kokoro()
        
        self._initialized = True
        logger.info(f"TTS engine initialized: {settings.tts_engine}")
    
    async def _init_pyttsx3(self) -> None:
        """Initialize pyttsx3 (system TTS)."""
        loop = asyncio.get_event_loop()
        self._engine = await loop.run_in_executor(None, pyttsx3.init)
        
        # Configure voice
        if settings.tts_voice_id:
            self._engine.setProperty('voice', settings.tts_voice_id)
        else:
            # Try to find a good Spanish/English voice
            voices = self._engine.getProperty('voices')
            for voice in voices:
                if any(lang in voice.id.lower() for lang in ['spanish', 'es_', 'es-', 'mexico']):
                    self._engine.setProperty('voice', voice.id)
                    logger.info(f"Selected Spanish voice: {voice.name}")
                    break
        
        self._engine.setProperty('rate', settings.tts_rate)
        self._engine.setProperty('volume', settings.tts_volume)
    
    async def _init_kokoro(self) -> None:
        """Initialize Kokoro TTS (neural, higher quality)."""
        try:
            from kokoro_onnx import Kokoro
            self._kokoro = Kokoro(
                model_path=str(settings.models_dir / "kokoro" / "kokoro-v1.0.onnx"),
                voices_path=str(settings.models_dir / "kokoro" / "voices.json"),
            )
            self._kokoro_available = True
            logger.info("Kokoro TTS initialized")
        except ImportError:
            logger.warning("Kokoro not available, falling back to pyttsx3")
            await self._init_pyttsx3()
        except FileNotFoundError:
            logger.warning("Kokoro model not found, falling back to pyttsx3")
            await self._init_pyttsx3()
    
    async def speak(self, text: str) -> bytes:
        """Convert text to speech and return audio bytes."""
        if not self._initialized:
            await self.initialize()
        
        if settings.tts_engine == "kokoro" and self._kokoro_available:
            return await self._speak_kokoro(text)
        else:
            return await self._speak_pyttsx3(text)
    
    async def _speak_pyttsx3(self, text: str) -> bytes:
        """Speak using pyttsx3 and return WAV bytes."""
        loop = asyncio.get_event_loop()
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        
        def _save_to_file():
            self._engine.save_to_file(text, tmp_path)
            self._engine.runAndWait()
        
        await loop.run_in_executor(None, _save_to_file)
        
        # Read the generated file
        with open(tmp_path, "rb") as f:
            audio_data = f.read()
        
        # Cleanup
        Path(tmp_path).unlink(missing_ok=True)
        return audio_data
    
    async def _speak_kokoro(self, text: str) -> bytes:
        """Speak using Kokoro and return WAV bytes."""
        loop = asyncio.get_event_loop()
        
        def _generate():
            return self._kokoro.create(
                text,
                voice=settings.kokoro_voice,
                speed=1.0,
            )
        
        samples, sample_rate = await loop.run_in_executor(None, _generate)
        
        # Convert to WAV bytes
        import soundfile as sf
        import io
        
        buffer = io.BytesIO()
        await loop.run_in_executor(
            None,
            lambda: sf.write(buffer, samples, sample_rate, format='WAV')
        )
        return buffer.getvalue()
    
    async def speak_to_file(self, text: str, output_path: Path) -> None:
        """Speak text and save directly to file."""
        audio_data = await self.speak(text)
        output_path.write_bytes(audio_data)
    
    def get_available_voices(self) -> list[dict]:
        """Get list of available system voices."""
        if self._engine:
            voices = self._engine.getProperty('voices')
            return [
                {"id": v.id, "name": v.name, "languages": getattr(v, 'languages', [])}
                for v in voices
            ]
        return []


tts_engine = TTSEngine()
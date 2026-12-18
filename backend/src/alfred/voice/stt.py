"""Speech-to-Text using faster-whisper (local, offline)."""
import asyncio
import logging
from pathlib import Path
from typing import AsyncGenerator, Optional

import numpy as np
from faster_whisper import WhisperModel

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class STTEngine:
    """Local speech-to-text engine using faster-whisper."""
    
    def __init__(self):
        self.model: Optional[WhisperModel] = None
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize the Whisper model."""
        if self._initialized:
            return
        
        logger.info(f"Loading Whisper model: {settings.stt_model} on {settings.stt_device}")
        
        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        self.model = await loop.run_in_executor(
            None,
            lambda: WhisperModel(
                settings.stt_model,
                device=settings.stt_device,
                compute_type=settings.stt_compute_type,
                download_root=str(settings.models_dir / "whisper"),
            )
        )
        self._initialized = True
        logger.info("STT engine initialized")
    
    async def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe audio data to text."""
        if not self._initialized:
            await self.initialize()
        
        # Normalize audio
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32) / 32768.0
        
        # Run transcription in executor
        loop = asyncio.get_event_loop()
        segments, info = await loop.run_in_executor(
            None,
            lambda: self.model.transcribe(
                audio_data,
                language=settings.stt_language,
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
            )
        )
        
        text = " ".join(segment.text for segment in segments).strip()
        logger.debug(f"STT result ({info.language}): {text}")
        return text
    
    async def transcribe_stream(self, audio_queue: asyncio.Queue) -> AsyncGenerator[str, None]:
        """Transcribe streaming audio (for future real-time implementation)."""
        # Placeholder for streaming transcription
        raise NotImplementedError("Streaming transcription not yet implemented")


stt_engine = STTEngine()
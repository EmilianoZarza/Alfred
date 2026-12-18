"""Wake word detection - supports Picovoice Porcupine and OpenWakeWord."""
import asyncio
import logging
import struct
from pathlib import Path
from typing import Optional, Callable, Awaitable

import numpy as np
import pyaudio

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class WakeWordDetectorBase:
    """Base class for wake word detectors."""
    
    def __init__(self, on_detected: Callable[[], Awaitable[None]]):
        self.on_detected = on_detected
        self._running = False
        self._task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._listen_loop())
        logger.info("Wake word detection started")
    
    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Wake word detection stopped")
    
    async def _listen_loop(self) -> None:
        raise NotImplementedError
    
    async def cleanup(self) -> None:
        await self.stop()


class PorcupineDetector(WakeWordDetectorBase):
    """Wake word detection using Picovoice Porcupine (requires access key)."""
    
    def __init__(self, on_detected: Callable[[], Awaitable[None]]):
        super().__init__(on_detected)
        self.porcupine = None
        self.audio_stream = None
        self.pyaudio = None
    
    async def initialize(self) -> None:
        """Initialize Porcupine with custom wake word."""
        if not settings.porcupine_access_key:
            raise ValueError("Porcupine access key required. Get one at https://console.picovoice.ai/")
        
        # Try to import pvporcupine
        try:
            import pvporcupine
        except ImportError:
            raise ImportError("pvporcupine not installed. Run: uv add pvporcupine")
        
        keyword_path = settings.models_dir / "porcupine" / f"{settings.wake_word}_windows.ppn"
        keyword_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not keyword_path.exists():
            logger.warning(f"Custom wake word model not found at {keyword_path}")
            logger.warning("Using built-in 'computer' keyword. Generate custom model at Picovoice Console.")
            keyword_paths = [pvporcupine.KEYWORD_PATHS["computer"]]
        else:
            keyword_paths = [str(keyword_path)]
        
        loop = asyncio.get_event_loop()
        self.porcupine = await loop.run_in_executor(
            None,
            lambda: pvporcupine.create(
                access_key=settings.porcupine_access_key,
                keyword_paths=keyword_paths,
                sensitivities=[settings.wake_word_sensitivity],
            )
        )
        
        self.pyaudio = pyaudio.PyAudio()
        self.audio_stream = self.pyaudio.open(
            rate=self.porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self.porcupine.frame_length,
        )
        
        logger.info(f"Porcupine detector initialized: '{settings.wake_word}' (sample_rate={self.porcupine.sample_rate})")
    
    async def _listen_loop(self) -> None:
        """Main listening loop for Porcupine."""
        loop = asyncio.get_event_loop()
        
        while self._running:
            try:
                pcm = await loop.run_in_executor(
                    None,
                    lambda: self.audio_stream.read(self.porcupine.frame_length, exception_on_overflow=False)
                )
                
                pcm_unpacked = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                keyword_index = self.porcupine.process(pcm_unpacked)
                
                if keyword_index >= 0:
                    logger.info(f"Wake word detected: {settings.wake_word}")
                    await self.on_detected()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Wake word detection error: {e}")
                await asyncio.sleep(0.1)
    
    async def cleanup(self) -> None:
        await self.stop()
        
        if self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
        if self.pyaudio:
            self.pyaudio.terminate()
        if self.porcupine:
            self.porcupine.delete()
        
        logger.info("Porcupine detector cleaned up")


class OpenWakeWordDetector(WakeWordDetectorBase):
    """Wake word detection using OpenWakeWord (no API key required, fully local)."""
    
    # Pre-trained models available in openwakeword
    PRETRAINED_MODELS = {
        "alexa": "alexa",
        "hey_jarvis": "hey_jarvis",
        "hey_mycroft": "hey_mycroft",
        "ok_nabu": "ok_nabu",
    }
    
    def __init__(self, on_detected: Callable[[], Awaitable[None]]):
        super().__init__(on_detected)
        self.model = None
        self.audio_stream = None
        self.pyaudio = None
        self._chunk_size = 1280  # OpenWakeWord expects 1280 samples (80ms at 16kHz)
        self._sample_rate = 16000
    
    async def initialize(self) -> None:
        """Initialize OpenWakeWord model."""
        try:
            from openwakeword.model import Model
        except ImportError:
            raise ImportError("openwakeword not installed. Run: uv add openwakeword")
        
        # Determine which model to use
        wake_word = settings.wake_word.lower()
        
        if wake_word in self.PRETRAINED_MODELS:
            model_name = self.PRETRAINED_MODELS[wake_word]
            logger.info(f"Using pre-trained OpenWakeWord model: '{model_name}'")
        elif wake_word == "alfred":
            # Try to use hey_jarvis as closest match for "Alfred"
            # User can train custom model later
            model_name = "hey_jarvis"
            logger.info(f"No pre-trained 'alfred' model. Using 'hey_jarvis' as closest match.")
            logger.info("Say 'Hey Jarvis' to activate. For custom 'Alfred', train with: openwakeword train")
        else:
            # Default to hey_jarvis
            model_name = "hey_jarvis"
            logger.warning(f"Unknown wake word '{wake_word}', defaulting to 'hey_jarvis'")
        
        loop = asyncio.get_event_loop()
        self.model = await loop.run_in_executor(
            None,
            lambda: Model(
                wakeword_models=[model_name],
                inference_framework="onnx",
                enable_speex_noise_suppression=False,  # Disabled: speexdsp_ns not available on Python 3.13
            )
        )
        
        self.pyaudio = pyaudio.PyAudio()
        self.audio_stream = self.pyaudio.open(
            rate=self._sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self._chunk_size,
        )
        
        logger.info(f"OpenWakeWord detector initialized: '{model_name}' (sample_rate={self._sample_rate}, chunk={self._chunk_size})")
        if model_name == "hey_jarvis":
            logger.info("  Palabra de activación: 'Hey Jarvis'")
    
    async def _listen_loop(self) -> None:
        """Main listening loop for OpenWakeWord."""
        loop = asyncio.get_event_loop()
        
        while self._running:
            try:
                # Read audio chunk
                pcm = await loop.run_in_executor(
                    None,
                    lambda: self.audio_stream.read(self._chunk_size, exception_on_overflow=False)
                )
                
                # Convert to numpy array
                audio_data = np.frombuffer(pcm, dtype=np.int16)
                
                # Process with OpenWakeWord
                prediction = await loop.run_in_executor(
                    None,
                    lambda: self.model.predict(audio_data)
                )
                
                # Check if any model detected wake word (threshold ~0.5)
                for model_name, score in prediction.items():
                    if score > 0.5:
                        logger.info(f"Wake word detected: {model_name} (score: {score:.3f})")
                        await self.on_detected()
                        break
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Wake word detection error: {e}")
                await asyncio.sleep(0.1)
    
    async def cleanup(self) -> None:
        await self.stop()
        
        if self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
        if self.pyaudio:
            self.pyaudio.terminate()
        
        logger.info("OpenWakeWord detector cleaned up")


class AudioRecorder:
    """Records audio from microphone after wake word detection."""
    
    def __init__(self, sample_rate: int = 16000, chunk_size: int = 1024):
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.pyaudio: Optional[pyaudio.PyAudio] = None
        self.stream: Optional[pyaudio.PyAudio.Stream] = None
        self._recording = False
    
    async def start_recording(self) -> None:
        """Start recording audio."""
        loop = asyncio.get_event_loop()
        self.pyaudio = await loop.run_in_executor(None, pyaudio.PyAudio)
        self.stream = await loop.run_in_executor(
            None,
            lambda: self.pyaudio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
            )
        )
        self._recording = True
    
    async def stop_recording(self) -> bytes:
        """Stop recording and return audio data."""
        self._recording = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.pyaudio:
            self.pyaudio.terminate()
        
        return b""
    
    async def record_until_silence(
        self,
        silence_threshold: int = 500,
        max_duration: float = 10.0,
        min_duration: float = 0.5
    ) -> bytes:
        """Record until silence detected or max duration reached."""
        
        await self.start_recording()
        
        frames = []
        silent_chunks = 0
        chunks_per_second = self.sample_rate / self.chunk_size
        max_chunks = int(max_duration * chunks_per_second)
        min_chunks = int(min_duration * chunks_per_second)
        silence_chunks_needed = int(silence_threshold / 1000 * chunks_per_second)
        
        loop = asyncio.get_event_loop()
        
        try:
            for _ in range(max_chunks):
                if not self._recording:
                    break
                
                data = await loop.run_in_executor(
                    None,
                    lambda: self.stream.read(self.chunk_size, exception_on_overflow=False)
                )
                frames.append(data)
                
                # Check for silence
                audio_chunk = np.frombuffer(data, dtype=np.int16)
                rms = np.sqrt(np.mean(audio_chunk.astype(np.float32) ** 2))
                
                if rms < 300:  # Silence threshold
                    silent_chunks += 1
                    if silent_chunks >= silence_chunks_needed and len(frames) >= min_chunks:
                        break
                else:
                    silent_chunks = 0
        
        finally:
            await self.stop_recording()
        
        return b"".join(frames)


def create_wake_word_detector(on_detected: Callable[[], Awaitable[None]]) -> WakeWordDetectorBase:
    """Factory function to create the appropriate wake word detector."""
    engine = getattr(settings, 'wake_word_engine', 'openwakeword').lower()
    
    if engine == 'porcupine':
        if not settings.porcupine_access_key:
            logger.warning("Porcupine access key not set, falling back to OpenWakeWord")
            engine = 'openwakeword'
    
    if engine == 'openwakeword':
        logger.info("Using OpenWakeWord (no API key required)")
        return OpenWakeWordDetector(on_detected)
    else:
        logger.info("Using Picovoice Porcupine")
        return PorcupineDetector(on_detected)
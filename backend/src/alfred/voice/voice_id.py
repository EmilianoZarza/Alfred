"""Voice ID / Speaker Verification using WeSpeaker/ResNet34 (ONNX)."""
import asyncio
import logging
from pathlib import Path
from typing import Optional

import numpy as np
import onnxruntime as ort

from alfred.config.settings import settings

logger = logging.getLogger(__name__)


class VoiceID:
    """Speaker verification using WeSpeaker ResNet34 model (ONNX)."""
    
    def __init__(self):
        self.session: Optional[ort.InferenceSession] = None
        self.enrollment_embedding: Optional[np.ndarray] = None
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize the speaker verification model."""
        if self._initialized:
            return
        
        # Try new filename first, then old
        if settings.voice_id_model_path:
            model_path = settings.voice_id_model_path
        else:
            new_path = settings.models_dir / "wespeaker" / "voxceleb_resnet34_LM.onnx"
            old_path = settings.models_dir / "wespeaker" / "resnet34.onnx"
            model_path = str(new_path if new_path.exists() else old_path)
        
        if not Path(model_path).exists():
            logger.warning(f"Voice ID model not found at {model_path}")
            logger.warning("Voice ID disabled. Download model from HuggingFace: Wespeaker/wespeaker-voxceleb-resnet34-LM")
            return
        
        loop = asyncio.get_event_loop()
        self.session = await loop.run_in_executor(
            None,
            lambda: ort.InferenceSession(
                model_path,
                providers=['CPUExecutionProvider']
            )
        )
        
        # Load enrollment if exists
        enrollment_path = settings.data_dir / "voice_id.npy"
        if enrollment_path.exists():
            self.enrollment_embedding = np.load(enrollment_path)
            logger.info("Loaded existing voice enrollment")
        
        self._initialized = True
        logger.info("Voice ID initialized")
    
    def _preprocess_audio(self, audio: np.ndarray, sample_rate: int = 16000) -> np.ndarray:
        """Preprocess audio for the model."""
        # Resample if needed (model expects 16kHz)
        if sample_rate != 16000:
            import librosa
            audio = librosa.resample(audio, orig_sr=sample_rate, target_sr=16000)
        
        # Normalize
        audio = audio.astype(np.float32)
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio))
        
        # Pad or truncate to expected length (e.g., 4 seconds = 64000 samples)
        target_length = 64000
        if len(audio) > target_length:
            audio = audio[:target_length]
        elif len(audio) < target_length:
            audio = np.pad(audio, (0, target_length - len(audio)))
        
        # Add batch and channel dimensions: [1, 1, T]
        return audio.reshape(1, 1, -1)
    
    async def extract_embedding(self, audio: np.ndarray, sample_rate: int = 16000) -> np.ndarray:
        """Extract speaker embedding from audio."""
        if not self._initialized or not self.session:
            raise RuntimeError("Voice ID not initialized")
        
        input_data = self._preprocess_audio(audio, sample_rate)
        
        loop = asyncio.get_event_loop()
        outputs = await loop.run_in_executor(
            None,
            lambda: self.session.run(None, {"input": input_data})
        )
        
        embedding = outputs[0].flatten()
        # Normalize embedding
        embedding = embedding / np.linalg.norm(embedding)
        return embedding
    
    async def enroll(self, audio: np.ndarray, sample_rate: int = 16000) -> bool:
        """Enroll a new speaker (save their voice profile)."""
        embedding = await self.extract_embedding(audio, sample_rate)
        
        if self.enrollment_embedding is not None:
            # Average with existing enrollment
            self.enrollment_embedding = (self.enrollment_embedding + embedding) / 2
            self.enrollment_embedding /= np.linalg.norm(self.enrollment_embedding)
        else:
            self.enrollment_embedding = embedding
        
        # Save enrollment
        enrollment_path = settings.data_dir / "voice_id.npy"
        np.save(enrollment_path, self.enrollment_embedding)
        
        logger.info("Voice enrollment saved")
        return True
    
    async def verify(self, audio: np.ndarray, sample_rate: int = 16000) -> tuple[bool, float]:
        """Verify if audio matches enrolled speaker."""
        if self.enrollment_embedding is None:
            # No enrollment - allow all (first run)
            return True, 1.0
        
        test_embedding = await self.extract_embedding(audio, sample_rate)
        
        # Cosine similarity
        similarity = np.dot(self.enrollment_embedding, test_embedding)
        similarity = float(np.clip(similarity, -1.0, 1.0))
        
        verified = similarity >= settings.voice_id_threshold
        logger.debug(f"Voice ID similarity: {similarity:.3f} (threshold: {settings.voice_id_threshold})")
        
        return verified, similarity
    
    def is_enrolled(self) -> bool:
        """Check if a voice profile exists."""
        return self.enrollment_embedding is not None
    
    async def reset_enrollment(self) -> None:
        """Reset voice enrollment."""
        self.enrollment_embedding = None
        enrollment_path = settings.data_dir / "voice_id.npy"
        enrollment_path.unlink(missing_ok=True)
        logger.info("Voice enrollment reset")


voice_id = VoiceID()
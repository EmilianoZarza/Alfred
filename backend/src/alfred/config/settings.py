"""Alfred configuration settings."""
import os
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _find_env_file() -> str | None:
    """Locate the project's .env regardless of the current working directory.

    Searches the CWD and its parents, then the package location and its
    parents, and returns the first .env found. This lets the backend be
    launched from either the project root or the backend/ directory.
    """
    search_roots: list[Path] = []
    cwd = Path.cwd()
    search_roots.extend([cwd, *cwd.parents])
    here = Path(__file__).resolve()
    search_roots.extend([here.parent, *here.parents])

    seen: set[Path] = set()
    for directory in search_roots:
        if directory in seen:
            continue
        seen.add(directory)
        env_path = directory / ".env"
        if env_path.is_file():
            return str(env_path)
    return None


class AlfredSettings(BaseSettings):
    """Main Alfred settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=_find_env_file(),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # App info
    app_name: str = "Alfred"
    app_version: str = "0.1.0"
    debug: bool = False
    
    # Paths
    data_dir: Path = Field(
        default_factory=lambda: Path.home() / ".alfred",
        description="Data directory for models, logs, voice profiles"
    )
    models_dir: Path = Field(
        default_factory=lambda: Path.home() / ".alfred" / "models",
        description="Directory for local models"
    )
    
    # Wake word
    wake_word: str = "alfred"
    wake_word_engine: str = "openwakeword"  # openwakeword, porcupine
    porcupine_access_key: str = ""
    wake_word_sensitivity: float = 0.5
    
    # Voice (STT)
    stt_model: str = "base"  # tiny, base, small, medium, large
    stt_device: str = "cpu"  # cpu, cuda
    stt_compute_type: str = "int8"  # int8, float16, float32
    stt_language: str = "es"  # Spanish default
    
    # Voice (TTS)
    tts_engine: str = "pyttsx3"  # pyttsx3, kokoro
    tts_voice_id: str = ""  # System voice ID
    tts_rate: int = 180
    tts_volume: float = 0.9
    kokoro_voice: str = "af_heart"  # Kokoro voice name
    
    # Voice ID (speaker verification)
    voice_id_enabled: bool = True
    voice_id_threshold: float = 0.75
    voice_id_model_path: str = ""  # Defaults to ~/.alfred/models/wespeaker/voxceleb_resnet34_LM.onnx
    
    # LLM Brain
    llm_provider: str = "openrouter"  # openrouter, nvidia, ollama, openai
    llm_model: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2048
    ollama_host: str = "http://localhost:11434"
    
    # Telegram Bot
    telegram_bot_token: str = ""
    telegram_allowed_users: str = ""  # Comma-separated user IDs
    telegram_voice_reply: bool = True
    
    # Neural Orb HUD
    orb_enabled: bool = True
    orb_color_scheme: str = "silver_pearl"  # silver_pearl, original_orange
    orb_size: int = 200
    orb_position: str = "center"
    orb_fps: int = 60
    
    # Server
    host: str = "127.0.0.1"
    port: int = 8765
    ws_port: int = 8766
    
    # Features
    enable_pilot_mode: bool = False
    enable_screen_context: bool = True
    enable_reminders: bool = True
    enable_calendar: bool = False
    enable_gmail: bool = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)


settings = AlfredSettings()
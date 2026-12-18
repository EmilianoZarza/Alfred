"""FastAPI server with WebSocket for Alfred."""
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Dict, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from alfred.agents.agent import alfred_agent
from alfred.telegram.bot import create_telegram_bot
from alfred.voice.wakeword import create_wake_word_detector, AudioRecorder
from alfred.config.settings import settings

logger = logging.getLogger(__name__)


# Global state
telegram_bot = None
wake_word_detector = None
audio_recorder = None
active_connections: Set[WebSocket] = set()
orb_state = "idle"  # idle, listening, thinking, speaking


class TextRequest(BaseModel):
    text: str
    user_id: int = 0


class VoiceEnrollRequest(BaseModel):
    audio_base64: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global telegram_bot, wake_word_detector, audio_recorder
    
    logger.info("Starting Alfred...")
    
    # Initialize agent
    await alfred_agent.initialize()
    
    # Initialize Telegram bot
    if settings.telegram_bot_token:
        telegram_bot = create_telegram_bot(
            on_message=handle_telegram_message,
            on_voice=handle_telegram_voice,
        )
        await telegram_bot.start()
    
    # Initialize wake word detector
    if settings.wake_word:
        wake_word_detector = create_wake_word_detector(on_wake_word_detected)
        audio_recorder = AudioRecorder()
        try:
            await wake_word_detector.initialize()
            await wake_word_detector.start()
        except Exception as e:
            logger.error(f"Failed to initialize wake word detector: {e}")
            wake_word_detector = None
            audio_recorder = None
    
    logger.info("Alfred started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Alfred...")
    
    if wake_word_detector:
        await wake_word_detector.cleanup()
    
    if telegram_bot:
        await telegram_bot.stop()
    
    await alfred_agent.shutdown()
    
    logger.info("Alfred shut down complete")


app = FastAPI(
    title="Alfred",
    description="Your personal AI voice assistant",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# WebSocket connection manager
async def broadcast_orb_state(state: str, data: dict = None):
    """Broadcast orb state to all connected clients."""
    global orb_state
    orb_state = state
    message = json.dumps({"type": "orb_state", "state": state, "data": data or {}})
    
    disconnected = set()
    for ws in active_connections:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.add(ws)
    
    for ws in disconnected:
        active_connections.discard(ws)


async def handle_telegram_message(text: str, user_id: int) -> str:
    """Handle incoming Telegram text message."""
    await broadcast_orb_state("thinking")
    response = await alfred_agent.process_text(text, user_id)
    await broadcast_orb_state("speaking")
    await broadcast_orb_state("idle")
    return response


async def handle_telegram_voice(voice_bytes: bytes, user_id: int) -> tuple[str, bytes]:
    """Handle incoming Telegram voice message."""
    await broadcast_orb_state("listening")
    response_text, response_voice = await alfred_agent.process_voice(voice_bytes, user_id)
    await broadcast_orb_state("speaking")
    await broadcast_orb_state("idle")
    return response_text, response_voice


async def on_wake_word_detected():
    """Callback when wake word is detected."""
    logger.info("Wake word detected!")
    await broadcast_orb_state("listening")
    
    # Record audio until silence
    audio_data = await audio_recorder.record_until_silence()
    
    if len(audio_data) < 16000:  # Less than 1 second
        await broadcast_orb_state("idle")
        return
    
    await broadcast_orb_state("thinking")
    response_text, response_voice = await alfred_agent.process_voice(audio_data)
    await broadcast_orb_state("speaking")
    
    # Play response locally
    import sounddevice as sd
    import soundfile as sf
    import io
    
    try:
        data, samplerate = sf.read(io.BytesIO(response_voice))
        sd.play(data, samplerate)
        sd.wait()
    except Exception as e:
        logger.error(f"Error playing response: {e}")
    
    await broadcast_orb_state("idle")


# REST endpoints
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": settings.app_version, "orb_state": orb_state}


@app.post("/api/chat")
async def chat_endpoint(request: TextRequest):
    await broadcast_orb_state("thinking")
    response = await alfred_agent.process_text(request.text, request.user_id)
    await broadcast_orb_state("idle")
    return {"response": response}


@app.post("/api/voice")
async def voice_endpoint(request: VoiceEnrollRequest):
    """Process voice input (base64 encoded audio)."""
    import base64
    audio_bytes = base64.b64decode(request.audio_base64)
    await broadcast_orb_state("listening")
    response_text, response_voice = await alfred_agent.process_voice(audio_bytes)
    await broadcast_orb_state("speaking")
    await broadcast_orb_state("idle")
    
    import base64
    return {
        "text": response_text,
        "audio_base64": base64.b64encode(response_voice).decode(),
    }


@app.post("/api/enroll")
async def enroll_voice(request: VoiceEnrollRequest):
    """Enroll user's voice for Voice ID."""
    import base64
    audio_bytes = base64.b64decode(request.audio_base64)
    success = await alfred_agent.enroll_voice(audio_bytes)
    return {"success": success}


@app.get("/api/settings")
async def get_settings():
    return {
        "orb_color_scheme": settings.orb_color_scheme,
        "orb_size": settings.orb_size,
        "orb_fps": settings.orb_fps,
        "wake_word": settings.wake_word,
        "voice_id_enabled": settings.voice_id_enabled,
    }


# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.add(websocket)
    
    # Send initial state
    await websocket.send_text(json.dumps({
        "type": "orb_state",
        "state": orb_state,
        "data": {}
    }))
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message["type"] == "chat":
                await broadcast_orb_state("thinking")
                response = await alfred_agent.process_text(message["text"])
                await websocket.send_text(json.dumps({
                    "type": "chat_response",
                    "text": response
                }))
                await broadcast_orb_state("idle")
            
            elif message["type"] == "voice":
                import base64
                audio_bytes = base64.b64decode(message["audio_base64"])
                await broadcast_orb_state("listening")
                response_text, response_voice = await alfred_agent.process_voice(audio_bytes)
                await websocket.send_text(json.dumps({
                    "type": "voice_response",
                    "text": response_text,
                    "audio_base64": base64.b64encode(response_voice).decode(),
                }))
                await broadcast_orb_state("speaking")
                await broadcast_orb_state("idle")
                
    except WebSocketDisconnect:
        active_connections.discard(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        active_connections.discard(websocket)


# Serve frontend
frontend_path = Path(__file__).parent.parent.parent.parent / "frontend" / "dist"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
else:
    @app.get("/")
    async def root():
        return {"message": "Alfred API", "docs": "/docs", "ws": "/ws"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "alfred.server:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
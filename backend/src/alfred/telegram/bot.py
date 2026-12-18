"""Telegram Bot integration for Alfred."""
import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Callable, Awaitable, Optional

from telegram import Update, Voice, Message
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from alfred.config.settings import settings
from alfred.voice.stt import stt_engine
from alfred.voice.tts import tts_engine

logger = logging.getLogger(__name__)


class AlfredTelegramBot:
    """Telegram bot for Alfred voice assistant."""
    
    def __init__(
        self,
        on_message: Callable[[str, int], Awaitable[str]],
        on_voice: Callable[[bytes, int], Awaitable[tuple[str, bytes]]],
    ):
        self.on_message = on_message  # (text, user_id) -> response_text
        self.on_voice = on_voice      # (voice_bytes, user_id) -> (response_text, response_voice_bytes)
        
        self.application: Optional[Application] = None
        self._allowed_users: set[int] = set()
        self._running = False
    
    def _parse_allowed_users(self) -> set[int]:
        """Parse comma-separated user IDs from settings."""
        if not settings.telegram_allowed_users:
            return set()  # Allow all if not configured
        
        users = set()
        for part in settings.telegram_allowed_users.split(","):
            part = part.strip()
            if part.isdigit():
                users.add(int(part))
        return users
    
    def _is_allowed(self, user_id: int) -> bool:
        """Check if user is allowed to use the bot."""
        if not self._allowed_users:
            return True  # No restriction configured
        return user_id in self._allowed_users
    
    async def initialize(self) -> None:
        """Initialize the Telegram bot."""
        if not settings.telegram_bot_token:
            logger.warning("Telegram bot token not configured")
            return
        
        self._allowed_users = self._parse_allowed_users()
        
        self.application = Application.builder().token(settings.telegram_bot_token).build()
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self._cmd_start))
        self.application.add_handler(CommandHandler("help", self._cmd_help))
        self.application.add_handler(CommandHandler("status", self._cmd_status))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_text))
        self.application.add_handler(MessageHandler(filters.VOICE, self._handle_voice))
        
        # Initialize STT/TTS
        await stt_engine.initialize()
        await tts_engine.initialize()
        
        logger.info("Telegram bot initialized")
    
    async def start(self) -> None:
        """Start the bot."""
        if not self.application:
            await self.initialize()
        
        if not self.application:
            logger.error("Cannot start bot: not initialized")
            return
        
        self._running = True
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        
        logger.info("Telegram bot started")
    
    async def stop(self) -> None:
        """Stop the bot."""
        if self.application and self._running:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()
            self._running = False
            logger.info("Telegram bot stopped")
    
    async def _cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command."""
        if not self._is_allowed(update.effective_user.id):
            await update.message.reply_text("⛔ No tienes permiso para usar este bot.")
            return
        
        welcome = (
            "🤖 *Alfred a tu servicio*\n\n"
            "Puedes escribirme o enviarme notas de voz.\n"
            "Comandos disponibles:\n"
            "• /help - Mostrar ayuda\n"
            "• /status - Estado del sistema\n\n"
            "¿En qué puedo ayudarte?"
        )
        await update.message.reply_text(welcome, parse_mode="Markdown")
    
    async def _cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command."""
        if not self._is_allowed(update.effective_user.id):
            return
        
        help_text = (
            "📋 *Ayuda de Alfred*\n\n"
            "*Mensajes de texto:* Escríbeme normalmente, te responderé.\n\n"
            "*Notas de voz:* Envía una nota de voz, la transcribiré, "
            "procesaré tu petición y responderé con voz.\n\n"
            "*Comandos:*\n"
            "• `/start` - Iniciar conversación\n"
            "• `/help` - Esta ayuda\n"
            "• `/status` - Estado del sistema\n\n"
            "*Ejemplos:*\n"
            "• \"¿Qué hora es?\"\n"
            "• \"Abre la calculadora\"\n"
            "• \"Busca el clima en Madrid\"\n"
            "• \"Pon un recordatorio para dentro de 10 minutos\""
        )
        await update.message.reply_text(help_text, parse_mode="Markdown")
    
    async def _cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /status command."""
        if not self._is_allowed(update.effective_user.id):
            return
        
        status = (
            "📊 *Estado de Alfred*\n\n"
            f"• Versión: {settings.app_version}\n"
            f"• STT: {'✅' if stt_engine._initialized else '⏳'}\n"
            f"• TTS: {'✅' if tts_engine._initialized else '⏳'}\n"
            f"• LLM: {settings.llm_provider} ({settings.llm_model})\n"
            f"• Voz ID: {'✅' if settings.voice_id_enabled else '❌'}\n"
        )
        await update.message.reply_text(status, parse_mode="Markdown")
    
    async def _handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle incoming text messages."""
        if not self._is_allowed(update.effective_user.id):
            return
        
        user_id = update.effective_user.id
        text = update.message.text
        
        # Show typing indicator
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        try:
            response = await self.on_message(text, user_id)
            await update.message.reply_text(response)
        except Exception as e:
            logger.error(f"Error processing text message: {e}")
            await update.message.reply_text("❌ Error procesando tu mensaje. Inténtalo de nuevo.")
    
    async def _handle_voice(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle incoming voice messages."""
        if not self._is_allowed(update.effective_user.id):
            return
        
        user_id = update.effective_user.id
        voice: Voice = update.message.voice
        
        # Show "recording" indicator
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="record_voice")
        
        try:
            # Download voice file
            voice_file = await context.bot.get_file(voice.file_id)
            
            with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
                await voice_file.download_to_drive(tmp.name)
                voice_bytes = Path(tmp.name).read_bytes()
            
            # Process voice: transcribe -> get response -> synthesize
            response_text, response_voice = await self.on_voice(voice_bytes, user_id)
            
            # Send text response
            await update.message.reply_text(response_text)
            
            # Send voice response if enabled
            if settings.telegram_voice_reply and response_voice:
                await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="record_voice")
                
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    tmp.write(response_voice)
                    tmp_path = tmp.name
                
                try:
                    await update.message.reply_voice(voice=tmp_path)
                finally:
                    Path(tmp_path).unlink(missing_ok=True)
                    
        except Exception as e:
            logger.error(f"Error processing voice message: {e}")
            await update.message.reply_text("❌ Error procesando tu nota de voz. Inténtalo de nuevo.")


# Factory function
def create_telegram_bot(
    on_message: Callable[[str, int], Awaitable[str]],
    on_voice: Callable[[bytes, int], Awaitable[tuple[str, bytes]]],
) -> AlfredTelegramBot:
    return AlfredTelegramBot(on_message, on_voice)
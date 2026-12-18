# Changelog

All notable changes to Alfred will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-18

### Added
- **Neural Orb HUD** - 3D silver/pearl orb with custom shaders (Three.js + React Three Fiber)
  - Four states: idle (dark silver), listening (bright pearl), thinking (cool silver-blue), speaking (warm lavender)
  - Particle system, glow rings, organic noise animations
  - Responsive design (mobile to desktop)
  
- **Wake Word Detection** - Offline "Alfred" wake word using Picovoice Porcupine
  - No audio leaves the device
  - Configurable sensitivity
  - Falls back to built-in "computer" keyword
  
- **Speech-to-Text (STT)** - Local faster-whisper (SYSTRAN)
  - Models: tiny, base, small, medium, large
  - CPU/CUDA support, int8/float16 quantization
  - Spanish language default, configurable
  
- **Text-to-Speech (TTS)** - Dual engine support
  - pyttsx3 (system voices, zero dependencies)
  - Kokoro (neural, higher quality, ONNX)
  - Voice selection, rate/volume control
  
- **Voice ID (Speaker Verification)** - WeSpeaker ResNet34 ONNX
  - Enrollment via voice sample
  - Cosine similarity threshold (default 0.75)
  - Only responds to enrolled speaker
  - Model auto-download script included
  
- **LLM Brain** - Flexible provider system
  - OpenRouter (free models: Nemotron, Llama, etc.)
  - NVIDIA Nemotron API
  - Ollama (local models)
  - OpenAI API
  - Mock provider for testing without API keys
  - Tool calling support
  
- **Telegram Bot** - Full integration
  - Text messages with typed responses
  - Voice notes → STT → LLM → TTS → voice reply
  - User allowlist for security
  - Commands: /start, /help, /status
  
- **Pilot Mode** - AI-driven PC control (Windows UI Automation)
  - Natural language → action sequences
  - Click, type, key press, scroll, wait
  - Screen tree inspection
  - Pause/resume/stop controls
  - Safety: asks before destructive actions
  
- **System Tools** - Local PC control
  - Open applications, volume, brightness
  - Lock screen, screenshots, monitor info
  - Web search (DuckDuckGo), weather (wttr.in)
  - Reminders with natural language parsing (Spanish)
  
- **Calendar & Gmail** - Google API integration
  - Read events, create events
  - Search/read/send emails (drafts only)
  - OAuth2 with token refresh
  
- **Frontend** - React + TypeScript + Vite
  - Silver/pearl theme with CSS custom properties
  - Dark/light mode toggle (persisted)
  - Framer Motion animations
  - Zustand state management
  - WebSocket real-time updates
  - Responsive: mobile, tablet, desktop
  - Keyboard shortcuts (⌘S settings, ⌘C chat, ⌘T theme, Space voice, Esc close)
  
- **Installer & Distribution**
  - NSIS installer for Windows
  - Portable ZIP (Windows/Linux)
  - PowerShell build script
  - GitHub Actions CI/CD pipeline
  - Auto-release on tag push

### Security
- All voice processing local (except LLM API calls)
- Wake word runs offline
- Voice ID enrollment stored locally (encrypted file)
- Telegram user allowlist
- Google OAuth tokens stored locally
- No telemetry or analytics
- API keys only in .env (not committed)

### Developer Experience
- TypeScript strict mode
- Ruff + MyPy for Python
- ESLint + Prettier for TypeScript
- Pre-commit hooks
- Comprehensive README with setup guide

## [Unreleased]

### Planned
- macOS/Linux support for Pilot Mode
- Custom wake word training UI
- Plugin system for custom tools
- WebRTC for real-time voice streaming
- Mobile app companion
- Multi-language support
- Offline LLM quantization (GGUF)
- Settings persistence to disk

---

**Full history**: See [GitHub Releases](https://github.com/alfred-ai/alfred/releases)
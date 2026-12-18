# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | ✅ Active          |
| < 0.1   | ❌ Unsupported     |

## Reporting a Vulnerability

**Please do NOT report security vulnerabilities via public GitHub issues.**

Instead, please report them privately via:

1. **GitHub Security Advisories** (preferred): Go to the [Security tab](https://github.com/alfred-ai/alfred/security/advisories) and click "Report a vulnerability"
2. **Email**: security@alfred-ai.example.com (replace with actual email)

### What to Include
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)
- Your contact information

We will acknowledge receipt within 48 hours and provide a timeline for fix.

## Security Model

### Local-First Architecture
Alfred is designed with a **local-first** security model:

| Component | Location | Data Leaves Device |
|-----------|----------|-------------------|
| Wake Word | Local (Porcupine) | ❌ No |
| STT (Whisper) | Local (faster-whisper) | ❌ No |
| Voice ID | Local (ONNX) | ❌ No |
| TTS (pyttsx3/Kokoro) | Local | ❌ No |
| LLM | Configurable | ✅ Yes (only text) |
| Telegram | Cloud | ✅ Yes (messages) |
| Calendar/Gmail | Google Cloud | ✅ Yes (API calls) |

### Data Handling

#### Voice Data
- Wake word audio: Processed in-memory, discarded immediately
- STT audio: Processed locally, not stored
- Voice ID enrollment: Stored as encrypted embedding (~25MB model + ~1KB embedding)
- TTS output: Generated in-memory, played, discarded

#### Text Data
- Conversation history: In-memory only (configurable limit, default 20 messages)
- LLM requests: Only text sent to configured provider
- Tool outputs: May include system info (CPU, RAM, etc.) - sent to LLM if tools used

#### Credentials
- API keys: Stored in `.env` file (gitignored)
- Google OAuth tokens: Stored in `~/.alfred/token_*.json` (user-only readable)
- Voice ID model: Downloaded to `~/.alfred/models/wespeaker/` 
- Porcupine keyword: `~/.alfred/models/porcupine/`

### Network Exposure

| Service | Port | Binding | Purpose |
|---------|------|---------|---------|
| API Server | 8765 | 127.0.0.1 | REST API |
| WebSocket | 8766 | 127.0.0.1 | Real-time updates |
| Frontend Dev | 3000 | 0.0.0.0 | Vite dev server |
| Frontend Preview | 4173 | 0.0.0.0 | Vite preview |

**All production services bind to localhost only.**

### Threat Model

#### Mitigated Risks
- ✅ **Eavesdropping**: Wake word/STT/TTS local
- ✅ **Voice spoofing**: Voice ID verification
- ✅ **Unauthorized Telegram access**: User allowlist
- ✅ **Credential theft**: Keys in .env, not code
- ✅ **Remote code execution**: No eval/exec of user input
- ✅ **Data exfiltration**: Local-first, minimal cloud calls

#### Accepted Risks
- ⚠️ **LLM provider sees conversation text**: Use local Ollama for full privacy
- ⚠️ **Telegram sees messages**: End-to-end encrypted in Secret Chats only
- ⚠️ **Google sees Calendar/Gmail data**: Standard OAuth permissions
- ⚠️ **Physical access**: Voice ID can be re-enrolled

### Secure Configuration Checklist

- [ ] Use strong, unique API keys
- [ ] Restrict Telegram allowlist to known users
- [ ] Enable Voice ID (`VOICE_ID_ENABLED=true`)
- [ ] Use local Ollama for sensitive conversations
- [ ] Keep `.env` out of version control
- [ ] Regularly update dependencies (`uv sync --upgrade`)
- [ ] Monitor GitHub Security Advisories for dependencies

### Dependency Security

- Automated via GitHub Dependabot
- `uv` pins exact versions in `uv.lock`
- Minimal dependencies (no unnecessary packages)
- Regular security audits: `uv run pip-audit`

## Incident Response

1. **Detection**: Security advisory, user report, or automated scan
2. **Assessment**: Severity (CVSS), affected versions, exploitability
3. **Containment**: Disable affected feature, deploy workaround
4. **Fix**: Develop patch, test thoroughly
5. **Release**: Patch version, update changelog
6. **Disclosure**: Security advisory after fix released

## Contact

For security concerns:
- GitHub Security Advisories (preferred)
- Email: security@alfred-ai.example.com

We appreciate responsible disclosure and will credit reporters (unless anonymity requested).
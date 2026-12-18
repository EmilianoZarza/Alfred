# Alfred

> Tu asistente de voz personal con IA — Orbe neural plateado/perlado, wake word offline, STT local, TTS neural, integración Telegram.

![Alfred Banner](assets/alfred-banner.png)

## Características

- 🎙️ **Wake word offline "Alfred"** — Usa Picovoice Porcupine, nada sale de tu PC
- 🧠 **Cerebro LLM flexible** — OpenRouter (gratis), NVIDIA Nemotron, Ollama (local), OpenAI
- 🗣️ **Voz natural** — STT local con faster-whisper, TTS con pyttsx3 o Kokoro (neural)
- 🔐 **Voice ID** — Verificación de locutor con WeSpeaker/ResNet34 (ONNX), solo responde a tu voz
- 🤖 **Bot de Telegram** — Texto y notas de voz, respuestas en voz
- ✨ **Orbe Neural HUD** — Visualización 3D plateada/perlada con Three.js + React Three Fiber
- 🛠️ **Herramientas de sistema** — Abrir apps, volumen, brillo, capturas, clima, búsqueda web, recordatorios
- 🏠 **Local-first** — Funciona sin internet (excepto LLM cloud y Telegram)

## Arquitectura

```
alfred/
├── backend/                 # Python FastAPI + WebSocket
│   └── src/alfred/
│       ├── agents/          # Agente principal + proveedores LLM
│       ├── config/          # Configuración (Pydantic Settings)
│       ├── tools/           # Herramientas: sistema, web, recordatorios
│       ├── voice/           # STT, TTS, Wake Word, Voice ID
│       ├── telegram/        # Bot de Telegram
│       └── server.py        # FastAPI + WebSocket server
├── frontend/                # React + TypeScript + Three.js
│   └── src/
│       ├── components/      # NeuralOrb, ChatPanel, SettingsPanel, StatusBar
│       ├── hooks/           # Custom hooks
│       ├── lib/             # Store (Zustand), types
│       └── styles/          # CSS global (silver pearl theme)
├── assets/                  # Iconos, imágenes
├── pyproject.toml           # Dependencias Python
├── .env.example             # Configuración de ejemplo
└── Start Alfred.cmd         # Script de inicio Windows
```

## Requisitos

- **Windows 10/11** (probado en Windows 11)
- **Python 3.11+** 
- **Node.js 20+**
- **uv** (gestor de paquetes Python rápido) — `pip install uv`
- **Micrófono** funcional
- **Porcupine Access Key** (gratis en [Picovoice Console](https://console.picovoice.ai/)) para wake word

### Opcional
- **GPU NVIDIA** (4GB+ VRAM) para STT/TTS más rápido
- **Ollama** instalado para modelos locales
- **Bot de Telegram** (crear con @BotFather)

## Instalación Rápida

```bash
# 1. Clonar/descargar el proyecto
cd alfred

# 2. Copiar configuración
copy .env.example .env

# 3. Editar .env con tus claves:
#    - PORCUPINE_ACCESS_KEY (obligatorio para wake word)
#    - LLM_API_KEY (OpenRouter/NVIDIA/OpenAI)
#    - TELEGRAM_BOT_TOKEN (opcional)

# 4. Ejecutar
.\"Start Alfred.cmd"
```

El script:
1. Instala dependencias Python (`uv sync`)
2. Instala dependencias frontend (`npm install`)
3. Compila el frontend (`npm run build`)
4. Inicia el backend en `http://127.0.0.1:8765`
5. Inicia el frontend preview en `http://127.0.0.1:4173`

## Configuración (.env)

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `PORCUPINE_ACCESS_KEY` | Clave Picovoice para wake word | `xxx==` |
| `WAKE_WORD` | Palabra de activación | `alfred` |
| `LLM_PROVIDER` | Proveedor LLM | `openrouter` |
| `LLM_MODEL` | Modelo a usar | `nvidia/nemotron-3-ultra` |
| `LLM_API_KEY` | API key del proveedor | `sk-...` |
| `TELEGRAM_BOT_TOKEN` | Token de @BotFather | `123:ABC` |
| `TELEGRAM_ALLOWED_USERS` | User IDs permitidos (csv) | `123456,789012` |
| `STT_MODEL` | Modelo Whisper | `base` |
| `TTS_ENGINE` | Motor TTS | `pyttsx3` / `kokoro` |
| `VOICE_ID_ENABLED` | Verificación de voz | `true` |

## Uso

### Voz (Wake Word)
1. Asegúrate de tener `PORCUPINE_ACCESS_KEY` en `.env`
2. Di **"Alfred"** claramente
3. El orbe cambiará a azul (escuchando)
4. Habla tu petición
5. El orbe pensará (violeta) y responderá (rosa/lavanda)

### Chat Web
Abre `http://127.0.0.1:8765` o `http://127.0.0.1:4173` en tu navegador.

- **Click en 💬** o presiona `C` → Abre panel de chat
- **Click en ⚙️** o presiona `⌘S` → Abre ajustes
- **Espacio** (en body) → Trigger manual de voz
- **Esc** → Cerrar paneles

### Telegram
1. Crea bot con @BotFather → obtén token
2. Pon token en `TELEGRAM_BOT_TOKEN`
3. (Opcional) Añade tu User ID en `TELEGRAM_ALLOWED_USERS`
4. Reinicia Alfred
5. Escribe o envía notas de voz al bot

### Comandos de ejemplo
```
"Alfred, ¿qué hora es?"
"Alfred, abre la calculadora"
"Alfred, pon el volumen al 50"
"Alfred, busca el clima en Madrid"
"Alfred, pon un recordatorio para dentro de 10 minutos: revisar correo"
"Alfred, bloquea la pantalla"
"Alfred, abre github.com"
"Alfred, ¿qué tiempo hace en Barcelona?"
```

## Desarrollo

### Backend
```bash
cd backend
uv run python -m alfred.server
# O con auto-reload:
uv run python -m alfred.server --reload
```

### Frontend
```bash
cd frontend
npm run dev     # Servidor dev en puerto 3000
npm run build   # Compilar para producción
npm run preview # Preview de build
```

### Estructura de comandos
```bash
# Verificar tipos
cd frontend && npx tsc --noEmit

# Lint
cd frontend && npm run lint

# Tests backend
uv run pytest tests/ -v
```

## Modelo de Voz (Voice ID)

Para que Voice ID funcione, descarga el modelo WeSpeaker:

```bash
# Crear directorio
mkdir -p ~/.alfred/models/wespeaker

# Descargar modelo ONNX (ResNet34 entrenado en VoxCeleb)
# Desde: https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet34-LM
# Colocar en ~/.alfred/models/wespeaker/resnet34.onnx
```

O configura `VOICE_ID_MODEL_PATH` en `.env`.

## Wake Word Personalizada

La wake word "Alfred" requiere un modelo `.ppn` de Porcupine:
1. Ve a [Picovoice Console](https://console.picovoice.ai/)
2. Crea keyword personalizada "Alfred"
3. Descarga el archivo `.ppn` para Windows
4. Colócalo en `~/.alfred/models/porcupine/alfred_windows.ppn`

Mientras tanto, usa la palabra integrada "computer" (menos natural).

## Temas de Color del Orbe

El orbe usa **Silver Pearl** (plateado/perlado) por defecto. Colores por estado:

| Estado | Color Principal | Descripción |
|--------|-----------------|-------------|
| `idle` | Plata oscuro | Esperando wake word |
| `listening` | Perla brillante | Grabando audio |
| `thinking` | Plata azulado | Procesando LLM |
| `speaking` | Lavanda/perla cálida | Reproduciendo TTS |

## Licencia

Apache 2.0 — Libre para uso personal y comercial.

## Créditos

- Inspirado en **OpenUltron** / **OpenJarvis** (Stanford Hazy Research)
- STT: **faster-whisper** (SYSTRAN)
- TTS: **pyttsx3** / **Kokoro** (hexgrad)
- Wake Word: **Porcupine** (Picovoice)
- Voice ID: **WeSpeaker** (Wenet)
- 3D: **Three.js** + **React Three Fiber** + **Drei**
- UI: **React** + **TypeScript** + **Zustand** + **Framer Motion**

---

**Alfred** — *Tu asistente, a tu servicio.* 🤖✨
# Contributing to Alfred

¡Gracias por tu interés en contribuir a Alfred! 🎉

## Tabla de Contenidos
- [Código de Conducta](#código-de-conducta)
- [Cómo Contribuir](#cómo-contribuir)
- [Configuración del Entorno](#configuración-del-entorno)
- [Estándares de Código](#estándares-de-código)
- [Pull Requests](#pull-requests)
- [Reportar Bugs](#reportar-bugs)
- [Solicitar Funcionalidades](#solicitar-funcionalidades)

## Código de Conducta

Este proyecto sigue el [Contributor Covenant](https://www.contributor-covenant.org/). Al participar, se espera que mantengas un entorno respetuoso e inclusivo.

## Cómo Contribuir

### 1. Fork y Clone
```bash
git clone https://github.com/tu-usuario/alfred.git
cd alfred
```

### 2. Crear Rama
```bash
git checkout -b feature/nombre-descriptivo
# o
git checkout -b fix/descripcion-del-bug
```

### 3. Hacer Cambios
- Escribe código limpio y documentado
- Añade tests si es aplicable
- Actualiza documentación si es necesario

### 4. Verificar
```bash
# Backend
cd alfred/backend
uv run ruff check .
uv run ruff format --check .
uv run pytest tests/ -v

# Frontend
cd alfred/frontend
npm run lint
npx tsc --noEmit
npm run build
```

### 5. Commit y Push
```bash
git add .
git commit -m "feat: descripción clara del cambio"
git push origin feature/nombre-descriptivo
```

### 6. Pull Request
Abre un PR contra `main` con:
- Descripción clara del cambio
- Referencia a issue relacionado (si existe)
- Screenshots si hay cambios visuales

## Configuración del Entorno

### Requisitos
- Python 3.11+
- Node.js 20+
- uv (`pip install uv`)
- Git

### Backend
```bash
cd alfred/backend
uv sync --extra dev --extra voice --extra local-llm
cp .env.example .env
# Edita .env con tus claves
uv run python -m alfred.server
```

### Frontend
```bash
cd alfred/frontend
npm install
npm run dev
```

### Frontend Build
```bash
npm run build
npm run preview
```

## Estándares de Código

### Python (Backend)
- **Ruff** para linting y formatting (line-length: 100)
- **Type hints** obligatorios en funciones públicas
- **Docstrings** en estilo Google/NumPy
- **Tests** con pytest (async support)
- **Imports** organizados: stdlib, third-party, local

```python
# Ejemplo
async def process_text(self, user_text: str, user_id: int = 0) -> str:
    """Procesa un mensaje de texto del usuario.
    
    Args:
        user_text: Texto del usuario.
        user_id: ID opcional del usuario (para Telegram).
        
    Returns:
        Respuesta generada por el asistente.
    """
```

### TypeScript (Frontend)
- **Strict mode** habilitado
- **ESLint** + **Prettier**
- **Componentes funcionales** con hooks
- **Zustand** para estado global
- **CSS Modules** o CSS-in-JS (evitar estilos globales)

```tsx
// Ejemplo
interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export function MessageBubble({ message }: { message: Message }) {
  return <div className="message-bubble">{message.content}</div>;
}
```

### Commits
Usa [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: nueva funcionalidad
fix: corrección de bug
docs: cambios en documentación
style: formato, sin cambios de lógica
refactor: reestructuración de código
test: añadir tests
chore: mantenimiento, dependencias
```

Ejemplos:
- `feat: add pilot mode for calculator automation`
- `fix: voice id enrollment fails on windows`
- `docs: update installation guide for linux`

## Pull Requests

### Checklist
- [ ] Tests pasan
- [ ] Linting pasa
- [ ] Type checking pasa
- [ ] Build exitoso
- [ ] Documentación actualizada
- [ ] Changelog actualizado (si aplica)

### Reviews
- Mínimo 1 aprobación requerida
- Resolver todos los comentarios
- Squash commits antes de merge (opcional)

## Reportar Bugs

Usa el template de issue:

```markdown
**Descripción**: Breve descripción del bug
**Pasos para reproducir**:
1. Paso 1
2. Paso 2
3. ...

**Comportamiento esperado**: Qué debería pasar
**Comportamiento actual**: Qué pasa realmente
**Entorno**:
- OS: Windows 11 / Linux / macOS
- Python: 3.x.x
- Node: 20.x.x
- Alfred version: 0.1.0

**Logs**: Adjunta logs relevantes
**Screenshots**: Si aplica
```

## Solicitar Funcionalidades

Usa el template de feature request:

```markdown
**¿Está relacionada con un problema?**: Describe el problema
**Solución propuesta**: Describe tu idea
**Alternativas consideradas**: Otras opciones
**Contexto adicional**: Mockups, referencias, etc.
```

## Áreas de Contribución Prioritarias

1. **Pilot Mode en macOS/Linux** - Port de UI Automation
2. **Más proveedores LLM** - Anthropic, Google Gemini, etc.
3. **Wake words personalizadas** - UI para entrenar Porcupine
4. **Tests de integración** - E2E con Playwright/Cypress
4. **Internacionalización (i18n)** - Soporte multi-idioma
5. **Accesibilidad (a11y)** - ARIA, screen readers
6. **Documentación** - Guías, tutorials, API reference

## Preguntas

¿Dudas? Abre un [Discussion](https://github.com/alfred-ai/alfred/discussions) o pregunta en el PR.

---

**¡Gracias por contribuir a Alfred!** 🤖✨
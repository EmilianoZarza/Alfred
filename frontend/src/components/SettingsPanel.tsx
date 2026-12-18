'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAlfredStore } from '@/lib/store'

interface SettingsPanelProps {
  isOpen: boolean
  onClose: () => void
}

export function SettingsPanel({ isOpen, onClose }: SettingsPanelProps) {
  const [settings, setSettings] = useState({
    orbSize: 200,
    orbFPS: 60,
    wakeWord: 'alfred',
    voiceIdEnabled: true,
    ttsEngine: 'pyttsx3',
    llmProvider: 'openrouter',
    llmModel: 'nvidia/nemotron-3-ultra',
  })
  const [activeTab, setActiveTab] = useState<'general' | 'voice' | 'ai' | 'about'>('general')
  const version = useAlfredStore((s) => s.version)

  const tabs = [
    { id: 'general', label: 'General', icon: <IconHome /> },
    { id: 'voice', label: 'Voz', icon: <IconMic /> },
    { id: 'ai', label: 'IA', icon: <IconBrain /> },
    { id: 'about', label: 'Acerca de', icon: <IconInfo /> },
  ]

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="settings-panel"
          initial={{ x: '100%', opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: '100%', opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 300 }}
        >
          <div className="settings-backdrop" onClick={onClose} />
          
          <div className="settings-container">
            {/* Header */}
            <header className="settings-header">
              <h2>Ajustes de Alfred</h2>
              <button className="settings-close" onClick={onClose} aria-label="Cerrar">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </header>

            {/* Tabs */}
            <nav className="settings-tabs" role="tablist">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  className={`settings-tab ${activeTab === tab.id ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab.id as typeof activeTab)}
                >
                  {tab.icon}
                  <span>{tab.label}</span>
                </button>
              ))}
            </nav>

            {/* Content */}
            <div className="settings-content">
              {activeTab === 'general' && <GeneralSettings settings={settings} onChange={setSettings} />}
              {activeTab === 'voice' && <VoiceSettings settings={settings} onChange={setSettings} />}
              {activeTab === 'ai' && <AISettings settings={settings} onChange={setSettings} />}
              {activeTab === 'about' && <AboutSettings version={version} />}
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

function GeneralSettings({ settings, onChange }: any) {
  return (
    <div className="settings-section">
      <h3>Orbe Neural</h3>
      <div className="setting-row">
        <label htmlFor="orbSize">Tamaño del orbe</label>
        <input
          id="orbSize"
          type="range"
          min="100"
          max="300"
          value={settings.orbSize}
          onChange={(e) => onChange({ ...settings, orbSize: Number(e.target.value) })}
        />
        <span>{settings.orbSize}px</span>
      </div>
      <div className="setting-row">
        <label htmlFor="orbFPS">FPS</label>
        <select
          id="orbFPS"
          value={settings.orbFPS}
          onChange={(e) => onChange({ ...settings, orbFPS: Number(e.target.value) })}
        >
          <option value={30}>30</option>
          <option value={60}>60</option>
          <option value={120}>120</option>
        </select>
      </div>
      <div className="setting-row">
        <label htmlFor="wakeWord">Palabra de activación</label>
        <input
          id="wakeWord"
          type="text"
          value={settings.wakeWord}
          onChange={(e) => onChange({ ...settings, wakeWord: e.target.value })}
          placeholder="alfred"
        />
      </div>
      
      <h3>Interfaz</h3>
      <div className="setting-row toggle">
        <label>
          <input
            type="checkbox"
            checked={settings.voiceIdEnabled}
            onChange={(e) => onChange({ ...settings, voiceIdEnabled: e.target.checked })}
          />
          <span>Verificación de voz (Voice ID)</span>
        </label>
      </div>
    </div>
  )
}

function VoiceSettings({ settings, onChange }: any) {
  return (
    <div className="settings-section">
      <h3>Motor de voz (TTS)</h3>
      <div className="setting-row">
        <label htmlFor="ttsEngine">Motor</label>
        <select
          id="ttsEngine"
          value={settings.ttsEngine}
          onChange={(e) => onChange({ ...settings, ttsEngine: e.target.value })}
        >
          <option value="pyttsx3">pyttsx3 (Sistema)</option>
          <option value="kokoro">Kokoro (Neural)</option>
        </select>
      </div>
      
      <h3>Reconocimiento de voz (STT)</h3>
      <div className="setting-row">
        <label>Modelo Whisper</label>
        <div className="setting-note">Configurable en backend (tiny, base, small, medium, large)</div>
      </div>
      <div className="setting-row">
        <label>Idioma</label>
        <div className="setting-note">Español (configurable en .env)</div>
      </div>
    </div>
  )
}

function AISettings({ settings, onChange }: any) {
  return (
    <div className="settings-section">
      <h3>Proveedor LLM</h3>
      <div className="setting-row">
        <label htmlFor="llmProvider">Proveedor</label>
        <select
          id="llmProvider"
          value={settings.llmProvider}
          onChange={(e) => onChange({ ...settings, llmProvider: e.target.value })}
        >
          <option value="openrouter">OpenRouter (Gratis)</option>
          <option value="nvidia">NVIDIA Nemotron</option>
          <option value="ollama">Ollama (Local)</option>
          <option value="openai">OpenAI</option>
        </select>
      </div>
      <div className="setting-row">
        <label htmlFor="llmModel">Modelo</label>
        <input
          id="llmModel"
          type="text"
          value={settings.llmModel}
          onChange={(e) => onChange({ ...settings, llmModel: e.target.value })}
          placeholder="nvidia/nemotron-3-ultra"
        />
      </div>
      <div className="setting-row">
        <label>API Key</label>
        <div className="setting-note">Configurar en archivo .env del backend</div>
      </div>
    </div>
  )
}

function AboutSettings({ version }: { version: string }) {
  return (
    <div className="settings-section">
      <div className="about-card">
        <div className="about-icon">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <polygon points="12 2 22 8.5 22 15.5 12 22 2 15.5 2 8.5 12 2" />
          </svg>
        </div>
        <h3>Alfred</h3>
        <p className="version">Versión {version}</p>
        <p className="description">
          Tu asistente de voz personal con IA.<br />
          Orbe neural plateado/perlado, wake word offline,<br />
          STT local, TTS neural, integración Telegram.
        </p>
        <div className="about-links">
          <a href="https://github.com" target="_blank" rel="noopener">GitHub</a>
          <a href="#" target="_blank" rel="noopener">Documentación</a>
          <a href="#" target="_blank" rel="noopener">Licencia Apache 2.0</a>
        </div>
        <p className="credits">
          Inspirado en OpenUltron / OpenJarvis (Stanford)
        </p>
      </div>
    </div>
  )
}

// Icons
function IconHome() {
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" /><polyline points="9 22 9 12 15 12 15 22" /></svg>
}
function IconMic() {
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" /><path d="M19 10v2a7 7 0 0 1-14 0v-2" /><line x1="12" y1="19" x2="12" y2="22" /></svg>
}
function IconBrain() {
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2a3 3 0 0 0-3 3v1a3 3 0 0 1-3 3v1a2 2 0 0 0-2 2v1c0 .6.4 1 1 1h18a1 1 0 0 0 1-1v-1a2 2 0 0 0-2-2v-1a3 3 0 0 1-3-3V5a3 3 0 0 0-3-3z" /></svg>
}
function IconInfo() {
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10" /><line x1="12" y1="16" x2="12" y2="12" /><line x1="12" y1="8" x2="12.01" y2="8" /></svg>
}
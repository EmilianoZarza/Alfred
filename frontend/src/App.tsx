import { useEffect, useState, useCallback } from 'react'
import { NeuralOrb } from '@/components/NeuralOrb'
import { ChatPanel } from '@/components/ChatPanel'
import { StatusBar } from '@/components/StatusBar'
import { SettingsPanel } from '@/components/SettingsPanel'
import { useAlfredStore } from '@/lib/store'
import type { OrbState } from '@/lib/types'

declare global {
  interface Window {
    startVoiceRecording: () => Promise<void>
    stopVoiceRecording: () => void
    isRecording: boolean
  }
}

function App() {
  const { orbState, setOrbState, connected, setConnected, version } = useAlfredStore()
  const [showSettings, setShowSettings] = useState(false)
  const [showChat, setShowChat] = useState(false)
  const [theme, setTheme] = useState<'light' | 'dark'>('dark')

  // Initialize theme from localStorage
  useEffect(() => {
    const saved = localStorage.getItem('alfred-theme') as 'light' | 'dark' | null
    if (saved) {
      setTheme(saved)
      document.documentElement.setAttribute('data-theme', saved)
    }
  }, [])

  const toggleTheme = useCallback(() => {
    const newTheme = theme === 'dark' ? 'light' : 'dark'
    setTheme(newTheme)
    localStorage.setItem('alfred-theme', newTheme)
    document.documentElement.setAttribute('data-theme', newTheme)
  }, [theme])

  // WebSocket connection
  useEffect(() => {
    const ws = new WebSocket(`ws://${window.location.hostname}:8765/ws`)
    let mediaRecorder: MediaRecorder | null = null
    let audioChunks: Blob[] = []
    let isRecording = false
    
    const startRecording = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=opus' })
        audioChunks = []
        
        mediaRecorder.ondataavailable = (e) => {
          if (e.data.size > 0) audioChunks.push(e.data)
        }
        
        mediaRecorder.onstop = async () => {
          const blob = new Blob(audioChunks, { type: 'audio/webm' })
          const arrayBuffer = await blob.arrayBuffer()
          const base64 = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)))
          
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'voice', audio_base64: base64 }))
          }
          
          // Stop all tracks
          stream.getTracks().forEach(t => t.stop())
          ;(window as any).isRecording = false
        }
        
        mediaRecorder.start(100) // Collect chunks every 100ms
        isRecording = true
        ;(window as any).isRecording = true
        setOrbState('listening')
      } catch (err) {
        console.error('Mic access denied:', err)
        setOrbState('idle')
      }
    }
    
    const stopRecording = () => {
      if (mediaRecorder && isRecording) {
        mediaRecorder.stop()
        isRecording = false
        setOrbState('thinking')
      }
    }
    
    ws.onopen = () => {
      setConnected(true)
      console.log('WebSocket connected')
    }
    
    ws.onclose = () => {
      setConnected(false)
      console.log('WebSocket disconnected')
      setTimeout(() => {
        window.location.reload()
      }, 3000)
    }
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        handleMessage(data)
      } catch (e) {
        console.error('WS message parse error:', e)
      }
    }
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
    
    const handleMessage = (data: any) => {
      switch (data.type) {
        case 'orb_state':
          setOrbState(data.state as OrbState)
          break
        case 'chat_response':
          useAlfredStore.getState().addMessage({ role: 'assistant', content: data.text })
          break
        case 'voice_response':
          useAlfredStore.getState().addMessage({ role: 'assistant', content: data.text })
          playAudio(data.audio_base64)
          break
      }
    }
    
    const playAudio = (base64: string) => {
      const audio = new Audio(`data:audio/wav;base64,${base64}`)
      audio.play().catch(console.error)
    }
    
    // Expose for keyboard shortcut
    window.startVoiceRecording = startRecording
    window.stopVoiceRecording = stopRecording
    window.isRecording = false
    
    return () => {
      ws.close()
      if (mediaRecorder && isRecording) mediaRecorder.stop()
    }
  }, [setConnected, setOrbState])

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setShowSettings(false)
        setShowChat(false)
      }
      if (e.key === ' ' && e.target === document.body) {
        e.preventDefault()
        if (window.startVoiceRecording && window.stopVoiceRecording) {
          // Check if currently recording via a flag on window
          if (!(window as any).isRecording) {
            window.startVoiceRecording()
            ;(window as any).isRecording = true
          } else {
            window.stopVoiceRecording()
            ;(window as any).isRecording = false
          }
        }
      }
      if (e.key === 's' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        setShowSettings(!showSettings)
      }
      if (e.key === 'c' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        setShowChat(!showChat)
      }
      if (e.key === 't' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        toggleTheme()
      }
    }
    
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [showSettings, showChat, toggleTheme])

  const sendTextMessage = async (text: string) => {
    setOrbState('thinking')
    try {
      const response = await fetch('http://127.0.0.1:8765/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      })
      const data = await response.json()
      useAlfredStore.getState().addMessage({ role: 'assistant', content: data.response })
    } catch (error) {
      console.error('Chat error:', error)
      useAlfredStore.getState().addMessage({ 
        role: 'assistant', 
        content: 'Error de conexión. ¿Está el servidor corriendo?' 
      })
    } finally {
      setOrbState('idle')
    }
  }

  return (
    <div className="app">
      {/* Background glow that follows orb state */}
      <div 
        className="orb-glow"
        style={{
          background: `radial-gradient(ellipse at center, var(--color-accent-glow) 0%, transparent 70%)`,
          opacity: orbState === 'speaking' ? 0.3 : orbState === 'thinking' ? 0.15 : orbState === 'listening' ? 0.2 : 0,
          transition: 'opacity 500ms ease',
        }}
      />
      
      {/* Theme toggle button */}
      <button
        className="theme-toggle"
        onClick={toggleTheme}
        aria-label={`Cambiar a modo ${theme === 'dark' ? 'claro' : 'oscuro'}`}
        title={`Tema: ${theme === 'dark' ? 'Oscuro' : 'Claro'} (⌘T)`}
      >
        {theme === 'dark' ? (
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="5" />
            <line x1="12" y1="1" x2="12" y2="3" />
            <line x1="12" y1="21" x2="12" y2="23" />
            <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
            <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
            <line x1="1" y1="12" x2="3" y2="12" />
            <line x1="21" y1="12" x2="23" y2="12" />
            <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
            <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
          </svg>
        ) : (
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
          </svg>
        )}
      </button>
      
      {/* Main orb - centered */}
      <main className="main-content">
        <NeuralOrb state={orbState} />
        
        {/* State indicator */}
        <div className="state-indicator" aria-live="polite">
          <span className={`state-dot ${orbState}`}></span>
          <span className="state-text">{getStateLabel(orbState)}</span>
        </div>
        
        {/* Wake word hint */}
        <div className="wake-hint">
          Di <kbd>"Alfred"</kbd> para activar
        </div>
      </main>
      
      {/* Chat panel - slide up from bottom */}
      <ChatPanel 
        isOpen={showChat} 
        onClose={() => setShowChat(false)}
        onSendMessage={sendTextMessage}
      />
      
      {/* Settings panel - slide from right */}
      <SettingsPanel 
        isOpen={showSettings} 
        onClose={() => setShowSettings(false)}
      />
      
      {/* Status bar at bottom */}
      <StatusBar 
        connected={connected}
        orbState={orbState}
        onChatClick={() => setShowChat(true)}
        onSettingsClick={() => setShowSettings(true)}
        version={version}
      />
      
      {/* Keyboard hints */}
      <div className="keyboard-hints">
        <kbd>⌘S</kbd> Ajustes · <kbd>⌘C</kbd> Chat · <kbd>⌘T</kbd> Tema · <kbd>Espacio</kbd> Voz · <kbd>Esc</kbd> Cerrar
      </div>
    </div>
  )
}

function getStateLabel(state: OrbState): string {
  const labels: Record<OrbState, string> = {
    idle: 'En espera',
    listening: 'Escuchando...',
    thinking: 'Pensando...',
    speaking: 'Hablando...',
  }
  return labels[state] || state
}

export default App
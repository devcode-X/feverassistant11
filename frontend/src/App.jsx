// frontend/src/App.jsx
import React, { useState, useEffect } from 'react'
import ChatBot from './components/ChatBot'
import Disclaimer from './components/Disclaimer'
import LanguageSelector from './components/LanguageSelector'
import LLMProviderSelector from './components/LLMProviderSelector'
import SymptomSelector from './components/SymptomSelector'
import TemperatureChart from './components/TemperatureChart'
import ThemeToggle from './components/ThemeToggle'
import AccessibilityToggle from './components/AccessibilityToggle'
import QuickActions from './components/QuickActions'
import DoctorMap from './components/DoctorMap'
import './App.css'

function App() {
  const [language, setLanguage] = useState('en')
  const [llmProvider, setLlmProvider] = useState('openai')
  const [showDisclaimer, setShowDisclaimer] = useState(true)
  const [prefillMessage, setPrefillMessage] = useState('')
  const [symptomData, setSymptomData] = useState(null)
  const [sessionId, setSessionId] = useState(null)
  const [showDoctorMap, setShowDoctorMap] = useState(false)
  const [userCoords, setUserCoords] = useState(null)

  useEffect(() => {
    const disclaimerShown = localStorage.getItem('disclaimerShown')
    if (disclaimerShown) setShowDisclaimer(false)
  }, [])

  const handleDisclaimerAccept = () => {
    setShowDisclaimer(false)
    localStorage.setItem('disclaimerShown', 'true')
  }

  const handleSymptomsSubmit = (payload, summaryText) => {
    setSymptomData(payload)
    setPrefillMessage(
      `${summaryText}\n\nPlease assess these symptoms for fever triage. Language: ${language.toUpperCase()}`
    )
  }

  const handleQuickAction = (action) => {
    switch (action) {
      case 'fever':
        setPrefillMessage('I have a fever. Can you help me assess my symptoms?')
        break
      case 'emergency':
        setPrefillMessage('EMERGENCY: I need immediate medical attention.')
        break
      case 'find-doctor':
        setShowDoctorMap(true)
        break
      default:
        break
    }
  }

  return (
    <div className="App">
      <div className="app-container">
        <header className="app-header">
          <div className="header-top">
            <h1>🌡️ HealthGuide</h1>
            <div className="header-actions">
              <ThemeToggle />
              <AccessibilityToggle />
            </div>
          </div>
          <p className="subtitle">Fever Helpline - Your AI Health Assistant</p>
          <div className="header-controls">
            <LanguageSelector language={language} onLanguageChange={setLanguage} />
            <LLMProviderSelector provider={llmProvider} onProviderChange={setLlmProvider} />
          </div>
        </header>

        {showDisclaimer && <Disclaimer onAccept={handleDisclaimerAccept} language={language} />}

        {/* Quick Actions */}
        <QuickActions 
          onAction={handleQuickAction} 
          onMapOpen={(lat, lon) => {
            setUserCoords({ lat, lon })
            setShowDoctorMap(true)
          }} 
          language={language} 
        />

        {/* Show Doctor Map */}
        {showDoctorMap && userCoords && (
          <div style={{ margin: '20px 0' }}>
            <DoctorMap lat={userCoords.lat} lon={userCoords.lon} />
          </div>
        )}

        {/* Symptom Selector */}
        <SymptomSelector onSubmit={handleSymptomsSubmit} language={language} />

        {/* Temperature Chart */}
        {sessionId && <TemperatureChart sessionId={sessionId} />}

        {/* ChatBot */}
        <ChatBot 
          language={language} 
          llmProvider={llmProvider} 
          prefillMessage={prefillMessage}
          symptomData={symptomData}
          onSessionIdChange={setSessionId}
        />
      </div>
    </div>
  )
}

export default App

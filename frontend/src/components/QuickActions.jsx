import { FaExclamationTriangle, FaStethoscope, FaHospital } from 'react-icons/fa'
import './QuickActions.css'

function QuickActions({ onAction, onMapOpen, language = 'en' }) {
  const actions = {
    en: {
      fever: { label: 'I have fever', icon: FaStethoscope, action: 'fever' },
      emergency: { label: 'Emergency', icon: FaExclamationTriangle, action: 'emergency' },
      findDoctor: { label: 'Find Doctor', icon: FaHospital, action: 'find-doctor' }
    },
    hi: {
      fever: { label: 'मुझे बुखार है', icon: FaStethoscope, action: 'fever' },
      emergency: { label: 'आपातकाल', icon: FaExclamationTriangle, action: 'emergency' },
      findDoctor: { label: 'डॉक्टर खोजें', icon: FaHospital, action: 'find-doctor' }
    }
  }

  const currentActions = actions[language] || actions.en

  const handleClick = async (action) => {
    // 🚨 Emergency Action
    if (action === 'emergency') {
      const res = await fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: 'User reports a medical emergency. Provide immediate steps and safety guidance.'
        })
      })
      const data = await res.json()
      onAction?.('🚨 Emergency Advice:\n' + (data.reply || 'Please seek immediate help!'))
      return
    }

    // 🏥 Find Doctor Action
    if (action === 'find-doctor') {
      if (!navigator.geolocation) {
        onAction?.('⚠️ Geolocation not supported.')
        return
      }

      onAction?.('📍 Getting your location... please allow permission.')

      navigator.geolocation.getCurrentPosition(
        async (position) => {
          const { latitude, longitude } = position.coords
          onAction?.(`✅ Location found (Lat: ${latitude.toFixed(4)}, Lon: ${longitude.toFixed(4)})`)

          // 🗺️ Trigger map modal or section
          onMapOpen?.(latitude, longitude)

          try {
            const payload = { latitude, longitude, radius: 5, provider_type: null }
            const res = await fetch('http://localhost:8000/api/providers', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify(payload)
            })
            const data = await res.json()
            const clinics = Array.isArray(data) ? data : data.clinics || []

            if (clinics.length > 0) {
              const list = clinics
                .slice(0, 5)
                .map((c, i) => `🏥 ${i + 1}. ${c.name} — ${c.address} (${c.distance ?? '?'} km)`)
                .join('\n\n')
              onAction?.(`Nearby healthcare facilities:\n\n${list}`)
            } else {
              onAction?.('⚠️ No nearby clinics found.')
            }
          } catch (err) {
            console.error('Find doctor error:', err)
            onAction?.('❌ Failed to fetch providers.')
          }
        },
        (err) => {
          console.error('Geolocation error:', err)
          const messages = {
            1: '❌ Permission denied.',
            2: '⚠️ Location unavailable.',
            3: '⌛ Request timed out.'
          }
          onAction?.(messages[err.code] || '❌ Could not fetch location.')
        },
        { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 }
      )
      return
    }

    // 🩺 Fever Action
    if (onAction) onAction(action)
  }

  return (
    <div className="quick-actions">
      <h3 className="quick-actions-title">Quick Actions</h3>
      <div className="quick-actions-grid">
        {Object.values(currentActions).map((item, index) => {
          const Icon = item.icon
          return (
            <button
              key={index}
              className={`quick-action-btn ${item.action}`}
              onClick={() => handleClick(item.action)}
              aria-label={item.label}
            >
              <Icon className="quick-action-icon" />
              <span className="quick-action-label">{item.label}</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}

export default QuickActions

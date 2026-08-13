import React, { useState, useEffect } from 'react';
import { Cpu, Mic, MicOff, Volume2, Shield, Settings } from 'lucide-react';

export default function Header({ systemHealth, voiceEnabled, toggleVoice, voices, selectedVoice, onSelectVoice, onTestVoice }) {
  const [time, setTime] = useState(new Date().toLocaleTimeString());
  const [showSettings, setShowSettings] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date().toLocaleTimeString()), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <header className="hud-panel topbar" style={{ padding: '16px 24px', marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', position: 'relative' }}>
      <div className="brand-block" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '14px',
            height: '14px',
            borderRadius: '50%',
            background: systemHealth?.ollama_connected ? 'var(--accent-cyan)' : 'var(--accent-amber)',
            boxShadow: systemHealth?.ollama_connected ? '0 0 10px var(--accent-cyan)' : '0 0 10px var(--accent-amber)'
          }} />
          <h1 style={{ fontSize: '1.5rem', fontWeight: '800', letterSpacing: '1.5px', margin: 0, color: 'var(--text-main)' }}>
            NOVA <span style={{ color: 'var(--accent-cyan)', fontSize: '0.9rem', fontWeight: '500', marginLeft: '6px' }}>v2.0 VOICE OS</span>
          </h1>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <span className="mono-badge" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <Cpu size={12} /> {systemHealth?.active_model || 'Ollama Offline'}
          </span>
          <span className="mono-badge" style={{ display: 'flex', alignItems: 'center', gap: '4px', borderColor: 'rgba(16, 185, 129, 0.3)', color: 'var(--accent-emerald)' }}>
            <Shield size={12} /> WAKE WORD ACTIVE
          </span>
        </div>
      </div>

      <div className="topbar-actions" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
          {time}
        </div>

        {/* Test Voice Audio Button */}
        <button
          onClick={onTestVoice}
          className="hud-btn"
          style={{ padding: '8px 12px', borderColor: 'rgba(0, 240, 255, 0.4)' }}
          title="Test Voice Speech Output"
        >
          <Volume2 size={16} color="var(--accent-cyan)" />
          <span style={{ fontSize: '0.8rem' }}>TEST VOICE</span>
        </button>

        {/* Voice Selection Settings Trigger */}
        <button 
          onClick={() => setShowSettings(!showSettings)}
          className="hud-btn"
          style={{ padding: '8px 12px' }}
          title="Voice Settings"
        >
          <Settings size={16} />
        </button>

        {/* Hands-Free Voice Toggle */}
        <button 
          onClick={toggleVoice} 
          className="hud-btn"
          style={{
            borderColor: voiceEnabled ? 'var(--accent-cyan)' : 'rgba(255, 255, 255, 0.1)',
            background: voiceEnabled ? 'rgba(0, 240, 255, 0.18)' : 'transparent'
          }}
        >
          {voiceEnabled ? <Mic size={18} color="var(--accent-cyan)" /> : <MicOff size={18} color="var(--text-muted)" />}
          <span>{voiceEnabled ? 'HANDS-FREE ACTIVE' : 'VOICE OFF'}</span>
        </button>
      </div>

      {/* Voice Settings Dropdown Modal */}
      {showSettings && (
        <div className="hud-panel" style={{
          position: 'absolute',
          top: '70px',
          right: '24px',
          zIndex: 100,
          padding: '16px',
          width: '280px',
          background: 'rgba(13, 19, 34, 0.95)'
        }}>
          <div style={{ fontWeight: 'bold', fontSize: '0.9rem', marginBottom: '10px', color: 'var(--accent-cyan)' }}>
            VOICE SYNTHESIS SETTINGS
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>macOS Voice Persona:</label>
            <select 
              value={selectedVoice} 
              onChange={(e) => onSelectVoice(e.target.value)}
              className="hud-input"
              style={{ fontSize: '0.85rem', padding: '6px 10px' }}
            >
              {voices.map((v, idx) => (
                <option key={idx} value={v.name} style={{ background: '#0d1322', color: '#fff' }}>
                  {v.name} ({v.lang})
                </option>
              ))}
            </select>
          </div>
        </div>
      )}
    </header>
  );
}

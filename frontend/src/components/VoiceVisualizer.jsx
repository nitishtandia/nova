import React from 'react';
import { VOICE_STATES } from '../utils/VoiceController';
import { Mic, Square } from 'lucide-react';

export default function VoiceVisualizer({ voiceState, statusText, micVolume, onOrbClick, onStopClick }) {
  const getOrbStyle = () => {
    switch (voiceState) {
      case VOICE_STATES.WAKE_ACTIVE:
        return {
          background: 'radial-gradient(circle, #ffb703 0%, #00f0ff 70%, transparent 100%)',
          boxShadow: '0 0 45px rgba(255, 183, 3, 0.8), inset 0 0 25px rgba(0, 240, 255, 0.8)',
          scale: '1.15'
        };
      case VOICE_STATES.RECORDING_PROMPT:
        return {
          background: 'radial-gradient(circle, #10b981 0%, #00f0ff 70%, transparent 100%)',
          boxShadow: '0 0 50px rgba(16, 185, 129, 0.85), inset 0 0 30px rgba(0, 240, 255, 0.9)',
          scale: '1.2'
        };
      case VOICE_STATES.NOVA_SPEAKING:
        return {
          background: 'radial-gradient(circle, #f43f5e 0%, #9d4edd 70%, transparent 100%)',
          boxShadow: '0 0 50px rgba(244, 63, 94, 0.9), inset 0 0 25px rgba(244, 63, 94, 0.8)',
          scale: '1.15'
        };
      case VOICE_STATES.PASSIVE_LISTEN:
        return {
          background: 'radial-gradient(circle, rgba(0, 240, 255, 0.6) 0%, rgba(13, 19, 34, 0.9) 100%)',
          boxShadow: '0 0 25px rgba(0, 240, 255, 0.4), inset 0 0 15px rgba(0, 240, 255, 0.5)',
          scale: '1.0'
        };
      default:
        return {
          background: 'radial-gradient(circle, rgba(0, 240, 255, 0.2) 0%, rgba(13, 19, 34, 0.9) 100%)',
          boxShadow: '0 0 15px rgba(0, 240, 255, 0.2)',
          scale: '0.95'
        };
    }
  };

  const getStatusLabel = () => {
    if (statusText) return statusText;
    switch (voiceState) {
      case VOICE_STATES.WAKE_ACTIVE: return 'WAKE WORD DETECTED — SAY COMMAND...';
      case VOICE_STATES.RECORDING_PROMPT: return 'CAPTURING VOICE PROMPT...';
      case VOICE_STATES.NOVA_SPEAKING: return 'NOVA SPEAKING — CLICK STOP OR PRESS ESC';
      case VOICE_STATES.PASSIVE_LISTEN: return 'LISTENING FOR WAKE WORD "NOVA"... (OR CLICK ORB)';
      default: return 'VOICE ENGINE IDLE (CLICK HANDS-FREE OR ORB TO START)';
    }
  };

  const orbStyle = getOrbStyle();

  return (
    <div className="hud-panel voice-hero" style={{
      padding: '24px',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justify: 'center',
      position: 'relative',
      minHeight: '210px',
      marginBottom: '20px'
    }}>
      {/* Holographic Glowing Orb (Clickable!) */}
      <div className="orb-stage">
        <span className="orb-ring orb-ring-one" />
        <span className="orb-ring orb-ring-two" />
      <div 
        onClick={voiceState === VOICE_STATES.NOVA_SPEAKING ? onStopClick : onOrbClick}
        title={voiceState === VOICE_STATES.NOVA_SPEAKING ? "Click to STOP speech instantly" : "Click to talk to Nova instantly"}
        className="orb-active nova-orb"
        style={{
          width: '84px',
          height: '84px',
          borderRadius: '50%',
          background: orbStyle.background,
          boxShadow: orbStyle.boxShadow,
          transform: `scale(${orbStyle.scale})`,
          marginBottom: '14px',
          transition: 'all 0.4s ease',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          cursor: 'pointer'
        }}
      >
        {voiceState === VOICE_STATES.NOVA_SPEAKING ? (
          <Square size={24} color="#ffffff" />
        ) : (
          <Mic size={24} color="#00f0ff" />
        )}
      </div>
      </div>

      {/* Real-time Mic Hardware Volume Meter Bar */}
      <div style={{
        width: '200px',
        height: '6px',
        background: 'rgba(13, 19, 34, 0.8)',
        borderRadius: '3px',
        border: '1px solid rgba(0, 240, 255, 0.2)',
        overflow: 'hidden',
        marginBottom: '12px'
      }}>
        <div style={{
          width: `${micVolume || 0}%`,
          height: '100%',
          background: (micVolume || 0) > 40 ? 'var(--accent-emerald)' : 'var(--accent-cyan)',
          boxShadow: '0 0 10px var(--accent-cyan)',
          transition: 'width 0.1s ease'
        }} />
      </div>

      {/* Instant Stop Button when Nova is Speaking */}
      {voiceState === VOICE_STATES.NOVA_SPEAKING && (
        <button
          onClick={onStopClick}
          className="hud-btn"
          style={{
            background: 'rgba(244, 63, 94, 0.25)',
            borderColor: 'var(--accent-rose)',
            color: '#fff',
            marginBottom: '10px',
            boxShadow: '0 0 15px rgba(244, 63, 94, 0.4)'
          }}
        >
          <Square size={14} color="var(--accent-rose)" />
          <span>STOP SPEAKING (Esc)</span>
        </button>
      )}

      {/* Dynamic Sound Waves */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', height: '24px', marginBottom: '10px' }}>
        {[0.3, 0.7, 1.1, 0.5, 0.9, 0.4, 0.8, 0.2].map((delay, idx) => (
          <div 
            key={idx} 
            className="wave-bar" 
            style={{ 
              animationDelay: `${delay}s`,
              opacity: voiceState !== VOICE_STATES.IDLE ? 1 : 0.2,
              background: voiceState === VOICE_STATES.NOVA_SPEAKING 
                ? 'var(--accent-rose)' 
                : voiceState === VOICE_STATES.RECORDING_PROMPT
                  ? 'var(--accent-emerald)'
                  : 'var(--accent-cyan)'
            }} 
          />
        ))}
      </div>

      <div style={{
        fontFamily: 'var(--font-mono)',
        fontSize: '0.85rem',
        color: voiceState === VOICE_STATES.NOVA_SPEAKING 
          ? 'var(--accent-rose)' 
          : voiceState === VOICE_STATES.RECORDING_PROMPT
            ? 'var(--accent-emerald)'
            : voiceState === VOICE_STATES.WAKE_ACTIVE
              ? 'var(--accent-amber)'
              : 'var(--text-muted)',
        letterSpacing: '1px',
        textAlign: 'center',
        fontWeight: 'bold'
      }}>
        {getStatusLabel()}
      </div>
    </div>
  );
}

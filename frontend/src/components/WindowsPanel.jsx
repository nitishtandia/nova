import React, { useState, useEffect } from 'react';
import { Monitor, Lock, Terminal, Wifi, Globe, Key, Settings, Volume2, VolumeX, Speaker } from 'lucide-react';

export default function WindowsPanel({ onExecuteSkill }) {
  const [windowsIp, setWindowsIp] = useState('192.168.29.203');
  const [token, setToken] = useState('nova-secure-token-2026');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [psCommand, setPsCommand] = useState('Get-Process | Select-Object -First 5');
  const [statusMsg, setStatusMsg] = useState(null);
  const [isConnecting, setIsConnecting] = useState(false);
  const [volume, setVolume] = useState(10);
  const [textToType, setTextToType] = useState('');
  const [liveKeyboard, setLiveKeyboard] = useState(false);

  // Auto-load saved Windows configuration on mount
  useEffect(() => {
    fetch('/api/windows/config')
      .then(res => res.json())
      .then(data => {
        if (data.target_ip) setWindowsIp(data.target_ip);
        if (data.token) setToken(data.token);
      })
      .catch(err => console.warn("Could not load windows config:", err));
  }, []);

  const saveConfig = async (ipVal, tokenVal) => {
    try {
      await fetch('/api/windows/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_ip: ipVal, token: tokenVal })
      });
    } catch (e) {}
  };

  const handleTestConnection = async () => {
    setIsConnecting(true);
    setStatusMsg("Pinging Windows Satellite...");
    const cleanIp = windowsIp.trim();
    const cleanToken = token.trim();
    
    await saveConfig(cleanIp, cleanToken);

    try {
      const res = await fetch('/api/plugins/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tool_name: 'windows_cmd',
          args: { command: 'echo Nova_Connected', target_ip: cleanIp, token: cleanToken }
        })
      });
      const data = await res.json();
      if (data.success) {
        setStatusMsg("🟢 Windows PC Online & Responsive!");
      } else {
        setStatusMsg(`🔴 Offline: ${data.error || 'Make sure windows_satellite.py is running on Windows PC'}`);
      }
    } catch (e) {
      setStatusMsg(`🔴 Connection Error: ${e.message}`);
    } finally {
      setIsConnecting(false);
    }
  };

  const handleRunPowerShell = (e) => {
    e.preventDefault();
    if (!psCommand.trim()) return;
    saveConfig(windowsIp.trim(), token.trim());
    onExecuteSkill('windows_cmd', { command: psCommand.trim(), target_ip: windowsIp.trim(), token: token.trim() });
  };

  const executeWindowsAction = (toolName, args) => {
    saveConfig(windowsIp.trim(), token.trim());
    onExecuteSkill(toolName, { ...args, target_ip: windowsIp.trim(), token: token.trim() });
  };

  return (
    <div className="hud-panel" style={{ padding: '20px', marginBottom: '20px' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifySpace: 'space-between',
        marginBottom: '14px',
        paddingBottom: '10px',
        borderBottom: '1px solid rgba(0, 240, 255, 0.1)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Monitor size={18} color="var(--accent-amber)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>WINDOWS REMOTE CONTROL</span>
        </div>
        <button 
          onClick={() => setShowAdvanced(!showAdvanced)}
          style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
          title="Toggle Token & Advanced Settings"
        >
          <Settings size={14} />
        </button>
      </div>

      <form onSubmit={(event) => { event.preventDefault(); if (textToType.trim() && !liveKeyboard) { executeWindowsAction('windows_type', { text: textToType }); setTextToType(''); } }} style={{ display: 'flex', gap: '8px', marginBottom: '6px' }}>
        <input className="hud-input" value={textToType} onChange={(event) => { if (!liveKeyboard) setTextToType(event.target.value); }} onKeyDown={(event) => {
          if (!liveKeyboard) return;
          event.preventDefault();
          const specialKeys = { Enter: 'Enter', Backspace: 'Backspace', Tab: 'Tab', Escape: 'Escape', ' ': 'Space', ArrowLeft: 'ArrowLeft', ArrowRight: 'ArrowRight', ArrowUp: 'ArrowUp', ArrowDown: 'ArrowDown', Delete: 'Delete', Home: 'Home', End: 'End', PageUp: 'PageUp', PageDown: 'PageDown' };
          const modifier = event.ctrlKey ? 'Ctrl+' : event.altKey ? 'Alt+' : event.shiftKey ? 'Shift+' : '';
          const key = specialKeys[event.key] || (event.key.length === 1 ? event.key : null);
          const isPlainCharacter = event.key.length === 1 && !modifier;
          if (key) executeWindowsAction(isPlainCharacter ? 'windows_type' : 'windows_key', isPlainCharacter ? { text: event.key } : { key: modifier + key });
        }} placeholder={liveKeyboard ? "LIVE — every key goes to Windows" : "Type into focused Windows app…"} style={{ padding: '8px 10px', fontSize: '.78rem', borderColor: liveKeyboard ? 'var(--accent-emerald)' : undefined }} />
        <button type="submit" className="hud-btn" style={{ padding: '8px 11px', fontSize: '.74rem' }}>TYPE</button>
      </form>
      <button type="button" onClick={() => { setLiveKeyboard(!liveKeyboard); setTextToType(''); }} className="hud-btn" style={{ width: '100%', justifyContent: 'center', padding: '5px', fontSize: '.68rem', marginBottom: '14px', borderColor: liveKeyboard ? 'var(--accent-emerald)' : 'rgba(0,240,255,.2)', background: liveKeyboard ? 'rgba(16,185,129,.16)' : undefined }}>
        {liveKeyboard ? '● LIVE KEYBOARD ON — CLICK TO STOP' : 'ENABLE LIVE KEYBOARD'}
      </button>

      <button onClick={() => executeWindowsAction('windows_audio_output', { action: 'use_soundbar', device: 'lg_soundbar' })} className="hud-btn" style={{ width: '100%', justifyContent: 'center', padding: '8px', marginBottom: '14px', fontSize: '.78rem', borderColor: 'rgba(16, 185, 129, .45)' }}>
        <Speaker size={15} color="var(--accent-emerald)" /> USE LG_SOUNDBAR
      </button>
      <button onClick={() => executeWindowsAction('windows_audio_diagnostics', {})} className="hud-btn" style={{ width: '100%', justifyContent: 'center', padding: '6px', marginTop: '-7px', marginBottom: '14px', fontSize: '.7rem' }}>
        <Settings size={13} /> CHECK SOUNDBAR STATUS
      </button>

      {/* Target IP Input */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
        <div style={{ display: 'flex', gap: '8px' }}>
          <input 
            type="text" 
            placeholder="Windows IP (e.g. 192.168.29.203)"
            value={windowsIp}
            onChange={(e) => setWindowsIp(e.target.value)}
            className="hud-input"
            style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem' }}
          />
          <button
            onClick={handleTestConnection}
            className="hud-btn"
            style={{ padding: '8px 12px', fontSize: '0.8rem' }}
            disabled={isConnecting}
          >
            <Wifi size={14} color="var(--accent-amber)" />
            <span>CONNECT</span>
          </button>
        </div>

        {/* Optional Advanced Settings (Token) */}
        {showAdvanced && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
            <Key size={14} color="var(--accent-amber)" />
            <input 
              type="text" 
              placeholder="Auth Token"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="hud-input"
              style={{ flex: 1, padding: '6px 10px', fontSize: '0.8rem' }}
            />
          </div>
        )}
      </div>

      {statusMsg && (
        <div style={{
          fontSize: '0.78rem',
          fontFamily: 'var(--font-mono)',
          padding: '6px 10px',
          borderRadius: '6px',
          background: 'rgba(13, 19, 34, 0.7)',
          border: '1px solid rgba(255, 183, 3, 0.2)',
          marginBottom: '12px',
          color: statusMsg.includes('🟢') ? 'var(--accent-emerald)' : 'var(--accent-rose)'
        }}>
          {statusMsg}
        </div>
      )}

      {/* Quick Action Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '14px' }}>
        <button
          onClick={() => executeWindowsAction('windows_power', { action: 'lock' })}
          className="hud-btn"
          style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '8px 10px' }}
        >
          <Lock size={14} color="var(--accent-rose)" />
          <span>LOCK WIN PC</span>
        </button>

        <button
          onClick={() => executeWindowsAction('windows_app', { app_name: 'browser', action: 'start' })}
          className="hud-btn"
          style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '8px 10px' }}
        >
          <Globe size={14} color="var(--accent-cyan)" />
          <span>OPEN BROWSER</span>
        </button>
      </div>

      <div style={{ padding: '11px', border: '1px solid rgba(0, 240, 255, 0.14)', borderRadius: '10px', background: 'rgba(6, 16, 31, 0.42)', marginBottom: '14px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '9px', fontSize: '.75rem', color: 'var(--text-muted)' }}>
          <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}><Volume2 size={14} color="var(--accent-cyan)" /> WINDOWS VOLUME</span>
          <span style={{ color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)' }}>{volume}%</span>
        </div>
        <input type="range" min="0" max="100" value={volume} onChange={(event) => setVolume(Number(event.target.value))}
          onMouseUp={() => executeWindowsAction('windows_volume', { action: 'set', level: volume })}
          onTouchEnd={() => executeWindowsAction('windows_volume', { action: 'set', level: volume })}
          style={{ width: '100%', accentColor: 'var(--accent-cyan)', cursor: 'pointer' }} />
        <button onClick={() => executeWindowsAction('windows_volume', { action: 'toggle_mute' })} className="hud-btn" style={{ width: '100%', justifyContent: 'center', padding: '6px', marginTop: '9px', fontSize: '.76rem' }}>
          <VolumeX size={14} color="var(--accent-rose)" /> TOGGLE MUTE
        </button>
      </div>

      {/* Remote PowerShell Form */}
      <form onSubmit={handleRunPowerShell} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <input 
          type="text" 
          placeholder="PowerShell command..."
          value={psCommand}
          onChange={(e) => setPsCommand(e.target.value)}
          className="hud-input"
          style={{ padding: '8px 12px', fontSize: '0.85rem' }}
        />
        <button type="submit" className="hud-btn" style={{ justifyContent: 'center', padding: '6px 12px', fontSize: '0.82rem' }}>
          <Terminal size={14} color="var(--accent-amber)" /> RUN POWERSHELL
        </button>
      </form>
    </div>
  );
}

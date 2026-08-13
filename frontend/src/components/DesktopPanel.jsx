import React, { useState } from 'react';
import { Monitor, Camera, Clipboard, Folder, Terminal, ExternalLink } from 'lucide-react';

export default function DesktopPanel({ onExecuteSkill }) {
  const [screenshotUrl, setScreenshotUrl] = useState(null);
  const [clipboardText, setClipboardText] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleTakeScreenshot = async () => {
    setIsLoading(true);
    try {
      const res = await fetch('/api/plugins/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_name: 'desktop_screenshot', args: {} })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.success && data.url) {
          setScreenshotUrl(data.url);
        }
      }
    } catch (e) {
      console.error("Screenshot error:", e);
    } finally {
      setIsLoading(false);
    }
  };

  const handleReadClipboard = async () => {
    try {
      const res = await fetch('/api/plugins/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_name: 'desktop_clipboard', args: { action: 'read' } })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.success) {
          setClipboardText(data.clipboard_text || '(Clipboard empty)');
        }
      }
    } catch (e) {
      console.error("Clipboard error:", e);
    }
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
          <Monitor size={18} color="var(--accent-cyan)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>DESKTOP AUTOMATION</span>
        </div>
        <span className="mono-badge" style={{ color: 'var(--accent-cyan)', borderColor: 'rgba(0, 240, 255, 0.3)' }}>
          macOS OS CONTROL
        </span>
      </div>

      {/* Quick Action Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '14px' }}>
        <button
          onClick={handleTakeScreenshot}
          disabled={isLoading}
          className="hud-btn"
          style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '8px 10px' }}
        >
          <Camera size={14} color="var(--accent-cyan)" />
          <span>{isLoading ? 'CAPTURING...' : 'SCREENSHOT'}</span>
        </button>

        <button
          onClick={handleReadClipboard}
          className="hud-btn"
          style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '8px 10px' }}
        >
          <Clipboard size={14} color="var(--accent-purple)" />
          <span>CLIPBOARD</span>
        </button>

        <button
          onClick={() => onExecuteSkill('apps_open', { app_name: 'Finder' })}
          className="hud-btn"
          style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '8px 10px' }}
        >
          <Folder size={14} color="var(--accent-amber)" />
          <span>OPEN FINDER</span>
        </button>

        <button
          onClick={() => onExecuteSkill('desktop_type', { text: 'Cmd+Space' })}
          className="hud-btn"
          style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '8px 10px' }}
        >
          <Terminal size={14} color="var(--accent-emerald)" />
          <span>SPOTLIGHT</span>
        </button>
      </div>

      {/* Clipboard View */}
      {clipboardText && (
        <div style={{
          background: 'rgba(13, 19, 34, 0.6)',
          border: '1px solid rgba(157, 78, 221, 0.25)',
          borderRadius: '8px',
          padding: '10px 12px',
          fontSize: '0.8rem',
          fontFamily: 'var(--font-mono)',
          color: 'var(--text-muted)',
          marginBottom: '12px',
          wordBreak: 'break-word',
          maxHeight: '80px',
          overflowY: 'auto'
        }}>
          <div style={{ color: 'var(--accent-purple)', fontWeight: 'bold', marginBottom: '4px' }}>📋 CLIPBOARD CONTENT:</div>
          {clipboardText}
        </div>
      )}

      {/* Desktop Screenshot Preview */}
      {screenshotUrl && (
        <div style={{
          background: 'rgba(13, 19, 34, 0.8)',
          border: '1px solid rgba(0, 240, 255, 0.3)',
          borderRadius: '10px',
          padding: '8px',
          display: 'flex',
          flexDirection: 'column',
          gap: '6px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            <span>DESKTOP SNAPSHOT</span>
            <a href={screenshotUrl} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--accent-cyan)', display: 'flex', alignItems: 'center', gap: '4px', textDecoration: 'none' }}>
              FULL VIEW <ExternalLink size={10} />
            </a>
          </div>
          <img 
            src={screenshotUrl} 
            alt="Desktop Screenshot" 
            style={{ width: '100%', borderRadius: '6px', border: '1px solid rgba(0, 240, 255, 0.2)' }} 
          />
        </div>
      )}
    </div>
  );
}

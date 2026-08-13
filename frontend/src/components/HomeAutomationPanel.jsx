import React, { useEffect, useState } from 'react';
import { Home, KeyRound, Lightbulb, Plug, RefreshCw, Radio, Save, Wifi } from 'lucide-react';

const iconFor = (entityId) => entityId.startsWith('light.') ? <Lightbulb size={15} /> : entityId.startsWith('media_player.') ? <Radio size={15} /> : <Plug size={15} />;

export default function HomeAutomationPanel({ onExecuteSkill }) {
  const [baseUrl, setBaseUrl] = useState('');
  const [token, setToken] = useState('');
  const [devices, setDevices] = useState([]);
  const [notice, setNotice] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const loadConfig = async () => {
    try {
      const response = await fetch('/api/home/config');
      if (response.ok) {
        const config = await response.json();
        setBaseUrl(config.base_url || ''); setToken(config.token || '');
      }
    } catch (_) {}
  };
  useEffect(() => { loadConfig(); }, []);

  const refreshDevices = async () => {
    setIsLoading(true); setNotice('');
    try {
      const response = await fetch('/api/home/devices');
      const data = await response.json();
      if (!response.ok || !data.success) throw new Error(data.error || 'Connection failed.');
      setDevices(data.devices || []); setNotice(`Connected · ${data.count} devices found`);
    } catch (error) { setNotice(`✕ ${error.message}`); }
    finally { setIsLoading(false); }
  };

  const save = async (event) => {
    event.preventDefault(); setIsLoading(true); setNotice('');
    try {
      const response = await fetch('/api/home/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ base_url: baseUrl.trim(), token: token.trim() }) });
      if (!response.ok) throw new Error('Could not save configuration.');
      setNotice('Configuration saved. Testing connection…');
      await refreshDevices();
    } catch (error) { setNotice(`✕ ${error.message}`); }
    finally { setIsLoading(false); }
  };

  const control = (device, action) => onExecuteSkill('home_control', { device: device.entity_id, action });

  return <div className="hud-panel home-panel" style={{ padding: '20px', marginBottom: '20px' }}>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px', paddingBottom: '10px', borderBottom: '1px solid rgba(16, 185, 129, 0.16)' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Home size={18} color="var(--accent-emerald)" /><span style={{ fontWeight: 600, letterSpacing: '.5px' }}>HOME AUTOMATION</span></div>
      <span className="mono-badge" style={{ color: 'var(--accent-emerald)' }}>PHASE 6</span>
    </div>
    <form onSubmit={save} style={{ display: 'grid', gap: '8px', marginBottom: '10px' }}>
      <input className="hud-input" value={baseUrl} onChange={(event) => setBaseUrl(event.target.value)} placeholder="Home Assistant URL (e.g. http://homeassistant.local:8123)" style={{ padding: '8px 10px', fontSize: '.78rem' }} />
      <div style={{ display: 'flex', gap: '8px' }}><input className="hud-input" type="password" value={token} onChange={(event) => setToken(event.target.value)} placeholder="Long-lived access token" style={{ padding: '8px 10px', fontSize: '.78rem' }} /><button type="submit" className="hud-btn" disabled={isLoading} title="Save and test"><Save size={14} /></button></div>
    </form>
    <button onClick={refreshDevices} className="hud-btn" disabled={isLoading} style={{ width: '100%', justifyContent: 'center', padding: '7px', fontSize: '.78rem', marginBottom: '10px' }}><Wifi size={14} /> {isLoading ? 'CONNECTING…' : 'TEST & DISCOVER DEVICES'}</button>
    {notice && <div style={{ fontSize: '.75rem', marginBottom: '10px', color: notice.startsWith('✕') ? 'var(--accent-rose)' : 'var(--accent-emerald)' }}>{notice}</div>}
    {devices.length > 0 && <div style={{ display: 'grid', gap: '7px', maxHeight: '220px', overflowY: 'auto' }}>{devices.map((device) => <div key={device.entity_id} className="home-device"><div style={{ display: 'flex', gap: '8px', alignItems: 'center', minWidth: 0, color: 'var(--accent-emerald)' }}>{iconFor(device.entity_id)}<span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{device.attributes?.friendly_name || device.entity_id}</span></div><button onClick={() => control(device, device.state === 'on' ? 'off' : 'on')} className={`device-toggle ${device.state === 'on' ? 'is-on' : ''}`}>{device.state === 'on' ? 'ON' : 'OFF'}</button></div>)}</div>}
  </div>;
}

import React, { useEffect, useState } from 'react';
import { Copy, Mic2, ShieldCheck, ToggleLeft } from 'lucide-react';

export default function AlexaBridgePanel() {
  const [config, setConfig] = useState(null);
  const [notice, setNotice] = useState('');
  const load = async () => {
    try { const response = await fetch('/api/alexa/config'); if (response.ok) setConfig(await response.json()); } catch (_) { setNotice('Nova backend is not reachable.'); }
  };
  useEffect(() => { load(); }, []);
  const updateEnabled = async () => {
    if (!config) return;
    const response = await fetch('/api/alexa/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ enabled: !config.enabled }) });
    if (response.ok) { setConfig({ ...config, enabled: !config.enabled }); setNotice(!config.enabled ? 'Alexa bridge enabled.' : 'Alexa bridge disabled.'); }
  };
  const copyToken = async () => { try { await navigator.clipboard.writeText(config.bridge_token); setNotice('Bridge token copied.'); } catch (_) { setNotice('Copy the token manually.'); } };
  return <div className="hud-panel alexa-panel" style={{ padding: '20px', marginBottom: '20px' }}>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px', paddingBottom: '10px', borderBottom: '1px solid rgba(137, 104, 255, .18)' }}><div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Mic2 size={18} color="#ae93ff" /><span style={{ fontWeight: 600, letterSpacing: '.5px' }}>ALEXA BRIDGE</span></div><span className="mono-badge">SECURED</span></div>
    <div style={{ color: 'var(--text-muted)', fontSize: '.76rem', lineHeight: 1.45, marginBottom: '11px' }}>Ready for a Custom Alexa Skill or secure cloud relay. Only approved device and home commands are accepted.</div>
    <button className="hud-btn" onClick={updateEnabled} style={{ width: '100%', justifyContent: 'center', padding: '7px', fontSize: '.78rem', marginBottom: '9px', borderColor: config?.enabled ? 'rgba(16,185,129,.5)' : 'rgba(148,163,184,.2)' }}><ToggleLeft size={15} color={config?.enabled ? 'var(--accent-emerald)' : 'var(--text-dim)'} /> {config?.enabled ? 'BRIDGE ENABLED' : 'BRIDGE DISABLED'}</button>
    {config && <div className="bridge-token"><ShieldCheck size={13} /><code>{config.bridge_token}</code><button onClick={copyToken} title="Copy bridge token"><Copy size={13} /></button></div>}
    {notice && <div style={{ marginTop: '8px', fontSize: '.73rem', color: 'var(--accent-emerald)' }}>{notice}</div>}
  </div>;
}

import React from 'react';
import { ArrowUpRight, Cpu, FolderSearch, Monitor, Sparkles, Wifi } from 'lucide-react';

export default function CommandDeck({ health, stats, onExecuteSkill }) {
  const online = health?.status === 'online';
  return (
    <section className="command-deck" id="command-deck">
      <div className="deck-copy">
        <div className="eyebrow"><Sparkles size={14} /> PERSONAL AI COMMAND CENTER</div>
        <h2>Everything you run.<br /><em>One intelligence.</em></h2>
        <p>Control your machines, search your knowledge, and keep Nova close at hand.</p>
        <div className="deck-actions">
          <button className="primary-action" onClick={() => onExecuteSkill('apps_open', { app_name: 'Google Chrome' })}><Monitor size={17} /> Open Chrome <ArrowUpRight size={15} /></button>
          <button className="ghost-action" onClick={() => onExecuteSkill('desktop_screenshot', {})}><FolderSearch size={17} /> Capture screen</button>
        </div>
      </div>
      <div className="deck-scene" aria-label="Nova core status">
        <div className="scene-grid" />
        <div className="scene-orbit orbit-a" /><div className="scene-orbit orbit-b" /><div className="scene-orbit orbit-c" />
        <div className="scene-core"><span>N</span></div>
        <div className="scene-chip chip-top"><Cpu size={14} /><span>{health?.active_model || 'LOCAL CORE'}</span></div>
        <div className="scene-chip chip-bottom"><Wifi size={14} /><span>{online ? 'SYSTEM ONLINE' : 'CONNECTING'}</span></div>
      </div>
      <div className="deck-stats">
        <div><span>CPU load</span><strong>{stats?.cpu_usage_percent ?? '—'}<small>%</small></strong></div>
        <div><span>Memory</span><strong>{stats?.ram_usage_percent ?? '—'}<small>%</small></strong></div>
        <div><span>Modules</span><strong>{health?.plugin_count ?? '—'}</strong></div>
      </div>
    </section>
  );
}

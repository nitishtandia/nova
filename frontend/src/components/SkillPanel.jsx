import React from 'react';
import { Wrench, FolderSearch, Monitor, Terminal, CloudSun, Play } from 'lucide-react';

export default function SkillPanel({ plugins, onExecuteSkill }) {
  const getPluginIcon = (name) => {
    switch (name) {
      case 'files': return <FolderSearch size={18} color="var(--accent-cyan)" />;
      case 'apps': return <Monitor size={18} color="var(--accent-purple)" />;
      case 'terminal': return <Terminal size={18} color="var(--accent-amber)" />;
      case 'weather': return <CloudSun size={18} color="var(--accent-emerald)" />;
      default: return <Wrench size={18} color="var(--accent-cyan)" />;
    }
  };

  return (
    <div className="hud-panel" style={{ padding: '20px', marginBottom: '20px' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: '14px',
        paddingBottom: '10px',
        borderBottom: '1px solid rgba(0, 240, 255, 0.1)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Wrench size={18} color="var(--accent-cyan)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>ACTIVE PLUGINS ({plugins.length})</span>
        </div>
        <span className="mono-badge">MODULAR ENGINE</span>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {plugins.map((plugin, idx) => (
          <div 
            key={idx}
            style={{
              background: 'rgba(13, 19, 34, 0.6)',
              border: '1px solid rgba(0, 240, 255, 0.12)',
              borderRadius: '12px',
              padding: '12px 14px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                {getPluginIcon(plugin.name)}
                <span style={{ fontWeight: '600', fontSize: '0.95rem', textTransform: 'capitalize' }}>
                  {plugin.name} Skill
                </span>
              </div>
              <span className="mono-badge" style={{ fontSize: '0.7rem' }}>v{plugin.version}</span>
            </div>

            <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              {plugin.description}
            </div>

            {/* Tool actions list */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
              {plugin.tools.map((tool, tIdx) => (
                <button
                  key={tIdx}
                  onClick={() => onExecuteSkill(tool)}
                  className="hud-btn"
                  style={{
                    padding: '4px 10px',
                    fontSize: '0.75rem',
                    borderRadius: '6px',
                    border: '1px solid rgba(0, 240, 255, 0.2)'
                  }}
                >
                  <Play size={10} color="var(--accent-cyan)" />
                  {tool}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

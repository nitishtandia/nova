import React from 'react';
import { Bot, Command, Monitor, BookOpen, Activity, Settings, Zap } from 'lucide-react';

const items = [
  { icon: Command, label: 'Command', target: 'command-deck' },
  { icon: Monitor, label: 'Devices', target: 'device-controls' },
  { icon: BookOpen, label: 'Knowledge', target: 'knowledge-base' },
  { icon: Activity, label: 'Telemetry', target: 'telemetry' },
];

export default function ControlRail() {
  const scrollTo = (target) => document.getElementById(target)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  return (
    <aside className="control-rail">
      <div className="rail-logo"><Bot size={23} /><span>N</span></div>
      <div className="rail-line" />
      <nav className="rail-nav" aria-label="Nova navigation">
        {items.map(({ icon: Icon, label, target }, index) => (
          <button key={label} className={`rail-item ${index === 0 ? 'is-active' : ''}`} onClick={() => scrollTo(target)} title={label}>
            <Icon size={19} /><span>{label}</span>
          </button>
        ))}
      </nav>
      <div className="rail-bottom">
        <div className="rail-live"><Zap size={14} /> LIVE</div>
        <button className="rail-item" title="Settings"><Settings size={19} /><span>Settings</span></button>
      </div>
    </aside>
  );
}

import React from 'react';
import { Activity, Cpu, HardDrive, Server } from 'lucide-react';

export default function SystemStatus({ health, stats }) {
  const cpuUsage = stats?.cpu_usage_percent || 0;
  const ramUsage = stats?.ram_usage_percent || 0;
  const diskUsage = stats?.disk_usage_percent || 0;

  return (
    <div className="hud-panel" style={{ padding: '20px' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifySpace: 'space-between',
        marginBottom: '14px',
        paddingBottom: '10px',
        borderBottom: '1px solid rgba(0, 240, 255, 0.1)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={18} color="var(--accent-amber)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>SYSTEM DIAGNOSTICS</span>
        </div>
        <span className="mono-badge" style={{ color: 'var(--accent-amber)', borderColor: 'rgba(255, 183, 3, 0.3)' }}>
          HARDWARE
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px' }}>
        {/* CPU Metric */}
        <div style={{
          background: 'rgba(13, 19, 34, 0.6)',
          border: '1px solid rgba(255, 183, 3, 0.2)',
          borderRadius: '10px',
          padding: '12px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '6px'
        }}>
          <Cpu size={16} color="var(--accent-amber)" />
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>CPU</span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '1.1rem', fontWeight: 'bold', color: 'var(--accent-amber)' }}>
            {cpuUsage}%
          </span>
        </div>

        {/* RAM Metric */}
        <div style={{
          background: 'rgba(13, 19, 34, 0.6)',
          border: '1px solid rgba(0, 240, 255, 0.2)',
          borderRadius: '10px',
          padding: '12px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '6px'
        }}>
          <Server size={16} color="var(--accent-cyan)" />
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>RAM</span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '1.1rem', fontWeight: 'bold', color: 'var(--accent-cyan)' }}>
            {ramUsage}%
          </span>
        </div>

        {/* DISK Metric */}
        <div style={{
          background: 'rgba(13, 19, 34, 0.6)',
          border: '1px solid rgba(16, 185, 129, 0.2)',
          borderRadius: '10px',
          padding: '12px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '6px'
        }}>
          <HardDrive size={16} color="var(--accent-emerald)" />
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>DISK</span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '1.1rem', fontWeight: 'bold', color: 'var(--accent-emerald)' }}>
            {diskUsage}%
          </span>
        </div>
      </div>
    </div>
  );
}

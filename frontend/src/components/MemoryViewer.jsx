import React, { useState } from 'react';
import { Database, Plus, Bookmark, Search, Cpu } from 'lucide-react';

export default function MemoryViewer({ facts, onSaveFact }) {
  const [activeTab, setActiveTab] = useState('search'); // 'facts' or 'search'
  const [key, setKey] = useState('');
  const [value, setValue] = useState('');
  const [category, setCategory] = useState('general');

  // Semantic Search State
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);

  const handleAddFact = (e) => {
    e.preventDefault();
    if (!key.trim() || !value.trim()) return;
    onSaveFact(key.trim(), value.trim(), category);
    setKey('');
    setValue('');
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setIsSearching(true);
    try {
      const res = await fetch(`/api/memory/search?query=${encodeURIComponent(searchQuery.trim())}`);
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data.results || []);
      }
    } catch (err) {
      console.error("Semantic search error:", err);
    } finally {
      setIsSearching(false);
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
          <Database size={18} color="var(--accent-purple)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>EXTENDED MEMORY ENGINE</span>
        </div>
        <span className="mono-badge" style={{ color: 'var(--accent-purple)', borderColor: 'rgba(157, 78, 221, 0.3)' }}>
          VECTOR RAG
        </span>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '14px' }}>
        <button
          onClick={() => setActiveTab('search')}
          className="hud-btn"
          style={{
            flex: 1,
            justify: 'center',
            fontSize: '0.8rem',
            padding: '6px 10px',
            borderColor: activeTab === 'search' ? 'var(--accent-cyan)' : 'rgba(255, 255, 255, 0.1)',
            background: activeTab === 'search' ? 'rgba(0, 240, 255, 0.15)' : 'transparent'
          }}
        >
          <Search size={14} /> VECTOR SEARCH
        </button>

        <button
          onClick={() => setActiveTab('facts')}
          className="hud-btn"
          style={{
            flex: 1,
            justify: 'center',
            fontSize: '0.8rem',
            padding: '6px 10px',
            borderColor: activeTab === 'facts' ? 'var(--accent-purple)' : 'rgba(255, 255, 255, 0.1)',
            background: activeTab === 'facts' ? 'rgba(157, 78, 221, 0.15)' : 'transparent'
          }}
        >
          <Bookmark size={14} /> FACTS ({facts.length})
        </button>
      </div>

      {/* Tab 1: Semantic Vector Search */}
      {activeTab === 'search' && (
        <div>
          <form onSubmit={handleSearch} style={{ display: 'flex', gap: '8px', marginBottom: '14px' }}>
            <input 
              type="text"
              placeholder="Search context e.g., project setup..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="hud-input"
              style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem' }}
            />
            <button type="submit" className="hud-btn" style={{ padding: '8px 14px' }} disabled={isSearching}>
              <Search size={14} />
            </button>
          </form>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '180px', overflowY: 'auto' }}>
            {searchResults.length === 0 ? (
              <div style={{ fontSize: '0.82rem', color: 'var(--text-dim)', textAlign: 'center', padding: '12px' }}>
                {isSearching ? "Computing vector similarity..." : "Enter a search query to test semantic memory retrieval."}
              </div>
            ) : (
              searchResults.map((item, idx) => (
                <div 
                  key={idx}
                  style={{
                    background: 'rgba(13, 19, 34, 0.6)',
                    border: '1px solid rgba(0, 240, 255, 0.2)',
                    borderRadius: '8px',
                    padding: '10px 12px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <span style={{ fontWeight: 'bold', fontSize: '0.85rem', color: 'var(--accent-cyan)' }}>
                      {item.title}
                    </span>
                    <span className="mono-badge" style={{ color: 'var(--accent-emerald)', borderColor: 'rgba(16, 185, 129, 0.3)' }}>
                      {item.match_percent}% Match
                    </span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    {item.content}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Stored Key-Value Facts */}
      {activeTab === 'facts' && (
        <div>
          <form onSubmit={handleAddFact} style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '14px' }}>
            <div style={{ display: 'flex', gap: '8px' }}>
              <input 
                type="text" 
                placeholder="Key (e.g., favorite_editor)"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                className="hud-input"
                style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem' }}
              />
              <input 
                type="text" 
                placeholder="Value (e.g., VS Code)"
                value={value}
                onChange={(e) => setValue(e.target.value)}
                className="hud-input"
                style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem' }}
              />
            </div>
            <button type="submit" className="hud-btn" style={{ justifyContent: 'center', padding: '6px 12px', fontSize: '0.85rem' }}>
              <Plus size={14} /> SAVE FACT
            </button>
          </form>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '180px', overflowY: 'auto' }}>
            {facts.length === 0 ? (
              <div style={{ fontSize: '0.85rem', color: 'var(--text-dim)', textAlign: 'center', padding: '12px' }}>
                No facts recorded yet. Save your preferences or ask Nova to remember facts.
              </div>
            ) : (
              facts.map((fact, idx) => (
                <div 
                  key={idx}
                  style={{
                    background: 'rgba(13, 19, 34, 0.5)',
                    border: '1px solid rgba(157, 78, 221, 0.2)',
                    borderRadius: '8px',
                    padding: '8px 12px',
                    display: 'flex',
                    alignItems: 'center',
                    justifySpace: 'between',
                    fontSize: '0.85rem'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Bookmark size={14} color="var(--accent-purple)" />
                    <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>{fact.key}</span>
                  </div>
                  <span style={{ color: 'var(--text-main)', fontWeight: '500' }}>{fact.value}</span>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}

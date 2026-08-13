import React, { useEffect, useState } from 'react';
import { BookOpen, FileText, Search, Database, RefreshCw } from 'lucide-react';

export default function KnowledgePanel() {
  const [path, setPath] = useState('');
  const [query, setQuery] = useState('');
  const [documents, setDocuments] = useState([]);
  const [results, setResults] = useState([]);
  const [notice, setNotice] = useState('');
  const [isIndexing, setIsIndexing] = useState(false);
  const [isSearching, setIsSearching] = useState(false);

  const loadDocuments = async () => {
    try {
      const response = await fetch('/api/knowledge');
      if (response.ok) setDocuments((await response.json()).documents || []);
    } catch (_) {
      setNotice('Nova backend is not reachable.');
    }
  };

  useEffect(() => { loadDocuments(); }, []);

  const indexDocument = async (event) => {
    event.preventDefault();
    if (!path.trim()) return;
    setIsIndexing(true);
    setNotice('');
    try {
      const response = await fetch('/api/knowledge/index', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: path.trim() })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Indexing failed.');
      setNotice(`✓ ${data.message} (${data.chunks_indexed} sections)`);
      setPath('');
      loadDocuments();
    } catch (error) {
      setNotice(`✕ ${error.message}`);
    } finally {
      setIsIndexing(false);
    }
  };

  const search = async (event) => {
    event.preventDefault();
    if (!query.trim()) return;
    setIsSearching(true);
    try {
      const response = await fetch(`/api/knowledge/search?query=${encodeURIComponent(query.trim())}`);
      if (!response.ok) throw new Error('Search failed.');
      setResults((await response.json()).results || []);
    } catch (error) {
      setNotice(`✕ ${error.message}`);
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="hud-panel" style={{ padding: '20px', marginBottom: '20px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px', paddingBottom: '10px', borderBottom: '1px solid rgba(0, 240, 255, 0.1)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <BookOpen size={18} color="var(--accent-emerald)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>PERSONAL KNOWLEDGE</span>
        </div>
        <span className="mono-badge" style={{ color: 'var(--accent-emerald)', borderColor: 'rgba(16, 185, 129, 0.3)' }}>LOCAL RAG</span>
      </div>

      <form onSubmit={indexDocument} style={{ display: 'flex', gap: '8px', marginBottom: '10px' }}>
        <input className="hud-input" value={path} onChange={(event) => setPath(event.target.value)}
          placeholder="Path to a PDF, Markdown, or text file" style={{ padding: '8px 10px', fontSize: '0.8rem' }} />
        <button className="hud-btn" type="submit" disabled={isIndexing} title="Index document" style={{ padding: '8px 12px' }}>
          <Database size={14} />
        </button>
      </form>
      <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)', marginBottom: '12px' }}>Files stay on this Mac. Re-index a file after changing it.</div>

      <form onSubmit={search} style={{ display: 'flex', gap: '8px', marginBottom: '10px' }}>
        <input className="hud-input" value={query} onChange={(event) => setQuery(event.target.value)}
          placeholder="Ask your indexed notes..." style={{ padding: '8px 10px', fontSize: '0.8rem' }} />
        <button className="hud-btn" type="submit" disabled={isSearching} title="Search knowledge" style={{ padding: '8px 12px' }}>
          <Search size={14} />
        </button>
      </form>

      {notice && <div style={{ fontSize: '0.76rem', color: notice.startsWith('✓') ? 'var(--accent-emerald)' : 'var(--accent-rose)', marginBottom: '10px' }}>{notice}</div>}

      {results.length > 0 && <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '220px', overflowY: 'auto', marginBottom: '10px' }}>
        {results.map((result, index) => <div key={`${result.source_path}-${result.chunk_index}-${index}`} style={{ background: 'rgba(13, 19, 34, 0.6)', border: '1px solid rgba(16, 185, 129, 0.2)', borderRadius: '8px', padding: '9px 10px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', fontSize: '0.78rem', color: 'var(--accent-emerald)', fontWeight: '600' }}>
            <span>{result.filename}{result.page_number ? ` · p.${result.page_number}` : ''}</span><span>{result.match_percent}%</span>
          </div>
          <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: '4px', lineHeight: '1.4' }}>{result.content}</div>
        </div>)}
      </div>}

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: 'var(--text-dim)', fontSize: '0.75rem' }}>
        <span><FileText size={12} style={{ verticalAlign: 'middle', marginRight: '5px' }} />{documents.length} indexed document{documents.length === 1 ? '' : 's'}</span>
        <button onClick={loadDocuments} className="hud-btn" title="Refresh indexed documents" style={{ padding: '4px 7px', background: 'transparent' }}><RefreshCw size={12} /></button>
      </div>
    </div>
  );
}

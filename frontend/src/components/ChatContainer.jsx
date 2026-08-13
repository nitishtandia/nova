import React, { useState } from 'react';
import { Send, Terminal, Sparkles, Mic } from 'lucide-react';

export default function ChatContainer({ messages, onSendMessage, isStreaming, onMicClick, isListening }) {
  const [input, setInput] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    onSendMessage(input);
    setInput('');
  };

  return (
    <div className="hud-panel chat-panel" style={{
      display: 'flex',
      flexDirection: 'column',
      height: '620px',
      padding: '20px'
    }}>
      {/* Header / Title */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifySpace: 'space-between',
        paddingBottom: '14px',
        marginBottom: '14px',
        borderBottom: '1px solid rgba(0, 240, 255, 0.1)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Sparkles size={18} color="var(--accent-cyan)" />
          <span style={{ fontWeight: '600', letterSpacing: '0.5px' }}>CONVERSATION INTERFACE</span>
        </div>
        <span className="mono-badge">NEURAL FEED</span>
      </div>

      {/* Messages Timeline */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        paddingRight: '8px',
        display: 'flex',
        flexDirection: 'column',
        gap: '16px'
      }}>
        {messages.length === 0 ? (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            height: '100%',
            color: 'var(--text-muted)',
            textAlign: 'center',
            gap: '12px'
          }}>
            <Terminal size={40} color="rgba(0, 240, 255, 0.3)" />
            <p style={{ maxWidth: '400px', fontSize: '0.95rem' }}>
              Nova OS initialized. Try asking: <br />
              <i style={{ color: 'var(--accent-cyan)' }}>"Check system status"</i>, <i style={{ color: 'var(--accent-cyan)' }}>"Take a screenshot"</i>, or <i style={{ color: 'var(--accent-cyan)' }}>"What is the weather in Tokyo?"</i>
            </p>
          </div>
        ) : (
          messages.map((msg, idx) => {
            const isUser = msg.role === 'user';
            return (
              <div 
                key={idx}
                style={{
                  alignSelf: isUser ? 'flex-end' : 'flex-start',
                  maxWidth: '82%',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px'
                }}
              >
                <div style={{
                  fontFamily: 'var(--font-mono)',
                  fontSize: '0.75rem',
                  color: isUser ? 'var(--accent-cyan)' : 'var(--accent-purple)',
                  alignSelf: isUser ? 'flex-end' : 'flex-start'
                }}>
                  {isUser ? 'YOU' : 'NOVA'}
                </div>

                <div style={{
                  background: isUser 
                    ? 'linear-gradient(135deg, rgba(0, 240, 255, 0.15) 0%, rgba(13, 19, 34, 0.9) 100%)'
                    : 'linear-gradient(135deg, rgba(15, 23, 42, 0.95) 0%, rgba(13, 19, 34, 0.9) 100%)',
                  border: isUser ? '1px solid rgba(0, 240, 255, 0.3)' : '1px solid rgba(157, 78, 221, 0.25)',
                  padding: '12px 16px',
                  borderRadius: isUser ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                  lineHeight: '1.6',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  fontSize: '0.95rem'
                }}>
                  {msg.toolResult && (
                    <div style={{
                      marginBottom: '10px',
                      padding: '8px 12px',
                      background: 'rgba(0, 240, 255, 0.08)',
                      borderLeft: '3px solid var(--accent-cyan)',
                      borderRadius: '4px',
                      fontFamily: 'var(--font-mono)',
                      fontSize: '0.8rem'
                    }}>
                      <div style={{ color: 'var(--accent-cyan)', fontWeight: 'bold', marginBottom: '4px' }}>
                        ⚡ SKILL EXECUTION: {msg.toolResult.tool_name}
                      </div>
                      <pre style={{ margin: 0, whiteSpace: 'pre-wrap', color: 'var(--text-muted)' }}>
                        {JSON.stringify(msg.toolResult.result, null, 2)}
                      </pre>
                    </div>
                  )}
                  {msg.content}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Input Box */}
      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '10px', marginTop: '16px' }}>
        <input 
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={isStreaming ? "Nova is thinking..." : "Type command or click mic to speak..."}
          disabled={isStreaming}
          className="hud-input"
        />

        {/* Push-to-Talk Mic Button */}
        <button
          type="button"
          onClick={onMicClick}
          className="hud-btn"
          style={{
            borderColor: isListening ? 'var(--accent-emerald)' : 'rgba(0, 240, 255, 0.3)',
            background: isListening ? 'rgba(16, 185, 129, 0.25)' : 'rgba(0, 240, 255, 0.1)'
          }}
          title="Push to speak to Nova"
        >
          <Mic size={18} color={isListening ? 'var(--accent-emerald)' : 'var(--accent-cyan)'} />
        </button>

        <button 
          type="submit" 
          disabled={isStreaming || !input.trim()}
          className="hud-btn"
          style={{ opacity: isStreaming || !input.trim() ? 0.5 : 1 }}
        >
          <Send size={18} />
          <span>SEND</span>
        </button>
      </form>
    </div>
  );
}

import React, { useState, useRef } from 'react';
import { API } from '../utils';

// Chat — the /chat tool-calling agent in the browser. Shows the answer,
// the evidence hotels it is grounded in, the real tool trace, the
// backend that answered, and the response time.
const SUGGESTED = [
  'Hotels in Lahore under 30000',
  '5 star hotel in Karachi',
  'Best hotels in Bahawalpur',
  'Hotels with good food in Islamabad',
];

export default function ChatPanel() {
  const [backend, setBackend] = useState('rule');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [openTrace, setOpenTrace] = useState(null);
  const listRef = useRef(null);

  const send = async (text) => {
    const msg = (text ?? input).trim();
    if (!msg || loading) return;
    setInput('');
    setMessages(m => [...m, { role: 'user', text: msg }]);
    setLoading(true);
    const t0 = performance.now();
    try {
      const r = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: msg, backend,
          ollama_model: 'llama3.1',
        }),
      });
      const ms = Math.round(performance.now() - t0);
      if (!r.ok) {
        let detail = '';
        try { const j = await r.json(); detail = typeof j.detail === 'string' ? j.detail : ''; } catch { /* ignore */ }
        throw new Error(`server returned HTTP ${r.status}${detail ? ': ' + detail : ''}`);
      }
      const d = await r.json();
      setMessages(m => [...m, {
        role: 'assistant', text: d.answer || '(no answer)',
        evidence: d.evidence || [], trace: d.trace || [],
        backendName: d.backend || backend, ms,
      }]);
    } catch (e) {
      const ms = Math.round(performance.now() - t0);
      setMessages(m => [...m, {
        role: 'assistant', text: '', error: e.message || 'request failed', ms,
      }]);
    }
    setLoading(false);
    setTimeout(() => listRef.current && (listRef.current.scrollTop = listRef.current.scrollHeight), 50);
  };

  return (
    <div className="wrap lab-wrap">
      <h2 className="lab-title">💬 Chat — ask the hotel assistant</h2>
      <p className="lab-intro">
        The agent answers only from the hotel data, using tools
        (recommend, search, aspects, details). The backend label under
        each answer says exactly what answered you.
      </p>

      <div className="chat-backend-row">
        <label>
          Backend:&nbsp;
          <select value={backend} onChange={e => setBackend(e.target.value)}>
            <option value="rule">Rule-based (deterministic, not an LLM)</option>
            <option value="ollama">Ollama LLM (needs Ollama running locally)</option>
          </select>
        </label>
        {backend === 'ollama' && (
          <span className="lab-note">Ollama model: llama3.1 — start it with <code>ollama serve</code> on the machine running the backend.</span>
        )}
      </div>

      <div className="chat-box" ref={listRef}>
        {messages.length === 0 && (
          <div className="empty"><div className="big">💬</div><p>Ask about hotels — city, budget, or what matters to you.</p></div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`chat-msg ${m.role}`}>
            {m.role === 'user' ? (
              <div className="chat-bubble user">{m.text}</div>
            ) : (
              <div className="chat-bubble assistant">
                {m.error ? (
                  <><b>⚠️ {m.error}</b></>
                ) : (
                  <>
                    <div className="chat-answer">{m.text}</div>
                    {m.evidence && m.evidence.length > 0 && (
                      <div className="chat-evidence">
                        Evidence:&nbsp;
                        {m.evidence.map(e => (
                          <span key={e.hotel_id} className="ev-chip">
                            {e.hotel_name} ({e.city})
                          </span>
                        ))}
                      </div>
                    )}
                    {m.trace && m.trace.length > 0 && (
                      <div className="chat-trace">
                        <button
                          type="button"
                          className="why-toggle"
                          onClick={() => setOpenTrace(openTrace === i ? null : i)}
                        >
                          {openTrace === i ? '▾ Hide tool trace' : `▸ Tool trace (${m.trace.length} calls)`}
                        </button>
                        {openTrace === i && (
                          <div className="trace-list">
                            {m.trace.map((t, j) => (
                              <div key={j} className="trace-row">
                                <b>{t.tool}</b>
                                <code>{JSON.stringify(t.args || {})}</code>
                                {t.result_count !== undefined && <span>→ {t.result_count} result(s)</span>}
                                {t.error && <span className="trace-err">{t.error}</span>}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </>
                )}
                <div className="chat-meta">
                  {m.backendName && <>answered by: {m.backendName} · </>}
                  {m.ms !== undefined && <>{m.ms} ms</>}
                </div>
              </div>
            )}
          </div>
        ))}
        {loading && <div className="chat-msg assistant"><div className="chat-bubble assistant">Thinking…</div></div>}
      </div>

      <div className="sugg-row">
        {SUGGESTED.map(q => (
          <button key={q} type="button" className="sugg-chip" onClick={() => send(q)}>{q}</button>
        ))}
      </div>

      <div className="search-row chat-input-row">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter') send(); }}
          placeholder="Ask, e.g. hotels in Lahore under 30000"
        />
        <button className="btn" onClick={() => send()} disabled={loading || !input.trim()}>
          {loading ? '…' : 'Send'}
        </button>
      </div>
    </div>
  );
}

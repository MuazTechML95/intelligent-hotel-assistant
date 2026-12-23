import React, { useState, useRef } from 'react';
import { API, fmtPKR, stars, imageFor } from '../utils';

// Chat — the /chat tool-calling agent in the browser. Simple clean
// light design: white surface, blue accent, user bubbles right,
// assistant left, hotel results as neat cards. Shows the answer, the
// evidence hotels it is grounded in, the real tool trace, the backend
// that answered, and the response time.
const SUGGESTED = [
  'Hotels in Lahore under 30000',
  '5 star hotel in Karachi',
  'Best hotels in Bahawalpur',
  'Hotels with good food in Islamabad',
];

function HotelResultCard({ hotel }) {
  const price = fmtPKR(hotel.price_pkr_snapshot);
  const rating = Number(hotel.overall_rating);
  const aspects = hotel.aspects
    ? Object.entries(hotel.aspects)
        .filter(([, v]) => Number.isFinite(Number(v)))
        .sort((a, b) => Number(b[1]) - Number(a[1]))
        .slice(0, 2)
    : [];
  return (
    <div className="chat-hotel-card">
      <div className="chat-hotel-img">
        <img src={imageFor(hotel)} alt="" loading="lazy"
             onError={e => { e.currentTarget.style.display = 'none'; }} />
      </div>
      <div className="chat-hotel-body">
        <div className="chat-hotel-name">{hotel.hotel_name}</div>
        <div className="chat-hotel-city">📍 {hotel.city}</div>
        {rating > 0 && (
          <div className="chat-hotel-stars">
            <span className="chat-stars">{stars(rating)}</span>
            <span className="chat-rating-num">{rating.toFixed(1)}</span>
          </div>
        )}
        <div className="chat-hotel-price">
          {price
            ? <><b>{price}</b> <span>/ night</span></>
            : <span className="chat-price-unknown">Price unknown</span>}
        </div>
        {aspects.map(([name, score]) => (
          <div key={name} className="chat-aspect">
            <div className="chat-aspect-row">
              <span className="chat-aspect-name">{name}</span>
              <span className="chat-aspect-num">
                {(Number(score) / 10).toFixed(1)}
              </span>
            </div>
            <div className="chat-aspect-bar">
              <div className="chat-aspect-fill"
                   style={{ width: `${Math.min(100, Math.max(0, Number(score)))}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function ChatPanel() {
  const [backend, setBackend] = useState('rule');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [openTrace, setOpenTrace] = useState(null);
  const listRef = useRef(null);

  const scrollDown = () => setTimeout(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, 50);

  const fetchCards = async (evidence) => {
    // Evidence carries id/name/city; card details (rating, price,
    // aspects) come from the existing /hotels/{id} endpoint.
    const cards = await Promise.all((evidence || []).slice(0, 5).map(
      async (e) => {
        try {
          const r = await fetch(`${API}/hotels/${e.hotel_id}`);
          if (!r.ok) return null;
          return await r.json();
        } catch {
          return null;
        }
      }));
    return cards.filter(Boolean);
  };

  const send = async (text) => {
    const msg = (text ?? input).trim();
    if (!msg || loading) return;
    setInput('');
    setMessages(m => [...m, { role: 'user', text: msg }]);
    setLoading(true);
    scrollDown();
    const t0 = performance.now();
    const askOnce = async () => {
      const r = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: msg, backend,
          ollama_model: 'llama3.1',
        }),
      });
      if (!r.ok) throw new Error('unavailable');
      return r.json();
    };
    try {
      let d;
      try {
        d = await askOnce();
      } catch {
        // One retry: a cold serverless instance can fail the first
        // request transiently (live 2026-12-23); the retry lands on a
        // warm instance and answers.
        await new Promise(res => setTimeout(res, 800));
        d = await askOnce();
      }
      const ms = Math.round(performance.now() - t0);
      const cards = await fetchCards(d.evidence || []);
      setMessages(m => [...m, {
        role: 'assistant', text: d.answer || '(no answer)',
        evidence: d.evidence || [], trace: d.trace || [],
        cards, backendName: d.backend || backend, ms,
      }]);
    } catch {
      const ms = Math.round(performance.now() - t0);
      setMessages(m => [...m, {
        role: 'assistant', text: '', ms,
        error: 'Sorry, the assistant could not answer just now. ' +
               'Please try again in a moment.',
      }]);
    }
    setLoading(false);
    scrollDown();
  };

  const answerText = (m) => {
    // When hotel cards are shown, the bullet list in the answer text
    // would duplicate them — keep only the intro line.
    if (m.cards && m.cards.length > 0) {
      return (m.text || '').split('\n')[0];
    }
    return m.text;
  };

  return (
    <div className="wrap lab-wrap">
      <div className="chat-shell">
        <div className="chat-head">
          <div>
            <h2 className="chat-title">Intelligent Hotel Assistant</h2>
            <p className="chat-subtitle">
              Ask about hotels — city, budget, or what matters to you.
              Answers come only from the hotel data.
            </p>
          </div>
          <label className="chat-backend">
            Backend
            <select value={backend}
                    onChange={e => setBackend(e.target.value)}>
              <option value="rule">Rule-based (not an LLM)</option>
              <option value="ollama">Ollama LLM (local)</option>
            </select>
          </label>
        </div>
        {backend === 'ollama' && (
          <p className="chat-note">
            Ollama model: llama3.1 — start it with <code>ollama serve</code>{' '}
            on the machine running the backend.
          </p>
        )}

        <div className="chat-box" ref={listRef}>
          {messages.length === 0 && (
            <div className="chat-empty">
              <div className="chat-empty-icon">💬</div>
              <p>Ask about hotels — city, budget, or what matters to you.</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`chat-msg ${m.role}`}>
              {m.role === 'user' ? (
                <div className="chat-bubble user">{m.text}</div>
              ) : (
                <>
                  <div className="chat-avatar" aria-hidden="true">🏨</div>
                  <div className="chat-bubble assistant">
                    {m.error ? (
                      <div className="chat-error">⚠️ {m.error}</div>
                    ) : (
                      <>
                        <div className="chat-answer">{answerText(m)}</div>
                        {m.cards && m.cards.length > 0 && (
                          <div className="chat-cards">
                            {m.cards.map(h => (
                              <HotelResultCard key={h.hotel_id}
                                               hotel={h} />
                            ))}
                          </div>
                        )}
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
                              onClick={() => setOpenTrace(
                                openTrace === i ? null : i)}
                            >
                              {openTrace === i
                                ? '▾ Hide tool trace'
                                : `▸ Tool trace (${m.trace.length} calls)`}
                            </button>
                            {openTrace === i && (
                              <div className="trace-list">
                                {m.trace.map((t, j) => (
                                  <div key={j} className="trace-row">
                                    <b>{t.tool}</b>
                                    <code>{JSON.stringify(t.args || {})}</code>
                                    {t.result_count !== undefined && (
                                      <span>→ {t.result_count} result(s)</span>
                                    )}
                                    {t.error && (
                                      <span className="trace-err">{t.error}</span>
                                    )}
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
                </>
              )}
            </div>
          ))}
          {loading && (
            <div className="chat-msg assistant">
              <div className="chat-avatar" aria-hidden="true">🏨</div>
              <div className="chat-bubble assistant chat-typing">
                Thinking<span className="chat-dots">…</span>
              </div>
            </div>
          )}
        </div>

        <div className="sugg-row">
          {SUGGESTED.map(q => (
            <button key={q} type="button" className="sugg-chip"
                    onClick={() => send(q)}>{q}</button>
          ))}
        </div>

        <div className="chat-input-row">
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') send(); }}
            placeholder="Ask, e.g. hotels in Lahore under 30000"
          />
          <button className="chat-send" onClick={() => send()}
                  disabled={loading || !input.trim()}
                  aria-label="Send">
            {loading ? '…' : '➤'}
          </button>
        </div>
      </div>
    </div>
  );
}

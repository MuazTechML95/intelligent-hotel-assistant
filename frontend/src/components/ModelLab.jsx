import React from 'react';
import { useState } from 'react';
import { API } from '../utils';

// Model Lab — test the chat agent (rule-based or a local LLM via Ollama)
// and see the formal evaluation scores of the recommender.
// Scores below are the verified results of evaluation/run_evaluation.py
// (12 test queries, proxy relevance labels — see
// evaluation/EVALUATION_RESULTS.md in the project for the full method).
const METRICS = [
  { name: 'P@5', value: '0.617',
    mean: 'Of the first 5 recommended hotels, how many were actually relevant.' },
  { name: 'P@10', value: '0.425',
    mean: 'Same check for the first 10. Kept low by data coverage — Karachi (555 hotels) and Peshawar have no rated hotels at all, so no result there can be labelled relevant.' },
  { name: 'NDCG@10', value: '0.758', badge: 'SDD target 0.65 ✓',
    mean: 'Are the relevant hotels also in the right ORDER (best first)? 1.000 is a perfect ranking — five of the twelve queries scored exactly that.' },
  { name: 'MRR', value: '0.778',
    mean: 'How soon the first relevant hotel appears. 1.000 would mean it is always at rank 1.' },
];

const VARIANTS = [
  { name: 'Hybrid blend (the live system)', p5: '0.617', p10: '0.425', ndcg: '0.758', mrr: '0.778' },
  { name: 'DeBERTa-v3 only', p5: '0.617', p10: '0.425', ndcg: '0.740', mrr: '0.792' },
  { name: 'Lexicon baseline', p5: '0.600', p10: '0.417', ndcg: '0.749', mrr: '0.792' },
];

const EXAMPLES = [
  'clean hotels in Lahore under 50000 rupees',
  'hotel with good food in Karachi',
  'best hotels in Murree',
];

const STEPS = [
  { icon: '💬', title: '1 · Question', text: 'You ask in plain words — no filters to fill.' },
  { icon: '🧠', title: '2 · Model decides', text: 'The model reads the question and picks a tool itself (tool calling).' },
  { icon: '🗄️', title: '3 · Real data only', text: 'The tool runs on the real dataset — 1,483 Pakistani hotels. Nothing is invented.' },
  { icon: '✅', title: '4 · Grounded answer', text: 'The reply is built only from the tool\u2019s output — real names, prices and scores.' },
];

export default function ModelLab() {
  const [backend, setBackend] = useState('ollama');
  const [model, setModel] = useState('qwen2.5:1.5b');
  const [message, setMessage] = useState(EXAMPLES[0]);
  const [asking, setAsking] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const ask = async () => {
    if (!message.trim() || asking) return;
    setAsking(true); setError(''); setResult(null);
    try {
      const r = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message,
          backend,
          ollama_model: backend === 'ollama' ? model : undefined,
        }),
      });
      if (!r.ok) {
        let detail = '';
        try { const j = await r.json(); detail = typeof j.detail === 'string' ? j.detail : ''; } catch { /* non-JSON */ }
        throw new Error(detail || `server returned HTTP ${r.status}`);
      }
      setResult(await r.json());
    } catch (e) {
      setError(e.message || 'connection failed');
    }
    setAsking(false);
  };

  return (
    <div className="lab">
      <div className="lab-card">
        <h2 className="lab-title">🔬 How the model works</h2>
        <div className="lab-steps">
          {STEPS.map(s => (
            <div className="lab-step" key={s.title}>
              <div className="lab-step-icon">{s.icon}</div>
              <b>{s.title}</b>
              <p>{s.text}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="lab-card">
        <h2 className="lab-title">🤖 Test the model — ask a question</h2>
        <div className="filters" style={{ marginBottom: 10 }}>
          <span className="filter-label">Backend</span>
          <div className="source-pills">
            <button className={'pill' + (backend === 'ollama' ? ' active' : '')}
              onClick={() => setBackend('ollama')}>🦙 Ollama (local LLM)</button>
            <button className={'pill' + (backend === 'rule' ? ' active' : '')}
              onClick={() => setBackend('rule')}>⚡ Rule-based (instant)</button>
          </div>
          {backend === 'ollama' && (
            <>
              <span className="filter-label">Model</span>
              <input type="text" value={model} onChange={e => setModel(e.target.value)}
                style={{ width: 170 }} title="The model you pulled with ollama pull" />
            </>
          )}
        </div>

        <div className="search-row">
          <input type="text" value={message} onChange={e => setMessage(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && ask()}
            placeholder="Ask about hotels in plain words…" />
          <button className="btn" onClick={ask} disabled={asking}>
            {asking ? 'Thinking…' : 'Ask'}
          </button>
        </div>
        <div className="lab-examples">
          {EXAMPLES.map(x => (
            <button key={x} className="pill" onClick={() => setMessage(x)}>{x}</button>
          ))}
        </div>

        {backend === 'ollama' && (
          <p className="lab-hint">Ollama must be running with this model pulled
            (<code>ollama pull {model || 'llama3.1'}</code>). The first answer can take
            1–3 minutes while the model loads — that is normal.</p>
        )}
        {asking && <p className="lab-hint">⏳ The model is thinking and calling its tools…</p>}

        {error && (
          <div className="notice" style={{ marginTop: 12 }}>⚠️ {error}</div>
        )}

        {result && (
          <div className="lab-result">
            <div className="lab-answer">{result.answer}</div>
            <div className="lab-meta">
              <span className="mini-badge">Backend: {result.backend}</span>
            </div>
            {Array.isArray(result.evidence) && result.evidence.length > 0 && (
              <div className="lab-evidence">
                <div className="lab-evidence-title">📚 Based on (dataset evidence)</div>
                {result.evidence.map(e => (
                  <div key={e.hotel_id} className="lab-evidence-row">
                    <span>{e.hotel_name || e.hotel_id} — {e.city}</span>
                    {e.distance !== undefined && (
                      <span className="mini-badge">RAG distance {e.distance}</span>
                    )}
                  </div>
                ))}
              </div>
            )}
            {Array.isArray(result.trace) && result.trace.length > 0 && (
              <>
                <b className="lab-trace-title">Steps the model took (tool calling):</b>
                <ol className="lab-trace">
                  {result.trace.map((t, i) => (
                    <li key={i}>
                      <code>{t.tool}</code>
                      {t.args && <> — {Object.entries(t.args)
                        .map(([k, v]) => `${k}: ${v}`).join(', ')}</>}
                      {typeof t.result_count === 'number' && <> → {t.result_count} results</>}
                    </li>
                  ))}
                </ol>
              </>
            )}
          </div>
        )}
      </div>

      <div className="lab-card">
        <h2 className="lab-title">📊 Evaluation scores — how good is the ranking?</h2>
        <p className="lab-sub">Measured on 12 test queries against the real dataset
          (formal evaluation, November 2026). Full method and per-query table:
          <code> evaluation/EVALUATION_RESULTS.md</code> in the project.</p>
        <div className="lab-metrics">
          {METRICS.map(m => (
            <div className="lab-metric" key={m.name}>
              <div className="lab-metric-value">{m.value}</div>
              <div className="lab-metric-name">{m.name}
                {m.badge && <span className="lab-badge">{m.badge}</span>}</div>
              <p>{m.mean}</p>
            </div>
          ))}
        </div>
        <table className="lab-table">
          <thead>
            <tr><th>Model variant</th><th>P@5</th><th>P@10</th><th>NDCG@10</th><th>MRR</th></tr>
          </thead>
          <tbody>
            {VARIANTS.map(v => (
              <tr key={v.name}><td>{v.name}</td><td>{v.p5}</td><td>{v.p10}</td><td>{v.ndcg}</td><td>{v.mrr}</td></tr>
            ))}
          </tbody>
        </table>
        <p className="lab-hint">The three variants score almost the same — with aspect
          profiles for only 29 hotels, the variant choice rarely changes a top-10.
          The trained BERT feature on the global dataset is a small, safe refinement:
          it changes at most 1 of 10 top results per country and never lowers precision.</p>
      </div>
    </div>
  );
}

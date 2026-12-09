import React, { useState, useEffect } from 'react';
import { API } from '../utils';

// Model Lab — evaluation dashboard. Every number comes from
// GET /evaluation (read live from evaluation/results/*.csv); nothing
// is hardcoded. A missing file shows as "not available", never a
// made-up number.
function Section({ title, evaluated, note, children }) {
  return (
    <section className="lab-section">
      <h3>{title}</h3>
      {evaluated && <div className="lab-eval-date">Evaluated: {evaluated}</div>}
      {children}
      {note && <p className="lab-note">{note}</p>}
    </section>
  );
}

function Unavailable({ text }) {
  return <p className="lab-unavailable">{text || 'Evaluation not available.'}</p>;
}

function MetricCard({ label, value, sub }) {
  return (
    <div className="metric-card">
      <div className="metric-value">{value}</div>
      <div className="metric-label">{label}</div>
      {sub && <div className="metric-sub">{sub}</div>}
    </div>
  );
}

function Table({ head, rows }) {
  return (
    <div className="lab-table-wrap">
      <table className="lab-table">
        <thead><tr>{head.map(h => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const fmt = v => (v === null || v === undefined || v === '' ? '—' : String(v));

export default function ModelLab() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [absaText, setAbsaText] = useState('The room was clean and spacious, and the staff were very friendly.');
  const [absaOut, setAbsaOut] = useState(null);
  const [absaLoading, setAbsaLoading] = useState(false);
  const [absaError, setAbsaError] = useState('');

  useEffect(() => {
    fetch(`${API}/evaluation`)
      .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setData)
      .catch(e => setError(e.message || 'could not load evaluation'));
  }, []);

  const runAbsa = async () => {
    if (!absaText.trim()) return;
    setAbsaLoading(true);
    setAbsaError('');
    setAbsaOut(null);
    try {
      const r = await fetch(`${API}/absa`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ review_text: absaText }),
      });
      if (!r.ok) throw new Error(`server returned HTTP ${r.status}`);
      setAbsaOut(await r.json());
    } catch (e) {
      setAbsaError(e.message || 'request failed');
    }
    setAbsaLoading(false);
  };

  if (error) {
    return (
      <div className="wrap lab-wrap">
        <div className="offline"><b>⚠️ Evaluation not available.</b><br />{error}</div>
      </div>
    );
  }
  if (!data) {
    return <div className="wrap lab-wrap"><div className="skel" /></div>;
  }

  const rec = data.recommender_pakistani || {};
  const blend = (rec.mean_metrics_by_variant || {}).blend || {};
  const variants = rec.mean_metrics_by_variant || {};
  const rag = data.rag || {};
  const agent = data.agent || {};
  const lat = data.latency || {};
  const cf = data.collaborative_filtering || {};
  const absaLex = data.absa_lexicon || {};
  const absaHy = data.absa_hybrid || {};
  const sent = data.sentiment || {};
  const abl = data.recommender_global_bert_ablation || {};

  return (
    <div className="wrap lab-wrap">
      <h2 className="lab-title">🔬 Model Lab — evaluation, measured not claimed</h2>
      <p className="lab-intro">
        Every number below was read live from the evaluation results
        (evaluation/results/*.csv). Dates show when each evaluation ran.
      </p>

      <Section title="Recommender — Pakistani hotels (12 queries)"
        evaluated={rec.evaluated} note={rec.note}>
        {rec.status === 'not available' ? <Unavailable /> : (
          <>
            <div className="metric-grid">
              <MetricCard label="P@5 (blend)" value={fmt(blend['P@5'])} />
              <MetricCard label="P@10 (blend)" value={fmt(blend['P@10'])} sub="target ≥ 0.70" />
              <MetricCard label="NDCG@10 (blend)" value={fmt(blend['NDCG@10'])} sub="target ≥ 0.65" />
              <MetricCard label="MRR (blend)" value={fmt(blend.MRR)} />
            </div>
            <Table
              head={['Variant', 'P@5', 'P@10', 'NDCG@10', 'MRR']}
              rows={Object.entries(variants).map(([v, m]) => [
                v, fmt(m['P@5']), fmt(m['P@10']), fmt(m['NDCG@10']), fmt(m.MRR)])}
            />
          </>
        )}
      </Section>

      <Section title="Recommender — global BERT ablation (Blend A)"
        evaluated={abl.evaluated} note={abl.note}>
        {abl.status === 'not available' ? <Unavailable /> : (
          <Table
            head={['Country', 'Top-10 overlap (BERT on/off)', 'P@10 BERT on', 'P@10 BERT off']}
            rows={(abl.per_country || []).map(r => [
              r.country, fmt(r.top10_overlap), fmt(r.P10_BERT_on), fmt(r.P10_BERT_off)])}
          />
        )}
      </Section>

      <Section title="RAG retrieval (30 questions)"
        evaluated={rag.evaluated}>
        {rag.status === 'not available' ? <Unavailable /> : (
          <div className="metric-grid">
            <MetricCard label="Hit@5" value={fmt(rag.hit_at_5)} />
            <MetricCard label="MRR" value={fmt(rag.mrr)} />
            <MetricCard label="Questions" value={fmt(rag.n_questions)} />
          </div>
        )}
      </Section>

      <Section title="Agent — tool calling (30 queries)"
        evaluated={agent.evaluated} note={agent.note}>
        {agent.status === 'not available' ? <Unavailable /> : (
          <div className="metric-grid">
            <MetricCard label="First-tool accuracy" value={fmt(agent.first_tool_accuracy)} />
            <MetricCard label="Parameters correct" value={fmt(agent.params_correct)} />
            <MetricCard label="Aspect-tool accuracy" value={fmt(agent.aspect_tool_accuracy)} />
          </div>
        )}
      </Section>

      <Section title="Latency (p50, ms)" evaluated={lat.evaluated}>
        {lat.status === 'not available' ? <Unavailable /> : (
          <Table
            head={['Endpoint', 'Runs', 'Mean ms', 'p50 ms', 'p95 ms']}
            rows={(lat.endpoints || []).map(r => [
              r.endpoint, fmt(r.runs), fmt(r.mean_ms), fmt(r.p50_ms), fmt(r.p95_ms)])}
          />
        )}
      </Section>

      <Section title="Collaborative filtering — alpha sweep"
        evaluated={cf.evaluated} note={cf.note}>
        {cf.status === 'not available' ? <Unavailable /> : (
          <Table
            head={['Alpha (CBF weight)', 'Method', 'Sessions', 'P@10', 'Recall@10', 'NDCG@10']}
            rows={(cf.by_alpha || []).map(r => [
              fmt(r.alpha), fmt(r.method), fmt(r.sessions), fmt(r['precision@10']),
              fmt(r['recall@10']), fmt(r['ndcg@10'])])}
          />
        )}
      </Section>

      <Section title="ABSA — aspect sentiment (106 hand-labelled pairs)"
        evaluated={absaLex.evaluated} note={absaLex.note}>
        {absaLex.status === 'not available' ? <Unavailable /> : (
          <Table
            head={['Class', 'Precision', 'Recall', 'F1', 'Support']}
            rows={(absaLex.per_class || []).map(r => [
              r.class, fmt(r.precision), fmt(r.recall), fmt(r.f1), fmt(r.support)])}
          />
        )}
        <h4 className="lab-sub">Hybrid blend — independent accuracy</h4>
        {absaHy.status ? (
          <Unavailable text={absaHy.status} />
        ) : (
          <Table
            head={['System', 'Accuracy', 'Positive F1', 'Neutral F1', 'Negative F1']}
            rows={(absaHy.systems || []).map(r => [
              r.system, fmt(r.accuracy), fmt(r.positive_f1), fmt(r.neutral_f1), fmt(r.negative_f1)])}
          />
        )}
        {absaHy.note && <p className="lab-note">{absaHy.note}</p>}
      </Section>

      <Section title="Sentiment — lexicon vs BERT (35 reviews)"
        evaluated={sent.evaluated} note={sent.note}>
        {sent.status === 'not available' ? <Unavailable /> : (
          <Table
            head={['System', 'Class', 'Precision', 'Recall', 'F1', 'Support']}
            rows={(sent.per_system_class || []).map(r => [
              r.system, r.class, fmt(r.precision), fmt(r.recall), fmt(r.f1), fmt(r.support)])}
          />
        )}
      </Section>

      <Section title="Try the ABSA model — paste a review">
        <div className="absa-tester">
          <textarea
            value={absaText}
            onChange={e => setAbsaText(e.target.value)}
            rows={3}
            placeholder="Type a hotel review sentence…"
          />
          <button className="btn" onClick={runAbsa} disabled={absaLoading}>
            {absaLoading ? 'Analysing…' : 'Analyse aspects'}
          </button>
          {absaError && <div className="offline"><b>⚠️ {absaError}</b></div>}
          {absaOut && (
            <div className="absa-out">
              {Object.entries(absaOut).map(([asp, info]) => (
                <div key={asp} className="aspect-row">
                  <span>{asp}</span>
                  <span className="bar"><i style={{ width: info.score + '%' }} /></span>
                  <span className="val">{info.score} · {info.label}</span>
                </div>
              ))}
              <p className="lab-note">Lexicon ABSA (baseline). The hybrid
              blend adds the pre-trained DeBERTa-v3 model — see the accuracy
              table above.</p>
            </div>
          )}
        </div>
      </Section>
    </div>
  );
}

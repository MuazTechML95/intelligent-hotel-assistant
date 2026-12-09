import React from 'react';
import { useState, useCallback } from 'react';
import SearchPanel from './components/SearchPanel';
import HotelCard from './components/HotelCard';
import HotelModal from './components/HotelModal';
import ErrorBoundary from './components/ErrorBoundary';
import ModelLab from './components/ModelLab';
import DatasetDashboard from './components/DatasetDashboard';
import ChatPanel from './components/ChatPanel';
import { API } from './utils';

export default function App() {
  const [query, setQuery] = useState('Hotel in Lahore under 30000');
  const [city, setCity] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [minRating, setMinRating] = useState('');
  const [source, setSource] = useState('blend');
  const [dataset, setDataset] = useState('pakistani'); // pakistani | global
  const [countries, setCountries] = useState([]);
  const [results, setResults] = useState([]);
  const [parsed, setParsed] = useState(null);
  const [notice, setNotice] = useState(null);
  const [loading, setLoading] = useState(false);
  const [backendOk, setBackendOk] = useState(true);
  const [backendError, setBackendError] = useState('');
  const [selectedId, setSelectedId] = useState(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [theme, setTheme] = useState(
    () => localStorage.getItem('iha-theme') || 'dark');
  const [sessionId, setSessionId] = useState(''); // Gap 1: CF hybrid session
  const [view, setView] = useState('search'); // search | lab | dataset | chat

  // dark / light theme (persisted)
  React.useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('iha-theme', theme);
  }, [theme]);

  // load country list once (for global dataset toggle)
  React.useEffect(() => {
    fetch(`${API}/countries`).then(r => r.ok ? r.json() : null)
      .then(d => d && setCountries(d.countries || [])).catch(() => {});
  }, []);

  const switchDataset = (ds) => {
    setDataset(ds);
    setResults([]); setParsed(null); setNotice(null); setHasSearched(false); setCity('');
    setQuery(ds === 'global' ? 'Best hotels' : 'Hotel in Lahore under 30000');
  };

  const search = useCallback(async (qOverride) => {
    // only accept a real string override: a click handler passes the click
    // EVENT here, which used to be sent as the query and crash JSON.stringify
    const q = typeof qOverride === 'string' ? qOverride : query;
    setLoading(true);
    try {
      const r = await fetch(`${API}/recommend`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: q,
          city: city || undefined,
          max_price: dataset === 'global' ? undefined
            : (maxPrice ? Number(maxPrice) : undefined),
          min_rating: minRating ? Number(minRating) : undefined,
          top_n: 9,
          aspect_source: source,
          dataset,
          session_id: sessionId || undefined,
        }),
      });
      if (!r.ok) {
        let detail = '';
        try { const j = await r.json(); detail = typeof j.detail === 'string' ? j.detail : ''; } catch { /* non-JSON body */ }
        throw new Error(`server returned HTTP ${r.status}${detail ? ': ' + detail : ''}`);
      }
      const d = await r.json();
      setParsed(d.parsed);
      setNotice(d.notice || null);
      setResults(d.results || []);
      setBackendOk(true);
    } catch (e) {
      setBackendOk(false);
      setBackendError(e.message || 'connection failed');
      setNotice(null);
      setResults([]);
    }
    setLoading(false);
    setHasSearched(true);
  }, [query, city, maxPrice, minRating, source, dataset, sessionId]);


  const sourceLabel = { blend: 'Hybrid Model', transformer: 'DeBERTa-v3 (single model)', baseline: 'Lexicon' }[source];

  return (
    <>
      <button
        className="theme-toggle"
        onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
        title="Toggle dark / light mode"
      >
        {theme === 'dark' ? '☀️ Light' : '🌙 Dark'}
      </button>
      <div className="wrap">
        <div className="topbar">
          <span className="view-title">
            {view === 'search' && '🏨 Hotel Search'}
            {view === 'lab' && '🔬 Model Lab'}
            {view === 'dataset' && '📊 Dataset'}
            {view === 'chat' && '💬 Chat'}
          </span>
          <span className="tabs">
            {[
              ['search', '🏨 Search'],
              ['lab', '🔬 Model Lab'],
              ['dataset', '📊 Dataset'],
              ['chat', '💬 Chat'],
            ].map(([v, label]) => (
              <button
                key={v}
                type="button"
                className={'tab-btn' + (view === v ? ' active' : '')}
                onClick={() => setView(v)}
              >
                {label}
              </button>
            ))}
          </span>
        </div>
      </div>
      {view === 'search' && (
      <>
      <SearchPanel
        query={query} setQuery={setQuery}
        city={city} setCity={setCity}
        maxPrice={maxPrice} setMaxPrice={setMaxPrice}
        minRating={minRating} setMinRating={setMinRating}
        source={source} setSource={setSource}
        sessionId={sessionId} setSessionId={setSessionId}
        dataset={dataset} switchDataset={switchDataset} countries={countries}
        onSearch={search} loading={loading} parsed={parsed}
      />

      <div className="wrap">
        {!backendOk && (
          <div className="offline">
            {backendError.startsWith('server returned') ? (
              <><b>⚠️ The backend rejected the request.</b> <code>{backendError}</code></>
            ) : (<>
              <b>⚠️ Could not connect to the backend.</b>{backendError && <> <code>{backendError}</code></>}<br />
              Run the backend in a separate terminal:<br />
              <code>cd backend</code> → <code>pip install -r requirements.txt</code> → <code>uvicorn main:app --reload</code><br />
              Then open <code>http://127.0.0.1:8000/health</code> — you should see <code>{'{"status":"ok"}'}</code>.
            </>)}
          </div>
        )}

        {backendOk && !hasSearched && !loading && (
          <div className="empty">
            <div className="big">🏨</div>

          </div>
        )}

        {backendOk && (hasSearched || loading) && (
          <>
            <div className="results-head">
              <h2>{loading ? 'Searching hotels…' : `🏆 Top ${results.length} hotels for you`}</h2>
              <span>{dataset === 'global'
                ? '🌍 Global · 515K reviews · 1,492 hotels · ranked by rating, guest sentiment & review volume'
                : <>🇵🇰 Pakistani dataset (1,483) · Model: <b>{sourceLabel}</b> · ranked by match score (rating + sentiment + value)</>}</span>
            </div>

            {notice && !loading && (
              <div className="notice">⚠️ {notice}</div>
            )}

            <div className="grid">
              <ErrorBoundary>
              {loading && [1, 2, 3].map(i => <div key={i} className="skel" />)}
              {!loading && results.length === 0 && (
                <div className="empty">
                  <div className="big">🔍</div>
                  <p>No hotels found — try a higher budget or a different city.</p>
                </div>
              )}
              {!loading && results.map((h, i) => (
                <HotelCard key={h.hotel_id} hotel={h} index={i} onOpen={setSelectedId} recommended={i < 3} />
              ))}
              </ErrorBoundary>
            </div>
          </>
        )}
      </div>
      </>
      )}

      {view === 'lab' && <ModelLab />}
      {view === 'dataset' && <DatasetDashboard />}
      {view === 'chat' && <ChatPanel />}

      <div className="footer">
        Intelligent Hotel Assistant — FYP · RAG + Hybrid Search · DeBERTa-v3 ABSA
      </div>

      {selectedId && (
        <HotelModal hotelId={selectedId} onClose={() => setSelectedId(null)} />
      )}
    </>
  );
}

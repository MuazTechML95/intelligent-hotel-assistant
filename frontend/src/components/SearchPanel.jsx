import React from 'react';
import { CITIES } from '../utils';

const SOURCES = [
  { id: 'blend', label: '🔮 Hybrid Model' },
  { id: 'transformer', label: '🤖 DeBERTa-v3 (single model)' },
];

export default function SearchPanel(props) {
  const { query, setQuery, city, setCity, maxPrice, setMaxPrice,
          minRating, setMinRating, source, setSource, onSearch,
          loading, dataset, switchDataset, countries,
          sessionId, setSessionId } = props;
  const isGlobal = dataset === 'global';

  return (
    <>
      <div className="hero">
        <div className="hero-bg">
          <div className="orb o1" />
          <div className="orb o2" />
          <div className="orb o3" />
          <div className="hero-grid" />
        </div>
        <div className="hero-inner">
          <h1><span className="brand-icon" aria-hidden="true">🏨</span><span className="grad-text">Intelligent Hotel Assistant</span></h1>
          <p>{isGlobal
            ? 'Rank 1,492 European hotels from 515K real reviews'
            : 'Find hotels across Pakistan with RAG + hybrid search'}</p>
          <div className="badge-row">
            <span className="mini-badge">{isGlobal ? '1,492 hotels' : '1,483 hotels'}</span>
            <span className="mini-badge">{isGlobal ? '515K reviews' : '9 cities'}</span>
            <span className="mini-badge">{isGlobal ? 'BERT ABSA (111 aspects)' : 'DeBERTa-v3 ABSA'}</span>
          </div>
          <div className="badge-row" style={{ marginTop: 10 }}>
            <button className={'pill' + (!isGlobal ? ' active' : '')}
              onClick={() => switchDataset('pakistani')}
              style={isGlobal ? {} : { background: '#0d9488', borderColor: '#0d9488', color: '#fff' }}>
              🇵🇰 Pakistani dataset
            </button>
            <button className={'pill' + (isGlobal ? ' active' : '')}
              onClick={() => switchDataset('global')}
              style={isGlobal ? { background: '#0d9488', borderColor: '#0d9488', color: '#fff' } : {}}>
              🌍 Global dataset
            </button>
          </div>
        </div>
      </div>

      <div className="wrap">
        <div className="search-panel">
          <div className="search-row">
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && onSearch()}
              placeholder="Search hotels…"
            />
            <button className="btn" onClick={() => onSearch()} disabled={loading}>
              {loading ? 'Searching…' : '🔍 Search Hotels'}
            </button>
          </div>

          <div className="filters">
            <span className="filter-label">{isGlobal ? 'Country' : 'City'}</span>
            <select value={city} onChange={e => setCity(e.target.value)}>
              <option value="">{isGlobal ? 'All countries' : 'All cities'}</option>
              {(isGlobal ? countries : CITIES).map(c =>
                <option key={c} value={c}>{c}</option>)}
            </select>

            {!isGlobal && (<>
              <span className="filter-label">Budget</span>
              <input
                type="number" min="0" placeholder="Max Rs/night"
                value={maxPrice} onChange={e => setMaxPrice(e.target.value)}
                style={{ width: 130 }}
              />
            </>)}

            <span className="filter-label">Rating</span>
            <select value={minRating} onChange={e => setMinRating(e.target.value)}>
              <option value="">Any</option>
              <option value="3">3★+</option>
              <option value="4">4★+</option>
              <option value="4.5">4.5★+</option>
            </select>

            {!isGlobal && (
            <div className="source-pills" title="Search model">
              <span className="filter-label">Model</span>
              {SOURCES.map(s => (
                <button
                  key={s.id}
                  className={'pill' + (source === s.id ? ' active' : '')}
                  onClick={() => setSource(s.id)}
                >{s.label}</button>
              ))}
            </div>
            )}

            {!isGlobal && (
            <>
              <span className="filter-label">Session (CF)</span>
              <input
                type="text" placeholder="e.g. SIM-P06-S001 (optional)"
                value={sessionId || ''} onChange={e => setSessionId(e.target.value)}
                style={{ width: 190 }}
                title="Optional: a session id with interaction history enables the hybrid CBF + Collaborative Filtering blend"
              />
            </>
            )}
          </div>

        </div>
      </div>
    </>
  );
}

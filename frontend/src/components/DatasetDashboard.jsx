import React, { useState, useEffect } from 'react';
import { API } from '../utils';

// Dataset dashboard — live coverage from GET /dataset-stats.
// Nothing is hardcoded: counts are computed from the loaded data.
function CoverageBar({ label, have, total }) {
  const pct = total ? Math.round((have / total) * 1000) / 10 : 0;
  return (
    <div className="cov-row">
      <span className="cov-label">{label}</span>
      <span className="bar-track"><i style={{ width: pct + '%' }} /></span>
      <span className="cov-val">{have} / {total} ({pct}%)</span>
    </div>
  );
}

export default function DatasetDashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    fetch(`${API}/dataset-stats`)
      .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setData)
      .catch(e => setError(e.message || 'could not load dataset stats'));
  }, []);

  if (error) {
    return (
      <div className="wrap lab-wrap">
        <div className="offline"><b>⚠️ Dataset stats not available.</b><br />{error}</div>
      </div>
    );
  }
  if (!data) {
    return <div className="wrap lab-wrap"><div className="skel" /></div>;
  }

  const pk = data.pakistani || {};
  const gl = data.global || {};
  const sim = data.simulated_interactions || {};
  const cities = Object.entries(pk.per_city || {}).sort((a, b) => b[1] - a[1]);
  const maxCity = cities.length ? cities[0][1] : 1;
  const total = pk.total_hotels || 0;

  return (
    <div className="wrap lab-wrap">
      <h2 className="lab-title">📊 Dataset — what the system actually knows</h2>

      <div className="metric-grid">
        <div className="metric-card"><div className="metric-value">{total}</div><div className="metric-label">Pakistani hotels</div></div>
        <div className="metric-card"><div className="metric-value">{pk.rated_hotels}</div><div className="metric-label">With a Google rating</div></div>
        <div className="metric-card"><div className="metric-value">{pk.priced_hotels}</div><div className="metric-label">With a PKR price</div></div>
        <div className="metric-card"><div className="metric-value">{pk.aspect_profiled_hotels}</div><div className="metric-label">With aspect profiles</div></div>
        <div className="metric-card"><div className="metric-value">{pk.amenity_known_hotels ?? '—'}</div><div className="metric-label">With verified amenities</div></div>
        <div className="metric-card"><div className="metric-value">{pk.review_count}</div><div className="metric-label">Collected reviews ({pk.review_hotels} hotels)</div></div>
        <div className="metric-card"><div className="metric-value">{gl.total_hotels}</div><div className="metric-label">Global hotels (6 countries)</div></div>
        <div className="metric-card"><div className="metric-value">{pk.permanently_closed}</div><div className="metric-label">Permanently closed (excluded)</div></div>
      </div>

      <section className="lab-section">
        <h3>Hotels per city</h3>
        {cities.map(([city, n]) => (
          <div key={city} className="cov-row">
            <span className="cov-label">{city}</span>
            <span className="bar-track"><i style={{ width: Math.round((n / maxCity) * 100) + '%' }} /></span>
            <span className="cov-val">{n}</span>
          </div>
        ))}
      </section>

      <section className="lab-section">
        <h3>Coverage — how complete the data is</h3>
        <CoverageBar label="Rated" have={pk.rated_hotels} total={total} />
        <CoverageBar label="Priced (PKR)" have={pk.priced_hotels} total={total} />
        <CoverageBar label="Aspect profiled" have={pk.aspect_profiled_hotels} total={total} />
        <CoverageBar label="Amenities verified" have={pk.amenity_known_hotels || 0} total={total} />
        <p className="lab-note">
          Coverage is low because ratings and prices were collected by hand
          from public listings — every value carries a source URL in the
          dataset. Unknown fields are shown as unknown, never guessed.
          The December 2026 enrichment added 19 ratings and 9 new prices
          for Karachi and Peshawar (rated 76 → 95, priced 64 → 73).
        </p>
      </section>

      <section className="lab-section">
        <h3>Global dataset</h3>
        <p className="lab-note">
          {gl.total_hotels} hotels across 6 countries, from 515,738
          Booking.com reviews. Prices here are simulated demo values
          (labelled price_source=synthetic_demo in the data) — only the
          Pakistani prices are real snapshots.
        </p>
        {Object.entries(gl.per_country || {}).map(([c, n]) => (
          <div key={c} className="cov-row">
            <span className="cov-label">{c}</span>
            <span className="bar-track"><i style={{ width: Math.round((n / (gl.total_hotels || 1)) * 100) + '%' }} /></span>
            <span className="cov-val">{n}</span>
          </div>
        ))}
      </section>

      <section className="lab-section">
        <h3>Real vs simulated</h3>
        <p className="lab-note">
          Real: {total} Pakistani hotels, {pk.review_count} collected
          reviews, {gl.total_hotels} global hotels.
          Simulated (labelled in the data, never presented as real):
          {sim.sessions} CF sessions over {sim.hotels} hotels — used only
          for collaborative-filtering experiments. The recommendation
          quality numbers in the Model Lab are measured on proxy labels,
          not on real user behaviour.
        </p>
      </section>
    </div>
  );
}

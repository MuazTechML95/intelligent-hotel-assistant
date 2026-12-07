import React, { useRef } from 'react';
import { gradientFor, imageFor, fmtPrice, stars, availableAmenities, AMENITY_LABELS } from '../utils';

export default function HotelCard({ hotel, onOpen, index, recommended }) {
  const price = fmtPrice(hotel);
  const pct = Math.round((hotel.score || 0) * 100);
  const amens = availableAmenities(hotel).slice(0, 3);
  const ref = useRef(null);

  // 3D tilt follows the mouse; resets on leave
  const onMove = (e) => {
    const el = ref.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5;
    const py = (e.clientY - r.top) / r.height - 0.5;
    el.style.transform =
      `rotateY(${px * 10}deg) rotateX(${-py * 10}deg) translateY(-6px) translateZ(8px)`;
  };
  const onLeave = () => {
    if (ref.current) ref.current.style.transform = '';
  };

  return (
    <div className="tilt">
      <div
        className="card"
        ref={ref}
        onClick={() => onOpen(hotel.hotel_id)}
        onMouseMove={onMove}
        onMouseLeave={onLeave}
        style={{ '--d': `${Math.min(index, 8) * 0.07}s` }}
      >
        <div className="card-thumb" style={{ background: gradientFor(hotel.hotel_id) }}>
          <span className="thumb-letter">{hotel.hotel_name ? hotel.hotel_name.charAt(0) : 'H'}</span>
          <img
            className="thumb-img"
            src={imageFor(hotel)}
            alt={hotel.hotel_name || 'Hotel photo'}
            loading="lazy"
            onError={e => { e.currentTarget.style.display = 'none'; }}
          />
          <span className="type-badge">{(hotel.hotel_type || 'hotel').replace('_', ' ')}</span>
          {recommended && (
            <span className="rec-badge">⭐ Recommended for you</span>
          )}
          <span className="score-badge" style={{
            background: pct >= 85 ? 'linear-gradient(135deg,#059669,#34d399)'
              : pct >= 70 ? 'linear-gradient(135deg,#2563eb,#38bdf8)'
              : 'linear-gradient(135deg,#d97706,#fbbf24)',
          }}>{pct}% match</span>
        </div>

        <div className="card-body">
          <h3>{hotel.hotel_name}</h3>
          <div className="card-city">📍 {hotel.city}</div>

          <div className="card-price-row">
            <div className="price">
              {price ? <>{price}<small>/night</small></> : <small>Price unknown</small>}
            </div>
            {stars(hotel.overall_rating) && (
              <div className="stars">{stars(hotel.overall_rating)}<small> {hotel.overall_rating}</small></div>
            )}
          </div>

          <div className="score-bar"><i style={{ width: pct + '%' }} /></div>

          {amens.length > 0 && (
            <div className="card-amen">
              {amens.map(a => <span key={a} className="amen">✓ {AMENITY_LABELS[a]}</span>)}
            </div>
          )}

          {hotel.why && <div className="why">{hotel.why}</div>}
        </div>
      </div>
    </div>
  );
}

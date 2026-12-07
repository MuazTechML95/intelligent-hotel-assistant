import React from 'react';
import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { API, gradientFor, imageFor, fmtPrice, fmtPKR, stars, barColor, AMENITY_LABELS } from '../utils';

export default function HotelModal({ hotelId, onClose }) {
  const [hotel, setHotel] = useState(null);
  const [err, setErr] = useState(false);
  const mapRef = useRef(null);
  const mapBoxRef = useRef(null);

  useEffect(() => {
    setHotel(null); setErr(false);
    fetch(`${API}/hotels/${hotelId}`)
      .then(r => {
        if (!r.ok) throw new Error('not found');  // FastAPI errors use {detail}, not {error}
        return r.json();
      })
      .then(d => setHotel(d))
      .catch(() => setErr(true));
  }, [hotelId]);

  useEffect(() => {
    if (!hotel || !mapBoxRef.current) return;
    const lat = parseFloat(hotel.latitude), lng = parseFloat(hotel.longitude);
    if (!lat || !lng) return;
    if (mapRef.current) { mapRef.current.remove(); mapRef.current = null; }
    const map = L.map(mapBoxRef.current, { scrollWheelZoom: false }).setView([lat, lng], 14);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors',
    }).addTo(map);
    L.marker([lat, lng], {
      icon: L.divIcon({
        className: '',
        html: '<div style="background:#0f766e;width:18px;height:18px;border-radius:50%;border:3px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.4)"></div>',
        iconSize: [18, 18], iconAnchor: [9, 9],
      }),
    }).addTo(map);
    mapRef.current = map;
    return () => { if (mapRef.current) { mapRef.current.remove(); mapRef.current = null; } };
  }, [hotel]);

  useEffect(() => {
    const fn = e => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', fn);
    return () => window.removeEventListener('keydown', fn);
  }, [onClose]);

  const aspects = hotel && hotel.aspects ? Object.entries(hotel.aspects) : [];
  const price = hotel ? (fmtPrice(hotel) || fmtPKR(hotel.price_pkr_snapshot)) : null;
  const amenKeys = hotel ? Object.keys(AMENITY_LABELS) : [];
  const knownAmens = hotel ? amenKeys.filter(k => {
    const v = String(hotel[k] || '').toLowerCase();
    return v !== 'unknown' && v !== '';
  }) : [];
  const ratingScale = hotel && Number(hotel.overall_rating) > 5 ? 10 : 5;

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        {!hotel && !err && (
          <div className="modal-body"><div className="skel" style={{ height: 200 }} /></div>
        )}
        {err && <div className="modal-body"><p>Could not load hotel details.</p></div>}
        {hotel && (
          <>
            <div className="modal-head">
              <div>
                <h2>{hotel.hotel_name}</h2>
                <div className="sub">📍 {hotel.full_address || hotel.address || hotel.city} · {(hotel.hotel_type || '').replace('_', ' ')}</div>
              </div>
              <button className="modal-close" onClick={onClose}>✕</button>
            </div>
            <img
              className="modal-photo"
              src={imageFor(hotel)}
              alt={hotel.hotel_name || 'Hotel photo'}
              onError={e => { e.currentTarget.style.display = 'none'; }}
            />
            <div className="modal-body">
              <div className="modal-price">
                <div className="price">{price ? <>{price}<small>/night</small></> : 'Price unknown'}</div>
                {stars(hotel.overall_rating) && (
                  <div className="stars" style={{ fontSize: '1.2rem' }}>
                    {stars(hotel.overall_rating)}<small> {hotel.overall_rating}/{ratingScale}</small>
                  </div>
                )}
                {hotel.price_tier && <span className="kv">Tier: <b>{hotel.price_tier}</b></span>}
              </div>

              {hotel.hotel_description && hotel.hotel_description !== 'Unknown' && (
                <div>
                  <p className="sec-title">About</p>
                  <p className="desc">{hotel.hotel_description}</p>
                </div>
              )}

              {aspects.length > 0 && (
                <div>
                  <p className="sec-title">Guest sentiment by aspect (hybrid AI)</p>
                  {aspects.map(([a, s]) => (
                    <div className="aspect-row" key={a}>
                      <span style={{ textTransform: 'capitalize' }}>{a}</span>
                      <span className="bar"><i style={{ width: Math.min(100, s) + '%', background: barColor(s) }} /></span>
                      <span className="val">{Math.round(s)}</span>
                    </div>
                  ))}
                </div>
              )}

              {knownAmens.length > 0 && (
              <div>
                <p className="sec-title">Facilities</p>
                <div className="amen-grid">
                  {knownAmens.map(k => {
                    const v = String(hotel[k] || '').toLowerCase();
                    return (
                      <span key={k} className={v === 'true' ? 'amen-full' : 'amen-off'}>
                        {v === 'true' ? '✓ ' : '✗ '}{AMENITY_LABELS[k]}
                      </span>
                    );
                  })}
                </div>
              </div>
              )}

              {(parseFloat(hotel.latitude) && parseFloat(hotel.longitude)) ? (
                <div>
                  <p className="sec-title">Location</p>
                  <div className="map-box" ref={mapBoxRef} />
                </div>
              ) : null}

              <div className="link-row">
                {hotel.google_maps_url && hotel.google_maps_url !== 'Unknown' && (
                  <a className="link-btn primary" href={hotel.google_maps_url} target="_blank" rel="noreferrer">📍 Google Maps</a>
                )}
                {hotel.booking_url && hotel.booking_url !== 'Unknown' && (
                  <a className="link-btn" href={hotel.booking_url} target="_blank" rel="noreferrer">🔗 Booking</a>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

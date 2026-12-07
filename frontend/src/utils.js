// Override with VITE_API_URL in frontend/.env if the backend runs elsewhere.
export const API = (import.meta.env && import.meta.env.VITE_API_URL) || 'http://127.0.0.1:8000';

export const CITIES = ['Lahore', 'Bahawalpur', 'Multan', 'Faisalabad',
  'Rawalpindi', 'Islamabad', 'Murree', 'Peshawar', 'Karachi'];

export const AMENITY_LABELS = {
  swimming_pool: 'Swimming Pool',
  restaurant: 'Restaurant',
  breakfast_available: 'Breakfast',
  wifi_available: 'WiFi',
  parking_available: 'Parking',
  air_conditioning: 'AC',
  gym_available: 'Gym',
  room_service: 'Room Service',
  laundry_service: 'Laundry',
  family_friendly: 'Family Friendly',
  conference_facilities: 'Conference Hall',
  airport_shuttle: 'Airport Shuttle',
  wheelchair_accessibility: 'Wheelchair Access',
  pet_friendly: 'Pet Friendly',
};

const GRADIENTS = [
  'linear-gradient(135deg,#0f766e,#2dd4bf)',
  'linear-gradient(135deg,#1e3a8a,#3b82f6)',
  'linear-gradient(135deg,#7c2d12,#f59e0b)',
  'linear-gradient(135deg,#4c1d95,#a78bfa)',
  'linear-gradient(135deg,#831843,#f472b6)',
  'linear-gradient(135deg,#14532d,#4ade80)',
  'linear-gradient(135deg,#0e7490,#22d3ee)',
  'linear-gradient(135deg,#9d174d,#fb7185)',
  'linear-gradient(135deg,#3730a3,#818cf8)',
  'linear-gradient(135deg,#854d0e,#facc15)',
  'linear-gradient(135deg,#7c2d12,#fb923c)',
  'linear-gradient(135deg,#134e4a,#5eead4)',
];

export function gradientFor(id) {
  let h = 0;
  for (const c of String(id)) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return GRADIENTS[h % GRADIENTS.length];
}

export function fmtPKR(v) {
  if (v === '' || v === null || v === undefined) return null;
  const n = Number(v);
  if (!n) return null;
  return 'Rs ' + n.toLocaleString('en-PK');
}

const CURRENCY_SYMBOL = { GBP: '£', EUR: '€', USD: '$', PKR: 'Rs ' };

// price for any hotel: local-currency amount (global) or PKR (Pakistani)
export function fmtPrice(hotel) {
  if (!hotel) return null;
  if (hotel.price_amount && hotel.currency) {
    const sym = CURRENCY_SYMBOL[hotel.currency] || (hotel.currency + ' ');
    return sym + Number(hotel.price_amount).toLocaleString('en-GB');
  }
  return fmtPKR(hotel.price_pkr_snapshot || hotel.price_pkr);
}

export function stars(rating) {
  const r = Number(rating);
  if (!r || Number.isNaN(r)) return null;
  // ratings come in two scales: Pakistani 0-5, global 0-10 -> normalize to 5
  const r5 = r > 5 ? r / 2 : r;
  const full = Math.min(5, Math.max(0, Math.round(r5)));
  return '★'.repeat(full) + '☆'.repeat(5 - full);
}

export function chipClass(score) {
  if (score >= 75) return 'good';
  if (score >= 50) return 'mid';
  return 'low';
}

export function barColor(score) {
  if (score >= 75) return '#16a34a';
  if (score >= 50) return '#f59e0b';
  return '#dc2626';
}

export function availableAmenities(hotel) {
  return Object.keys(AMENITY_LABELS).filter(
    k => String(hotel[k]).toLowerCase() === 'true');
}

// Representative photos per hotel type (the dataset itself has no photos;
// if a real image_url is ever added to the data it takes precedence).
// The pick is deterministic per hotel so a hotel always shows the same photo.
const PHOTOS = {
  hotel: ['1566073771259-6a8506099945', '1542314831-068cd1dbfeeb',
          '1551882547-ff40c63fe5fa', '1520250497591-112f2f40a3f4',
          '1571896349842-33c89424de2d'],
  guest_house: ['1582719508461-905c673771fd', '1590490360182-c33d57733427',
                '1512918728675-ed5a9ecdebfd', '1445019980597-93fa8acb246c'],
  hostel: ['1555854877-bab0e564b8d5', '1590490360182-c33d57733427',
           '1512918728675-ed5a9ecdebfd'],
  motel: ['1611892440504-42a792e24d32', '1591088398332-8a7791972843',
          '1582719508461-905c673771fd'],
};

export function imageFor(hotel) {
  if (!hotel) return null;
  if (hotel.image_url) return hotel.image_url;
  const type = String(hotel.hotel_type || 'hotel').toLowerCase();
  const set = PHOTOS[type] || PHOTOS.hotel;
  let h = 0;
  const id = String(hotel.hotel_id || hotel.hotel_name || '');
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return `https://images.unsplash.com/photo-${set[h % set.length]}?auto=format&fit=crop&w=800&q=60`;
}

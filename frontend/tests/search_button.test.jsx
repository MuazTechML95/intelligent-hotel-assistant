// Frontend tests (not wired into package.json to keep `npm install` light).
// Run once with:
//   npm i --no-save vitest@2 jsdom@24 @testing-library/react@16 @testing-library/dom@10
//   npx vitest run tests --environment jsdom
// @vitest-environment jsdom
import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import App from '../src/App.jsx';

const hotel = { hotel_id:'LHR-001', hotel_name:'Test Inn', city:'Lahore', hotel_type:'hotel',
  overall_rating:4.2, price_pkr:12000, score:0.81, why:'rating 0.84' };

afterEach(() => cleanup());
beforeEach(() => {
  globalThis.fetch = vi.fn(async (url, opts) => {
    if (String(url).endsWith('/countries')) return { ok:true, json: async()=>({countries:['Italy']}) };
    if (String(url).endsWith('/recommend')) {
      return { ok:true, json: async()=>({parsed:{city:'Lahore',max_price:30000}, results:[hotel]}) };
    }
    return { ok:false, json: async()=>({}) };
  });
});

describe('search button (mocked fetch)', () => {
  it('sends the typed query as a STRING when the button is clicked', async () => {
    render(<App />);
    fireEvent.click(screen.getByText(/Get recommendations/));
    await screen.findByText('Test Inn');
    const calls = globalThis.fetch.mock.calls.filter(c => String(c[0]).endsWith('/recommend'));
    expect(calls.length).toBe(1);
    expect(typeof JSON.parse(calls[0][1].body).query).toBe('string');
  });
  it('Enter key path works', async () => {
    render(<App />);
    fireEvent.keyDown(screen.getByPlaceholderText(/Lahore me/), { key:'Enter' });
    await screen.findByText('Test Inn');
  });
});

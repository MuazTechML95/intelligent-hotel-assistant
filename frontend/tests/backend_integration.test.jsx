// Frontend tests (not wired into package.json to keep `npm install` light).
// Run once with:
//   npm i --no-save vitest@2 jsdom@24 @testing-library/react@16 @testing-library/dom@10
//   npx vitest run tests --environment jsdom
// @vitest-environment jsdom
import React from 'react';
import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, fireEvent, cleanup, within } from '@testing-library/react';
import App from '../src/App.jsx';
afterEach(() => cleanup());

// Needs the backend running on 127.0.0.1:8000 (uvicorn main:app); skipped otherwise.
const up = await fetch('http://127.0.0.1:8000/health').then(r => r.ok).catch(() => false);
const suite = up ? describe : describe.skip;

suite('REAL backend integration (no mocks)', () => {
  it('search button -> real results -> card -> detail modal', async () => {
    render(<App />);
    fireEvent.click(screen.getByText(/Get recommendations/));
    const cards = await screen.findAllByText(/% match/, {}, { timeout: 15000 });
    expect(cards.length).toBeGreaterThan(0);
    expect(screen.queryByText(/Could not connect/)).toBeNull();
    expect(screen.getByText(/Understood|city=/)).toBeTruthy();
    fireEvent.click(cards[0].closest('.card'));
    const modalClose = await screen.findByText('✕', {}, { timeout: 15000 });
    fireEvent.click(modalClose);
  }, 30000);

  it('global dataset toggle + country query', async () => {
    render(<App />);
    fireEvent.click(screen.getByText(/Global dataset/));
    fireEvent.change(screen.getByPlaceholderText(/Hotels in Italy/), { target: { value: 'Hotels in Italy' } });
    fireEvent.click(screen.getByText(/Get recommendations/));
    const cards = await screen.findAllByText(/% match/, {}, { timeout: 15000 });
    expect(screen.queryByText(/Country from your query/)).toBeTruthy();
    expect(cards.length).toBeGreaterThan(0);
    fireEvent.click(cards[0].closest('.card'));
    await screen.findByText('✕', {}, { timeout: 15000 });
  }, 30000);

  it('invalid input shows readable error, not a crash', async () => {
    render(<App />);
    fireEvent.change(screen.getByPlaceholderText(/Max Rs/), { target: { value: '-5' } });
    fireEvent.click(screen.getByText(/Get recommendations/));
    const banner = await screen.findByText(/rejected the request/, {}, { timeout: 15000 });
    expect(banner.parentElement.textContent).toMatch(/rejected the request/);
  }, 30000);
});

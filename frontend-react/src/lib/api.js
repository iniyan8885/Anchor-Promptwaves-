import { LIMITS } from './constants';

export async function runDesk(body) {
  const r = await fetch('/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      item: '',
      scenario: 'none',
      limits: LIMITS,
      ...body,
    }),
  });
  if (!r.ok) {
    let m = await r.text();
    try {
      m = JSON.parse(m).detail || m;
    } catch {}
    throw Error(r.status === 429 ? 'Rate limit reached — wait a minute and retry.' : m);
  }
  return r.json();
}

export function fetchProfile() {
  return fetch('/profile').then((r) => r.json());
}

export function fetchCompanies() {
  return fetch('/companies').then((r) => r.json());
}

export function fetchCompare(a, b) {
  return fetch(`/compare/${a}/${b}`).then((r) => r.json());
}

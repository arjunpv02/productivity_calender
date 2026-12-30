// Google sign-in and Calendar. URL overrides exist only so tests can use a fake Google.
import { get, put } from './store.js';

const AUTH = e => e.GOOGLE_AUTH_URL || 'https://accounts.google.com/o/oauth2/v2/auth';
const TOKEN = e => e.GOOGLE_TOKEN_URL || 'https://oauth2.googleapis.com/token';
const API = e => (e.GOOGLE_API_URL || 'https://www.googleapis.com/calendar/v3') + '/calendars/primary/events';
const SCOPE = 'openid email https://www.googleapis.com/auth/calendar.events';

export const authUrl = (env, origin, state) => AUTH(env) + '?' + new URLSearchParams({
  client_id: env.GOOGLE_CLIENT_ID, redirect_uri: origin + '/google/callback', response_type: 'code',
  scope: SCOPE, access_type: 'offline', prompt: 'consent', state });

async function token(env, params) {
  const r = await fetch(TOKEN(env), { method: 'POST', body: new URLSearchParams({
    client_id: env.GOOGLE_CLIENT_ID, client_secret: env.GOOGLE_CLIENT_SECRET, ...params }) });
  if (!r.ok) throw new Error('Google sign-in failed (' + r.status + '). Sign in again.');
  return r.json();
}

// returns the signed-in email; keeps the refresh token only for the allowed account
export async function finishSignIn(env, origin, code) {
  const t = await token(env, { code, grant_type: 'authorization_code', redirect_uri: origin + '/google/callback' });
  // the id_token comes straight from Google's token endpoint over TLS
  const claims = JSON.parse(atob(t.id_token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
  const email = String(claims.email || '').toLowerCase();
  const ok = claims.email_verified && email === String(env.ALLOWED_EMAIL || '').toLowerCase();
  if (ok && t.refresh_token) await put(env, 'google', { refresh: t.refresh_token });
  return ok ? email : null;
}

async function call(env, path, init = {}) {
  const g = await get(env, 'google');
  if (!g) throw new Error('Google Calendar is not signed in');
  const { access_token } = await token(env, { refresh_token: g.refresh, grant_type: 'refresh_token' });
  return fetch(API(env) + path, { ...init, headers: { Authorization: 'Bearer ' + access_token, 'Content-Type': 'application/json' } });
}

const day = (d, n) => new Date(Date.parse(d + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10);

export async function listEvents(env) {
  const now = Date.now(), out = [];
  const q = new URLSearchParams({ singleEvents: 'true', orderBy: 'startTime', maxResults: '2500',
    timeMin: new Date(now - 366 * 864e5).toISOString(), timeMax: new Date(now + 732 * 864e5).toISOString() });
  let page = '';
  do {
    const r = await call(env, '?' + q + (page ? '&pageToken=' + page : ''));
    if (!r.ok) throw new Error('Google Calendar error ' + r.status);
    const j = await r.json();
    for (const e of j.items || []) {
      if (e.status === 'cancelled') continue;
      const timed = e.start.dateTime;
      out.push({ id: e.id, date: (timed || e.start.date).slice(0, 10), title: (timed ? timed.slice(11, 16) + ' ' : '') + (e.summary || '(No title)') });
    }
    page = j.nextPageToken || '';
  } while (page);
  return out;
}

export async function changeEvents(env, { add = [], del = [] }) {
  for (const id of del) {                       // goes to Google Calendar's bin
    const r = await call(env, '/' + encodeURIComponent(id), { method: 'DELETE' });
    if (!r.ok && r.status !== 404 && r.status !== 410) throw new Error('Google Calendar delete failed ' + r.status);
  }
  if (!add.length) return;
  const have = new Set((await listEvents(env)).map(e => e.date + '\n' + e.title));
  for (const e of add) {
    if (have.has(e.date + '\n' + e.title)) continue;     // reconnecting must not duplicate
    const r = await call(env, '', { method: 'POST', body: JSON.stringify({ summary: e.title, start: { date: e.date }, end: { date: day(e.date, 1) } }) });
    if (!r.ok) throw new Error('Google Calendar add failed ' + r.status);
  }
}

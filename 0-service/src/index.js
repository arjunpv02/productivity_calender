// Calendar Widget service: app pairing + sync, and an OAuth-protected MCP endpoint for Claude.
import { hex, hash, get, put, take, save, since } from './store.js';
import { authUrl, finishSignIn, listEvents, changeEvents } from './google.js';
import { mcp } from './mcp.js';

const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Authorization, Content-Type, Mcp-Protocol-Version',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS' };
const json = (b, status = 200, headers = {}) => Response.json(b, { status, headers: { ...CORS, 'Cache-Control': 'no-store', ...headers } });
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const page = (body, status = 200) => new Response(`<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Calendar Widget</title><body style="font:16px system-ui;background:#000;color:#fff;text-align:center;padding:3em 1em">${body}`,
  { status, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; form-action 'self' https: http://localhost:* http://127.0.0.1:*", 'Cache-Control': 'no-store' } });

// Claude (web/desktop/mobile) and Claude Code on this computer only
const allowedRedirect = u => { try { const x = new URL(u);
  return (x.protocol === 'https:' && ['claude.ai', 'claude.com'].includes(x.hostname)) || (x.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(x.hostname));
} catch (e) { return false; } };

async function session(env, request, kind) {
  const t = (request.headers.get('Authorization') || '').replace(/^Bearer /, '');
  return t ? get(env, kind + ':' + await hash(t)) : null;
}
async function issue(env, kind, ttl) {
  const t = hex(32);
  await put(env, kind + ':' + await hash(t), { at: Date.now() }, ttl);
  return t;
}

async function toGoogle(env, origin, data) {
  const state = hex(16);
  await put(env, 'state:' + state, data, 600);
  return Response.redirect(authUrl(env, origin, state), 302);
}

async function callback(env, url) {
  const data = await take(env, 'state:' + url.searchParams.get('state'));
  if (!data || !url.searchParams.get('code')) return page('<h3>Sign-in expired. Start again.</h3>', 400);
  if (!await finishSignIn(env, url.origin, url.searchParams.get('code'))) return page('<h3>This Google account is not allowed.</h3>', 403);
  if (data.pair) {
    const abc = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    const code = [...crypto.getRandomValues(new Uint8Array(10))].map(b => abc[b % 32]).join('');
    await put(env, 'pair:' + code, {}, 600);
    return page(`<p>Type this code in the app (valid 10 minutes)</p><h1 style="letter-spacing:.2em">${code}</h1>`);
  }
  const ticket = hex(32);                       // Claude: ask before handing out access
  await put(env, 'consent:' + ticket, data.oauth, 600);
  return page(`<h3>Allow Claude to read and change your tasks and notes?</h3><p>Returns to <b>${esc(new URL(data.oauth.redirect_uri).host)}</b></p>
    <form method="post" action="/authorize/allow"><input type="hidden" name="ticket" value="${ticket}">
    <button style="font-size:1.1em;padding:.6em 2em">Allow</button></form>`);
}

async function oauth(request, env, url) {
  const o = url.origin, p = url.pathname;
  if (p.startsWith('/.well-known/oauth-protected-resource'))
    return json({ resource: o + '/mcp', authorization_servers: [o], bearer_methods_supported: ['header'] });
  if (p.startsWith('/.well-known/oauth-authorization-server'))
    return json({ issuer: o, authorization_endpoint: o + '/authorize', token_endpoint: o + '/token', registration_endpoint: o + '/register',
      response_types_supported: ['code'], grant_types_supported: ['authorization_code', 'refresh_token'],
      code_challenge_methods_supported: ['S256'], token_endpoint_auth_methods_supported: ['none'] });
  if (p === '/register' && request.method === 'POST') {
    const b = await request.json().catch(() => ({}));
    const uris = b.redirect_uris;
    if (!Array.isArray(uris) || !uris.length || !uris.every(allowedRedirect)) return json({ error: 'invalid_redirect_uri' }, 400);
    const client_id = hex(16);
    await put(env, 'client:' + client_id, { uris });
    return json({ client_id, redirect_uris: uris, token_endpoint_auth_method: 'none', grant_types: ['authorization_code', 'refresh_token'], response_types: ['code'] }, 201);
  }
  if (p === '/authorize') {
    const q = Object.fromEntries(url.searchParams);
    const client = await get(env, 'client:' + q.client_id);
    if (!client || !client.uris.includes(q.redirect_uri) || !q.code_challenge || q.code_challenge_method !== 'S256')
      return page('<h3>Invalid connection request.</h3>', 400);
    return toGoogle(env, o, { oauth: { client_id: q.client_id, redirect_uri: q.redirect_uri, challenge: q.code_challenge, state: q.state || '' } });
  }
  if (p === '/authorize/allow' && request.method === 'POST') {
    const d = await take(env, 'consent:' + (await request.formData()).get('ticket'));
    if (!d) return page('<h3>Expired. Start again.</h3>', 400);
    const code = hex(32);
    await put(env, 'code:' + code, d, 300);
    const back = new URL(d.redirect_uri);
    back.searchParams.set('code', code);
    if (d.state) back.searchParams.set('state', d.state);
    return Response.redirect(back.toString(), 302);
  }
  if (p === '/token' && request.method === 'POST') {
    const f = Object.fromEntries(await request.formData());
    if (f.grant_type === 'authorization_code') {
      const d = await take(env, 'code:' + f.code);
      if (!d || d.client_id !== f.client_id || d.redirect_uri !== f.redirect_uri || await hash(f.code_verifier || '') !== d.challenge)
        return json({ error: 'invalid_grant' }, 400);
    } else if (f.grant_type === 'refresh_token') {
      if (!await take(env, 'refresh:' + await hash(f.refresh_token || ''))) return json({ error: 'invalid_grant' }, 400);
    } else return json({ error: 'unsupported_grant_type' }, 400);
    return json({ access_token: await issue(env, 'claude', 3600), token_type: 'Bearer', expires_in: 3600, refresh_token: await issue(env, 'refresh') });
  }
  return null;
}

async function sync(request, env) {
  const b = await request.json();
  for (const it of b.items || []) {
    if (!/^[\w-]{8,64}$/.test(it.id) || !['task', 'note'].includes(it.type) || typeof it.data !== 'object') continue;
    await save(env, { ...it, updated: Math.min(Number(it.updated) || 0, Date.now() + 60000) });
  }
  const items = await since(env, Number(b.since) || 0);
  const out = { items, seq: items.length ? items[items.length - 1].seq : Number(b.since) || 0, events: null, warning: '' };
  try {                                         // calendar trouble must not block tasks and notes
    await changeEvents(env, b.events || {});
    out.events = await listEvents(env);
  } catch (e) { out.warning = e.message; }
  return json(out);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), p = url.pathname;
    if (request.method === 'OPTIONS') return new Response(null, { headers: CORS });
    try {
      if (p === '/') return page('<h3>Calendar Widget service is running.</h3>');
      if (p === '/pair' && request.method === 'GET') return toGoogle(env, url.origin, { pair: true });
      if (p === '/google/callback') return callback(env, url);
      if (p === '/pair/claim' && request.method === 'POST') {
        const code = String((await request.json()).code || '').toUpperCase().replace(/\s/g, '');
        if (!await take(env, 'pair:' + code)) return json({ error: 'Wrong or expired code' }, 400);
        return json({ token: await issue(env, 'device') });
      }
      if (p === '/api/sync' && request.method === 'POST')
        return await session(env, request, 'device') ? sync(request, env) : json({ error: 'unauthorized' }, 401);
      if (p === '/api/disconnect' && request.method === 'POST') {
        const t = (request.headers.get('Authorization') || '').replace(/^Bearer /, '');
        await take(env, 'device:' + await hash(t));
        return json({ ok: true });
      }
      if (p === '/mcp') {
        if (await session(env, request, 'claude')) return mcp(request, env);
        return json({ error: 'unauthorized' }, 401, { 'WWW-Authenticate': `Bearer resource_metadata="${url.origin}/.well-known/oauth-protected-resource"` });
      }
      return await oauth(request, env, url) || json({ error: 'not found' }, 404);
    } catch (e) { return json({ error: e.message }, 500); }
  },
};

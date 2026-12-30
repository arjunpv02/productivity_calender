// D1 helpers: short-lived/key values, random ids, tasks+notes items
export const hex = n => [...crypto.getRandomValues(new Uint8Array(n))].map(b => b.toString(16).padStart(2, '0')).join('');
export const sha256 = async s => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)));
export const hash = async s => btoa(String.fromCharCode(...await sha256(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');

export async function put(env, k, v, ttl) {
  await env.DB.prepare('INSERT OR REPLACE INTO kv (k, v, expires) VALUES (?, ?, ?)')
    .bind(k, JSON.stringify(v), ttl ? Date.now() + ttl * 1000 : null).run();
}
export async function get(env, k) {
  const r = await env.DB.prepare('SELECT v FROM kv WHERE k = ? AND (expires IS NULL OR expires > ?)').bind(k, Date.now()).first();
  return r ? JSON.parse(r.v) : null;
}
export async function take(env, k) {          // one-time use
  const r = await env.DB.prepare('DELETE FROM kv WHERE k = ? RETURNING v, expires').bind(k).first();
  return r && (r.expires === null || r.expires > Date.now()) ? JSON.parse(r.v) : null;
}

const row = r => ({ id: r.id, type: r.type, data: JSON.parse(r.data), updated: r.updated, deleted: r.deleted, seq: r.seq });
const NEXT = '(SELECT COALESCE(MAX(seq), 0) + 1 FROM items)';

export async function save(env, it) {          // latest edit wins
  await env.DB.prepare(`INSERT INTO items (id, type, data, updated, deleted, seq) VALUES (?, ?, ?, ?, ?, ${NEXT})
    ON CONFLICT(id) DO UPDATE SET data = excluded.data, updated = excluded.updated, deleted = excluded.deleted, seq = excluded.seq
    WHERE excluded.updated >= items.updated`)
    .bind(it.id, it.type, JSON.stringify(it.data), it.updated, it.deleted ? 1 : 0).run();
}
export async function one(env, id) {
  const r = await env.DB.prepare('SELECT * FROM items WHERE id = ?').bind(id).first();
  return r ? row(r) : null;
}
export async function since(env, seq) {
  return (await env.DB.prepare('SELECT * FROM items WHERE seq > ? ORDER BY seq').bind(seq).all()).results.map(row);
}
export async function live(env, type) {
  return (await env.DB.prepare('SELECT * FROM items WHERE type = ? AND deleted = 0 ORDER BY updated DESC').bind(type).all()).results.map(row);
}

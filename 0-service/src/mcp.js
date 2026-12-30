// MCP (Streamable HTTP, stateless) - tasks and notes for Claude. Events use Claude's Google Calendar connector.
import { hex, live, one, save } from './store.js';

const PRI = ['high', 'medium', 'low'];
const str = d => ({ type: 'string', description: d });
const tool = (name, description, properties, required = [], readOnly = false) =>
  ({ name, description, inputSchema: { type: 'object', properties, required }, annotations: { readOnlyHint: readOnly, destructiveHint: false } });
const taskProps = { text: str('Task text'), day: str('YYYY-MM-DD'), time: str('24-hour HH:MM, or empty for none'),
  priority: { type: 'string', enum: PRI }, done: { type: 'boolean' } };

export const TOOLS = [
  tool('list_tasks', 'List daily tasks, optionally for one day.', { day: str('YYYY-MM-DD'), include_done: { type: 'boolean' } }, [], true),
  tool('add_task', 'Add a task to a day.', taskProps, ['text', 'day']),
  tool('update_task', 'Change a task: text, move to another day, time, priority, or mark done.', { id: str('Task id'), ...taskProps }, ['id']),
  tool('delete_task', 'Remove a task from the app (kept on the server, recoverable).', { id: str('Task id') }, ['id']),
  tool('list_notes', 'List or search notes.', { query: str('Text to find') }, [], true),
  tool('get_note', 'Read one note in full.', { id: str('Note id') }, ['id'], true),
  tool('add_note', 'Create a note. The first line is the title.', { text: str('Note text'), pinned: { type: 'boolean' } }, ['text']),
  tool('update_note', 'Replace note text or pin/unpin it.', { id: str('Note id'), text: str('New full text'), pinned: { type: 'boolean' } }, ['id']),
  tool('trash_note', 'Move a note to Recently Deleted.', { id: str('Note id') }, ['id']),
];

function check(a) {
  if (a.day !== undefined && (!/^\d{4}-\d\d-\d\d$/.test(a.day) || isNaN(Date.parse(a.day)))) throw new Error('day must be YYYY-MM-DD');
  if (a.time && !/^([01]\d|2[0-3]):[0-5]\d$/.test(a.time)) throw new Error('time must be 24-hour HH:MM');
  if (a.priority !== undefined && !PRI.includes(a.priority)) throw new Error('priority must be high, medium or low');
  if (a.text !== undefined && !String(a.text).trim()) throw new Error('text cannot be empty');
}
const task = t => ({ id: t.id, day: t.data.day, text: t.data.text, time: t.data.time, priority: PRI[t.data.pri], done: t.data.done });
const title = n => n.data.text.split('\n').find(l => l.trim()) || 'New Note';

async function find(env, id, type) {
  const it = await one(env, id);
  if (!it || it.type !== type || it.deleted) throw new Error(`No ${type} with that id`);
  return it;
}
async function write(env, it) {
  it.updated = Math.max(Date.now(), (it.updated || 0) + 1);
  await save(env, it);
  return it;
}

async function run(env, name, a) {
  check(a);
  const pick = (d, keys) => keys.forEach(k => { if (a[k] !== undefined) d[k] = a[k]; });
  switch (name) {
    case 'list_tasks': return (await live(env, 'task')).map(task)
      .filter(t => (!a.day || t.day === a.day) && (a.include_done !== false || !t.done))
      .sort((x, y) => x.day.localeCompare(y.day) || PRI.indexOf(x.priority) - PRI.indexOf(y.priority) || (x.time || '99').localeCompare(y.time || '99'));
    case 'add_task': {
      if (!a.text || !a.day) throw new Error('text and day are required');
      return task(await write(env, { id: hex(16), type: 'task', data: { day: a.day, text: a.text.trim(), time: a.time || '',
        pri: PRI.indexOf(a.priority || 'medium'), done: !!a.done } }));
    }
    case 'update_task': {
      const t = await find(env, a.id, 'task');
      pick(t.data, ['day', 'text', 'time', 'done']);
      if (a.priority) t.data.pri = PRI.indexOf(a.priority);
      return task(await write(env, t));
    }
    case 'delete_task': { const t = await find(env, a.id, 'task'); t.deleted = 1; await write(env, t); return { removed: a.id }; }
    case 'list_notes': return (await live(env, 'note')).filter(n => !n.data.trashed && n.data.text.toLowerCase().includes((a.query || '').toLowerCase()))
      .map(n => ({ id: n.id, title: title(n), pinned: n.data.pinned, edited: new Date(n.data.edited).toISOString() }));
    case 'get_note': { const n = await find(env, a.id, 'note'); return { id: n.id, text: n.data.text, pinned: n.data.pinned, in_recently_deleted: !!n.data.trashed }; }
    case 'add_note': {
      if (!a.text) throw new Error('text is required');
      const n = await write(env, { id: hex(16), type: 'note', data: { text: a.text, pinned: !!a.pinned, trashed: 0, edited: Date.now() } });
      return { id: n.id, title: title(n) };
    }
    case 'update_note': {
      const n = await find(env, a.id, 'note');
      pick(n.data, ['text', 'pinned']);
      n.data.edited = Date.now();
      await write(env, n);
      return { id: n.id, title: title(n) };
    }
    case 'trash_note': { const n = await find(env, a.id, 'note'); n.data.trashed = Date.now(); await write(env, n); return { trashed: a.id }; }
    default: throw new Error('Unknown tool');
  }
}

export async function mcp(request, env) {
  if (request.method !== 'POST') return new Response(null, { status: 405, headers: { Allow: 'POST' } });
  let m;
  try { m = await request.json(); } catch (e) { return Response.json({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }); }
  if (m.id === undefined) return new Response(null, { status: 202 });          // notification
  const reply = result => Response.json({ jsonrpc: '2.0', id: m.id, result });
  if (m.method === 'initialize') return reply({ protocolVersion: m.params?.protocolVersion || '2025-06-18', capabilities: { tools: {} },
    serverInfo: { name: 'calendar-widget', version: '1.0.0' } });
  if (m.method === 'ping') return reply({});
  if (m.method === 'tools/list') return reply({ tools: TOOLS });
  if (m.method === 'tools/call') {
    try {
      const out = await run(env, m.params.name, m.params.arguments || {});
      return reply({ content: [{ type: 'text', text: JSON.stringify(out) }] });
    } catch (e) { return reply({ content: [{ type: 'text', text: e.message }], isError: true }); }
  }
  return Response.json({ jsonrpc: '2.0', id: m.id, error: { code: -32601, message: 'Method not found' } });
}

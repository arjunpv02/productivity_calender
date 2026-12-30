/* Calendar widget - same design/logic as the Linux version.
   Calendar (Year / Month / Week) and a daily task manager. Past days dimmed, overdue tasks in red. */
(() => {
  const DESKTOP = !!window.native;           // set by Electron preload (Windows)
  document.body.classList.add(DESKTOP ? 'desktop' : 'mobile');

  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const KEY = 'calendar-widget-events';

  const pad = n => String(n).padStart(2, '0');
  const iso = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const parse = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
  const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  const sod = d => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const wstart = d => addDays(d, -((d.getDay() + 6) % 7));          // Monday
  const esc = s => s.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const plural = n => `${n} day${n === 1 ? '' : 's'}`;
  const fmt = (d, o) => d.toLocaleDateString('en-US', o);

  let events = {};
  try { events = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { events = {}; }
  const saveEvents = () => { localStorage.setItem(KEY, JSON.stringify(events)); changed(); };

  const TKEY = 'calendar-widget-tasks';
  const PRI = ['High', 'Medium', 'Low'];
  let tasks = {};
  try { tasks = JSON.parse(localStorage.getItem(TKEY) || '{}'); } catch (e) { tasks = {}; }
  const saveTasks = () => {
    Object.keys(tasks).forEach(k => { if (!tasks[k].length) delete tasks[k]; });
    localStorage.setItem(TKEY, JSON.stringify(tasks));
    changed();
  };

  // notes and half-typed entries are saved as you type
  const NKEY = 'calendar-widget-notes', DKEY = 'calendar-widget-drafts';
  const read = (k, def) => { try { return JSON.parse(localStorage.getItem(k)) || def; } catch (e) {
    localStorage.setItem(k + '-damaged', localStorage.getItem(k)); return def; } };
  const old = Date.now() - 30 * 864e5;                              // Recently Deleted keeps 30 days
  let notes = read(NKEY, []).filter(n => !n.deleted || n.deleted > old);
  const saveNotes = () => { localStorage.setItem(NKEY, JSON.stringify(notes.filter(n => n.text.trim()))); changed(); };
  const drafts = Object.assign({ task: '', time: '', pri: 1, events: {} }, read(DKEY, {}));

  let today = sod(new Date());
  const S = { tab: 'Month', sel: today, year: today.getFullYear(), month: new Date(today.getFullYear(), today.getMonth(), 1),
              week: wstart(today), pinned: true,
              section: 'Calendar', day: today, draft: drafts.task, time: drafts.time, pri: drafts.pri, note: null, q: '', trash: false };
  const app = document.getElementById('app');

  // ---------- pieces
  const topbar = () => `
    <div class="bar">
      ${DESKTOP ? `<button class="light close" data-a="quit" title="Close">×</button>
                   <button class="light hide" data-a="hide" title="Hide to taskbar">–</button>` : ''}
      ${S.section === 'Calendar' ? `<div class="seg">${['Year', 'Month', 'Week'].map(t =>
        `<button class="${t === S.tab ? 'active' : ''}" data-a="tab" data-v="${t}">${t}</button>`).join('')}</div>` : ''}
      <div class="spacer"></div>
      ${['Notes', 'Server'].includes(S.section) ? '' : '<button class="flat small" data-a="today">Today</button>'}
      <button class="flat small ${server.token ? '' : 'off'}" data-a="section" data-v="Server" title="${server.token ? 'Connected' : 'Local only'}">☁</button>
      ${DESKTOP ? `<button class="flat small ${S.pinned ? '' : 'off'}" data-a="pin" title="Keep on top">📌</button>` : ''}
    </div>`;

  const ICONS = {
    Calendar: '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
    Tasks: '<svg viewBox="0 0 24 24"><path d="M4 13l5 5L20 6"/></svg>',
    Notes: '<svg viewBox="0 0 24 24"><rect x="4" y="3" width="16" height="18" rx="3"/><path d="M8 8h8M8 12h8M8 16h5"/></svg>',
  };
  const tabbar = () => `<div class="tabbar">${Object.keys(ICONS).map(n =>
    `<button class="${n === S.section ? 'active' : ''}" data-a="section" data-v="${n}">${ICONS[n]}${n}</button>`).join('')}</div>`;

  // ---------- Tasks
  const nowHM = () => { const n = new Date(); return `${pad(n.getHours())}:${pad(n.getMinutes())}`; };
  const overdue = (k, t) => !t.done && (k < iso(today) || (k === iso(today) && !!t.time && t.time < nowHM()));
  const overdueSig = () => (tasks[iso(S.day)] || []).map(t => overdue(iso(S.day), t) ? 1 : 0).join('');
  const earlierOpen = () => Object.keys(tasks).filter(k => k < iso(today)).sort()
    .flatMap(k => tasks[k].filter(t => !t.done).map(() => k));

  function tasksView() {
    const d = S.day, k = iso(d), list = tasks[k] || [], isToday = k === iso(today);
    const done = list.filter(t => t.done).length, over = list.filter(t => overdue(k, t)).length;
    const earlier = earlierOpen();
    const order = list.map((t, i) => [t, i]).sort((a, b) =>
      a[0].done - b[0].done || a[0].pri - b[0].pri || (a[0].time || '99:99').localeCompare(b[0].time || '99:99'));
    const rows = order.map(([t, i]) => {
      const o = overdue(k, t);
      const meta = [t.time, o ? 'Overdue' : ''].filter(Boolean).join(' · ');
      return `<div class="task ${t.done ? 'done' : ''} ${o ? 'over' : ''}">
        <button class="check ${t.done ? 'on' : ''}" data-a="tdone" data-v="${i}">✓</button>
        <div class="tmid"><div class="ttext">${esc(t.text)}</div>${meta ? `<div class="tmeta">${meta}</div>` : ''}</div>
        <button class="pri p${t.pri}" data-a="tpri" data-v="${i}" title="${PRI[t.pri]} priority">${PRI[t.pri][0]}</button>
        ${t.done ? '' : `<button class="flat" data-a="tcarry" data-v="${i}" title="${d < today ? 'Carry to today' : 'Carry to next day'}">↪</button>`}
        <button class="x" data-a="tdel" data-v="${i}">✕</button></div>`;
    }).join('');
    return `<div class="nav"><div class="big ${isToday ? 'red' : ''}">${isToday ? 'Today' : fmt(d, { weekday: 'short', month: 'short', day: 'numeric' })}</div>
        <div class="arrows"><button class="flat" data-a="tday" data-v="-1">‹</button><button class="flat" data-a="tday" data-v="1">›</button></div></div>
      <div class="cd"><div class="cd-line"><span class="tsum">${done} of ${list.length} done</span>${over ? `<span class="cd-big">${over} overdue</span>` : ''}</div>
        <div class="pb"><i style="width:${list.length ? done / list.length * 100 : 0}%"></i></div></div>
      ${isToday && earlier.length ? `<div class="carry"><button class="flat small" data-a="tgo" data-v="${earlier[0]}">${earlier.length} unfinished from earlier days</button>
        <button class="flat small" data-a="tcarryall">Carry all</button></div>` : ''}
      <div class="tlist">${rows || '<div class="none empty">No tasks for this day</div>'}</div>
      <div class="addbox">
        <input id="tkin" autocomplete="off" enterkeyhint="done" placeholder="New task" value="${esc(S.draft)}">
        <input id="tmin" type="time" title="Time (optional)" value="${esc(S.time)}">
        <button class="pri p${S.pri}" data-a="dpri">${PRI[S.pri]}</button>
        <button class="add" data-a="tadd" title="Add task">+</button>
      </div>`;
  }

  function addTask() {
    const text = S.draft.trim();
    if (!text) return;
    const k = iso(S.day);
    (tasks[k] = tasks[k] || []).push({ text, time: S.time, pri: S.pri, done: false });
    S.draft = ''; S.time = ''; S.pri = 1;
    saveDrafts();
    saveTasks();
  }

  function moveTask(k, i, to) {
    const [t] = tasks[k].splice(i, 1);
    (tasks[to] = tasks[to] || []).push(t);
  }

  function countdown() {
    const y = today.getFullYear();
    const ydays = Math.round((new Date(y + 1, 0, 1) - new Date(y, 0, 1)) / 864e5);
    const doy = Math.round((today - new Date(y, 0, 1)) / 864e5) + 1;
    const mdays = new Date(y, today.getMonth() + 1, 0).getDate();
    const dm = today.getDate();
    const wpos = (today.getDay() + 6) % 7 + 1;
    const rows = [
      [`${plural(ydays - doy)} left in ${y}`, `Day ${doy} of ${ydays}`, doy / ydays],
      [`${plural(mdays - dm)} left in ${MONTHS[today.getMonth()]}`, `Day ${dm} of ${mdays}`, dm / mdays],
      [`${plural(7 - wpos)} left this week`, `Day ${wpos} of 7`, wpos / 7],
    ];
    return `<div class="cd">${rows.map(([big, small, f]) => `
      <div><div class="cd-line"><span class="cd-big">${big}</span><span class="cd-small">${small} · ${Math.round(f * 100)}% gone</span></div>
      <div class="pb"><i style="width:${f * 100}%"></i></div></div>`).join('')}</div>`;
  }

  const nav = (title, red, back) => `
    <div class="nav">
      <div class="navl">${back ? `<button class="flat back" data-a="${back[1]}">‹ ${back[0]}</button>` : ''}
        <div class="big ${red ? 'red' : ''}">${title}</div></div>
      <div class="arrows"><button class="flat" data-a="shift" data-v="-1">‹</button><button class="flat" data-a="shift" data-v="1">›</button></div>
    </div>`;

  // ---------- Year
  function yearView() {
    const y = S.year;
    let h = nav(y, y === today.getFullYear()) + '<div class="year">';
    for (let m = 0; m < 12; m++) {
      const cur = y === today.getFullYear() && m === today.getMonth();
      const lead = (new Date(y, m, 1).getDay() + 6) % 7;
      const n = new Date(y, m + 1, 0).getDate();
      let cells = '<span></span>'.repeat(lead);
      for (let d = 1; d <= n; d++) {
        const dt = new Date(y, m, d);
        const c = ['md', iso(dt) === iso(today) ? 'today' : dt < today ? 'past' : '', (lead + d - 1) % 7 >= 5 ? 'wk' : ''];
        cells += `<span class="${c.join(' ')}">${d}</span>`;
      }
      h += `<div class="mini" data-a="openMonth" data-v="${y}-${m}"><div class="mini-name ${cur ? 'cur' : ''}">${MONTHS[m].slice(0, 3)}</div>
            <div class="mini-grid">${cells}</div></div>`;
    }
    return h + '</div>';
  }

  // ---------- Month
  function monthView() {
    const y = S.month.getFullYear(), m = S.month.getMonth();
    const isCur = y === today.getFullYear() && m === today.getMonth();
    const lead = (new Date(y, m, 1).getDay() + 6) % 7;
    const n = new Date(y, m + 1, 0).getDate();
    let h = nav(MONTHS[m], isCur, [String(y), 'yearback']);
    h += `<div class="dow">${'MTWTFSS'.split('').map(c => `<span>${c}</span>`).join('')}</div><div class="weeks">`;
    const rows = Math.ceil((lead + n) / 7);
    for (let r = 0; r < rows; r++) {
      h += '<div class="wk7">';
      for (let c = 0; c < 7; c++) {
        const d = r * 7 + c - lead + 1;
        if (d < 1 || d > n) { h += '<span></span>'; continue; }
        const dt = new Date(y, m, d), k = iso(dt);
        const cls = ['day', k === iso(today) ? 'today' : dt < today ? 'past' : '', c >= 5 ? 'wkend' : '', k === iso(S.sel) ? 'sel' : ''];
        h += `<button class="${cls.join(' ')}" data-a="sel" data-v="${k}"><span class="num">${d}</span>
              <i class="dot ${events[k] && events[k].length ? '' : 'no'}">●</i></button>`;
      }
      h += '</div>';
    }
    return h + '</div>' + dayPanel(S.sel);
  }

  function dayPanel(d) {
    const k = iso(d), past = d < today, evs = events[k] || [];
    const title = k === iso(today) ? 'Today' : fmt(d, { weekday: 'long', month: 'long', day: 'numeric' });
    return `<div class="evpanel"><div class="evhead ${past ? 'past' : ''}">${title}</div>
      ${evs.length ? `<div class="evlist">${evs.map((t, i) => `<div class="evrow"><span class="bar3"></span>
          <span class="ev ${past ? 'past' : ''}">${esc(t)}</span><button class="x" data-a="del" data-v="${k}|${i}">✕</button></div>`).join('')}</div>`
        : '<div class="none">No Events</div>'}
      ${entry(d)}</div>`;
  }
  const entry = d => `<input id="evin" data-k="${iso(d)}" value="${esc(drafts.events[iso(d)] || '')}" autocomplete="off" enterkeyhint="done" placeholder="Add event on ${fmt(d, { month: 'short', day: 'numeric' })} + Enter">`;

  // ---------- Week
  function weekView() {
    const ws = S.week, we = addDays(ws, 6);
    const title = ws.getMonth() === we.getMonth() ? `${fmt(ws, { month: 'short', day: 'numeric' })} – ${we.getDate()}`
                                                  : `${fmt(ws, { month: 'short', day: 'numeric' })} – ${fmt(we, { month: 'short', day: 'numeric' })}`;
    let h = nav(title, ws <= today && today <= we, [MONTHS[ws.getMonth()], 'weekback']) + '<div class="week">';
    for (let i = 0; i < 7; i++) {
      const d = addDays(ws, i), k = iso(d), evs = events[k] || [];
      const st = k === iso(today) ? 'today' : d < today ? 'past' : '';
      let right = k === iso(today) ? '<div class="tag">TODAY</div>' : '';
      right += evs.length
        ? `<div class="evrow"><span class="bar3"></span><span class="ev ${st === 'past' ? 'past' : ''}">${esc(evs[0])}</span>${evs.length > 1 ? `<span class="tag">+${evs.length - 1} more</span>` : ''}</div>`
        : '<div class="none">No Events</div>';
      h += `<div class="wrow ${k === iso(S.sel) ? 'sel' : ''}" data-a="pick" data-v="${k}">
              <div class="wleft ${st}"><div class="wname">${DAYS[i].slice(0, 3).toUpperCase()}</div><div class="wnum">${d.getDate()}</div></div>
              <div class="wright">${right}</div></div>`;
    }
    const inWeek = S.sel >= ws && S.sel <= we;
    return h + '</div>' + (inWeek ? `<div class="evpanel" style="border:none;padding:0">${entry(S.sel)}</div>` : '');
  }

  // ---------- My Notes
  const saveDrafts = () => {
    Object.assign(drafts, { task: S.draft, time: S.time, pri: S.pri });
    localStorage.setItem(DKEY, JSON.stringify(drafts));
  };
  const BOX = '○ ', TICK = '● ';
  const curNote = () => notes.find(n => n.id === S.note);
  const dropEmpty = () => { notes = notes.filter(n => n.text.trim()); };

  function noteGroup(n) {
    if (n.pinned && !n.deleted) return 'Pinned';
    const d = sod(new Date(n.updated)), age = Math.round((today - d) / 864e5);
    if (age <= 0) return 'Today';
    if (age === 1) return 'Yesterday';
    if (age <= 7) return 'Previous 7 Days';
    if (age <= 30) return 'Previous 30 Days';
    return d.getFullYear() === today.getFullYear() ? MONTHS[d.getMonth()] : String(d.getFullYear());
  }

  function noteList() {
    const q = S.q.toLowerCase();
    const found = notes.filter(n => !!n.deleted === S.trash && n.text.toLowerCase().includes(q))
      .sort((a, b) => (!S.trash && b.pinned - a.pinned) || b.updated - a.updated);
    let group = null, h = '';
    for (const n of found) {
      const g = noteGroup(n);
      if (g !== group) { h += `${group === null ? '' : '</div>'}<div class="nhead">${g}</div><div class="group">`; group = g; }
      const lines = n.text.split('\n').map(l => l.trim()).filter(Boolean);
      const d = new Date(n.updated);
      const when = sod(d) >= today ? `${pad(d.getHours())}:${pad(d.getMinutes())}` : `${d.getDate()}/${d.getMonth() + 1}/${pad(d.getFullYear() % 100)}`;
      h += `<button class="note" data-a="nopen" data-v="${n.id}"><b>${esc(lines[0] || 'New Note')}</b>
            <span>${when}&ensp;${esc(lines[1] || 'No additional text')}</span></button>`;
    }
    return h ? h + '</div>' : '<div class="none empty">No Notes</div>';
  }

  function notesView() {
    const n = curNote();
    if (n) return `<div class="ntop"><button class="gold" data-a="nback">‹ Notes</button><span class="spacer"></span>
        ${n.deleted ? '<button class="gold" data-a="nrecover">Recover</button><button class="gold" data-a="npurge">Delete Forever</button>'
          : `<button class="gold" data-a="npin">${n.pinned ? 'Unpin' : 'Pin'}</button><button class="gold" data-a="ndel">Delete</button>`}</div>
      <textarea id="ntext" placeholder="Title" ${n.deleted ? 'readonly' : ''}>${esc(n.text)}</textarea>
      ${n.deleted ? '' : '<div class="nfoot left"><button class="gold" data-a="ncheck">○ Checklist</button><button class="gold" data-a="ntick">● Tick line</button></div>'}`;
    const live = notes.filter(x => !x.deleted).length, gone = notes.length - live;
    return `<div class="big">${S.trash ? 'Recently Deleted' : 'My Notes'}</div>
      <input id="nq" type="search" autocomplete="off" placeholder="Search" value="${esc(S.q)}">
      <div id="nlist" class="tlist">${noteList()}</div>
      <div class="nfoot">${S.trash ? '<button class="gold" data-a="ntrash">‹ Notes</button><span></span><span></span>'
        : `${gone ? `<button class="gold" data-a="ntrash">Deleted (${gone})</button>` : '<span></span>'}
           <span class="count">${live} Note${live === 1 ? '' : 's'}</span><button class="gold" data-a="nnew">✎ New</button>`}</div>`;
  }

  // edit the line the cursor is on
  function checklist(tick) {
    const t = document.getElementById('ntext'), pos = t.selectionStart;
    const start = t.value.lastIndexOf('\n', pos - 1) + 1;
    const cur = t.value.slice(start, start + 2), has = cur === BOX || cur === TICK;
    const mark = tick ? (cur === BOX ? TICK : BOX) : (has ? '' : BOX);
    t.value = t.value.slice(0, start) + mark + t.value.slice(start + (has ? 2 : 0));
    const at = Math.max(start, pos + mark.length - (has ? 2 : 0));
    t.focus(); t.setSelectionRange(at, at);
    t.dispatchEvent(new Event('input', { bubbles: true }));
  }

  // ---------- optional server (local only until the user connects)
  const SKEY = 'calendar-widget-server';
  let server = read(SKEY, null) || Cloud.newState();
  let busy = false, serverMsg = '', upload = true, serverUrl = server.url, pushTimer = null;
  const saveServer = () => localStorage.setItem(SKEY, JSON.stringify(server));
  const data = () => ({ events, tasks, notes });

  function changed() {
    if (!server.token) return;
    Cloud.track(server, data());
    saveServer();
    clearTimeout(pushTimer);
    pushTimer = setTimeout(sync, 3000);
  }

  function refresh() {                         // re-render without losing the cursor
    const a = document.activeElement, id = a && a.id, pos = a && a.selectionStart;
    render();
    const el = id && document.getElementById(id);
    if (el) { el.focus(); try { el.setSelectionRange(pos, pos); } catch (e) { /* time inputs */ } }
  }

  async function sync() {
    if (!server.token || busy) return;
    busy = true;
    const state = server, sent = Cloud.requestBody(state, data()), sentEvents = Cloud.count(events), before = serverMsg;
    let updated = false;
    try {
      const reply = await Cloud.post(state.url + '/api/sync', sent, state.token);
      if (state === server) {
        updated = Cloud.apply(state, sent, sentEvents, reply, data());
        localStorage.setItem(KEY, JSON.stringify(events));
        localStorage.setItem(TKEY, JSON.stringify(tasks));
        localStorage.setItem(NKEY, JSON.stringify(notes.filter(n => n.text.trim())));
        saveServer();
        serverMsg = reply.warning || `Synced ${nowHM()}`;
      }
    } catch (e) {
      if (state === server && e.message === 'unauthorized') {
        server.token = ''; serverMsg = 'Signed out by the server. Connect again.'; saveServer(); updated = true;
      } else serverMsg = 'Offline - will retry';
    }
    busy = false;
    const typing = document.activeElement && ['ntext', 'surl', 'scode'].includes(document.activeElement.id);
    if ((updated && !typing) || (S.section === 'Server' && server.token && before !== serverMsg)) refresh();
  }

  async function connect() {
    const code = document.getElementById('scode').value;
    try {
      const url = Cloud.cleanUrl(serverUrl);
      const { token } = await Cloud.post(url + '/pair/claim', { code });
      [['events', events], ['tasks', tasks], ['notes', notes]].forEach(([n, v]) =>
        localStorage.setItem(`calendar-widget-backup-${n}`, JSON.stringify(v)));
      server = Object.assign(Cloud.newState(), { url, token });
      Object.values(tasks).forEach(l => l.forEach(t => delete t.local));
      notes.forEach(n => delete n.local);
      if (!upload) {
        Cloud.keepLocal(server, data());
        localStorage.setItem(TKEY, JSON.stringify(tasks));
        localStorage.setItem(NKEY, JSON.stringify(notes));
      }
      saveServer();
      serverMsg = 'Connected';
      render();
      sync();
    } catch (e) { serverMsg = e.message; render(); }
  }

  function disconnect() {
    Cloud.post(server.url + '/api/disconnect', {}, server.token).catch(() => {});
    server = Object.assign(Cloud.newState(), { url: server.url });
    saveServer();
    serverMsg = 'Disconnected. Your data stays on this device.';
  }

  function serverView() {
    const msg = `<div class="nsubtext">${esc(serverMsg)}</div>`;
    if (server.token) return `<div class="big">Server</div><div class="nhead">Connected</div><div class="nsubtext">${esc(server.url)}</div>${msg}
      <button class="flat small" data-a="ssync">Sync now</button><button class="flat small" data-a="sdisconnect">Disconnect</button>`;
    return `<div class="big">Server</div><div class="nhead">Local only</div>
      <div class="nsubtext">Your data stays on this device. Connect only if you want it on other devices and in Claude.</div>
      <input id="surl" type="url" autocomplete="off" autocapitalize="off" placeholder="Server address" value="${esc(serverUrl)}">
      <button class="flat small" data-a="ssignin">1. Sign in with Google</button>
      <input id="scode" autocomplete="off" autocapitalize="characters" placeholder="2. Code from the sign-in page">
      <label class="check-row"><input id="sup" type="checkbox" ${upload ? 'checked' : ''}> Upload what is already on this device</label>
      <button class="flat small" data-a="sconnect">3. Connect</button>${msg}`;
  }

  // ---------- render + actions
  let seen = '';
  function render() {
    const body = S.section === 'Calendar'
      ? countdown() + `<div class="body">${{ Year: yearView, Month: monthView, Week: weekView }[S.tab]()}</div>`
      : `<div class="body tasks">${S.section === 'Tasks' ? tasksView() : S.section === 'Notes' ? notesView() : serverView()}</div>`;
    app.innerHTML = `<div id="card">${topbar()}${body}${tabbar()}</div>`;
    seen = overdueSig();
  }

  const go = {
    section: v => { dropEmpty(); S.note = null; S.trash = false; S.section = v; },
    nopen: v => { S.note = +v; },
    nnew: () => { S.note = Math.max(Date.now(), ...notes.map(n => n.id + 1)); notes.push({ id: S.note, text: '', pinned: false, updated: Date.now(), deleted: 0 }); },
    nback: () => { dropEmpty(); S.note = null; },
    npin: () => { const n = curNote(); n.pinned = !n.pinned; saveNotes(); },
    ndel: () => { curNote().deleted = Date.now(); saveNotes(); S.note = null; },
    nrecover: () => { curNote().deleted = 0; saveNotes(); S.note = null; },
    npurge: () => { notes = notes.filter(n => n.id !== S.note); saveNotes(); S.note = null; },
    ntrash: () => { S.trash = !S.trash; },
    tab: v => { S.tab = v; },
    today: () => { S.sel = S.day = today; S.year = today.getFullYear(); S.month = new Date(today.getFullYear(), today.getMonth(), 1); S.week = wstart(today); },
    tday: v => { S.day = addDays(S.day, +v); },
    tgo: v => { S.day = parse(v); },
    tdone: i => { const t = tasks[iso(S.day)][+i]; t.done = !t.done; saveTasks(); },
    tpri: i => { const t = tasks[iso(S.day)][+i]; t.pri = (t.pri + 1) % 3; saveTasks(); },
    tdel: i => { tasks[iso(S.day)].splice(+i, 1); saveTasks(); },
    tcarry: i => { moveTask(iso(S.day), +i, iso(S.day < today ? today : addDays(S.day, 1))); saveTasks(); },
    tcarryall: () => {
      Object.keys(tasks).filter(k => k < iso(today)).forEach(k => {
        for (let i = tasks[k].length - 1; i >= 0; i--) if (!tasks[k][i].done) moveTask(k, i, iso(today));
      });
      saveTasks();
    },
    dpri: () => { S.pri = (S.pri + 1) % 3; saveDrafts(); },
    tadd: addTask,
    hide: () => window.native.hide(),
    ssync: () => { sync(); },
    sconnect: () => { connect(); },
    sdisconnect: disconnect,
    ssignin: () => { try { window.open(Cloud.cleanUrl(serverUrl) + '/pair', '_blank'); } catch (e) { serverMsg = e.message; } },
    shift: v => {
      const n = +v;
      if (S.tab === 'Year') S.year += n;
      else if (S.tab === 'Month') S.month = new Date(S.month.getFullYear(), S.month.getMonth() + n, 1);
      else { S.week = addDays(S.week, 7 * n); S.sel = addDays(S.sel, 7 * n); }   // keep a day selected in the shown week
    },
    sel: v => { S.sel = parse(v); S.month = new Date(S.sel.getFullYear(), S.sel.getMonth(), 1); },
    pick: v => { S.sel = parse(v); },
    openMonth: v => { const [y, m] = v.split('-').map(Number); S.month = new Date(y, m, 1); S.tab = 'Month'; },
    yearback: () => { S.year = S.month.getFullYear(); S.tab = 'Year'; },
    weekback: () => { S.month = new Date(S.week.getFullYear(), S.week.getMonth(), 1); S.tab = 'Month'; },
    del: v => {
      const [k, i] = v.split('|');
      events[k].splice(+i, 1);
      if (!events[k].length) delete events[k];
      saveEvents();
    },
    pin: () => { S.pinned = !S.pinned; window.native.setPin(S.pinned); },
    quit: () => window.native.quit(),
  };

  app.addEventListener('click', e => {
    const t = e.target.closest('[data-a]');
    if (!t) return;
    if (t.dataset.a === 'ncheck' || t.dataset.a === 'ntick') return checklist(t.dataset.a === 'ntick');   // no re-render
    if (!go[t.dataset.a]) return;
    go[t.dataset.a](t.dataset.v);
    render();
  });

  app.addEventListener('input', e => {
    const { id, value, dataset } = e.target;
    if (id === 'surl') serverUrl = value;
    if (id === 'sup') upload = e.target.checked;
    if (id === 'tkin') { S.draft = value; saveDrafts(); }
    if (id === 'tmin') { S.time = value; saveDrafts(); }
    if (id === 'evin') { if (value) drafts.events[dataset.k] = value; else delete drafts.events[dataset.k]; saveDrafts(); }
    if (id === 'ntext') { const n = curNote(); n.text = value; n.updated = Date.now(); saveNotes(); }
    if (id === 'nq') { S.q = value; document.getElementById('nlist').innerHTML = noteList(); }
  });

  app.addEventListener('keydown', e => {
    if ((e.target.id === 'tkin' || e.target.id === 'tmin') && e.key === 'Enter') {
      addTask(); render();
      const inp = document.getElementById('tkin');
      if (inp) inp.focus();
      return;
    }
    if (e.target.id !== 'evin' || e.key !== 'Enter') return;
    const text = e.target.value.trim();
    if (!text) return;
    const k = iso(S.sel);
    (events[k] = events[k] || []).push(text);
    saveEvents();
    delete drafts.events[k];
    saveDrafts();
    render();
    const inp = document.getElementById('evin');
    if (inp) inp.focus();
  });

  if (DESKTOP) document.addEventListener('keydown', e => { if (e.key === 'Escape') { if (S.note) { dropEmpty(); S.note = null; render(); } else window.native.quit(); } });

  // roll over at midnight / when the phone wakes up
  const tick = () => {
    const t = sod(new Date());
    if (iso(t) !== iso(today)) { if (iso(S.day) === iso(today)) S.day = t; today = t; render(); }
    else if (S.section === 'Tasks' && overdueSig() !== seen) {   // a task just passed its time
      const id = document.activeElement && document.activeElement.id;
      render();
      const inp = id && document.getElementById(id);
      if (inp) inp.focus();
    }
  };
  setInterval(tick, 20000);
  setInterval(sync, 30000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { tick(); sync(); } });

  if (DESKTOP) window.native.getPin().then(v => { S.pinned = v; render(); });
  render();
  sync();
})();

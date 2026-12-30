// Windows shell: frameless, rounded, always-on-top calendar widget. Same UI as Linux (www/).
const { app, BrowserWindow, ipcMain, screen, shell } = require('electron');
const path = require('path');
const fs = require('fs');

const W = 322, H = 553;
let win = null;
const file = () => path.join(app.getPath('userData'), 'window.json');
const load = () => { try { return JSON.parse(fs.readFileSync(file(), 'utf8')); } catch (e) { return {}; } };
const save = s => { try { fs.writeFileSync(file(), JSON.stringify(s)); } catch (e) { /* ignore */ } };
let state = {};

if (!app.requestSingleInstanceLock()) {            // one window only: a second launch just focuses the first
  app.quit();
} else {
  app.on('second-instance', () => {
    if (!win) return;
    if (win.isMinimized()) win.restore();
    win.show(); win.focus();
  });

  app.whenReady().then(() => {
    state = Object.assign({ pinned: true }, load());
    const opts = { width: W, height: H, frame: false, transparent: true, resizable: false, maximizable: false,
                   skipTaskbar: false, minimizable: true, hasShadow: false, alwaysOnTop: state.pinned, backgroundColor: '#00000000',
                   webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false } };
    if (state.pos) {                                // restore position only if it is still on a screen
      const [x, y] = state.pos;
      const on = screen.getAllDisplays().some(d => x >= d.bounds.x && x < d.bounds.x + d.bounds.width - 50 && y >= d.bounds.y && y < d.bounds.y + d.bounds.height - 50);
      if (on) { opts.x = x; opts.y = y; }
    }
    win = new BrowserWindow(opts);
    win.setMenuBarVisibility(false);
    win.webContents.setWindowOpenHandler(({ url }) => {   // sign-in opens in the real browser
      if (/^https:|^http:\/\/(localhost|127\.0\.0\.1)/.test(url)) shell.openExternal(url);
      return { action: 'deny' };
    });
    if (state.pinned) win.setAlwaysOnTop(true, 'floating');
    win.loadFile(path.join(__dirname, 'www', 'index.html'));
    let t = null;
    win.on('move', () => { clearTimeout(t); t = setTimeout(() => { state.pos = win.getPosition(); save(state); }, 400); });
    win.on('closed', () => { win = null; });
    if (app.isPackaged) app.setLoginItemSettings({ openAtLogin: true });   // start at login
  });

  ipcMain.handle('pin:get', () => state.pinned !== false);
  ipcMain.handle('pin:set', (_e, v) => { state.pinned = !!v; if (win) win.setAlwaysOnTop(state.pinned, 'floating'); save(state); });
  ipcMain.on('quit', () => app.quit());
  ipcMain.on('hide', () => { if (win) win.minimize(); });
  app.on('window-all-closed', () => app.quit());
}

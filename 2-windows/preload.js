const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('native', {
  getPin: () => ipcRenderer.invoke('pin:get'),
  setPin: v => ipcRenderer.invoke('pin:set', v),
  quit: () => ipcRenderer.send('quit'),
  hide: () => ipcRenderer.send('hide'),
});

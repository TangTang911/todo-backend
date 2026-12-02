const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('widget', {
  close: () => ipcRenderer.send('close-widget'),
  togglePin: () => ipcRenderer.invoke('toggle-pin'),
});

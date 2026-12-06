const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('applecySystem', Object.freeze({
  getSystemInfo: () => ipcRenderer.invoke('applecy:system-info'),
  openFileDialog: () => ipcRenderer.invoke('applecy:open-file-dialog'),
  saveFileDialog: (options = {}) => ipcRenderer.invoke('applecy:save-file-dialog', {
    defaultPath: typeof options.defaultPath === 'string' ? options.defaultPath : undefined,
    filters: Array.isArray(options.filters) ? options.filters : undefined
  })
}));

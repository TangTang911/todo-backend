// ============================================================
// preload.js —— 主进程和页面之间的「传话人」
// ============================================================
//
// 出于安全，Electron 默认不让网页直接碰系统能力（关窗口、调设置…）。
// preload 是唯一被允许的桥：在这里挑几个安全的操作，暴露给页面用。
//
// 页面里就能这样调用：
//   window.widget.close()       关掉小组件
//   window.widget.togglePin()   切换"置顶"

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('widget', {
  close: () => ipcRenderer.send('close-widget'),
  togglePin: () => ipcRenderer.invoke('toggle-pin'),
});

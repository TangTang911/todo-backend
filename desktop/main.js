const { app, BrowserWindow, ipcMain, screen } = require('electron');
const path = require('node:path');

const BACKEND = 'http://localhost:3000';

async function waitForBackend(timeoutMs) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(`${BACKEND}/todos`, { signal: AbortSignal.timeout(400) });
      if (res.ok) return true;
    } catch {
    }
    await new Promise((r) => setTimeout(r, 120));
  }
  return false;
}

async function ensureBackend() {
  if (await waitForBackend(500)) {
    console.log('[小组件] 检测到后端已在运行，直接复用');
    return;
  }

  console.log('[小组件] 后端没在跑，正在启动内置后端…');
  require('../server.js');

  if (await waitForBackend(3000)) {
    console.log('[小组件] 内置后端已就绪');
  } else {
    console.error('[小组件] 后端启动失败，窗口可能连不上数据');
  }
}

let win = null;

function createWindow() {
  const { width } = screen.getPrimaryDisplay().workAreaSize;

  win = new BrowserWindow({
    width: 320,
    height: 470,
    x: Math.max(0, width - 320 - 24),
    y: 24,

    frame: false,             // 无边框 —— 这是「小组件」的关键
    transparent: true,        // 背景透明，圆角才不会有白边
    resizable: false,
    alwaysOnTop: true,        // 浮在其他窗口上面，随时看得见
    backgroundColor: '#00000000',
    show: false,              // 等页面画好了再显示，避免白闪

    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
    },
  });

  win.loadFile(path.join(__dirname, 'widget.html'));

  win.once('ready-to-show', () => {
    win.show();
    win.setAlwaysOnTop(true, 'floating');
  });

  win.on('closed', () => { win = null; });
}

ipcMain.handle('toggle-pin', () => {
  if (!win) return false;
  const next = !win.isAlwaysOnTop();
  win.setAlwaysOnTop(next, 'floating');
  return next;
});

ipcMain.on('close-widget', () => {
  if (win) win.close();
});

app.whenReady().then(async () => {
  await ensureBackend();
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  app.quit();
});

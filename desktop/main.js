// ============================================================
// main.js —— Electron 主进程：负责「开窗口」
// ============================================================
//
// 网页是待在浏览器里的；Electron 把网页塞进一个「自己画的窗口」，
// 于是它看起来就是个桌面程序：无边框、圆角、能浮在最上面。
//
// 这个文件只干三件事：
//   1. 确保后端在跑（没跑就自己起一个，双击就全有了）
//   2. 开一个无边框透明的小窗口，把 widget.html 装进去
//   3. 处理「关闭」「置顶」这两个按钮

const { app, BrowserWindow, ipcMain, screen } = require('electron');
const path = require('node:path');

const BACKEND = 'http://localhost:3000';

// ------------------------------------------------------------
// 1. 后端：优先复用已经在跑的，没有就在这个进程里起一个
// ------------------------------------------------------------

// 反复试着连后端，连上就返回 true
async function waitForBackend(timeoutMs) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(`${BACKEND}/todos`, { signal: AbortSignal.timeout(400) });
      if (res.ok) return true;
    } catch {
      // 还没起来，接着等
    }
    await new Promise((r) => setTimeout(r, 120));
  }
  return false;
}

async function ensureBackend() {
  // 先看看是不是已经有一个在跑（比如你另开了终端 node server.js）
  if (await waitForBackend(500)) {
    console.log('[小组件] 检测到后端已在运行，直接复用');
    return;
  }

  // 没有就自己起：把 server.js require 进来，同一个进程里跑一个 HTTP 服务
  console.log('[小组件] 后端没在跑，正在启动内置后端…');
  require('../server.js');

  if (await waitForBackend(3000)) {
    console.log('[小组件] 内置后端已就绪');
  } else {
    console.error('[小组件] 后端启动失败，窗口可能连不上数据');
  }
}

// ------------------------------------------------------------
// 2. 窗口
// ------------------------------------------------------------
let win = null;

function createWindow() {
  // 放在主屏右上角，留点边距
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

  // 页面准备好再显示
  win.once('ready-to-show', () => {
    win.show();
    win.setAlwaysOnTop(true, 'floating');
  });

  // 想调试界面就打开这个
  // win.webContents.openDevTools({ mode: 'detach' });

  win.on('closed', () => { win = null; });
}

// ------------------------------------------------------------
// 3. 来自页面的两个消息
// ------------------------------------------------------------
ipcMain.handle('toggle-pin', () => {
  if (!win) return false;
  const next = !win.isAlwaysOnTop();
  win.setAlwaysOnTop(next, 'floating');
  return next;
});

ipcMain.on('close-widget', () => {
  if (win) win.close();
});

// ------------------------------------------------------------
// 启动
// ------------------------------------------------------------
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

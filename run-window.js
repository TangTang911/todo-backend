// ============================================================
// run-window.js —— 打开待办窗口（自包含，不依赖任何外部技巧）
// ============================================================
//
// 逻辑：
//   1. 端口 3000 没人占 → 在这里把后端跑起来（同一个窗口里）
//   2. 端口已经有人占 → 直接复用
//   3. 后端就绪后，用 Edge/Chrome 的 --app 模式开一个无地址栏窗口
//
// 为什么后端跑在这个窗口里？
// 因为"后台独立进程"这件事不可靠：Node 的 detached 在某些环境下会跟着
// 父进程一起被杀，PowerShell 的 Start-Process 也可能被拦。
// 跑在同一个窗口里最笨，但 100% 确定：窗口在 = 服务在。

const path = require('node:path');
const fs = require('node:fs');
const net = require('node:net');
const { spawn } = require('node:child_process');

const root = __dirname;
const PORT = 3000;
const URL = `http://localhost:${PORT}`;

function isPortOpen(port) {
  return new Promise((resolve) => {
    const sock = net.connect({ port, host: '127.0.0.1' });
    const done = (v) => { sock.destroy(); resolve(v); };
    sock.once('connect', () => done(true));
    sock.once('error', () => done(false));
    setTimeout(() => done(false), 800);
  });
}

const BROWSERS = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
];

async function openWindow() {
  const exe = BROWSERS.find((p) => fs.existsSync(p));

  if (!exe) {
    console.log('  没找到 Edge / Chrome，改用默认浏览器（会带地址栏）。');
    spawn('cmd', ['/c', 'start', '', URL], { stdio: 'ignore', windowsHide: true });
    return;
  }

  console.log(`  用 ${path.basename(exe)} 窗口模式打开…`);
  spawn(exe, [`--app=${URL}`, '--window-size=420,640'], {
    detached: true,
    stdio: 'ignore',
  }).unref();
  console.log('  窗口应该出来了。');
}

(async () => {
  console.log('');
  let ownBackend = false;

  // ---------- 1. 后端 ----------
  if (await isPortOpen(PORT)) {
    console.log('  后端已经在跑，直接复用。');
  } else {
    console.log('  后端没在跑，正在启动…');
    console.log('');

    const srv = spawn(process.execPath, [path.join(root, 'server.js')], {
      cwd: root,
      stdio: 'inherit',        // 后端日志直接显示在这个窗口里
    });
    ownBackend = true;

    srv.on('exit', (code) => {
      console.log('');
      console.log(`  [后端已停止] code=${code}`);
      process.exit(code || 0);
    });
  }

  // ---------- 2. 等它就绪 ----------
  let ready = false;
  for (let i = 0; i < 75; i++) {
    if (await isPortOpen(PORT)) { ready = true; break; }
    await new Promise((r) => setTimeout(r, 200));
  }

  if (!ready) {
    console.log('');
    console.log('  [X] 后端没能起来（等了 15 秒）。');
    console.log('      往上翻，看有没有红色报错。');
    console.log('');
    process.exit(1);
  }

  // ---------- 3. 开窗口 ----------
  await openWindow();

  console.log('');
  if (ownBackend) {
    console.log('  ┌─────────────────────────────────────────┐');
    console.log('  │  这个窗口别关，它就是你的待办服务。      │');
    console.log('  │  关掉它 = 服务停止（网页就打不开了）。   │');
    console.log('  │  可以把窗口最小化，不影响使用。          │');
    console.log('  └─────────────────────────────────────────┘');
  } else {
    console.log('  后端在别处跑着，这个窗口 3 秒后自动关。');
    // 让 .bat 的 timeout 接手，自己退出
    setTimeout(() => process.exit(0), 1500);
  }
})();

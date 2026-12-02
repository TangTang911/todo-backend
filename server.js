const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const store = require('./db');

const PORT = Number(process.env.PORT) || 3000;

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
  });
  res.end(body);
}

async function readJsonBody(req) {
  let raw = '';
  for await (const chunk of req) raw += chunk;
  if (!raw.trim()) return {};
  return JSON.parse(raw);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
  const pathname = url.pathname;
  const method = req.method;

  if (process.env.LOG !== '0') {
    const startedAt = Date.now();
    res.on('finish', () => {
      const ms = Date.now() - startedAt;
      console.log(`  ${method.padEnd(6)} ${pathname.padEnd(22)} -> ${res.statusCode}  ${ms}ms`);
    });
  }

  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  try {
    if (method === 'GET' && (pathname === '/' || pathname === '/index.html')) {
      const html = fs.readFileSync(path.join(__dirname, 'index.html'));
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }

    if (method === 'GET' && pathname === '/todos') {
      const all = url.searchParams.get('all') === '1';
      sendJson(res, 200, store.listTodos(all));
      return;
    }

    if (method === 'POST' && pathname === '/todos') {
      const body = await readJsonBody(req);
      const title = String(body.title ?? '').trim();

      if (!title) return sendJson(res, 400, { error: 'title 不能为空' });
      if (title.length > 100) return sendJson(res, 400, { error: 'title 最多 100 个字' });

      sendJson(res, 201, store.createTodo(title));
      return;
    }

    const doneMatch = pathname.match(/^\/todos\/(\d+)\/done$/);
    if (method === 'PATCH' && doneMatch) {
      const id = Number(doneMatch[1]);
      const body = await readJsonBody(req);
      const done = body.done === false ? 0 : 1;

      if (!store.setDone(id, done)) {
        return sendJson(res, 404, { error: `没有 id=${id} 这条待办` });
      }
      sendJson(res, 200, { ok: true, id, done });
      return;
    }

    const idMatch = pathname.match(/^\/todos\/(\d+)$/);
    if (method === 'DELETE' && idMatch) {
      const id = Number(idMatch[1]);
      if (!store.deleteTodo(id)) {
        return sendJson(res, 404, { error: `没有 id=${id} 这条待办` });
      }
      sendJson(res, 200, { ok: true, deleted: id });
      return;
    }

    sendJson(res, 404, { error: `没有这个接口：${method} ${pathname}` });
  } catch (err) {
    if (err instanceof SyntaxError) {
      return sendJson(res, 400, { error: '请求体不是合法的 JSON' });
    }
    console.error('[出错了]', err);
    sendJson(res, 500, { error: '服务器内部错误' });
  }
});

function lanAddresses() {
  const list = [];
  for (const [name, infos] of Object.entries(os.networkInterfaces())) {
    for (const info of infos || []) {
      const isIPv4 = info.family === 'IPv4' || info.family === 4;
      if (isIPv4 && !info.internal) list.push({ name, address: info.address });
    }
  }
  return list;
}

server.on('error', (err) => {
  if (err.code === 'EADDRINUSE') {
    console.error(`\n端口 ${PORT} 已经被别的程序占用了。`);
    console.error(`换个端口再启动，比如：PORT=3001 node server.js`);
    console.error(`（这条命令在 bash / Git Bash 里这样写；PowerShell 里要写 $env:PORT=3001; node server.js）\n`);
    process.exit(1);
  }
  throw err;
});

server.listen(PORT, () => {
  console.log(`\n待办事项后端已启动`);
  console.log(`  本机打开：      http://localhost:${PORT}`);

  const others = lanAddresses();
  if (others.length > 0) {
    console.log(`\n  同一局域网的其他电脑/手机，用下面这些地址（挑一个能通的）：`);
    for (const { name, address } of others) {
      console.log(`    http://${address}:${PORT}   (${name})`);
    }
    console.log(`  ※ 别人打不开时，多半是 Windows 防火墙挡住了，见 README 第十节`);
  } else {
    console.log(`\n  （没找到对外网卡，只有本机能访问）`);
  }

  console.log(`\n  数据库文件：${store.dbPath}`);
  console.log(`  停止：Ctrl + C\n`);
});

// ============================================================
// server.js —— 「接口」这一层
// ============================================================
//
// 后端 = 一个一直开着的程序，等人来敲门（发请求），然后回话（响应）。
//
// 一次请求 / 响应里有三样关键东西：
//   方法(method)  想干什么：GET 是「看看」，POST 是「新建」，PATCH 是「改」，DELETE 是「删」
//   路径(path)    对谁动手：/todos 是列表，/todos/3 是第 3 条
//   内容(body)    要带的数据，一般是 JSON
//
// 「路由」就是把 (方法 + 路径) 分派到对应处理函数的 if/else。
// 框架（Express 之类）也只是帮你写这个 if/else，所以先手写一遍最清楚。
//
// 启动：node server.js   然后浏览器打开 http://localhost:3000
// 停止：Ctrl + C

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const store = require('./db');

const PORT = Number(process.env.PORT) || 3000;

// ------------------------------------------------------------
// 两个小工具
// ------------------------------------------------------------

// 回一段 JSON。状态码是关键：200 成功 / 201 新建成功 / 400 你传错了 / 404 没这条 / 500 我崩了
function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
  });
  res.end(body);
}

// 把请求体读出来并解析成对象。
// 请求体是「流」过来的，要一段段读完才能拼成完整字符串，所以这里是异步的。
async function readJsonBody(req) {
  let raw = '';
  for await (const chunk of req) raw += chunk;
  if (!raw.trim()) return {};
  return JSON.parse(raw);
}

// ------------------------------------------------------------
// 服务器本体
// ------------------------------------------------------------
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
  const pathname = url.pathname;
  const method = req.method;

  // 每条请求处理完都打一行日志。
  // 这不只是调试用 —— 演示时它是最好用的道具：你在页面上点一下，
  // 旁边终端就滚出一行，别人能"看见"平时看不见的后端。
  // 不想看日志就设环境变量 LOG=0。
  if (process.env.LOG !== '0') {
    const startedAt = Date.now();
    res.on('finish', () => {
      const ms = Date.now() - startedAt;
      console.log(`  ${method.padEnd(6)} ${pathname.padEnd(22)} -> ${res.statusCode}  ${ms}ms`);
    });
  }

  // 允许别的页面来调这个接口 —— 桌面小组件的页面是 file:// 协议，
  // 对 localhost:3000 来说算"跨域"，不加这几个头浏览器会直接拦掉。
  // 同源访问时这些头不生效，所以不影响浏览器里那个页面。
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  // 预检请求：浏览器在发 PATCH/POST 带 JSON 之前，会先发个 OPTIONS 问一句"我能这么发吗"
  if (method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  try {
    // ===== 1. 首页：把 index.html 发给浏览器 =====
    // 顺手做个「试验台」，你就能点着玩，不用记命令行
    if (method === 'GET' && (pathname === '/' || pathname === '/index.html')) {
      const html = fs.readFileSync(path.join(__dirname, 'index.html'));
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }

    // ===== 2. 看列表  GET /todos =====
    // 默认只给没完成的；加 ?all=1 就给全部
    if (method === 'GET' && pathname === '/todos') {
      const all = url.searchParams.get('all') === '1';
      sendJson(res, 200, store.listTodos(all));
      return;
    }

    // ===== 3. 新建  POST /todos  {"title": "看一章线代"} =====
    if (method === 'POST' && pathname === '/todos') {
      const body = await readJsonBody(req);
      const title = String(body.title ?? '').trim();

      if (!title) return sendJson(res, 400, { error: 'title 不能为空' });
      if (title.length > 100) return sendJson(res, 400, { error: 'title 最多 100 个字' });

      sendJson(res, 201, store.createTodo(title));
      return;
    }

    // ===== 4. 打勾 / 取消打勾  PATCH /todos/3/done =====
    // body 不传或 {"done": true} → 完成；{"done": false} → 恢复成没完成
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

    // ===== 5. 真删除  DELETE /todos/3 =====
    // 注意：用户说的「打勾就消失」是第 4 条（只是不显示），数据还在；
    // 这里才是真的从数据库删掉，删了找不回来。
    const idMatch = pathname.match(/^\/todos\/(\d+)$/);
    if (method === 'DELETE' && idMatch) {
      const id = Number(idMatch[1]);
      if (!store.deleteTodo(id)) {
        return sendJson(res, 404, { error: `没有 id=${id} 这条待办` });
      }
      sendJson(res, 200, { ok: true, deleted: id });
      return;
    }

    // ===== 6. 兜底：上面都没匹配上 =====
    sendJson(res, 404, { error: `没有这个接口：${method} ${pathname}` });
  } catch (err) {
    // JSON 解析失败 = 你传过来的东西不是合法 JSON，这是「客户端传错了」，回 400
    if (err instanceof SyntaxError) {
      return sendJson(res, 400, { error: '请求体不是合法的 JSON' });
    }
    // 剩下的才是我的锅，回 500
    console.error('[出错了]', err);
    sendJson(res, 500, { error: '服务器内部错误' });
  }
});

// ------------------------------------------------------------
// 启动
// ------------------------------------------------------------

// 列出本机的所有 IPv4 地址 —— 这些就是「别人能从哪个地址访问你」。
// 127.0.0.1 那种内部的（internal）要跳过，因为它只有你自己能连。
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

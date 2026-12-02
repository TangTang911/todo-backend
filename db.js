// ============================================================
// db.js —— 「数据」这一层
// ============================================================
//
// 一个后端说白了就干两件事：
//   1. 收请求（server.js 管）
//   2. 动数据（这个文件管）
//
// 把它们分成两个文件，是为了以后好改：换数据库只动这里，
// 加接口只动 server.js，两边不会互相踩到。
//
// 数据库用的是 Node 自带的 SQLite（Node 22+ 内置，不用装任何东西）。
// SQLite 的「数据库」就是一个文件，这里叫 todo.db，跟这个文件放在一起。
// 删掉 todo.db = 清空所有待办。想备份就复制它，想重置就删它。

const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

// 用 __dirname 拼出绝对路径：不管你从哪个目录敲 node，都读写同一个 todo.db
const dbPath = path.join(__dirname, 'todo.db');
const db = new DatabaseSync(dbPath);

// ------------------------------------------------------------
// 建表（第一次运行才会真的建，之后 CREATE TABLE IF NOT EXISTS 直接跳过）
// ------------------------------------------------------------
//
// 表 = 一个 Excel 表格，每行是一条待办，每列是一个属性。
//
//   id         编号，自动 +1，用来指定「第几条」
//   title      待办内容
//   done       0 = 没做，1 = 完成了。SQLite 没有布尔类型，用 0/1 表示
//   created_at 什么时候加的（ISO 格式的字符串）
//
db.exec(`
  CREATE TABLE IF NOT EXISTS todos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    done       INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL
  )
`);

// ------------------------------------------------------------
// 下面这几个函数，就是 server.js 能动数据的全部入口。
// 每个函数对应一句 SQL，看注释就行。
// ------------------------------------------------------------

// 读列表。all=false 时只返回没完成的 —— 这就实现了「打勾的消失」。
function listTodos(all) {
  const sql = all
    ? `SELECT id, title, done, created_at FROM todos ORDER BY done ASC, id DESC`
    : `SELECT id, title, done, created_at FROM todos WHERE done = 0 ORDER BY id DESC`;

  const todos = db.prepare(sql).all();

  // 顺手算一下已完成几条，前端底部要显示「已完成 N 条」
  const doneCount = db
    .prepare(`SELECT COUNT(*) AS n FROM todos WHERE done = 1`)
    .get().n;

  return { todos, doneCount };
}

// 新建一条，返回刚建好的那条（带 id），前端可以直接拿来显示
function createTodo(title) {
  const createdAt = new Date().toISOString();

  // run() 返回 lastInsertRowid，也就是这条新记录的 id
  const { lastInsertRowid } = db
    .prepare(`INSERT INTO todos (title, done, created_at) VALUES (?, 0, ?)`)
    .run(title, createdAt);

  return { id: Number(lastInsertRowid), title, done: 0, created_at: createdAt };
}

// 打勾（done=1）或取消打勾（done=0），返回「有没有这一条」
function setDone(id, done) {
  const { changes } = db
    .prepare(`UPDATE todos SET done = ? WHERE id = ?`)
    .run(done, id);

  return changes > 0; // changes 是「改到了几行」，0 就是没找到这条
}

// 真删除（数据真的没了，跟「打勾」不是一回事）
function deleteTodo(id) {
  const { changes } = db.prepare(`DELETE FROM todos WHERE id = ?`).run(id);
  return changes > 0;
}

module.exports = { dbPath, listTodos, createTodo, setDone, deleteTodo };

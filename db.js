const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

const dbPath = path.join(__dirname, 'todo.db');
const db = new DatabaseSync(dbPath);

db.exec(`
  CREATE TABLE IF NOT EXISTS todos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    done       INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL
  )
`);

function listTodos(all) {
  const sql = all
    ? `SELECT id, title, done, created_at FROM todos ORDER BY done ASC, id DESC`
    : `SELECT id, title, done, created_at FROM todos WHERE done = 0 ORDER BY id DESC`;

  const todos = db.prepare(sql).all();

  const doneCount = db
    .prepare(`SELECT COUNT(*) AS n FROM todos WHERE done = 1`)
    .get().n;

  return { todos, doneCount };
}

function createTodo(title) {
  const createdAt = new Date().toISOString();

  const { lastInsertRowid } = db
    .prepare(`INSERT INTO todos (title, done, created_at) VALUES (?, 0, ?)`)
    .run(title, createdAt);

  return { id: Number(lastInsertRowid), title, done: 0, created_at: createdAt };
}

function setDone(id, done) {
  const { changes } = db
    .prepare(`UPDATE todos SET done = ? WHERE id = ?`)
    .run(done, id);

  return changes > 0; // changes 是「改到了几行」，0 就是没找到这条
}

function deleteTodo(id) {
  const { changes } = db.prepare(`DELETE FROM todos WHERE id = ?`).run(id);
  return changes > 0;
}

module.exports = { dbPath, listTodos, createTodo, setDone, deleteTodo };

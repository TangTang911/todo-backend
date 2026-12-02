#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
# todo_py.py —— 待办事项后端（Python 版）
# ============================================================
#
# 和 JS 版接口一模一样，可以对着看：
#
#   GET    /todos            看没完成的
#   GET    /todos?all=1      看全部
#   POST   /todos            新建
#   PATCH  /todos/3/done     打勾 / 取消打勾
#   DELETE /todos/3          真删除
#
# Python 有个好处：http.server 和 sqlite3 都是标准库自带的，
# 所以这一版也是「零依赖」—— 不用 pip install 任何东西。
#
# 启动：python todo_py.py
# 然后浏览器打开 http://localhost:3001
#
# 注意：为了不和你正在跑的 JS 版抢数据库文件，这一版用的是 todo_py.db。
#      把 DB 改成 "todo.db" 就能直接读到 JS 版那份数据（格式是通用的）。

import json
import re
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

PORT = 3001
DB = "todo_py.db"          # 想读 JS 版的数据就改成 "todo.db"

# Windows 控制台默认是 GBK，不改成 UTF-8 的话中文会乱码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ------------------------------------------------------------
# ① 数据层 —— 对应 db.js
# ------------------------------------------------------------

def connect():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row        # 让查询结果能按列名取，类似 JS 的对象
    return conn


def init_db():
    conn = connect()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT    NOT NULL,
            done       INTEGER NOT NULL DEFAULT 0,
            created_at TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def list_todos(all_todos):
    conn = connect()
    if all_todos:
        rows = conn.execute(
            "SELECT id, title, done, created_at FROM todos ORDER BY done ASC, id DESC"
        ).fetchall()
    else:
        # ← 这一句就是「打勾就消失」
        rows = conn.execute(
            "SELECT id, title, done, created_at FROM todos WHERE done = 0 ORDER BY id DESC"
        ).fetchall()

    done_count = conn.execute(
        "SELECT COUNT(*) AS n FROM todos WHERE done = 1"
    ).fetchone()["n"]
    conn.close()

    return {"todos": [dict(r) for r in rows], "doneCount": done_count}


def create_todo(title):
    conn = connect()
    cur = conn.execute(
        "INSERT INTO todos (title, done, created_at) VALUES (?, 0, datetime('now'))",
        (title,),
    )
    conn.commit()
    new_id = cur.lastrowid
    row = conn.execute(
        "SELECT id, title, done, created_at FROM todos WHERE id = ?", (new_id,)
    ).fetchone()
    conn.close()
    return dict(row)


def set_done(todo_id, done):
    conn = connect()
    cur = conn.execute("UPDATE todos SET done = ? WHERE id = ?", (done, todo_id))
    conn.commit()
    changed = cur.rowcount        # ← 对应 JS 里的 changes
    conn.close()
    return changed > 0


def delete_todo(todo_id):
    conn = connect()
    cur = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    changed = cur.rowcount
    conn.close()
    return changed > 0


# ------------------------------------------------------------
# ② 接口层 —— 对应 server.js
# ------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "TodoPy/1.0"

    # 把默认的日志（很啰嗦）换成和 JS 版一样清爽的一行
    def log_message(self, fmt, *args):
        status = args[1] if len(args) > 1 else ""
        print(f"  {self.command:6} {self.path:22} -> {status}")

    # ---- 小工具 ----
    def _send(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise ValueError("bad json")

    # ---- 预检请求 ----
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ---- 路由分派 ----
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            # 把网页发出去（复用 JS 版那个 index.html）
            try:
                with open("index.html", "rb") as f:
                    html = f.read()
            except FileNotFoundError:
                return self._send(404, {"error": "找不到 index.html"})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if path == "/todos":
            all_todos = parse_qs(parsed.query).get("all", ["0"])[0] == "1"
            return self._send(200, list_todos(all_todos))

        return self._send(404, {"error": f"没有这个接口：GET {path}"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/todos":
            return self._send(404, {"error": f"没有这个接口：POST {path}"})

        try:
            body = self._read_json()
        except ValueError:
            return self._send(400, {"error": "请求体不是合法的 JSON"})

        title = str(body.get("title") or "").strip()
        if not title:
            return self._send(400, {"error": "title 不能为空"})
        if len(title) > 100:
            return self._send(400, {"error": "title 最多 100 个字"})

        return self._send(201, create_todo(title))

    def do_PATCH(self):
        path = urlparse(self.path).path
        m = re.match(r"^/todos/(\d+)/done$", path)
        if not m:
            return self._send(404, {"error": f"没有这个接口：PATCH {path}"})

        todo_id = int(m.group(1))
        try:
            body = self._read_json()
        except ValueError:
            return self._send(400, {"error": "请求体不是合法的 JSON"})

        done = 0 if body.get("done") is False else 1
        if not set_done(todo_id, done):
            return self._send(404, {"error": f"没有 id={todo_id} 这条待办"})
        return self._send(200, {"ok": True, "id": todo_id, "done": done})

    def do_DELETE(self):
        path = urlparse(self.path).path
        m = re.match(r"^/todos/(\d+)$", path)
        if not m:
            return self._send(404, {"error": f"没有这个接口：DELETE {path}"})

        todo_id = int(m.group(1))
        if not delete_todo(todo_id):
            return self._send(404, {"error": f"没有 id={todo_id} 这条待办"})
        return self._send(200, {"ok": True, "deleted": todo_id})


# ------------------------------------------------------------
# ③ 启动
# ------------------------------------------------------------

def main():
    init_db()
    print(f"\n待办后端（Python 版）已启动")
    print(f"  本机打开： http://localhost:{PORT}")
    print(f"  数据库：   {DB}")
    print(f"  停止：     Ctrl + C\n")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()

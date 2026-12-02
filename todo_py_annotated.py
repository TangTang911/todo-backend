#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
# todo_py_annotated.py —— 逐行注释版（给第一次看 Python 的人）
# ============================================================
#
# 这个文件和你之前那个 todo_py.py 功能一模一样，
# 区别只是：每一段都写清楚了"为什么这么写"。
#
# 读法建议：
#   1. 先看每个大标题，知道这段干嘛
#   2. 再看【Python 新语法】的框，那是 C 里没有的东西
#   3. 最后看逐行注释
#
# 启动：python todo_py_annotated.py
# 然后浏览器打开 http://localhost:3002
#
# ============================================================


# ============================================================
# 【Python 新语法 ①】缩进就是语法，没有大括号
# ============================================================
#
# C 里，一段代码属于谁，靠大括号：
#
#     if (x > 0) {
#         printf("正数");
#     }
#
# Python 靠「缩进」，上面那段写成：
#
#     if x > 0:
#         print("正数")
#
# 三件事要记住：
#   1. 行尾不要分号 ;（写了也不报错，但没人这么干）
#   2. 冒号 : 表示「下面是属于我的块」
#   3. 缩进必须一致（一般 4 个空格，别混 Tab）
#
# 缩进错了，Python 会报 IndentationError —— 这是新手最高频的报错。
# ============================================================


# ============================================================
# 【Python 新语法 ②】# 号注释，不是 //
# ============================================================
# C：  // 单行注释   /* 多行 */
# Python：# 单行注释，没有多行注释语法
#   上面这种连着一堆 # 开头的，就是"多行注释"的民间写法
#   另一种是三个引号包起来（下面 docstring 用到）
# ============================================================


# ============================================================
# 第一步：把要用的工具领进来
# ============================================================
#
# 这几个全是 Python 自带的（标准库），不需要 pip install。
# 相当于 C 的 #include，但 Python 能「精确取用」。

import json                                    # 处理 JSON：对象 ↔ 字符串
import re                                      # 正则表达式：从 "/todos/3/done" 里抠出 3
import sqlite3                                 # SQLite 数据库
import sys                                     # 和解释器本身打交道（这里只用它改编码）

# 【Python 新语法 ③】from ... import ...
#
# C 里 #include <stdio.h> 是"整个头文件全倒进来"。
# Python 有两种取法：
#
#     import http.server            ← 整个模块，用时要写 http.server.xxx
#     from http.server import xxx   ← 只取 xxx，用的时候直接写 xxx
#
# 下面两行是第二种：只拿我要的名字，省得每个地方都写一长串。
#
# 【Python 新语法 ④】一行 import 多个，用逗号
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs


# ============================================================
# 【Python 新语法 ⑤】Windows 控制台的编码坑
# ============================================================
# Windows 的 cmd 默认用 GBK 编码显示文字，但 Python 输出的是 UTF-8，
# 结果中文全变乱码（你之前可能见过）。
#
# 这两行把它强制改成 UTF-8。
# hasattr 是"这个对象有没有这个属性"的检查，防止在某些环境报错。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ============================================================
# 【Python 新语法 ⑥】变量不用写类型，也没有 const
# ============================================================
# C：    int PORT = 3001;
# Python：PORT = 3001        ← 不用写 int，Python 自己知道是整数
#
# 那大写的 PORT 是什么意思？
#   它是「约定」——全大写代表"这是常量，别改我"。
#   但 Python 没有 const 关键字，你改它照样能改。
#   这行全大写是写给「人」看的，不是写给解释器看的。
#
# 下面的 PORT 和 DB 就是"配置"：改这两行，整个程序的行为就变了。
PORT = 3002                    # 监听哪个端口（3000 是 JS 版占的，3001 给上一版，这版用 3002）

DB = "todo_py_annotated.db"    # 数据库文件名（SQLite 的数据库就是一个文件）
                               # 想读别的版本的数据，改成 "todo.db" 就行


# ============================================================
# 第二部分：数据层（对应 JS 版的 db.js）
# ============================================================
# 这一层只管"数据怎么存、怎么取"，完全不知道 HTTP 的存在。
# 它不知道谁在调用它，也不知道成功了要不要回 200。
# ============================================================


def connect():
    """打开数据库，返回一个连接对象。

    对应 C 里的思路：像 fopen() 打开文件，用完要 fclose()。
    但这里不用你手动关——下面每个函数用完都会 conn.close()。
    """
    # sqlite3.connect(文件名)：文件不存在就自动创建
    conn = sqlite3.connect(DB)

    # 【Python 新语法 ⑦】属性赋值，改变对象行为
    #
    # row_factory 是"查询结果按什么形状给我"的设置。
    # 默认返回元组 (1, '看书', 0)，取的时候只能按下标：row[1] —— 谁记得住第几个是啥。
    # 设成 sqlite3.Row 之后，可以按列名取：row["title"]，清楚多了。
    conn.row_factory = sqlite3.Row

    return conn


def init_db():
    """建表。第一次运行时才真的建，之后每次启动都跳过。"""

    conn = connect()

    # 【Python 新语法 ⑧】三引号字符串
    #
    # 三个引号可以写多行字符串，换行原样保留。
    # C 里写多行字符串要用 "\n" 一个个接，很痛苦。
    #
    # 这里是 SQL 语句。注意 IF NOT EXISTS ——
    # 意思是"表不存在才建"，所以重复启动不会报"表已存在"的错。
    conn.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT    NOT NULL,
            done       INTEGER NOT NULL DEFAULT 0,
            created_at TEXT    NOT NULL
        )
    """)

    # 【Python 新语法 ⑨】commit 是什么
    #
    # 数据库的写操作先放在"事务"里，commit 才真正落盘。
    # 相当于 C 里 fwrite 之后要 fflush —— 不提交的话数据可能没写进去。
    #
    # 读操作（SELECT）不需要 commit。
    conn.commit()

    conn.close()


def list_todos(all_todos):
    """拿待办列表。参数 all_todos 是 True 就返回全部，False 只返回没做完的。

    对应 JS 版 db.js 里的 listTodos()。
    """

    conn = connect()

    # 【Python 新语法 ⑩】if / else 可以直接当表达式用
    #
    # 注意这里不是 if 语句块，是把条件写在括号里"选一个值"：
    #     a if 条件 else b
    # 意思是"条件成立就取 a，否则取 b"。
    #
    # C 里对应的是三元运算符：条件 ? a : b
    if all_todos:
        # 【关键】这句是"看全部"的情形：不加 WHERE，加了个排序
        #   ORDER BY done ASC   → 没做完的排前面
        #   id DESC             → 同状态下新的在前
        # execute() 执行 SQL，fetchall() 把结果全部取出来（一个列表）
        rows = conn.execute(
            "SELECT id, title, done, created_at FROM todos ORDER BY done ASC, id DESC"
        ).fetchall()
    else:
        # 【关键】这一句就是「打勾就消失」的全部秘密
        #
        # WHERE done = 0 —— 只拿没做完的。
        # 打勾的没被删除，只是被这个条件筛掉了。
        # 想让它回来？加 ?all=1 走上面那个分支。
        rows = conn.execute(
            "SELECT id, title, done, created_at FROM todos WHERE done = 0 ORDER BY id DESC"
        ).fetchall()

    # 【Python 新语法 ⑪】fetchone() 和 fetchall() 的区别
    #
    #   fetchall() → 返回一个列表，里面每条是一个 Row（可能 0 条、1 条、很多条）
    #   fetchone() → 只返回一条，没有就返回 None
    #
    # 这里 COUNT(*) 永远只返回一行，所以用 fetchone()。
    #
    # 【Python 新语法 ⑫】["n"] 是按下标取键
    # fetchone() 拿到的那一行，用 ["n"] 取名叫 n 的那一列（SQL 里 AS n）。
    done_count = conn.execute(
        "SELECT COUNT(*) AS n FROM todos WHERE done = 1"
    ).fetchone()["n"]

    conn.close()

    # 返回一个字典（Python 的字典 = JS 的对象 = C 里没有的现成结构）
    #
    # 【Python 新语法 ⑬】列表推导式 / 生成式
    #   [dict(r) for r in rows]
    # 读法：「对 rows 里的每一个 r，做一次 dict(r)，收集成一个列表」
    #
    # C 里要这样：
    #     for (i = 0; i < n; i++) result[i] = convert(rows[i]);
    #
    # dict(r) 是把 sqlite3.Row 转成普通字典（这样才能 JSON 序列化）
    return {"todos": [dict(r) for r in rows], "doneCount": done_count}


def create_todo(title):
    """新建一条待办，返回刚建好的那条。"""

    conn = connect()

    # 【Python 新语法 ⑭】问号占位符，和 C 的 printf 完全不是一回事
    #
    # SQL 里的 ? 是「占位符」，第二个参数 (title,) 里的值会填进去。
    #
    # 为什么不直接把 title 拼进字符串？
    #   拼字符串：  "INSERT ... VALUES ('" + title + "')"
    #   如果 title 是  "'); DROP TABLE todos; --"
    #   你的整张表就没了。这叫 SQL 注入。
    #
    # ? 占位符让数据库把参数当"值"处理，不当"代码"，这就安全了。
    #
    # 【Python 新语法 ⑮】为什么是 (title,) 带个逗号
    #
    # (x)   只是普通括号，等于 x
    # (x,)  才是"只有一个元素的元组"
    #
    # 元组 = 不能修改的列表，用来装参数。少那个逗号就报错，
    # 这是新手最常见的坑之一。
    #
    # 另外 datetime('now') 是 SQLite 自带的函数，直接给你当前时间。
    cursor = conn.execute(
        "INSERT INTO todos (title, done, created_at) VALUES (?, 0, datetime('now'))",
        (title,),
    )

    conn.commit()

    # 【Python 新语法 ⑯】lastrowid / rowcount
    #
    # cursor.lastrowid   → 刚插入那条的 id（对应 SQL 的 AUTOINCREMENT）
    # cursor.rowcount    → 上一句 SQL 影响了几行（UPDATE/DELETE 用它判断有没有找到）
    new_id = cursor.lastrowid

    # 把刚建的这条查出来返回，前端拿到就能直接显示，不用再查一次
    row = conn.execute(
        "SELECT id, title, done, created_at FROM todos WHERE id = ?", (new_id,)
    ).fetchone()

    conn.close()
    return dict(row)


def set_done(todo_id, done):
    """打勾（done=1）或取消打勾（done=0）。

    返回 True 表示改到了，False 表示没这条。
    对应 JS 版的 `return changes > 0`。
    """

    conn = connect()
    cursor = conn.execute("UPDATE todos SET done = ? WHERE id = ?", (done, todo_id))
    conn.commit()

    # 改到了几行？0 行说明没有这个 id
    changed = cursor.rowcount

    conn.close()

    # 【Python 新语法 ⑰】比较结果直接当返回值
    # changed > 0 本身就是 True 或 False，不用写成 if...return True
    return changed > 0


def delete_todo(todo_id):
    """真删除。数据真的没了，跟"打勾"不是一回事。"""

    conn = connect()
    cursor = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    changed = cursor.rowcount
    conn.close()
    return changed > 0


# ============================================================
# 第三部分：接口层（对应 JS 版的 server.js）
# ============================================================
# 这一层只管"外面怎么访问"，一行 SQL 都不写。
# 它不知道数据存在哪、是不是 SQLite —— 只知道调上面那些函数。
# ============================================================


# ============================================================
# 【Python 新语法 ⑱】class 和继承
# ============================================================
#
# C 里没有类。类 = 「一堆函数 + 它们共享的数据」打包在一起。
#
# 这一行：class Handler(BaseHTTPRequestHandler)
#           └─┬──┘        └────────┬─────────┘
#          我定义的名字        我继承自它
#
# 意思是：Handler 这个类，把 BaseHTTPRequestHandler 的能力全学会了，
# 然后我在它的基础上改几处。
#
# 改哪儿？—— 关键在【方法名约定】：
#   Python 的 http.server 会检查你类里有没有叫 do_GET 的方法，
#   有的话，收到 GET 请求就自动调用它。
#
#   所以：
#     def do_GET     → 处理 GET 请求
#     def do_POST    → 处理 POST 请求
#     def do_PATCH   → 处理 PATCH 请求
#     def do_DELETE  → 处理 DELETE 请求
#
#   这跟 JS 版完全不一样！JS 里是一个大 if：
#       if (method === 'GET' && path === '/todos') { ... }
#   Python 里是"你的方法名叫什么，就负责处理什么请求"。
# ============================================================
class Handler(BaseHTTPRequestHandler):

    # 这个类属性会被写进 HTTP 响应头，告诉对方"我是谁"
    server_version = "TodoPy/1.0"

    # ========================================================
    # 【Python 新语法 ⑲】self 是什么
    # ========================================================
    # 类里面每个方法的第一个参数必须是 self，代表"这个对象自己"。
    #
    # 类比 C：你写一个结构体函数，第一个参数总是传那个结构体的指针：
    #
    #     void handler_do_GET(Handler *self) { ... }
    #
    # Python 把这件事变成了自动的：调用时不用传，但定义时要写。
    # 方法里访问自己的东西，就写 self.xxx。
    # ========================================================

    def log_message(self, fmt, *args):
        """覆盖父类的日志方法，把默认的啰嗦格式换成清爽一行。

        【Python 新语法 ⑳】*args 是什么
            *args 表示"后面的参数个数不定，全收进一个元组"。
            C 里对应的是 ... 可变参数（要配 va_list，很麻烦）。
            Python 一句话搞定。
        """

        # args[0] 是请求行（如 'GET /todos HTTP/1.1'），args[1] 是状态码
        # 【Python 新语法 ㉑】f-string：字符串前面加 f，花括号里能放变量
        #
        #   f"  {self.command}"   ← 把 self.command 的值嵌进去
        #
        # C 里对应的是 printf("%s", self->command)，还要自己配格式符。
        # 【Python 新语法 ㉒】:6 是"至少占 6 个字符宽，不够补空格"
        #   用于对齐，让日志看起来整齐。
        status = args[1] if len(args) > 1 else ""
        print(f"  {self.command:6} {self.path:22} -> {status}")

    def _send(self, status, data):
        """发一个 JSON 响应。下划线开头表示"内部用的"。

        【Python 新语法 ㉓】下划线前缀是约定
            _send 前面的下划线意思是"这是内部函数，外面别直接调"。
            跟 Python 的大写常量一样，是给人看的约定，不强制。

        对应 JS 版 server.js 里的 sendJson()。
        """

        # 【Python 新语法 ㉔】json.dumps 的三个关键参数
        #
        #   json.dumps(data)               → 把字典转成 JSON 字符串
        #   ensure_ascii=False             → 中文不要转成 \u770b 这种，直接写中文
        #   .encode("utf-8")               → 把字符串转成字节（网络只能传字节）
        #
        # 对比 JS：JSON.stringify(data)，中文默认就是原样输出。
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")

        # send_response 写入状态码（200 / 404 / 500 ...）
        self.send_response(status)

        # 告诉对方"我发的是什么类型的内容"
        self.send_header("Content-Type", "application/json; charset=utf-8")

        # 告诉对方"内容有多长"（字节数）
        # 【Python 新语法 ㉕】len() 和 C 的 strlen 不一样
        #   C 的 strlen 数到 '\0' 为止，只对字符串有效
        #   Python 的 len() 什么都能数：字符串、列表、字典、字节...
        self.send_header("Content-Length", str(len(body)))

        # 允许别的页面调这个接口（桌面窗口是 file:// 协议，算跨域）
        self.send_header("Access-Control-Allow-Origin", "*")

        # 空一行，表示"响应头到此结束，下面是内容"
        # 这一步不能省，省了对方解析不出来
        self.end_headers()

        # 真正把内容写出去
        # 【Python 新语法 ㉖】self.wfile 是"往客户端写"的流
        #   C 里对应的是 write(fd, buf, len) 那种底层调用
        self.wfile.write(body)

    def _read_json(self):
        """把请求体读出来，解析成字典。

        对应 JS 版的 readJsonBody()。
        """

        # 【Python 新语法 ㉗】or 运算的"短路"用法
        #
        #   self.headers.get("Content-Length") or 0
        #
        # 如果 .get() 返回 None（没有这个头），就取 0。
        # 因为 None or 0 的结果是 0。
        #
        # 等价于 JS 的：self.headers.get(...) || 0
        length = int(self.headers.get("Content-Length") or 0)

        # 没有内容就直接返回空字典 {}
        if not length:
            return {}

        # 读出这么多字节，再按 utf-8 解码成字符串
        raw = self.rfile.read(length).decode("utf-8")

        # ====================================================
        # 【Python 新语法 ㉘】try / except —— 对应 C 里没有的"异常"
        # ====================================================
        # C 里出错只能靠返回值（-1、NULL）或全局变量 errno，
        # 调用方很容易忘记检查。
        #
        # Python 用"异常"：出错就"抛出"，一路往上跳，
        # 直到有人用 try/except 接住。
        #
        # 这里：JSON 格式不对时，json.loads 会抛 JSONDecodeError，
        # 我们接住它，改成抛我们自己的 ValueError。
        # ====================================================
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise ValueError("bad json")

    def do_OPTIONS(self):
        """浏览器发 PATCH/POST 带 JSON 之前，会先发个 OPTIONS 问一句
        "我能这么发吗"。这里回答"可以"。

        状态码 204 = 成功，但没有内容要返回。
        """

        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS"
        )
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ========================================================
    # 路由开始：每个 do_XXX 是一个入口
    # ========================================================

    def do_GET(self):
        """处理所有 GET 请求：看列表、或者拿首页 HTML。"""

        # 【Python 新语法 ㉙】urlparse 拆 URL
        #
        #   '/todos?all=1'  拆成
        #   path = '/todos'
        #   query = 'all=1'
        #
        # 为什么要拆？因为路由匹配只看 path。
        # 不拆的话 path 会是 '/todos?all=1'，跟 '/todos' 对不上，永远 404。
        parsed = urlparse(self.path)
        path = parsed.path

        # --------------------------------------------------
        # 路由 1：GET /  → 把 index.html 发出去
        # --------------------------------------------------
        if path in ("/", "/index.html"):

            # 【Python 新语法 ㉚】try / except FileNotFoundError
            # 文件不存在时不崩溃，而是回一个 404。
            try:
                # "rb" = read binary（二进制读），因为要原样发字节
                with open("index.html", "rb") as f:
                    html = f.read()
            except FileNotFoundError:
                return self._send(404, {"error": "找不到 index.html"})

            # 发 HTML（不是 JSON，所以不走 _send）
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

            # 【Python 新语法 ㉛】return 的作用变了
            # 在处理函数里，return 表示"这件事处理完了，别再往下走了"。
            # 不写 return 的话，代码会继续执行到下面那些 if 里去。
            return

        # --------------------------------------------------
        # 路由 2：GET /todos  → 看列表
        # --------------------------------------------------
        if path == "/todos":
            # 【Python 新语法 ㉜】parse_qs 拆参数
            #   'all=1'  →  {'all': ['1']}
            #   值是列表，因为参数可以重复（?tag=a&tag=b）
            #
            # 【Python 新语法 ㉝】.get(键, 默认值)
            #   取到了就返回它的值；没取到就返回默认值，不会报错。
            #   C 里没有这个，要自己写 if (found) ...
            #
            # [0] 取列表第一个；== "1" 比较，得到 True/False
            all_todos = parse_qs(parsed.query).get("all", ["0"])[0] == "1"
            return self._send(200, list_todos(all_todos))

        # --------------------------------------------------
        # 兜底：上面都没匹配上
        # --------------------------------------------------
        return self._send(404, {"error": f"没有这个接口：GET {path}"})

    def do_POST(self):
        """处理 POST 请求：新建一条待办。"""

        path = urlparse(self.path).path

        if path != "/todos":
            return self._send(404, {"error": f"没有这个接口：POST {path}"})

        # 读请求体。如果 JSON 格式坏了，_read_json 会抛 ValueError
        try:
            body = self._read_json()
        except ValueError:
            # 【重点】坏 JSON 是"你传错了"，回 400（客户端错），
            # 不是 500（服务器崩了）。这是新手很容易搞错的地方。
            return self._send(400, {"error": "请求体不是合法的 JSON"})

        # 【Python 新语法 ㉞】链式调用 + 默认值容错
        #   body.get("title")    → 没有 title 这个键时返回 None
        #   or ""                → None 换成空字符串
        #   str(...)             → 保证一定是字符串
        #   .strip()             → 去掉首尾空格
        #
        # 这一串是"不管用户传什么鬼，我都能得到一个安全的字符串"。
        title = str(body.get("title") or "").strip()

        # 后端校验：不能为空、不能太长
        # 注意：前端的 maxlength 是可以被绕过的（curl 一下就行），
        # 所以后端必须自己再查一遍。
        if not title:
            return self._send(400, {"error": "title 不能为空"})
        if len(title) > 100:
            return self._send(400, {"error": "title 最多 100 个字"})

        # 201 = Created（新建成功）。新建成功用 201 而不是 200，这是语义约定。
        return self._send(201, create_todo(title))

    def do_PATCH(self):
        """处理 PATCH 请求：打勾 / 取消打勾。

        URL 长这样：PATCH /todos/3/done
        要把里面的 3 抠出来。
        """

        path = urlparse(self.path).path

        # 【Python 新语法 ㉟】正则 re.match
        #
        #   r"^/todos/(\d+)/done$"
        #    r""        → 原始字符串，反斜杠不转义（写 \d 用）
        #    ^          → 开头
        #    \d+        → 一个或多个数字
        #    (...)      → 捕获这一小段
        #    $          → 结尾
        #
        # 匹配成功返回一个对象，失败返回 None。
        m = re.match(r"^/todos/(\d+)/done$", path)
        if not m:
            return self._send(404, {"error": f"没有这个接口：PATCH {path}"})

        # m.group(1) 就是括号里抠出来的那段，比如 "3"
        # int(...) 转成整数
        todo_id = int(m.group(1))

        try:
            body = self._read_json()
        except ValueError:
            return self._send(400, {"error": "请求体不是合法的 JSON"})

        # 【Python 新语法 ㊱】is False 和 == False 的区别
        #
        #   body.get("done") is False  → 严格判断"是不是 False 这个值本身"
        #   如果传的是 0 或者 "false"，这里不算 False。
        #
        # 所以：
        #   传 {"done": false}  → done = 0（取消打勾）
        #   不传、或者传别的  → done = 1（打勾）
        done = 0 if body.get("done") is False else 1

        # set_done 返回 False 说明没这个 id
        if not set_done(todo_id, done):
            return self._send(404, {"error": f"没有 id={todo_id} 这条待办"})

        return self._send(200, {"ok": True, "id": todo_id, "done": done})

    def do_DELETE(self):
        """处理 DELETE 请求：真删除一条。"""

        path = urlparse(self.path).path

        # URL 是 /todos/3，没有 /done
        m = re.match(r"^/todos/(\d+)$", path)
        if not m:
            return self._send(404, {"error": f"没有这个接口：DELETE {path}"})

        todo_id = int(m.group(1))

        if not delete_todo(todo_id):
            return self._send(404, {"error": f"没有 id={todo_id} 这条待办"})

        return self._send(200, {"ok": True, "deleted": todo_id})


# ============================================================
# 第四部分：启动
# ============================================================


def main():
    """建表 + 打印启动信息 + 开始监听。"""

    # 先确保表存在，否则第一次运行时查表会报错
    init_db()

    print(f"\n待办后端（注释版）已启动")
    print(f"  本机打开： http://localhost:{PORT}")
    print(f"  数据库：   {DB}")
    print(f"  停止：     Ctrl + C\n")

    # ========================================================
    # 【Python 新语法 ㊲】这一串是什么
    # ========================================================
    #
    #   HTTPServer(("0.0.0.0", PORT), Handler)
    #               └────┬────┘   └──┬──┘
    #               地址+端口      用哪个类处理
    #
    #   "0.0.0.0" 意思是"所有网卡都收"。
    #   如果写 "127.0.0.1"，就只有本机能访问，局域网里别人也连不上。
    #
    #   .serve_forever() 意思是"一直跑，别停"。
    #   这个函数不会返回 —— 直到你按 Ctrl+C。
    #
    #   对应 JS 版的 server.listen(PORT, callback)。
    # ========================================================
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


# ============================================================
# 【Python 新语法 ㊳】最后这两行是什么
# ============================================================
#
#   if __name__ == "__main__":
#
# __name__ 是 Python 自动给每个文件设的变量：
#   - 你直接运行这个文件 → __name__ 等于 "__main__"
#   - 这个文件被别人 import 进去 → __name__ 等于文件名
#
# 所以这句话的意思是：**"只有直接运行我时才启动服务器"**。
# 如果别人 import 我这个文件来用里面的函数，就不该启动服务器。
#
# C 里对应的是 main() 函数 —— 但 C 的 main 是被链接器找的，
# Python 这个是自己判断的，更灵活（一个文件可以既能跑又能被 import）。
# ============================================================
if __name__ == "__main__":
    main()

// ============================================================
// todo-c-demo.c —— 把待办后端「用 C 重写一遍」，用来对照理解
// ============================================================
//
// 先说清楚三件事：
//
//   1. 这不是原来的后端。原后端是 Node.js + HTTP 服务器；C 要写网络
//      得用 socket 库（Windows 上是 winsock），那是另一个课题。
//
//   2. 这里重写的是「数据层 + 业务逻辑」—— 也就是 db.js 全部，
//      加上 server.js 里那五个路由做的事。这部分跟语言无关。
//
//   3. 数据库换成了内存数组（C 里没有 node:sqlite 这种内置数据库），
//      所以关掉程序数据就没了。行为和原后端一致，只是不落盘。
//
// 编译：gcc -std=c99 -Wall -Wextra -O2 -o todo-c-demo.exe todo-c-demo.c
// 运行：./todo-c-demo.exe

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MAX_TODOS 100          // C 的数组要有上限，JS 的数组不用
#define TITLE_MAX 100

// ------------------------------------------------------------
// ① 数据形状：struct  vs  JS 的对象
// ------------------------------------------------------------
// JS 版是一张表，每个字段一列：
//     id INTEGER / title TEXT / done INTEGER / created_at TEXT
//
// C 里「一行数据」就是一个 struct：
typedef struct {
    int  id;
    char title[TITLE_MAX + 1];   // +1 是给结尾的 '\0'
    int  done;                   // 0 没做，1 完成（跟 JS 版一样用整数）
    char created_at[32];
} Todo;

// JS 版的「数据库」是 todo.db 文件；这里用一个数组顶替
static Todo todos[MAX_TODOS];
static int  todo_count = 0;      // 现在有几条 —— C 的数组不会自己记长度
static int  next_id    = 1;      // 对应 SQL 的 AUTOINCREMENT

// ------------------------------------------------------------
// ② listTodos —— 对应 db.js 的 listTodos()
// ------------------------------------------------------------
// JS 里是这样：
//     const sql = all
//       ? `SELECT ... FROM todos ORDER BY done ASC, id DESC`
//       : `SELECT ... FROM todos WHERE done = 0 ORDER BY id DESC`;
//     return db.prepare(sql).all();
//
// C 里没有 SQL，同一条过滤规则就是一个 if：
int listTodos(int all, Todo *out) {
    int n = 0;
    // 「新的在前」= 倒着扫（对应 JS 的 ORDER BY id DESC）
    for (int i = todo_count - 1; i >= 0; i--) {
        if (!all && todos[i].done) continue;   // ← 这一句就是 WHERE done = 0
        out[n++] = todos[i];
    }
    return n;                                  // 返回几条
}

// ------------------------------------------------------------
// ③ createTodo —— 对应 db.js 的 createTodo()
// ------------------------------------------------------------
Todo *createTodo(const char *title) {
    if (todo_count >= MAX_TODOS) return NULL;  // C 的数组会满，JS 不会

    Todo *t = &todos[todo_count++];
    t->id   = next_id++;
    t->done = 0;                               // 新建的一定是「没做」
    snprintf(t->title, sizeof(t->title), "%s", title);

    // JS 一行 new Date().toISOString()，C 要三行
    time_t now = time(NULL);
    struct tm *lt = localtime(&now);
    if (lt) strftime(t->created_at, sizeof(t->created_at), "%Y-%m-%dT%H:%M:%S", lt);
    else    t->created_at[0] = '\0';

    return t;
}

// ------------------------------------------------------------
// ④ setDone —— 对应 db.js 的 setDone()
// ------------------------------------------------------------
// JS：UPDATE todos SET done = ? WHERE id = ?  一行搞定，返回 changes
// C ：得自己循环找
int setDone(int id, int done) {
    for (int i = 0; i < todo_count; i++) {
        if (todos[i].id == id) {
            todos[i].done = done;
            return 1;                          // ← 对应 JS 的 changes > 0
        }
    }
    return 0;                                  // 没找到 → server.js 里回 404
}

// ------------------------------------------------------------
// ⑤ deleteTodo —— 对应 db.js 的 deleteTodo()
// ------------------------------------------------------------
int deleteTodo(int id) {
    for (int i = 0; i < todo_count; i++) {
        if (todos[i].id == id) {
            // C 里删数组元素，要自己把后面的往前挪
            for (int j = i; j < todo_count - 1; j++) todos[j] = todos[j + 1];
            todo_count--;
            return 1;
        }
    }
    return 0;
}

// ------------------------------------------------------------
// ⑥ 显示 —— 对应前端 index.html 干的活
// ------------------------------------------------------------
void showList(int all) {
    Todo buf[MAX_TODOS];
    int n = listTodos(all, buf);

    printf("\n");
    if (n == 0) {
        printf("  （一条都没有）\n");
    } else {
        printf("  %-4s %-30s %s\n", "id", "内容", "状态");
        printf("  ---------------------------------------------\n");
        for (int i = 0; i < n; i++) {
            printf("  %-4d %-30s %s\n", buf[i].id, buf[i].title,
                   buf[i].done ? "[已完成]" : "未完成");
        }
    }
    printf("\n");
}

// ------------------------------------------------------------
// ⑦ 路由分派 —— 对应 server.js 里的 if (method === 'GET' && pathname === ...)
// ------------------------------------------------------------
// JS 里每个路由是一段 if；C 里这里就是一个 switch。
// 注意：真实后端里 method/path 是从网络请求里读出来的，
//       这里是从键盘输入的，但分派的方式一模一样。

int main(void) {
    char line[256];

    printf("===== 待办事项（C 版，对照 JS 用）=====\n");

    while (1) {
        printf("\n  1) 加一条   2) 打勾   3) 看列表   4) 看全部   5) 删除   0) 退出\n  > ");
        fflush(stdout);

        if (!fgets(line, sizeof(line), stdin)) break;
        line[strcspn(line, "\r\n")] = '\0';

        if (strcmp(line, "0") == 0) {
            break;

        } else if (strcmp(line, "1") == 0) {
            // 对应 POST /todos
            printf("  写内容（最多 %d 字）：", TITLE_MAX);
            fflush(stdout);
            char buf[256];
            if (!fgets(buf, sizeof(buf), stdin)) break;
            buf[strcspn(buf, "\r\n")] = '\0';

            if (buf[0] == '\0') {
                printf("  [400] title 不能为空\n");       // 对应 sendJson(res, 400, ...)
            } else {
                Todo *t = createTodo(buf);
                if (t) printf("  [201] 建好了，id=%d\n", t->id);   // 对应 201
                else   printf("  [500] 数组满了\n");
            }

        } else if (strcmp(line, "2") == 0) {
            // 对应 PATCH /todos/:id/done
            printf("  要打勾的 id：");
            fflush(stdout);
            char buf[64];
            if (!fgets(buf, sizeof(buf), stdin)) break;
            int id = atoi(buf);
            if (setDone(id, 1)) printf("  [200] 已打勾\n");
            else                printf("  [404] 没有 id=%d 这条\n", id);  // 对应 404

        } else if (strcmp(line, "3") == 0) {
            // 对应 GET /todos
            showList(0);

        } else if (strcmp(line, "4") == 0) {
            // 对应 GET /todos?all=1
            showList(1);

        } else if (strcmp(line, "5") == 0) {
            // 对应 DELETE /todos/:id
            printf("  要删除的 id：");
            fflush(stdout);
            char buf[64];
            if (!fgets(buf, sizeof(buf), stdin)) break;
            int id = atoi(buf);
            if (deleteTodo(id)) printf("  [200] 已删除 id=%d\n", id);
            else                printf("  [404] 没有 id=%d 这条\n", id);

        } else {
            printf("  [404] 没有这个操作\n");   // 对应兜底 404
        }
    }

    printf("\n  退出。\n");
    return 0;
}

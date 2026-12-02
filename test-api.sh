#!/usr/bin/env bash
# ============================================================
# test-api.sh —— 用命令行把每个接口都敲一遍
#
# 用法：
#   1. 另开一个终端，进入这个目录，运行 node server.js
#   2. 再开一个终端，回到这个目录，运行 bash test-api.sh
#
# 说明：脚本会自己记下新建的 id，不会写死数字，所以可以反复运行。
#      跑完会把自己建的测试数据删掉，不留垃圾。
# ============================================================

B=http://localhost:3000
J='Content-Type: application/json'

# 新建一条，把返回里的 id 抓出来。
# 注意数据是走 stdin 送进去的（--data-binary @-）：直接把中文写在命令行参数里，
# Windows 的 curl 会按系统编码转一手，中文会变乱码；走 stdin 就没有这个问题。
new() {
  printf '{"title":"%s"}' "$1" \
    | curl -s -X POST $B/todos -H "$J" --data-binary @- \
    | sed -n 's/.*"id":\([0-9][0-9]*\).*/\1/p'
}

echo "=== 0. 后端活着吗 ==="
# 状态码用变量接住再 echo：把中文塞进 curl 的 -w 参数里，Windows 下会变乱码
CODE=$(curl -s -o /dev/null -w '%{http_code}' $B/)
if [ "$CODE" != "200" ]; then
  echo "连不上（HTTP $CODE）——先另开终端运行 node server.js"
  exit 1
fi
echo "首页 HTTP $CODE，后端活着"

echo
echo "=== 1. 建两条 ==="
ID1=$(new "看一章线代")
ID2=$(new "打一把瓦")
echo "建好了：id=$ID1  id=$ID2"

echo
echo "=== 2. 看列表（两条都在，新的在前）==="
curl -s $B/todos; echo

echo
echo "=== 3. 给 id=$ID1 打勾 ==="
curl -s -X PATCH $B/todos/$ID1/done; echo

echo
echo "=== 4. 再看列表（那条应该消失了，doneCount 变 1）==="
curl -s $B/todos; echo

echo
echo "=== 5. 加 ?all=1（刚才那条还在，只是 done=1）==="
curl -s "$B/todos?all=1"; echo

echo
echo "=== 6. 取消打勾，让它回来 ==="
curl -s -X PATCH $B/todos/$ID1/done -H "$J" -d '{"done":false}'; echo
curl -s $B/todos; echo

echo
echo "=== 7. 真删除 id=$ID2 ==="
curl -s -X DELETE $B/todos/$ID2; echo

echo
echo "=== 8. 出错的情况（只看状态码，期望 400/404）==="
printf '空 title          → '
curl -s -o /dev/null -w '%{http_code}\n' -X POST $B/todos -H "$J" -d '{"title":"   "}'
printf '超过 100 字        → '
curl -s -o /dev/null -w '%{http_code}\n' -X POST $B/todos -H "$J" -d "{\"title\":\"$(printf 'x%.0s' $(seq 1 101))\"}"
printf '不存在的 id       → '
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH $B/todos/999999/done
printf '不存在的接口      → '
curl -s -o /dev/null -w '%{http_code}\n' $B/nothing-here
printf '坏掉的 JSON       → '
curl -s -o /dev/null -w '%{http_code}\n' -X POST $B/todos -H "$J" -d 'not-json'

echo
echo "=== 9. 收尾：删掉本次剩下的测试数据 ==="
curl -s -X DELETE $B/todos/$ID1 > /dev/null
echo "已删除 id=$ID1"
echo
echo "全部跑完了。数据库里现在剩："
curl -s "$B/todos?all=1"; echo

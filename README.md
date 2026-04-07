# Claude Bar

Ubuntu 下的 Claude 通知栏 MVP，基于 PySide6。

## 功能
- 本地托盘常驻
- 接收 Claude hook 事件
- 自定义 toast 弹窗
- 查看通知详情与历史
- 标记已读
- SQLite 本地持久化

## 运行
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
claude-bar
```

应用启动后会在本地监听 `127.0.0.1:45871/events`。

## 手动测试
```bash
curl -X POST http://127.0.0.1:45871/events \
  -H 'Content-Type: application/json' \
  -d '{
    "title": "Claude finished",
    "summary": "MVP toast arrived.",
    "body": "This is a longer message shown in the detail window.",
    "event_type": "task_complete"
  }'
```

## Claude hook 脚本
可以把 `scripts/claude_hook_notify.py` 配到 Claude hook，让 Claude 在会话完成后把事件发给本地应用。

示例思路：
- Claude hook 触发
- 把 hook payload 通过 stdin 传给 `python scripts/claude_hook_notify.py`
- 脚本将其转发到本地 `claude-bar`

你也可以用环境变量控制：
- `CLAUDE_BAR_PORT`
- `CLAUDE_BAR_SHARED_SECRET`

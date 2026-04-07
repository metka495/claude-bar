# Claude hook 对接示例

下面是一个最小思路，不绑定特定 hook 配置格式。

## 目标
当 Claude 某个 hook 事件触发时：
1. hook payload 输出为 JSON
2. JSON 传给 `scripts/claude_hook_notify.py`
3. 本地 Claude Bar 收到事件并弹窗

## 示例命令
```bash
python /absolute/path/to/claude-bar/scripts/claude_hook_notify.py
```

该脚本从 `stdin` 读取 JSON，例如：

```json
{
  "hook_event_name": "Stop",
  "title": "Claude finished",
  "summary": "The current response is complete.",
  "message": "Full message body here.",
  "session_id": "abc123"
}
```

## 环境变量
可选：

```bash
export CLAUDE_BAR_PORT=45871
export CLAUDE_BAR_SHARED_SECRET=your-secret
```

如果设置了 `CLAUDE_BAR_SHARED_SECRET`，桌面应用配置里也要设置同一个值。

## 建议
MVP 阶段先只接一个最明确的完成事件，跑通链路后再扩展失败、中断、确认等事件。

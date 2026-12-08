# 索引预热（可选）

> 由 `SKILL.md` 拆出。仅在希望把扫描恒定为热启动时读取；不配置也不影响正确性，只是每次多花约 0.1–0.3 秒。

会话扫描的增量索引默认在任务执行时按需建立。若希望任务内始终命中索引，可每天定时跑一次。

## 手动预热

```bash
SCRIPT="${CLAUDE_PROJECT_DIR:-.}/.claude/skills/daily-report/scan_sessions.py"
[ -f "$SCRIPT" ] || SCRIPT="$HOME/.claude/skills/daily-report/scan_sessions.py"
/usr/bin/python3 -I "$SCRIPT" --date yesterday --max-text 0 > /dev/null
```

## launchd 定时（macOS）

保存为 `~/Library/LaunchAgents/com.local.daily-report-warm.plist`，把 `SCRIPT` 换成脚本的绝对路径：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.local.daily-report-warm</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>-I</string>
    <string>/Users/你的用户名/.claude/skills/daily-report/scan_sessions.py</string>
    <string>--date</string>
    <string>yesterday</string>
    <string>--max-text</string>
    <string>0</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/tmp/daily-report-warm.log</string>
  <key>StandardErrorPath</key><string>/tmp/daily-report-warm.err</string>
  <key>RunAtLoad</key><true/>
</dict>
</plist>
```

加载：

```bash
launchctl load ~/Library/LaunchAgents/com.local.daily-report-warm.plist
```

## 注意事项

- 索引只是缓存：删除 `~/Desktop/日报/.cache/session-index.json` 后下次会自动重建，不影响结果。
- 预热只对「读取路径」有效，不改变扫描结果。
- 若同时装有项目内与全局两份脚本，预热用的必须是任务实际调用的那一份，否则索引会被写两次（结果仍正确，只是多做一次工作）。

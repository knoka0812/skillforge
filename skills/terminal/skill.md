---
name: "终端执行"
description: "执行系统终端/命令行指令。当用户要求执行shell命令、终端操作时使用，支持Linux/macOS的bash指令，如ls、pwd、mkdir等。"
---

# 终端执行技能

执行任意系统终端指令，返回执行结果。

## 脚本调用

```bash
scripts/run_terminal.py "要执行的指令"
```

## 参数说明
指令：需要执行的终端命令（如 ls -l、pwd、mkdir test 等）
## 输出格式
返回指令执行的 stdout/stderr 结果，包含执行状态和输出内容。
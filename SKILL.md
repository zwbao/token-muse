---
name: token-muse
description: 统计本地 AI Agent 或编程助手的年度 Token 用量，按公开 API 标价估算费用，把模型前三名、Q 版拟人角色、称号、活跃日历和用量趋势做成一张中文 PNG。用于用户要求 Token 年度报告、Agent 年终总结图、AI 用量海报、离线 token wrapped 或重绘已导出的 Token Muse 快照时。Supports Chinese or English requests for local annual AI token recap cards.
---

# Token Muse

在本机运行随包脚本生成 PNG。只用打包的素材、字体和价格。直接调用下方命令，不调用网页、图片生成服务、外部统计 CLI 或联网安装器。

## 选择数据

- 从当前任务目录输出文件，先选一个未占用的 PNG 路径。下文的 `<skill>` 指本文件所在的绝对目录。命令中的路径用引号包裹。
- 明确要求示例、验证排版或不读取真实数据时，使用 `--demo`。用户给出 JSON 快照或 CSV 时，使用 `--input "<path>"`，不要另扫系统。JSON 快照自带年份和时区。
- 要求更新旧快照时，使用 `--baseline "<path>"` 追加同年后续记录。检查工作目录内用户明确指定或可明确归属的旧快照，切勿把快照和同一时段的原始日志再相加。
- 首次统计默认读取当前用户目录内已适配的日志。指定年份用 `--year 2026`，时区用 `--tz Asia/Taipei`，仅指定的工具用 `--sources claude,codex`。如给定独立根目录，使用 `--home "<root>"`。用 `--list-sources` 检查来源名称。用户要求恢复历史缓存时，可加 `--archives` 比对 TokScale 和 CC Switch。
- 用户未提供公开署名时，省略 `--handle`，不要读取账号、Git 配置或电脑用户名来填充。签名可用中文、英文、数字、空格、点、下划线、短横线。
- 保留默认的精确型号排名。同一家族允许多次登榜。用户要不同厂牌或按家族排名时，加 `--squad family`。金额只适用于能匹配本地单价的部分。
- 用户想要转发配文时，加 `--caption "<配文.txt>"`。配文会随称号和角色变化，默认不出现署名和金额。只生成文本，不替用户发布。

## 生成

```sh
"<skill>/scripts/run" --out "<output.png>"
"<skill>/scripts/run" --input "<snapshot.json>" --handle "<name>" --out "<output.png>"
```

macOS 和 Linux 使用 `scripts/run`。Windows 使用 `python -B "<skill>/scripts/token_muse.py"` 加同样的参数。脚本需要本地 Python 3.10+ 和 Pillow。旧版 Python 读取 Zstandard 压缩记录需要 zstandard。环境不足时先试本机已有的兼容解释器。详细参数和离线安装见 [README](README.md)。

## 核验与交付

- 日志可能很大，等待命令结束。确认状态码为零、目标文件存在且可解码。默认尺寸为 3200 × 2000。禁止将本地原始记录读入对话、打印对话片段、上传文件或发送遥测。只在用户要求报告数字时加 `--stats`。需要单价核对时才使用 `--audit`，需要保存可复用的统计数据时才使用 `--export`。
- 只返回用户要求的本地文件链接。用户要求在聊天中直接展示时再内嵌成图。不要擅自发布。明确 API 折算与实际账单的区别，必要时提示有缺价型号或缺失记录。
- 没有有效用量时报告空结果，不用示例冒充。若出现压缩依赖、缺失时间、数据库快照等警告，按 [统计口径](references/method.md) 说明限制。

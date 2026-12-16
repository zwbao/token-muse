---
name: token-muse
description: 统计本地 AI Agent 或编程助手的年度 Token 用量，按公开 API 标价估算费用，把模型前三名、Q 版拟人角色、称号、活跃日历和用量趋势做成一张中文 PNG。用于用户要求 Token 年度报告、Agent 年终总结图、AI 用量海报、离线 token wrapped 或重绘已导出的 Token Muse 快照时。Supports Chinese or English requests for local annual AI token recap cards.
---

# Token Muse

在本机运行随包脚本生成 PNG。统计、计价和出图只用本机日志与随包素材、字体、价格，不调用网页、图片生成服务、外部统计 CLI 或联网安装器。

## 首次安装并出图

- 用户同时要求安装和生成图片时，完成安装后直接使用安装目录中的脚本生成图片。无需等待下一轮识别技能，也无需让用户自己敲命令。已经安装时复用现有目录。
- 本仓库根目录包含 `SKILL.md`。下文的 `<skill>` 指安装后本文件所在的绝对目录。使用 Codex 的 skill-installer 时可传 `--repo zwbao/token-muse --path . --name token-muse --method download`。若下载超时或出现 `IncompleteRead`，改用 `--method git`，也可浅克隆本仓库到空的技能目录。离线安装只用本地完整包。
- 首次安装后，在读取记录前用本机的 Python 运行 `python3 -I -B "<skill>/check_install.py"`（Windows 使用 `py -3`）。该检查无需第三方库，不读取日志或联网。
- 若检查提示缺少脚本或图集，可能是 Git 只检出了根目录。确认是此次新装的原仓库，工作区干净且 `git -C "<skill>" config --bool core.sparseCheckout` 返回 `true`。允许联网安装时可运行 `git -C "<skill>" sparse-checkout disable` 补全，再检查一次。也可在空目录解压完整的发布包。保留已有安装和个人文件。
- 先查找本机已有的兼容 Python。仅在用户要求安装且缺少依赖时，在安装目录单独创建 `.venv`，用其中的 Python 按 `requirements.txt` 安装依赖。用户要求离线安装时，只使用本机现有包或离线安装包。准备环境后再读取日志。

## 选择数据

- 在当前任务目录中选一个未占用的 PNG 路径。命令中的路径用引号包裹。
- 明确要求示例、验证排版或不读取真实数据时，使用 `--demo`。用户给出 JSON 快照或 CSV 时，使用 `--input "<path>"`，不要另扫系统。JSON 快照自带年份和时区。
- 要求更新旧快照时，使用 `--baseline "<path>"` 追加同年后续记录。检查工作目录内用户明确指定或可明确归属的旧快照，切勿把快照和同一时段的原始日志再相加。
- 首次统计默认读取当前用户目录内已适配的日志。指定年份用 `--year 2026`，时区用 `--tz Asia/Taipei`，仅指定的工具用 `--sources claude,codex`。如给定独立根目录，使用 `--home "<root>"`。用 `--list-sources` 检查来源名称。用户要求恢复历史缓存时，可加 `--archives` 比对 TokScale 和 CC Switch。
- 用户未提供公开署名时，省略 `--handle`，不要读取账号、Git 配置或电脑用户名来填充。签名可用中文、英文、数字、空格、点、下划线、短横线。
- 保留默认的精确型号排名。同一家族允许多次登榜。默认二维码只链接到 GitHub 仓库的安装说明，扫码后把 README 顶部的一句话发给 Codex。要求去掉二维码、推广或仓库链接时加 `--no-qr`。不要另行生成二维码或上传数据。用户要不同厂牌或按家族排名时，加 `--squad family`。金额只适用于能匹配本地单价的部分。
- 仅想看角色时用 `--gallery --scale 1 --out "<characters.png>"`，仅想核对内置价表时用 `--coverage`，两者都不扫描用户日志。称号由用量和使用风格两部分组成，规则见[称号与计价](references/guide.md)。
- 用户想要转发配文时，加 `--caption "<配文.txt>"`。配文会随称号和角色变化，默认不出现署名和金额。只生成文本，不替用户发布。

## 生成

```sh
sh "<skill>/scripts/run" --out "<output.png>"
sh "<skill>/scripts/run" --input "<snapshot.json>" --handle "<name>" --out "<output.png>"
```

macOS 和 Linux 使用 `sh` 启动，兼容解压后没有可执行权限的脚本。Windows 使用安装环境中的 Python 执行 `python -B "<skill>/scripts/token_muse.py"`，参数相同。脚本需要本地 Python 3.10+ 和 Pillow 10+。Python 3.14 之前读取 Zstandard 压缩记录需要 zstandard。详细参数和离线安装见 [README](README.md)。

## 核验与交付

- 日志可能很大，等待命令结束。确认状态码为零、目标文件存在且可解码。默认尺寸为 3200 × 2000。禁止将本地原始记录读入对话、打印对话片段、上传文件或发送遥测。只在用户要求报告数字时加 `--stats`。需要单价核对时才使用 `--audit`，需要保存可复用的统计数据时才使用 `--export`。
- 只返回用户要求的本地文件链接。用户要求在聊天中直接展示时再内嵌成图。不要擅自发布。明确 API 折算与实际账单的区别，必要时提示有缺价型号或缺失记录。金额可能引用公开渠道价或历史参考价。明确标记免费的型号和没有报价的型号应分开说明。
- 没有有效用量时报告空结果，不用示例冒充。若出现压缩依赖、缺失时间、数据库快照等警告，按 [统计口径](references/method.md) 说明限制。

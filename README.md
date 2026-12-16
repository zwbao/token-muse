# Token Muse · 年度图鉴

[English](README.en.md) · [下载 Skill](https://github.com/zwbao/token-muse/releases/latest) · [统计口径](references/method.md) · [MIT](LICENSE)

**这一年，你的哪个模型戴上了皇冠？**

Token Muse 在本机读取 Claude Code、Codex、Gemini CLI 等工具的用量记录，把你的年度前三名画成一张 Q 版图鉴。可以当 Skill 调用，也可以直接在终端生成 PNG。运行时无需联网、API 密钥或网页账号。

![用模拟数据生成的 Token Muse 示例](references/example.png)

*上图完全由内置模拟数据生成。海报默认使用中文。*

- **谁站中间由用量决定。** 默认按具体型号排前三，也可合并家族。12 个家族有 20 张专属表情，另有 4 个机器人替补。
- **16 种年度称号。** 连用天数、周末偏好、模型集中度等决定你拿到「百日全勤生」「周末特攻队」还是「单推人」。配文可选，生成后由你决定是否分享。
- **看得见的使用节奏。** 热力图、月度趋势、最高用量日、连续使用、缓存复用和 API 标价估算。缺少单价的用量单独标明覆盖率。
- **支持 19 种本地来源。** 包括 OpenCode、DeepSeek Harness、Grok、Kimi Code 和 OpenClaw 等。可读取的记录取决于客户端版本与本机日志保留情况。

## 快速开始

下载 [最新版本](https://github.com/zwbao/token-muse/releases/latest) 中的 `token-muse-skill.zip` 并解压，或用 Git 克隆本仓库。

```sh
git clone https://github.com/zwbao/token-muse.git
cd token-muse
```

需要 Python 3.10+ 与 Pillow 10+。Python 3.14 起可直接读取 Zstandard 文件，较早版本还需要 zstandard。orjson 为可选的解析加速库。如果本机已有依赖，可以跳过安装。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

先用模拟数据生成一张预览，再按需读取本机日志。第二条命令中的 `sky` 是海报署名，省略 `--handle sky` 可匿名出图。

```sh
./scripts/run --demo --handle haru --out out/demo.png
./scripts/run --handle sky --out out/my-year.png
```

默认从本地当年 1 月 1 日统计到运行时刻，导出 3200 × 2000 的 PNG。若没有找到可核对的用量，程序会给出提示并退出。用 `./scripts/run --list-sources` 查看支持的工具，用 `./scripts/run --help` 查看完整参数。

<details>
<summary>Windows、离线安装和 Python 环境</summary>

Windows 可在仓库根目录用 PowerShell 运行以下命令。若系统缺少 IANA 时区库，可传 `--tz +08:00` 或安装 tzdata。部分客户端的自动发现路径因系统而异，详见[来源清单](references/method.md)。

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -B scripts\token_muse.py --demo -o out\demo.png
```

macOS 与 Linux 的启动器会查找本机已有的 Python 环境。也可用环境变量 `TOKEN_MUSE_PYTHON` 指定解释器。脚本不会自动装包。上面的常规 pip 安装需要能访问包源，在隔离机器上可先准备好相应平台的依赖包，再用本地目录安装。

```sh
.venv/bin/python -m pip install --no-index --find-links ./wheels -r requirements.txt
```

</details>

## 装成 Skill

将发布包里的 `token-muse` 目录放到 `~/.codex/skills/` 或其他兼容客户端的技能目录。也可以直接在目标目录克隆。请在最终安装位置准备依赖，虚拟环境请勿跨目录搬运。

```sh
git clone https://github.com/zwbao/token-muse.git ~/.codex/skills/token-muse
```

重新加载技能后即可输入以下请求。

> 请用 $token-muse 把今年的用量做成一张图。署名 sky，只统计 Claude Code 和 Codex，保留一份可以重画的本地快照。

## 最常用的命令

```sh
# 只扫描两个工具，附带可重绘的统计快照和逐型号美元折算表
./scripts/run --year 2026 --tz Asia/Taipei --sources claude,codex \
  --handle sky -o out/year.png --export out/usage.json --audit out/cost.csv

# 只用快照重排。同家族先合并再争夺三个角色席位，同时生成配文
./scripts/run --input out/usage.json --squad family --handle sky -o out/family.png --caption out/share.txt

# 同年增量更新，沿用原时区。基线文件保持不变
./scripts/run --baseline out/usage.json --sources claude,codex --handle sky \
  -o out/latest.png --export out/latest.json

# 在保留了历史缓存的机器上，额外比对 Claude 的 TokScale 与 CC Switch 记录
./scripts/run --archives --out out/history.png

# 指定一个包含 .claude、.codex 等子目录的独立日志根目录
./scripts/run --home "/path/to/exported-home" --year 2025 --tz +08:00 -o out/archive.png
```

| 参数 | 用途 |
| --- | --- |
| `--squad model` | 默认按具体型号排前三，重复家族可使用不同表情 |
| `--squad family` | 先合并为 Claude、GPT 等家族。下方型号排行保留原粒度 |
| `--caption` | 按称号和排名生成中文配文 TXT，不写署名和金额，也不自动发布 |
| `--scale 1/2/3` | 1600 × 1000、3200 × 2000、4800 × 3000 |
| `--until` | 指定不含端点的 ISO 时间。统计完整 2025 年可直接使用 `--year 2025` |
| `--list-sources` | 列出全部可选来源及缩写 |
| `--input` | 仅读取 JSON 快照或 CSV。两者都不会顺便扫描主目录 |
| `--rates` | 指向完整本地价表副本，四列依次为输入、缓存读取、写入、输出 |
| `--stats` | 在终端另行输出统计 JSON。默认只打印完成状态和不含日志内容的提示 |
| `--force` | 覆盖已存在的普通输出文件。默认拒绝重名 |

自定义来源可直接提供 UTF-8 CSV，每行计一次，避免把两个重叠导出拼起来。input 不含缓存读取，已经包含 cache_write。cache_write、model 可省略，价格只覆盖可识别的型号。

```csv
date,client,model,input,cache_read,cache_write,output
2025-02-01,Claude Code,claude-sonnet-4-5,1200,4000,200,320
2025-02-01,Codex,gpt-5.4,800,3200,0,130
```

```sh
./scripts/run --input sample.csv --year 2025 --tz +08:00 --out sample.png
```

## 隐私与口径

- 运行时只读本地文件。字体、角色、价表全部随包提供。没有网页、远端请求、遥测、API 密钥或运行时绘图服务。
- 想让整条工作流保持离线，直接在本地终端运行。云端助手仍可能接收你主动放入聊天的内容、工具输出或图片。
- 原始会话可能包含正文。解析时仅提取统计所需的字段，输出不包含提示词、工作区路径和会话标识。CSV 导入的 client 与命令行署名由你提供，可能出现在图上。
- 年报、明细和快照都可能反映个人习惯，建议放在源码目录之外。实付金额请查看服务商账单。图中的价格是统一费率下的可比估算，有缺价时仅统计可覆盖的部分。
- 来源范围、去重、称号、价格来源和已知限制见 [统计口径](references/method.md)。插画和字体说明见 [素材说明](references/assets.md)。

## 参与改进

欢迎提交新的日志适配器、价格修正或角色设计。反馈问题请只用模拟数据和脱敏后的格式说明。请勿粘贴原始会话、个人快照和含账号信息的截图。提交前可运行本地测试。

```sh
.venv/bin/python -B -m unittest discover -s tests -v
```

测试只使用临时构造的数据，无需线上账号。

## 许可与致谢

本项目采用 [MIT 许可](LICENSE)。随附字体按各自的 SIL Open Font License 1.1 分发。参见[插画和字体说明](references/assets.md)。

感谢 [token-wrapped](https://github.com/sleep9ull/token-wrapped) 的年度用量墙带来的灵感。

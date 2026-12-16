# Token Muse · 年度图鉴

[English](README.en.md) · [全部角色](references/characters.png) · [称号与计价](references/guide.md) · [统计口径](references/method.md) · [MIT](LICENSE)

这一年，哪个模型戴上了你的皇冠？Token Muse 把 Claude Code、Codex、Gemini CLI 等工具的本地用量记录做成一张 Q 版年度图鉴。

## 在 Codex 里生成（推荐）

打开电脑上的 Codex，复制下面这句话发给它。

```text
请帮我安装 https://github.com/zwbao/token-muse 这个 Skill，用本机记录生成我今年的 Token 图鉴。
```

首次安装可能需要联网下载 Skill 和依赖。之后，统计、计价和出图都在本机完成，默认生成一张 3200 × 2000 的 PNG。

**从朋友的图鉴扫码过来的？** 把上面这句话发给电脑上的 Codex 就行。二维码只打开这个仓库，不包含任何人的用量数据。

![用模拟数据生成的 Token Muse 示例](references/example.png)

*上图使用模拟数据。你的角色、称号和热力图会随实际用量变化。*

### 装好后，直接说你想怎么画

> 用 `$token-muse` 生成今年的年度图鉴，署名 sky，只统计 Claude Code 和 Codex。
>
> 用 `$token-muse` 按模型家族排前三，再帮我写一段分享配文。
>
> 用 `$token-muse` 画一张不带二维码的图，另外给我一份按型号列出的费用明细。

## 图鉴里有什么

- **谁戴皇冠？** 用量第一名站中间，第二和第三分列左右。默认按型号排名，也可以合并家族。[64 个家族都有自己的 Q 版角色](references/characters.png)，同一家族的不同型号可以一起登榜。
- **你是哪种玩家？** [18 档用量称号和 15 种使用风格](references/guide.md)分别计算。从「萌新报到」到「万亿俱乐部」甚至「百京造物主」，同一级也能分出「单推人」和「端水大师」。
- **这一年怎么用的？** 热力图、月度趋势、单日峰值、连用纪录和缓存复用一图看全。图上的 API 美元估算还会注明能计价的用量占比。[查看价格来源和缺价规则](references/guide.md#价格覆盖)。
- **让朋友也做一张。** 右下角默认有「扫码做同款」。想隐藏二维码，可以直接告诉 Codex。
- **支持 19 种本地来源。** 包括 OpenCode、DeepSeek Harness、Grok、Kimi Code 和 OpenClaw 等。可读取的记录取决于客户端版本与本机日志保留情况。

## 其他用法

<details>
<summary>手动安装、离线环境和 Windows</summary>

### 手动运行

下载 [最新版本](https://github.com/zwbao/token-muse/releases/latest) 中的 `token-muse-skill.zip` 并解压，或用 Git 克隆本仓库。

```sh
git clone https://github.com/zwbao/token-muse.git
cd token-muse
```

进入包含 `SKILL.md` 的目录。需要 Python 3.10+ 与 Pillow 10+。Python 3.14 起可直接读取 Zstandard 文件，较早版本还需要 zstandard。orjson 为可选的解析加速库。如果本机已有依赖，可以跳过安装。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

先用模拟数据生成一张预览，再按需读取本机日志。第二条命令中的 `sky` 是海报署名，省略 `--handle sky` 可匿名出图。

```sh
sh scripts/run --demo --handle haru --out out/demo.png
sh scripts/run --handle sky --out out/my-year.png
```

默认从本地当年 1 月 1 日统计到运行时刻。若没有找到可核对的用量，程序会给出提示并退出。用 `sh scripts/run --list-sources` 查看支持的工具，用 `sh scripts/run --help` 查看完整参数。

### Windows 与离线安装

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

### 手动安装到技能目录

本仓库根目录就是 Skill。Codex 内置安装器可用 `--repo zwbao/token-muse --path . --name token-muse --method download`。手动安装也可以把发布包中的 `token-muse` 目录放进技能目录。

**下载中断。** 安装包包含离线字体和全部角色。如果下载超时或出现 `IncompleteRead`，可以让 Codex 切换到 Git。安装器可将 `--method download` 改为 `--method git`。也可以直接浅克隆到空目录。

```sh
git clone --depth 1 https://github.com/zwbao/token-muse.git ~/.codex/skills/token-muse
```

**安装后缺少脚本。** 在安装目录运行 `python3 -I -B check_install.py`（Windows 用 `py -3 -I -B check_install.py`）。检查只用标准库，不联网，也不读日志。如果安装器只检出了根目录，让 Codex 确认这是刚安装、没有本地改动的稀疏检出，再执行 `git sparse-checkout disable` 补齐文件并重新检查。补齐时可能需要联网。离线安装请用完整发布包。

请在最终安装位置准备依赖，虚拟环境请勿跨目录搬运。若新技能没有出现在列表中，可尝试重新启动 Codex。参见 [Codex 官方安装说明](https://developers.openai.com/codex/skills/#install-curated-skills-for-local-use)。

</details>

<details>
<summary>终端命令、参数和 CSV 导入</summary>

### 常用命令

```sh
# 只扫描两个工具，附带可重绘的统计快照和逐型号美元折算表
sh scripts/run --year 2026 --tz Asia/Taipei --sources claude,codex \
  --handle sky -o out/year.png --export out/usage.json --audit out/cost.csv

# 只用快照重排。同家族先合并再争夺三个角色席位，同时生成配文
sh scripts/run --input out/usage.json --squad family --handle sky -o out/family.png --caption out/share.txt

# 同年增量更新，沿用原时区。基线文件保持不变
sh scripts/run --baseline out/usage.json --sources claude,codex --handle sky \
  -o out/latest.png --export out/latest.json

# 在保留了历史缓存的机器上，额外比对 Claude 的 TokScale 与 CC Switch 记录
sh scripts/run --archives --out out/history.png

# 指定一个包含 .claude、.codex 等子目录的独立日志根目录
sh scripts/run --home "/path/to/exported-home" --year 2025 --tz +08:00 -o out/archive.png
```

| 参数 | 用途 |
| --- | --- |
| `--squad model` | 默认按具体型号排前三，重复家族可使用不同表情 |
| `--squad family` | 先合并为 Claude、GPT 等家族。下方型号排行保留原粒度 |
| `--no-qr` | 不显示二维码，把底部空间还给图表 |
| `--gallery` | 单独导出角色图鉴，无需使用记录 |
| `--coverage` | 检查价表并列出尚无参考价格的型号，不读取使用记录 |
| `--audit` | 输出逐型号计数、单价、金额、计价状态、出处及缺价原因 CSV |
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
sh scripts/run --input sample.csv --year 2025 --tz +08:00 --out sample.png
```

</details>

## 隐私与口径

- 统计和绘图只读取本地文件。字体、角色、二维码和价表全部随包提供。程序不发起远端请求，不发送遥测，无需 API 密钥。只有主动扫码或打开链接才会访问 GitHub。
- 想让整条工作流保持离线，直接在本地终端运行。云端助手仍可能接收你主动放入聊天的内容、工具输出或图片。
- 原始会话可能包含正文。解析时仅提取统计所需的字段，输出不包含提示词、工作区路径和会话标识。CSV 导入的 client 与命令行署名由你提供，可能出现在图上。
- 年报、明细和快照都可能反映个人习惯，建议放在源码目录之外。实付金额请查看服务商账单。图中的价格是统一费率下的可比估算，有缺价时仅统计可覆盖的部分。
- 来源范围、去重、称号、价格来源和已知限制见 [统计口径](references/method.md)。插画和字体说明见 [素材说明](references/assets.md)。

## 参与改进

欢迎提交新的日志适配器、价格修正或角色设计。反馈问题请只用模拟数据和脱敏后的格式说明。请勿粘贴原始会话、个人快照和含账号信息的截图。

<details>
<summary>运行本地测试</summary>

```sh
.venv/bin/python -B -m unittest discover -s tests -v
```

测试使用模拟用量与固定的公开型号清单，无需线上账号。执行 `sh scripts/run --coverage` 可以检查价表。执行 `sh scripts/run --gallery --scale 1 --out out/characters.png` 可以检查整套角色。

</details>

## 许可与致谢

本项目采用 [MIT 许可](LICENSE)。随附字体按各自的 SIL Open Font License 1.1 分发。参见[插画和字体说明](references/assets.md)。

感谢 [token-wrapped](https://github.com/sleep9ull/token-wrapped) 的年度用量墙带来的灵感。

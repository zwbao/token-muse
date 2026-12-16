![Token Muse · 豆包、Claude、GPT、Gemini 和 DeepSeek 的年度合照](references/banner.png)

<p align="center"><a href="README.en.md">English</a> · <a href="references/characters.png">角色图鉴</a> · <a href="references/guide.md">称号与计价</a> · <a href="https://github.com/zwbao/token-muse/releases/latest">离线包</a></p>

# 这一年，你的 Token 都被谁吃了？

**Token Muse** 给用量前三的模型拍一张 Q 版年度合照。冠军站中间，戴皇冠。要是 Claude 包揽前三？那就三只 Claude。

把这句话发给电脑上的 **Codex**，一次拿到 **1 张年度总览 + 4 张小红书竖图**。

```text
请帮我安装 https://github.com/zwbao/token-muse 这个 Skill，用本机记录生成我今年的 Token 图鉴。
```

支持 Codex、Claude Code、Gemini CLI 等 [19 种工具](references/method.md)。首次安装可能联网，之后统计、计价、出图都在本机完成。无需上传日志或填写 API Key。

## 一张横图，看完这一年

![模拟年报。GPT-5.4 居首，全年活跃 300 天，最长连用 39 天](references/example.png)

拿内置的模拟用户 **@haru** 举例。GPT-5.4 以 **38%** 拿下第一，Claude 和 Gemini 分列两侧。全年有 **300 天** 留下了用量记录，最长连用 **39 天**，解锁「百亿指挥官」和「年度常驻嘉宾」。

## 四张竖图，按顺序就能发

横图是 **3200 × 2000**，竖图是 **1440 × 1920（3:4）**。两套图来自同一次统计。点图可放大，以下同样使用模拟数据。

<p align="center">
  <a href="references/cards/cover.png"><img src="references/cards/cover.png" alt="01 年度图鉴，Token 总量、双称号与 Q 版领奖台" width="48%"></a>
  <a href="references/cards/lineup.png"><img src="references/cards/lineup.png" alt="02 主力阵容，模型和工具各占多少" width="48%"></a>
  <br>
  <a href="references/cards/calendar.png"><img src="references/cards/calendar.png" alt="03 活跃日历，上下半年热力图、月度走势和单日峰值" width="48%"></a>
  <a href="references/cards/cost.png"><img src="references/cards/cost.png" alt="04 API 费用估算，计价覆盖率、缓存和输入输出构成" width="48%"></a>
</p>

横图和最后一张竖图带有「扫码做同款」。所有人的二维码都只指向这个 README，里面没有个人数据。想隐藏它，直接告诉 Codex。

## 你会是「单推人」还是「端水大师」？

- **看谁上榜。** [64 个模型家族，91 种角色表情](references/characters.png)。默认按具体型号排，同一家族可以占多席。只用过一个模型，就给它拍单人照。
- **看你怎么用。** [18 档用量称号 × 15 种使用风格](references/guide.md)。第一次用也有「萌新报到」。到了「万亿俱乐部」，照样可能是「双休守护者」。
- **找出最忙的一天。** 橙色星标点出单日峰值，日历分清了有用量、仅有活动和没有记录的日子。想想那天，你在赶什么项目？
- **算算按 API 价要多少钱。** 分开算普通输入、缓存读取、缓存写入和输出。图上同时写出[计价覆盖率](references/guide.md#价格覆盖)，缺价的用量保留，金额留空。实付看服务商账单。

## 装好后，还能这样说

> 用 `$token-muse` 只统计 Codex 和 Claude Code，署名 sky，顺便写一段分享配文。

> 用 `$token-muse` 把同一家族的型号合并排名，去掉二维码，再给我逐型号的费用明细。

> 用 `$token-muse` 把另一台电脑的这份快照和本机记录合并，生成今年的图鉴。

<details>
<summary><b>两台电脑怎么合？</b> 只需在自己的设备间传一个统计文件</summary>

在电脑 A 告诉 Codex「用 `$token-muse` 导出今年的私人统计快照，保存为 `snapshot-A.json`」。把快照私下传到电脑 B，再在 B 上用上面第三句话，附上快照的本地路径即可。已有旧版合并包也可以直接用。

- 适用于两台电脑分别留下的独立日志。两边都同步了同一批会话时，请只用一份。快照没有会话 ID，无法识别局部同步的对话。
- 两份记录用同一年的同一日历。工具和模型的用量相加，活跃天数、五分钟时段取并集，重新计算排名、连续天数和费用。旧快照只有时长总数时，合并图省略时长。
- 快照可能包含每五分钟的活跃时段。请将它保存在本机，公开分享前只挑看过的 PNG。更多信息见[多机合并](references/method.md#多机合并)。

</details>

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

第一条命令用模拟数据生成五张预览，第二条读取本机日志。省略 `--handle sky` 可匿名出图。

```sh
sh scripts/run --demo --handle haru --out out/demo.png
sh scripts/run --handle sky --out out/my-year.png
```

`--out out/my-year.png` 会写入横图，并在 `out/my-year-小红书/` 下按 01 到 04 保存封面、阵容、日历和费用页。默认从本地当年 1 月 1 日统计到运行时刻。若没有找到可核对的用量，程序会给出提示并退出。用 `sh scripts/run --list-sources` 查看支持的工具，用 `sh scripts/run --help` 查看完整参数。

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

# 本机用量和另一台电脑的快照合并。本机默认统计至快照的截止时刻
sh scripts/run --merge snapshot-A.json -o out/together.png

# 已有两台电脑的快照时，仅读取给定的两份文件，不扫描本机
sh scripts/run --input snapshot-B.json --merge token-muse-merge-kit.zip \
  -o out/joint.png --export out/joint.json

# 在保留了历史缓存的机器上，额外比对 Claude 的 TokScale 与 CC Switch 记录
sh scripts/run --archives --out out/history.png

# 指定一个包含 .claude、.codex 等子目录的独立日志根目录
sh scripts/run --home "/path/to/exported-home" --year 2025 --tz +08:00 -o out/archive.png
```

| 参数 | 用途 |
| --- | --- |
| `--squad model` | 默认按具体型号排前三，重复家族可使用不同表情 |
| `--squad family` | 先合并为 Claude、GPT 等家族。下方型号排行保留原粒度 |
| `--no-qr` | 去掉二维码，横图加宽图表，末页展示活跃日均估价 |
| `--gallery` | 单独导出角色图鉴，无需使用记录 |
| `--coverage` | 检查价表并列出尚无参考价格的型号，不读取使用记录 |
| `--audit` | 输出逐型号计数、单价、金额、计价状态、出处及缺价原因 CSV |
| `--caption` | 按称号和排名生成中文配文 TXT，不写署名和金额，也不自动发布 |
| `--scale 1/2/3` | 横版 1600 × 1000 和竖版 720 × 960 同时缩放。默认 2 倍 |
| `--until` | 指定不含端点的 ISO 时间。统计完整 2025 年可直接使用 `--year 2025` |
| `--list-sources` | 列出全部可选来源及缩写 |
| `--input` | 仅读取指定 JSON 快照、合并包 ZIP 或 CSV |
| `--merge` | 追加一台独立设备的 JSON 或 ZIP，可重复指定。与 `--input` 搭配时只接受快照或合并包 |
| `--export` | 另存私人 JSON，含按日汇总、型号用量及可用的五分钟活跃时段 |
| `--baseline` | 以同年快照为起点，仅追加本机在截止时刻之后的记录 |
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
- 年报、明细和快照都可能反映个人习惯，建议放在源码目录之外。`--export` 快照可包含五分钟时段编号和已合并来源的统计指纹，分享前请核对内容。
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

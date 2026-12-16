# 统计口径

## 范围与数据流

以指定时区的公历年为单位。起点为 1 月 1 日零点，包含起点，截止时刻不含在内。往年默认至下一年 1 月 1 日零点。默认时区优先取本机区域，无法识别时退回当前固定偏移。跨夏令时的记录建议指定 IANA 时区。没有时间戳的计量记录不推算日期。

扫描器只读取已适配的日志位置。JSON 和 CSV 输入不会触发其他日志读取。大目录扫描可能需要几分钟。读写均在当前机器完成，SQLite 使用只读、不可变模式打开主文件，不在日志目录创建辅助文件。未写回主文件的 WAL 增量可能缺失。解析器会在内存中短暂解码含正文的记录，只将时间、用量、公开模型类别和内存中的去重信息用于统计。

| 缩写 | 本地位置，相对用户目录 | 计量方式 |
| --- | --- | --- |
| claude | `.claude/projects`、`.claude-*/projects`、`.claude/history.jsonl` | 助手消息按 ID 合并流式块，保留用量最完整的一条。用户历史仅补活动日期 |
| cowork | `Library/Application Support/Claude/local-agent-mode-sessions` 等 | 与 Claude Code 共用消息去重集合 |
| codex | `.codex/sessions`、`.codex/archived_sessions`、`.codex/state_*.sqlite` | 按下文规则去重。状态库仅补足线程模型标签 |
| gemini | `.gemini/tmp/*/chats/session-*.json[l]` | Gemini CLI 的模型消息，按 ID 合并增量，使用总数核对工具和思维部分 |
| opencode | `.local/share/opencode` 等目录中的数据库和旧消息文件，另含 macOS 零点世界的内嵌库 | 合并 message 与 session_message，排除已迁移的 ID 及显式派生会话里早于创建时间的历史 |
| deepseek | `.dsh/sessions` | DeepSeek Harness 的压缩或普通记录，按回复 ID 或会话序号计数 |
| grok | `.grok/sessions`、`.grok/agent-host` 的 usage.json | 轮次计数，排除早于会话创建的继承历史。仅有部分用量时只计已报告部分 |
| kimi | `.kimi/sessions` 和 `.kimi-code/sessions` 的 wire.jsonl | 旧版状态事件与新版计量事件按时间和四项计数去重 |
| pi、openclaw、qclaw、feynman、s2f | `.pi/agent/sessions`、`.openclaw/agents/*/sessions`、`.qclaw/agents/*/sessions`、`.feynman/sessions`、`.s2f/agent` | 兼容 Pi 的消息按标识与时间去重 |
| proma | `.proma/agent-sessions` | 仅计带 usage 的 result 事件 |
| zcode | `.zcode/cli/db/db.sqlite` | 按模型计量 ID 取值，输入已包含读取 |
| science | `.claude-science` 组织目录里的 frames 表 | 合并主调用和辅助调用，按帧去重 |
| workbuddy | `.workbuddy/projects` | 按服务端消息 ID 归并，优先使用原始计量字段 |
| cursor | Cursor 日志目录中的 cursor.hooks 日志 | 只统计能核对 generation_id 与计数的本地钩子。普通编辑活动无法推算 Token |
| antigravity | `.gemini/antigravity-cli/conversations` | CLI 数据库中按响应 ID 合并生成、重试、步骤元数据。图形客户端另有格式 |

这些适配器读取可识别版本的本地计量字段。工具升级、清理日志、未开钩子、只保存在服务端的请求、独立部署和未支持的格式都可能造成缺口。跨工具无法识别的副本也可能残留。来源数量只计算实际有正用量的工具。

### 去重和历史补录

Codex 的缓存读取包含在输入内，推理包含在输出内。累计值不变时忽略重复快照。优先取单次非零的输入和输出。只有缺少单次区块而累计计数完整时才按累计差额计数。单次区块只有上下文总数时跳过。重放对比累计值与单次值的组合，结合会话标识、父子关系和复制历史判断。独立会话里相同的计量值可以分别计入。集中写盘的部分记录按对应轮次结束或开始时间归日。

`--archives` 需要同时选择 claude。它读取 `.config/tokscale/cache` 中可识别的 Claude 二进制历史计量缓存和 `.cc-switch/cc-switch.db` 里来自会话日志的用量列，按消息 ID 与已有记录合并。基础日志优先。仅在完整自然日缺少 Claude Code 明细时，才核对 `.cache/tokscale` 与 `.config/tokscale/cache` 下的 tui-data-cache.json 日汇总。仅用模型之和与 Claude 分项吻合且无额外推理歧义的条目。日汇总沿用原归日，迁移时区时应留意跨日误差。历史格式可能变化，无法确认的条目跳过。

`--baseline` 读取同年同一时区的私人快照，按其截止时刻切开时间轴。仅追加后续计量，不用新日志回填早先日期。更新时继续使用原来的来源选择。若有迟到的历史记录或调整了日历时区，应单独重扫并核对。快照不保存逐条消息 ID，边界两侧重复导入、延迟上报的流式块无法完全识别。跨年请重新生成。

## 图中数字

- **用量** 等于其余输入 + 缓存读取 + 输出。其余输入含缓存写入，重复读取同一上下文属于新的处理量。各模型按客户端给出的 Token 计数，不重新分词。
- **型号与角色** 先归并日期后缀、部分推理强度后缀和已知别名，再按正用量从大到小排序，同量按规范名称排序。可识别家族但版本不明时归在家族名下。未识别的型号保留用量，不参加排名。角色按第一名居中、第二名居左、第三名居右排列。只有一到两名时不补虚构名次。
- **活跃日均** 使用有正用量的天数作分母。活动痕迹不参与均值或连用天数。连续至少 7 天算一段，更长的连续期只算一次。单日和月度并列时取最早日期。
- **活跃时长** 按所有有精确事件时间的计量记录占用的五分钟区间并集估算。同一时段多个工具并行只计一次。日、小时或会话汇总无法定位五分钟区间时不补时长。计量记录有消息、轮次、汇总或评测等不同粒度。此数字不能推导人的工作时长或提问次数。
- **热力图** 按周一到周日排列。蓝色由浅到深对应正用量日的第 15、35、55、75、90 百分位切分，橙星标出最高日。斜线表示仅有活动痕迹，灰色表示未见记录，空心格表示统计范围之后。记录缺失不能推出用户没有使用。月柱按该月合计线性缩放，非零小值有最小可见高度。
- **周末和星期占比** 按 Token 数加权，不按登录次数。缓存占比以总输入为分母。输入复用倍数等于总输入除以其余输入。
- **称号** 和使用风格由 `scripts/muse/honors.py` 分别计算。数值档位使用原始整数，和显示舍入无关。详情见[称号与计价](guide.md)。不推算全网百分位。

## 美元折算与复核

默认费率快照为 2026-12-16。assets/prices-usd.json 的四列均为每百万 Token 的美元数，依次是普通输入、缓存读取、缓存写入和输出。按下式逐型号求和，最后才显示舍入金额。

```text
普通输入 = 其余输入 − 缓存写入
型号折算 = (普通输入 × 输入价 + 读取 × 读取价 + 写入 × 写入价 + 输出 × 输出价) / 1,000,000
缓存节省 = (总输入 × 输入价 + 输出 × 输出价) / 1,000,000 − 型号折算
计价覆盖率 = 可完整计价的型号所用 Token / 全部 Token
```

只计可匹配标价的部分。没有单价的行保留用量、计价状态和缺价原因，金额留空。明确的零费率与缺价分开处理。日均费用按相同口径除以活跃日数。无价部分不外推。明确计入总输入且未单列写入时，非读取部分按普通输入价计算。

为了让不同客户端可比较，按同一套标准文本或基础档美元价格回算整段历史。Claude 使用短时缓存写入价。OpenAI 有写入价时采用短时档。仅提供自动缓存、未区分写入价的条目按普通输入价。DeepSeek 直连版使用非高峰档。区分表内有独立费率的免费、批处理和特定路由版本。普通型号按基础档估算，不复原长上下文阶梯、历史调价、地区、订阅、赠额、未标注的批处理或折扣、缓存存储费、工具费、图片音视频附加价或税费。缓存节省是假定相同输入全按普通价的差额。实际开支请以服务商账单为准。

公开价格来源包括 [OpenAI](https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true)、[Anthropic](https://platform.claude.com/docs/en/about-claude/pricing)、[Google](https://ai.google.dev/gemini-api/docs/pricing)、[Grok](https://docs.grok.com/developers/models/grok-4.7)、[DeepSeek](https://api-docs.deepseek.com/quick_start/pricing)、[Z.AI](https://docs.z.ai/guides/overview/pricing)、[Kimi](https://platform.kimi.ai/docs/pricing/chat) 和 [MiniMax](https://platform.minimax.io/docs/pricing/overview)。基础数据还参考了 [Models.dev](https://models.dev/) 的型号条目。渠道参考、旧型号、未标价的原因与快照抽样见[价格覆盖](guide.md#价格覆盖)。每个有价 ID 都通过价表的 `origin` 和 `sources` 字段关联出处。所有链接只供人工核对，运行时不会访问。

## 分享与本机运行

二维码在导出图的最终尺寸上按整数像素绘制，四周留四个码点的纯白区。所有人的码点矩阵相同，只编码仓库的 README 链接。程序不解析二维码、不请求网址，也不向网址附带署名、用量、设备信息或追踪参数。使用 `--no-qr` 会去掉右下角的二维码并重排三列统计。

## 导出约定

- JSON 格式为 `token-muse/2`。usage 的每一行依次是本地日期、客户端、其余输入、缓存读取、输出。versions 按规范型号保存四项计数，顺序与价表相同。日汇总和型号汇总必须完全相等。
- records 是正计量行数，active_bins 为去重五分钟区间数，tail 标记截止时刻所在区间是否已计入。activity_only 仅含无正用量的活动日期。evaluations 是已包含的独立评测次数和总量，不二次相加。sample 表示模拟数据。
- CSV 导入要求每行日期在所选年份和截止范围内，计数为非负整数。cache_write 不能超过 input。导入者负责去重，日期粒度的 CSV 不推算活跃时长。
- 终端提示 `zstd_missing` 表示缺少压缩支持，`wal_snapshot` 表示数据库还有未写回内容，`partial_turn` 提示轮次计数不全，`no_time`、`no_id`、`invalid`、`inconsistent` 提示跳过了无法可靠归属的计数。不会为错误打印原始字段。

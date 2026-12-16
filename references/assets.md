# 素材与发布说明

## 角色

表情为本项目创作的 AI 生成插画，开发阶段以通用角色描述制作。它们不是厂商的官方形象。海报生成时，程序只从本地 PNG 图集选择对应单元格，用户数据不参与角色生成。

| 图集 | 左上 | 右上 | 左下 | 右下 |
| --- | --- | --- | --- | --- |
| team-a | Claude 推眼镜 | GPT 握拳 | Grok 比耶 | DeepSeek 吃饭 |
| team-b | Gemini 点赞 | Kimi 喝咖啡 | GLM 作揖 | Qwen 惊讶 |
| team-c | Claude 熬夜 | GPT 得意 | Claude 星星眼 | GPT 流泪 |
| team-d | MiniMax 打板 | 豆包吃包子 | MiMo 比耶 | 混元捧云 |
| team-e | Gemini 愣住 | DeepSeek 抱金币 | Gemini 抱星星 | Grok 吃爆米花 |
| team-f | 纸飞机机器人 | 点赞机器人 | 闪电机器人 | 思考机器人 |

图集采用正方形透明 PNG，每张四格。要扩展角色，可在 assets 添加新的二乘二图集，在 scripts/muse/poster.py 的 ART 中按左上、右上、左下、右下的 0 至 3 顺序登记别名。每个家族的表情按其在当次前三名里的出场顺序选择。未配图的型号或同家族表情不足时，使用前三款通用机器人。若全部记录都无法识别型号，思考机器人单独出场，不颁发名次。scripts/muse/pricing.py 中的规范化规则决定哪些已知型号可以进入统计。无价型号仍可参与排名。

灵感取自 [token-wrapped](https://github.com/sleep9ull/token-wrapped) 的年度墙信息结构，以及中文社区对 [AI 拟人形象](https://genderswapai.com/zh-CN/ai-gijinka/brand-to-character) 的通用色彩、发饰与道具联想。程序和图形布局独立实现，未打包参考网站代码、用户截图或社区立绘。

## 字体

- [Barlow](https://github.com/google/fonts/tree/main/ofl/barlow) 由 The Barlow Project Authors 创作。保留 [SIL OFL 1.1](../assets/fonts/barlow-OFL.txt)。
- [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc) 由 Adobe 等创作。保留 [SIL OFL 1.1](../assets/fonts/notosanssc-OFL.txt)。

## 许可与贡献

项目代码、文档及项目方有权授权的插画和图标采用 [MIT 许可](../LICENSE)。字体按上方各自的许可分发。产品和模型名称仅用于标识对应来源。角色由开发阶段的图像生成工具预先制作，运行时不需要生成服务。

建议只将技能目录纳入仓库。预览图应通过 `--demo` 或独立虚构数据生成。不要把个人快照、用量表、用户署名、实际年度图、原始日志、账号信息或本地安装路径提交到公开仓库。

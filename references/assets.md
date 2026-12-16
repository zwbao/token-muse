# 素材与发布说明

## 角色

[浏览全部 64 个家族](characters.png) · [返回首页](../README.md)

本项目使用 AI 工具预先绘制了一组非官方的 Q 版角色。运行时只读取本地 PNG 图集，不上传用户数据。64 个家族共有 91 张在用的专属表情，另有 4 个通用机器人。

同一家族可以有多个型号进前三。Claude、GPT、Gemini、Grok、DeepSeek、Kimi、GLM、Qwen、MiniMax、豆包、MiMo 和混元各有至少三张不同表情。在只有一款可辨认搭档时，Claude、GPT 和豆包还会使用单人特别表情。其他家族重复出场时，沿用角色并增加漫画反应符号。

豆包的偏分短发、单侧露耳和黑上衣参考了[官方 App 的头像](https://apps.apple.com/cn/app/id6459478672)。四种表情采用本系列的粗描边、亮色眼睛与半身动作。项目不打包官方图标。

| 图集 | 左上 | 右上 | 左下 | 右下 |
| --- | --- | --- | --- | --- |
| team-a | Claude 推眼镜 | GPT 握拳 | Grok 比耶 | DeepSeek 吃饭 |
| team-b | Gemini 点赞 | Kimi 喝咖啡 | GLM 作揖 | Qwen 惊讶 |
| team-c | Claude 熬夜 | GPT 得意 | Claude 星星眼 | GPT 流泪 |
| team-d | MiniMax 打板 | 旧稿，已停用 | MiMo 比耶 | 混元捧云 |
| team-e | Gemini 愣住 | DeepSeek 抱金币 | Gemini 抱星星 | Grok 吃爆米花 |
| team-f | 纸飞机机器人 | 点赞机器人 | 闪电机器人 | 思考机器人 |
| team-g | Llama 抱毛线 | Mistral 围巾 | Gemma 宝石 | StepFun 指天 |
| team-h | Meta Muse 竖琴 | Nemotron 芯片 | Phi 魔方 | Composer 方块 |
| team-i | 文心放大镜 | Ling 莲花 | 讯飞星火话筒 | Yi 棋子 |
| team-j | Cohere 拼图 | Perplexity 罗盘 | Amazon 行星 | Granite 晶石 |
| team-k | Aion 沙漏 | Sakana 河豚 | Inkling 钢笔 | Solar 太阳 |
| team-l | Hermes 信封 | Liquid 水球 | 百川团扇 | Reflection 棱镜 |
| team-m | Jamba 铃鼓 | KAT 猫耳 | LongCat 抱猫 | Macaron 甜点 |
| team-n | TheDrummer 击鼓 | Bonsai 盆景 | Perceptron 相机 | Schematron 分子 |
| team-o | Reka 回旋镖 | Relace 系鞋带 | Morph 蝴蝶 | Juice 橙汁 |
| team-p | DaisyRose 花束 | Mi:dm 耳麦 | Ripple 涟漪 | Motif 小提琴 |
| team-q | Particle 原子 | Glimpse 望远镜 | Fireworks 烟花 | Palmyra 羽毛笔 |
| team-r | UI-TARS 鼠标 | Dolphin 海豚 | Chimera 小龙 | Lunaris 月亮 |
| team-s | MythoMax 狮鹫 | ScaleDown 卷尺 | Flint 海螺 | Trinity 轮滑鞋 |
| team-t | 豆包比耶 | 豆包点赞 | 豆包托腮 | 豆包比心 |
| team-u | Kimi 惊讶 | Kimi 打盹 | GLM 招财猫 | GLM 折扇 |
| team-v | Qwen 抱电脑 | Qwen 比心 | MiMo 猫咪屏幕 | MiMo 调耳机 |
| team-w | MiniMax 喇叭 | MiniMax 摄像机 | 混元茶杯 | 混元托云 |
| team-x | Claude 抱书 | GPT 比心 | Grok 大笑 | DeepSeek 点赞 |

### 增加角色

1. 在 `assets/` 增加透明的二乘二正方形 PNG，留出透明的中缝和四周边距。不要在画面上加入品牌文字和底框。
2. 在 [pricing.py](../scripts/muse/pricing.py) 里登记公开家族、型号前缀和必要别名。在[价格表](../assets/prices-usd.json)中标注价格及来源，或登记缺价原因。未报价也可参与排名。
3. 在 [poster.py](../scripts/muse/poster.py) 的 `ART` 中按出场顺序登记表情。格子编号依次为左上 0、右上 1、左下 2、右下 3。每一家族的首张是角色图鉴中的形象。前三个格子按同一家族的出场次序分配，第四个可选格用于单人特别表情。
4. 若增加了图集文件，同步更新根目录的 [安装检查](../check_install.py)。使用 `sh scripts/run --gallery --scale 1 --out references/characters.png --force` 刷新总览，再用模拟数据测试单人、同家族连榜与不同家族混排。完全无法识别型号时只展示思考机器人，不虚构名次。

灵感取自 [token-wrapped](https://github.com/sleep9ull/token-wrapped) 的年度墙信息结构，以及中文社区对 [AI 拟人形象](https://genderswapai.com/zh-CN/ai-gijinka/brand-to-character) 的通用色彩、发饰与道具联想。程序和图形布局独立实现，未打包参考网站代码、用户截图或社区立绘。

## 字体

- [Barlow](https://github.com/google/fonts/tree/main/ofl/barlow) 由 The Barlow Project Authors 创作。保留 [SIL OFL 1.1](../assets/fonts/barlow-OFL.txt)。
- [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc) 由 Adobe 等创作。保留 [SIL OFL 1.1](../assets/fonts/notosanssc-OFL.txt)。

## 许可与贡献

项目代码、文档及项目方有权授权的插画和图标采用 [MIT 许可](../LICENSE)。字体按上方各自的许可分发。产品和模型名称仅用于标识对应来源。角色由开发阶段的图像生成工具预先制作，运行时不需要生成服务。

建议只将技能目录纳入仓库。预览图应通过 `--demo` 或独立虚构数据生成。不要把个人快照、用量表、用户署名、实际年度图、原始日志、账号信息或本地安装路径提交到公开仓库。

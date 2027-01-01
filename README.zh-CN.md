# Diablo IV 巅峰盘优化器

[English](README.md) · **简体中文**

**[打开网页版，无需安装](https://paragon-forge-d4.doujiang.chatgpt.site)** · [网页源码和模型范围](web/README.zh-CN.md)

网页版默认显示英文。点击右上角的 **中文** 即可切换，浏览器会记住你的选择。

## 命令行版

把 Maxroll 攻略或 D4Planner 链接交给命令行工具，选择配装阶段和能接受的属性损失，得到一张完整巅峰盘图及逐盘改点清单。无需登录。支持 Windows、macOS 和 Linux 上的 Python 命令行，开发时使用 Python 3.12。

**先看看结果**　[连锁闪电法师](maps/chain-lightning.svg) · [旋风斩野蛮人 小幅让防](maps/balanced.svg) · [保留防御](maps/safe.svg) · [进攻优先](maps/attack.svg)

金色为选中节点，紫色为雕文孔，青色为连接门。标题列出盘名或编号、雕文、顺时针旋转角度和已选格数。图已按最终方向旋转。

## 从网上找一套方案

下载仓库或运行以下命令。Windows 可将第四行改为 `.venv\Scripts\Activate.ps1`，创建环境时也可以用 `py -3.12` 代替 `python3`。

```sh
git clone https://github.com/DouJiangTer/Diablo_Paragon_Optimizor.git
cd Diablo_Paragon_Optimizor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

先列出配装变体，再选一个阶段。URL 加引号可以保留 #3 这样的编号。

```sh
python paragon.py "https://maxroll.gg/d4/build-guides/chain-lightning-sorcerer-guide" --list
python paragon.py "https://maxroll.gg/d4/planner/ch90md06#3" --defense-pp 1.5 --out results/chain
```

在浏览器里打开 `results/chain.svg`。同目录的 JSON 包含原始和新位置、雕文、节点增删和属性变化。节点编号为未旋转的 21 列网格，从 0 开始。位置为 [x, y, 顺时针 90° 次数]。计算在本机运行，不会修改原作者的方案。

连锁闪电 Endgame 示例在 346 格内获得了 **10 点智力**，护甲和全元素抗性加成各少 1.5 个百分点，生命与其余核心属性不变。换成自己的链接后请先确认终端打印的职业、阶段和格数。网站更新、版本差异和限时搜索都会影响结果。

### 常用选项

| 参数 | 用途 |
|---|---|
| `--profile 3 --step 2` | 从 0 开始编号。profile 覆盖网址片段，step 默认最后一步 |
| `--seconds 60` | 求解时间上限，默认 20 秒。0 跳过搜索，通用模式输出原盘，专用模式输出已保存方案 |
| `--defense-pp 1.5` | 通用模式下，生命、护甲、全抗加成各自最多下降 1.5 个百分点，默认 0 |
| `--trade 5` | 每项副属性最多让出 5 点，默认 0。请在游戏中核对稀有节点门槛 |
| `--glyph-weight 2` | 每增加 1 点可转换的雕文范围属性折算为 2 点主属性，默认 1。设为 0 只追求主属性 |
| `--lock-layout` | 保留原门、方向与盘面连接 |
| `--mode general` | 强制用通用评分，便于对照 |
| `--game data.json` | 指定本地 Maxroll 游戏数据文件。链接也可替换为已保存的规划器 HTML 或含 profiles 的 JSON |

## 两种评分方式

**通用模式**按输入方案读取职业、点数、盘面、雕文及等级。CP-SAT 在总格数不变的条件下搜索普通节点、门、连接和旋转，并可互换按范围属性增伤的雕文。保留原盘组、雕文集合、稀有及传奇节点。强化节点的雕文固定在原盘。允许让防时仅移除雕文范围外、单属性的生命、护甲、全抗魔法节点。每枚雕文的相关范围属性至少维持原值。求解后独立检查各盘连通、门双向匹配、预算和属性下限。

目标是主属性增量加上加权雕文覆盖增量，同分时倾向少改点。主属性按起始盘上方节点识别。雕文覆盖按原始属性点估算，未模拟各技能伤害、装备、附加属性门槛变化和触发循环，**不能把通用评分当作 DPS 增幅**。当前支持 21×21、1 至 5 盘、树形连接、每盘有 46 级以上雕文且半径为 5 的成型方案。已在线验证野蛮人和法师，其他职业仍需更多样本。旧版、缺失节点、私有页面和其他网站可能无法导入。

旋风斩专用模式识别 [Push](https://maxroll.gg/d4/planner/n42m2s0u#3) 和 [Endgame](https://maxroll.gg/d4/planner/n42m2s0u#2) 的 346 点盘面。导入时检查战吼和狂战士之怒分支、奥姆与双手锤配置。其余配装走通用模式。

```sh
python paragon.py "https://maxroll.gg/d4/planner/n42m2s0u#3" --preset balanced --seconds 30 --out results/push
python optimizer.py --cry-interval 6 --crit .9 --wrath-uptime .8 --charge .5 --min-vulnerable .8 --out results/gaps
python optimizer.py --endgame --preset balanced --out results/endgame
```

对 126 组附加盘做属性上界筛查，当前约束下仅原盘组通过。CP-SAT 分别搜索带和不带利用的可行路线，保留愤怒的怒气回复、统帅的冷却效果和雕文门槛，候选限于 10 枚有模型支持的雕文。每个分支的全盘搜索使用 `--seconds` 秒，达到 10 秒时追加局部搜索。设为 0 则复评已保存路线。非线性评分在同一情景内与原版比较，有限时间内不保证全局最优。

战吼按 4 秒计算，利用对单体每 5 秒触发 3 秒。假设持续命中且与战吼相位独立。只靠利用时必须保留它。可用 `--exploit-interval` 延长触发间隔。战吼同时触发易伤和狂暴，狂战士之怒按独立覆盖计算。`--charge` 表示狂战士之怒期间持有压制的比例，影响碾压者。Push 默认战吼每 4 秒一次、满暴、狂战士之怒和充能常驻。网页 5 秒与 6 秒情景均为暴击率 90%、狂战士之怒覆盖 80%、期间持有压制 50%。Endgame 采用相同比例，假设每 8 秒战吼且战吼不挂易伤。

装备倍率是假设。参考词缀给出 `--vulnerable-factor` 取 1.2 × (1 + 1.47)，`--crit-factor` 取 1.5 × (1 + 4.5) × 1.25。可把前者改成 1.2 做敏感性测试。默认近距精英、强固、双手锤，两只尘魔合计一次有效命中，继承锤伤。Maxroll 与 [InfinityTools](https://tools.infinitybuilds.gg/zh/damage) 分别对应 0.0008 和 0.001111 的力量系数。两套计算共享其余假设，未实测触发频率或 DPS。

## 复核与贡献

```sh
python -m unittest -v
python paragon.py "https://maxroll.gg/d4/planner/brbo0yn9#3" --out results/spear
```

`OPTIMAL` 仅表示当前模型和约束的目标已求到最优。`FEASIBLE` 为限时可行解。通用模式的 `timeout_original` 表示保留原方案。完整游戏数据首次从 [Maxroll 数据源](https://assets-ng.maxroll.gg/d4-tools/game/data.min.json?97bdaa07) 读取并缓存在 .cache，测试版本 3.3.0.74415。网页结构发生改变时，可提交公开链接、profile、step 和报错，不要上传账号信息或私有存档。

社区工具，与 Blizzard、Maxroll 和 InfinityTools 无隶属关系。代码沿用仓库的 [MIT 许可](LICENSE)。游戏名称、第三方内容及其权利归各自所有者。

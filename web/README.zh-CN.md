# Paragon Forge

[English](README.md) · **简体中文**

网页版默认显示英文。点击右上角的 **中文** 即可切换，浏览器会记住你的选择。

[在线使用](https://paragon-forge-d4.doujiang.chatgpt.site) · 使用 Node.js 22，运行 `npm ci` 和 `npm run dev`。生产构建使用 `npm run build` 和 `npm start`。线上采用 Vinext Worker，此目录使用同一份页面、引擎和 API 路由，提供 Next.js 本地运行入口。

服务端只读取公开的 Maxroll D4Planner 和攻略地址，返回巅峰盘字段。浏览器根据 3.3.0.74415 数据进行计算。三套内置示例在网络不可用时可作为快照使用。原始链接、所选目标、节点与差异可以下载为 JSON。

- 旋风斩 Push 与 Endgame 使用预计算的三档路线。Push 可切换战吼生效间隔，并比较易伤倍率假设。Endgame 保留唯一易伤来源「利用」。详见[计算假设](../README.zh-CN.md)。
- 其他方案在当前盘面内搜索连通的单点替换，保留原来的雕文、连接和方向。可用预算取决于防御目标。默认主属性 3000，可在参数设置中修改。伤害指数只反映主属性变化，两种系数为对照假设。没有找到合法增益时保留原盘。
- 若要运行更大范围的 CP-SAT 搜索，使用[上级目录的 Python 命令行工具](../README.zh-CN.md)。

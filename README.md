# CS-textbook-svg-skill

为计算机教材、课程报告和论文绘制**可编辑的 SVG 插图**。用自然语言向 Agent 描述算法、数据通路或协议交互，也可以直接用 Python 控制图形、连线和排版。

*An Agent Skill and Python toolkit for computer science diagrams, with SVG layout checks and optional PNG and PDF export.*

[作为 Skill 使用](#作为-skill-使用) · [运行 Python 示例](#运行-python-示例) · [更多效果图](#更多效果图) · [绘图 API](references/api.md) · [MIT 许可](LICENSE)

![TLB 地址转换示意图。虚拟地址拆分为标记、索引和页内偏移，选中行的标记与有效位共同决定是否命中。](assets/demo-color-tlb.png)

**TLB 地址转换** · [查看生成脚本](examples/demo_color_arch.py)

顺着蓝色虚线可以找到索引选中的表项。黑色实线表示数据通路，红色点划线表示未命中后的回填。打印成灰度图时，仍可通过线型区分三条路径。

## 作为 Skill 使用

仓库名是 `CS-textbook-svg-skill`，调用名是 [`textbook-svg-diagram`](SKILL.md)。如果你的 Agent 支持项目级 `.agents/skills` 目录，在项目根目录执行下面的命令。

```bash
git clone https://github.com/tjh25863/CS-textbook-svg-skill.git .agents/skills/textbook-svg-diagram
```

跨项目使用时，将克隆目标换成个人技能目录。Codex 可使用 `~/.codex/skills/textbook-svg-diagram`，Antigravity 可按本机配置选择对应目录，如 `~/.gemini/config/skills/textbook-svg-diagram`。

也可以下载 [ZIP 压缩包](https://github.com/tjh25863/CS-textbook-svg-skill/archive/refs/heads/main.zip)，将解压后的文件夹改名为 `textbook-svg-diagram`，放到 Agent 的技能目录。确保 `SKILL.md`、`scripts/` 和 `references/` 位于同一层。

### 让 Agent 画一张图

描述需求时，先说清楚**读者要从图中看懂什么**，再指定输出格式和版面宽度。下面是一条适用于支持 `$` 调用的 Agent 的提示词。

> 用 `$textbook-svg-diagram` 画 TCP 三次握手时序图，让读者看清客户端和服务器各在何时进入 `ESTABLISHED`。用斜箭头连接发送和接收时刻，两侧标出状态变化。箭头旁只保留标志位、序号和确认号。按 150 mm 宽排版，输出黑白 SVG 和 PDF。

如果已有论文段落或草图，可以一并提供。图中用位置、方向和分组表达关系，正文负责推导和解释。导出 PDF 或 PNG 需要先[配置渲染环境](#导出与灰度预览)。

## 运行 Python 示例

只想试用绘图工具时，可以单独克隆仓库。已经安装 Skill 的用户直接进入包含 `SKILL.md` 的目录即可。

```bash
git clone https://github.com/tjh25863/CS-textbook-svg-skill.git
cd CS-textbook-svg-skill
```

### 生成 SVG

建议使用 Python 3.10 或更高版本。[绘图库](scripts/svg_kit.py)和静态检查脚本只用 Python 标准库。

```bash
python scripts/check.py examples/demo_bw_graph.py out_bw.svg --skip-render --strict
```

生成的 `out_bw.svg` 可以直接用浏览器打开。左右两栏的顶点位置保持一致，便于对照原图和选中的回路。

![稀疏图、对应的边权矩阵和总长度为 8 的可行回路](assets/demo-bw-graph.png)

[查看黑白算法图生成脚本](examples/demo_bw_graph.py)

### 导出与灰度预览

安装 Playwright 后，脚本会尝试使用本机的 Chrome、Edge 或 Playwright Chromium。若没有可用的浏览器，可运行 `python -m playwright install chromium`。

```bash
python -m pip install playwright
python scripts/check.py examples/demo_color_arch.py out_tlb.svg --fit --pdf --gray --strict
```

| 输出文件 | 用途 |
| --- | --- |
| `out_tlb.svg` | 可编辑的矢量原图 |
| `out_tlb.png` | 默认 2 倍分辨率，适合 Word、PPT 和 Markdown |
| `out_tlb.pdf` | 矢量插图，适合 LaTeX 和论文排版 |
| `out_tlb_gray.png` | 检查黑白打印时的线型、文字与高亮行 |

对已有的 SVG，直接传入文件路径即可。

```bash
python scripts/check.py out_tlb.svg --fit --scale 3
```

对已有 SVG 使用 `--fit` 时，默认另存 `out_tlb_fit.svg` 和同名 PNG。只有同时指定 `--in-place` 才会改写原 SVG。

## 更多效果图

以下两张图仅作展示。可运行的示例见 [黑白算法图](examples/demo_bw_graph.py) 和 [TLB 地址转换图](examples/demo_color_arch.py)。

### 分支预测器 · BTB 查找

从取指地址到下一条指令地址，图中可以分别追踪索引、标记比较、预测选择和分支回写。

![BTB 查找、标记比较和下一条指令地址选择](assets/branch-predictor.png)

### 五级流水线 · 数据前递与停顿

沿横轴读时钟周期，沿纵轴看指令顺序。绿色箭头标出前递路径，琥珀色箭头对应加载后使用的依赖。第 7 个周期的 `Bubble` 标出了停顿。

![五级流水线中寄存器依赖、数据前递和加载后使用引起的停顿](assets/pipeline-hazard.png)

## 选择布局和印刷样式

**逻辑与可理解性 > 技术正确性 > 视觉清晰度 > 风格一致性 > 装饰性**

[布局参考](references/diagram-archetypes.md) 整理了 10 类常见图形。可以根据内容组合布局或自行设计。配色模式有黑白（`bw`）、蓝红双色（`color`）和多色区分依赖关系（`semantic`）。

| 想表达的关系 | 适用图形 | 建议配色 |
| --- | --- | --- |
| 算法执行前后有什么变化 | 多栏对照、数组与矩阵追踪 | `bw` |
| 地址怎样拆分、查询和转换 | 位域与查找表、内存或报文布局 | `color` |
| 模块怎样协作 | 系统架构与数据通路、分层架构 | `color` 或 `bw` |
| 哪个条件触发下一步 | 有限状态机、控制流程图 | `bw` 或 `color` |
| 谁先执行、数据何时可用 | 流水线时空图、消息时序图 | `semantic` 或 `bw` |

论文插图可选 `font_profile="thesis"`，优先使用宋体和 Times New Roman。报告与课件可选 `"sans"`。实际字体取决于本机安装情况。渲染中文前请确保系统中有相应的中文字体。

`print_mm` 是插图在文档中的目标宽度，默认 150 mm。检查器按这个宽度估算印刷字号，默认下限为 6.5 pt。如果插图最终只占 75 mm 宽，生成时就应设为 `print_mm=75`。提高 PNG 分辨率不会放大纸面上的文字。

## 如何看检查结果

[`check.py`](scripts/check.py) 会检查文字重叠、连线遮挡、箭头、字号和对比度等问题。启用浏览器渲染后，还会按实际字体测量文本边界。`--strict` 会将警告也计入失败。

| 状态 | 含义 |
| --- | --- |
| `PASS` | 请求的检查通过。单独指定 `--skip-render` 时只做静态检查。 |
| `PARTIAL` | 已完成静态检查，但渲染或所需导出未完成。检查 Playwright、浏览器和命令参数。 |
| `FAIL` | 检查发现错误。根据输出中的规则名、文字和坐标定位问题。 |

[静态检查](scripts/audit_svg.py)和[浏览器复检](scripts/render_svg.py)主要针对本工具生成的 SVG。旋转文字、嵌套变换和自定义路径可能导致误报或漏报。交稿前请按实际尺寸查看成图，并对照正文核实数据、连接关系和时序。

[Skill 设计原则](SKILL.md) · [绘图 API 与检查规则](references/api.md) · [配色、字体与印刷尺寸](references/visual-system.md) · [10 类布局](references/diagram-archetypes.md)

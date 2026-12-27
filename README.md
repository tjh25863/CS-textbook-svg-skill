# CS-textbook-svg-skill

采用计算机教材的图示风格，为课程报告和课程设计论文绘制**可编辑的 SVG 插图**。

你可以用自然语言向 Agent 描述算法、数据通路或协议交互，也可以直接用 Python 控制图形、连线和排版。

*An Agent Skill and Python toolkit for creating editable, textbook-style SVG diagrams for course reports and design project papers.*

[作为 Skill 使用](#作为-skill-使用) · [运行 Python 示例](#运行-python-示例) · [更多效果图](#更多效果图) · [绘图 API](references/api.md) · [MIT 许可](LICENSE)

![TLB 地址转换示意图。虚拟地址拆分为标记、索引和页内偏移，选中行的标记与有效位共同决定是否命中。](assets/demo-color-tlb.png)

**TLB 地址转换** · [查看生成脚本](examples/demo_color_arch.py)

顺着蓝色虚线可以找到索引选中的表项。黑色实线表示数据通路，红色点划线表示未命中后的回填。

## 作为 Skill 使用

仓库名是 `CS-textbook-svg-skill`，调用名是 [`textbook-svg-diagram`](SKILL.md)。如果你的 Agent 支持项目级 `.agents/skills` 目录，在项目根目录执行下面的命令。

```bash
git clone https://github.com/tjh25863/CS-textbook-svg-skill.git .agents/skills/textbook-svg-diagram
```

跨项目使用时，将克隆目标换成个人技能目录。Codex 可使用 `~/.codex/skills/textbook-svg-diagram`，Antigravity 可按本机配置选择对应目录，如 `~/.gemini/config/skills/textbook-svg-diagram`。

也可以下载 [ZIP 压缩包](https://github.com/tjh25863/CS-textbook-svg-skill/archive/refs/heads/main.zip)，将解压后的文件夹改名为 `textbook-svg-diagram`，放到 Agent 的技能目录。确保 `SKILL.md`、`scripts/` 和 `references/` 位于同一层。

### 让 Agent 画图

如果 Agent 支持 `$` 调用，可以直接使用下面的提示词。

**已经知道要画什么图**，可以直接说出主题和图的类型，也可以附上草图或相关段落。

> 用 `$textbook-svg-diagram` 画 TCP 三次握手时序图

**还没想好报告里该放哪些图**，可以把项目代码、报告模板和课程设计要求交给 Agent，让它规划整篇报告的配图。

> 用 `$textbook-svg-diagram` 为我的课程设计报告配图。请结合项目代码、报告模板和课设要求，抓住重点，尤其关注工作原理和系统结构。自行决定图的类型、数量和详细程度，绘制清晰、美观、风格统一的插图。先生成绘图计划供我核验。

原理图突出关键机制，项目实现图以代码和实际行为为依据。图中用位置、方向和分组表达关系，保留读图所需的条件与关键数值，正文负责推导和解释。导出 PDF 或 PNG 需要先[配置渲染环境](#导出-png-和-pdf)。

## 运行 Python 示例

只想试用绘图工具时，可以单独克隆仓库。已经安装 Skill 的用户直接进入包含 `SKILL.md` 的目录即可。

```bash
git clone https://github.com/tjh25863/CS-textbook-svg-skill.git
cd CS-textbook-svg-skill
```

### 生成 SVG

建议使用 Python 3.10 或更高版本。[绘图库](scripts/svg_kit.py)和静态检查脚本在常规使用时只需要 Python 标准库。

用 `check.py` 运行项目中的绘图脚本时，可以直接从 `svg_kit` 导入组件，将 SVG 保存到 `sys.argv[1]`。导入路径只对本次运行生效，无需修改系统环境变量。

```bash
python scripts/check.py examples/demo_bw_graph.py out_bw.svg --skip-render --strict
```

生成的 `out_bw.svg` 可以直接用浏览器打开。左右两栏的顶点位置保持一致，便于对照原图和选中的回路。

![稀疏图、对应的边权矩阵和总长度为 8 的可行回路](assets/demo-bw-graph.png)

[查看黑白算法图生成脚本](examples/demo_bw_graph.py)

### 导出 PNG 和 PDF

安装 Playwright 后，脚本会尝试使用本机的 Chrome、Edge 或 Playwright Chromium。若没有可用的浏览器，可运行 `python -m playwright install chromium`。

```bash
python -m pip install playwright
python scripts/check.py examples/demo_color_arch.py out_tlb.svg --fit --pdf --strict
```

| 输出文件 | 用途 |
| --- | --- |
| `out_tlb.svg` | 可编辑的矢量原图 |
| `out_tlb.png` | 默认 2 倍分辨率，适合 Word、PPT 和 Markdown |
| `out_tlb.pdf` | 矢量插图，适合 LaTeX 和论文排版 |

对已有的 SVG，直接传入文件路径即可。

```bash
python scripts/check.py out_tlb.svg --fit --scale 3
```

对已有 SVG 使用 `--fit` 时，默认另存 `out_tlb_fit.svg` 和同名 PNG。只有同时指定 `--in-place` 才会改写原 SVG。

### 可选的公式排版与字体测量

简单上下标可直接用 SVG 文本，仍能逐字编辑。分式、矩阵和多行公式可选用本机的 LaTeX 或 XeLaTeX 排版，需要安装 `amsmath`、`amssymb` 和 `dvisvgm`。仅编译可信的公式和宏定义。

公式以矢量路径嵌入 SVG，并保留 LaTeX 源码。修改公式时，编辑生成脚本后重新出图。查看成图或导出 PNG、PDF 无需安装 TeX。

中英文混排或表格较密时，建议在条件允许时用浏览器测量实际文字宽度，辅助确定模块和表格尺寸。详见[文字测量](references/api.md#typography)和 [LaTeX 公式](references/latex-math.md)。

## 更多效果图

以下示例涵盖系统架构、存储布局与算法/模型流程。可运行的示例脚本见 [黑白算法图](examples/demo_bw_graph.py)、[TLB 地址转换图](examples/demo_color_arch.py)、[流水线前递时空图](examples/demo_semantic_pipeline.py)、[五级流水线 CPU 总体结构图](examples/demo_cpu_datapath.py) 和 [虚拟磁盘与 Inode 布局图](examples/demo_disk_inode_layout.py)。

### 五级流水线 CPU 总体结构与片上外设

用黑色实线画正向数据与地址通路、蓝色虚线画控制与冒险阻塞信号、红色点划线画前递/写回/分支重定向反馈。左栏展示 IF–WB 五级流水线与同步哈佛存储，右栏以浅灰侧栏收拢时钟同步、MMIO 外设与提交观测口。

![ARMv8-A A32 五级流水线 CPU 总体结构与片上外设，展示五级数据通路、前递与冒险控制、分支预测器及 MMIO 接口](assets/demo-cpu-datapath.png)

[查看五级流水线 CPU 生成脚本](examples/demo_cpu_datapath.py)

### 虚拟磁盘物理布局与 Inode 存储结构

从 16 MiB 虚拟磁盘的 Inode 表中选出块 #4，再从 8 个槽位中选出 Inode #12。下方按字节比例展开 128 B 的 `ufs_dinode_t` 结构体，再放大其中的 `i_addr[0..12]` 混合索引数组。图中采用论文风格字体（`font_profile="thesis"`）。

![虚拟磁盘物理布局与 Inode 存储结构四级逐层放大示意图](assets/demo-disk-inode-layout.png)

[查看磁盘与 Inode 布局生成脚本](examples/demo_disk_inode_layout.py)

### 补全上下文的检索与筛选

以下两张图来自「合意 Accord」课程设计。滑动窗口每次读取 24 行源码，向前移动 18 行。图中的灰色区域标出相邻片段重叠的 6 行。系统根据查询词为片段评分，排序去重后选取最多 5 段作为补全上下文。

![从直接依赖和已打开的同语言文件中筛选候选源码，分段评分后保留不超过 2500 个字符的补全上下文](assets/accord-context-retrieval.png)

### 代码补全与 Transformer 解码器

对照图中首尾两行代码，可以看到模型如何根据“达到 25 °C 即偏高”的条件补出 `>=`。左侧展示逐个生成 token 的过程，右侧展开单层解码器的内部结构。

![代码补全前后的比较运算符对照，以及解码器中的掩码自注意力、残差连接、层归一化和前馈网络](assets/accord-code-completion.png)

## 选择布局和配色

插图应准确、易懂，也要美观。根据内容、读者和领域惯例灵活选择图形，用比例、对齐和留白平衡画面，让字号、线条和配色自然地引导视线。可以用间距和对齐自然分组，按需添加外框。缩小看整张图时，留意大块色底、粗线和加粗文字是否抢走了主体的注意力。同一篇报告或论文中的多张图，按最终版面大小对照字号、线宽、箭头和配色含义，构图可以各有不同。

图的复杂度由内容决定。需要看清多个模块如何协作时，鼓励把完整的交互过程画在一张图里，用分组和布线理清复杂关系。子图之间没有连线关系时，通常分开绘制。需要直接对照或共用坐标轴时，可以并排展示。

[布局参考](references/diagram-archetypes.md) 整理了 10 类常见图形。可以根据内容组合布局或自行设计。复杂图可用 [布局辅助工具](references/api.md) 绕开障碍、为连线标签找位置，或自动排布时序图中的水平消息。

默认优先使用内置配色（`color`），用中性色画主体，蓝色突出重点或控制路径，红色标记反馈或异常。追踪多条依赖关系时，可按需选用绿、青、琥珀色（`semantic`）。颜色含义由图的内容决定。线型和线宽可独立选择，通常用实线，有明确含义或领域惯例时再用虚线、点划线。配色由绘图脚本显式指定，单独切换到 `semantic` 不会自动着色。指定黑白风格时使用 `bw`。

配色较少时（如黑、蓝、红），重点模块默认用**经典蓝搭配极浅蓝底**（`BLUE_SOFT`）。表格选中行、数组元素或位域可用稍深的浅蓝底（`BLUE_TINT`）。表头或大面积实底需要较深的蓝色时，优先用 `BLUE_SOLID` 搭配白字。它比浅底上的文字、细线和箭头所用的 `BLUE` 稍浅。

多色图中需要突出主线时，经典蓝依然适用。若不同颜色争夺注意力，可用 `SvgDoc(blue="balanced")` 切换到更柔和的**协调蓝**。同系列插图通常沿用同一套蓝色。两套蓝色都可以按用途选择深浅，无需因为色块面积大就切换色系。

| 想表达的关系 | 适用图形 | 建议配色 |
| --- | --- | --- |
| 算法执行前后有什么变化 | 多栏对照、数组与矩阵追踪 | `color` |
| 地址怎样拆分、查询和转换 | 位域与查找表、内存或报文布局 | `color` |
| 模块怎样协作 | 系统架构与数据通路、分层架构 | `color` |
| 哪个条件触发下一步 | 有限状态机、控制流程图 | `color` |
| 谁先执行、数据何时可用 | 流水线时空图、消息时序图 | `semantic` 或 `color` |

默认字体方案为 `sans`。论文正文需要宋体和 Times New Roman 时可选 `font_profile="thesis"`，代码和位号仍可使用等宽字体。实际字体取决于本机安装情况。

按阅读效果和信息密度安排字号，次要标注可适当缩小。已知插入宽度时，可用 `print_mm` 指定，默认 150 mm。检查器据此估算字号，默认下限为 6 pt。

## 如何看检查结果

[`check.py`](scripts/check.py) 会检查文字重叠、连线遮挡、箭头、字号和文字对比度等问题。静态检查和浏览器复检都会检查文字是否局部压住节点、标签白底是否挡住节点轮廓、激活框或箭头。浏览器复检会按实际字体测量文本边界。静态检查还会提示模块局部重叠，检查导线汇合处是否漏画实心点、其他连线是否穿过箭头。`--strict` 会把警告计入失败。疑似悬空箭头、来源不明的连接点、未标明用途的图形和文字密度等复核提示不会导致检查失败。

| 状态 | 含义 |
| --- | --- |
| `PASS` | 请求的检查通过。单独指定 `--skip-render` 时只做静态检查。 |
| `PARTIAL` | 已完成静态检查，但渲染或所需导出未完成。检查 Playwright、浏览器和命令参数。 |
| `FAIL` | 检查发现错误。根据输出中的规则名、文字和坐标定位问题。 |

`check.py` 先在临时目录生成候选文件，检查失败时保留原有文件。`PARTIAL` 时，如果目标位置还没有同名 SVG，可以保留通过静态检查的新 SVG。本次实际保存的文件以 `[SAVED]` 为准。

[静态检查](scripts/audit_svg.py)和[浏览器复检](scripts/render_svg.py)主要针对本工具生成的 SVG。手写 SVG 可用 `data-role` 标明连线和节点。复杂样式、相对单位和复用符号仍需人工复核。即使检查通过，也要核实箭头指向、标签归属和连接关系。交稿前，先缩小看构图和视觉重心，再按阅读尺寸对照正文核实数据和时序，最后放大检查连线汇合处、箭头端点和密集标注。若读者仍难以看出关键机制，可以重新构图。

[Skill 设计原则](SKILL.md) · [绘图 API](references/api.md) · [导出选项与检查规则](references/audit-codes.md) · [配色、字体与尺寸](references/visual-system.md) · [10 类布局](references/diagram-archetypes.md)

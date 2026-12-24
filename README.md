# CS-textbook-svg-skill (`textbook-svg-diagram`)

面向计算机类专业（计算机组成与体系结构、操作系统、算法与数据结构、计算机网络、编译原理等）的**教材 / 课程报告 / 论文风格 SVG 原理与结构图 Agent Skill**。

> An AI Agent Skill & zero-dependency Python toolkit for generating publication-grade textbook and course-report SVG diagrams (both monochrome B&W and restrained academic color) with automated geometric/occlusion auditing, headless Chromium DOM font verification, grayscale print preview, and embedded-font PDF export.

---

## 效果展示 (Showcase)

### 1. 硬件结构与查找逻辑（`color`：位域切分 + 查找表 + 组合逻辑）
![分支预测器 BTB 查找结构](assets/branch-predictor.png)

### 2. 五级流水线时空与冒险追踪（`semantic`：跨模态分色联动）
![数据冒险前递与 Load-Use 阻塞时序图](assets/pipeline-hazard.png)

### 3. 内置可复现示例（`examples/` 一键生成）

**纯黑白算法演进图（`bw` — [examples/demo_bw_graph.py](examples/demo_bw_graph.py)）：**

![稀疏图、距离矩阵与可行回路](assets/demo-bw-graph.png)

**双色原理结构图（`color` — [examples/demo_color_arch.py](examples/demo_color_arch.py)）：**

![虚拟地址到 TLB 查表与物理地址转换](assets/demo-color-tlb.png)

---

## 核心特性

- **设计优先级清晰**：`逻辑与可理解性 > 技术正确性 > 视觉清晰度 > 风格一致性 > 装饰性`，引导 Agent 先做“读者视角复审”，再做视觉打磨。
- **克制的教材美学**：
  - 默认无大图标题、无底部大段说明框，让图负责几何与信号流、正文负责文字阐释；
  - 开放白底 + 领域标准图元（黑底表头查找表、半格着色读写单元、缺口 ALU、梯形 MUX/加法器、菱形判断、生命线与自动吸附激活条、分层栈、断轴压缩等）；
  - 三套面向黑白打印安全的色板：`bw`（自动 BT.709 转灰）、`color`（黑骨架 + 蓝虚线控制 + 红点划线反馈）、`semantic`（松绿 / 天青 / 暖琥珀多链联动）；
  - 支持 `font_profile="sans"`（微软雅黑 / 报告与 PPT）与 `font_profile="thesis"`（宋体 + Times New Roman / 学位论文与期刊）。
- **工程化自动质量闭环（`scripts/check.py`）**：
  - **尖锐箭头自动几何回退**：`svg_kit.py` 将 `<marker>` 锚定在箭头宽底并自动回退直线及贝塞尔曲线（de Casteljau 细分）端点，彻底消灭 SVG 常见的钝头/线帽戳穿；
  - **15 项硬性几何审计 + 2 项预警（`audit_svg.py`）**：自动检测字-字重叠、线/箭头遮字、线穿框/表头/圆/凹多边形、贴边重合、任意角度共线重叠、实心点位置、印刷字号下限（≥ `6.5 pt`）、低对比度填色、冗余长文等；
  - **真实浏览器 DOM 复检 + 多格式导出（`render_svg.py`）**：复用本地 Chrome/Edge 渲染 2× PNG，在 `document.fonts.ready` 后用真实 `getBBox()` 与原生路径采样复核溢出与线遮字；支持 `--fit` 自动紧裁画布、`--gray` 灰度打印预览、`--pdf` 导出嵌字矢量 PDF（直连 LaTeX / Overleaf）。

---

## 覆盖的 10 类常见 CS 图型

| 类别 | 典型主题 | 推荐模式 |
| :--- | :--- | :--- |
| 1. 多栏演进与结构差分 | 算法步骤、树/图变换、2-opt 邻域操作 | `bw` |
| 2. 位域 + 查找表 + 逻辑混合 | BTB、TLB/页表、Cache、路由表查找 | `color` |
| 3. 有限状态机（FSM） | 饱和计数器、TCP/进程状态、MESI 协议 | `color` / `bw` |
| 4. 时空流水线 / 执行轨迹 | 五级流水线、前递与阻塞、并发调度 | `semantic` |
| 5. 宏观系统架构 / 数据通路 | CPU 总图、OS 内核架构、分布式系统 | `color` |
| 6. 内存布局 / 位域 / 协议帧 | 虚拟地址、ELF、指令编码、报文格式 | `color` / `bw` |
| 7. 数组 / 矩阵 / DP 追踪 | 距离矩阵、滑动窗口、分治、DP 转移 | `bw` |
| 8. 消息时序图 | TCP 三次握手（斜线时延）、RPC/IPC | `color` |
| 9. 程序 / 控制流程图 | 中断处理、缺页流程、调度循环 | `color` / `bw` |
| 10. 分层架构栈 | OSI/TCP-IP 协议栈、OS 内核分层 | `color` / `bw` |

---

## 安装与使用

### 安装为 AI Agent Skill

将仓库克隆到你所用 Agent 的全局技能目录即可生效：

```bash
# Antigravity（全局技能目录）
git clone https://github.com/tjh25863/CS-textbook-svg-skill.git ~/.gemini/config/skills/textbook-svg-diagram

# 或放入任意项目目录（团队共享）
git clone https://github.com/tjh25863/CS-textbook-svg-skill.git .agents/skills/textbook-svg-diagram
```

### 依赖说明

- **生成与静态审计**（`svg_kit.py`、`audit_svg.py`）：仅依赖 Python 3 标准库，零第三方依赖。
- **渲染、DOM 复检与 PDF/灰度导出**（`render_svg.py`、`check.py`）：

```bash
pip install playwright
```

> 脚本会优先复用本机已安装的 Chrome 或 Edge，通常**无需**执行 `playwright install` 下载浏览器；若环境无浏览器，可传 `--skip-render` 仅执行静态检查。

### 快速运行内置示例

```bash
# 纯黑白图：生成 + 自动紧裁 + 嵌字 PDF + 严格审计
python scripts/check.py examples/demo_bw_graph.py out_bw.svg --strict --fit --pdf

# 彩色结构图：生成 + 自动紧裁 + 嵌字 PDF + 灰度打印预览 + 严格审计
python scripts/check.py examples/demo_color_arch.py out_tlb.svg --strict --fit --pdf --gray
```

---

## 仓库结构

```text
.
├── SKILL.md                          # Agent 主技能指南（设计优先级、默认规范、工作流与复审清单）
├── references/
│   ├── api.md                        # svg_kit.py 签名、返回值、Token 与审计码速查表
│   ├── visual-system.md              # 三模式色板、字号标定、字体方案、箭头与间距规范
│   └── diagram-archetypes.md         # 10 类计算机学科常用图示蓝图
├── scripts/
│   ├── svg_kit.py                    # 零依赖分层 SVG 绘图库（含自动灰度、尖锐箭头回退、时序吸附）
│   ├── audit_svg.py                  # 静态几何、遮挡、印刷字号与对比度审计器
│   ├── render_svg.py                 # Headless Chrome/Edge 渲染、真实 DOM 复核、--fit / --pdf / --gray
│   └── check.py                      # 一键“生成 → 渲染/DOM检查 → 静态审计”总控脚本
├── examples/
│   ├── demo_bw_graph.py              # Mode bw 示例：稀疏图 → 距离矩阵 → 可行回路
│   └── demo_color_arch.py            # Mode color 示例：虚拟地址 → TLB 查表转换
├── assets/                           # README 示例效果图
└── LICENSE                           # MIT License
```

---

## License

[MIT](LICENSE)

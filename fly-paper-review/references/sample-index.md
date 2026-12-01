# 原始样例索引

十篇原文件均保留在用户 `~/flyskill`，本 skill 不修改它们。以下每篇已读取正文及表格文字，统计媒体以文档实际引用为准。`sample-texts.md` 包含全量文字及图片位置；仅按需要读取相应编号。

| 编号 | 简称 | 正文字符（含表格） | 嵌入图片 | 排版表格 | 原文件 SHA-256 |
|---|---|---:|---:|---:|---|
| 01 | 自监督可微优化 | 1875 | 12 | 0 | `7a195ba270ac8fee9323dffc33cb74a7336f26a6e07a72d1c12d0c95f661942d` |
| 02 | 动态障碍感知与规划 | 2092 | 12 | 0 | `77f8ae9c65810b9d1d7f1166465f57460087cbe58d32847f88f010215c842f9e` |
| 03 | 优化嵌入网络 | 1883 | 7 | 0 | `b78d03efdf9b15dbd1839f730a840a765397c71366d83a179d8f4e01b2b83b8f` |
| 04 | 安全强化学习 | 1955 | 9 | 0 | `b7ef8a5716acc14870c4dab618e86ecf5e29ab44c275313d6e7506b3c4640c89` |
| 05 | 最小 snap 传统规划 | 1540 | 6 | 0 | `440ec48ede2c40295f66f2fe3988dd638026d90ac5151c6d00aa15a1abca58fd` |
| 06 | 特权信息导航 | 2046 | 11 | 0 | `dbb44425992f01dea7288f0b22cb872f1122675a1d4fc44e035c7562c9dad605` |
| 07 | B 样条传统规划 | 1799 | 7 | 0 | `b6c45c3e546c9f041f58f597e4324233f9996fb598ce2cae1a6983fcb6bb8a30` |
| 08 | SWIFT 多机引导学习 | 2130 | 13 | 1 | `80a76d16b2b06cc13c50dc750e05a7e2ca3d1e2f1a3ff7223f8403aacb949dd3` |
| 09 | YOPOv2 跟踪导航 | 2425 | 11 | 0 | `531ccd2282d0b6c98dbca784dcaeb7ac0d07c28354f8f2aade6e489efceab53c` |
| 10 | YOPO 引导学习 | 2405 | 9 | 2 | `75d08830f6ada30620cafbbd4cc16c68dcc1b241aa0d7c9b09be16d2e9d40e22` |

## 逐篇差异与选用

### 01 自监督可微优化

原文件：`A Self-Supervised Learning Approach with Differentiable Optimization for UAV Trajectory Planning.docx`

不单列前人方法；原文框架＋中文译图；自监督信号附图；含三个场景、走廊约束、控制努力和跟踪误差。分类行写作“强化学习”，新文章应依实际学习信号判断，不沿用该标签。

### 02 动态障碍感知与规划

原文件：`An Efficient Dynamic Obstacle Perception and Avoidance Framework for Robust Real-Time UAV Trajectory Planning.docx`

单列“以往不足”；原文框架＋中文译图；按感知、系统资源、规划、主动偏航组织实验。刊物名称在样例中截断，单位亦须回查原文，不模仿笔误。

### 03 优化嵌入网络

原文件：`Dynamically Feasible Trajectory Generation With Optimization-Embedded Networks for Autonomous Flight.docx`

单列“以前方法”，用1、2、比较传统与学习方法；原文框架＋中文译图；区别基元选择、空间约束与可微后端；包含泛化与实飞。

### 04 安全强化学习

原文件：`High-Speed Vision-Based Flight in Clutter With Safety-Shielded Reinforcement Learning.docx`

单列“以前方法”；原文框架＋中文译图；主章节18 pt，多数实验圈号标题16 pt；区分训练奖励和部署安全滤波，包含逐步消融。

### 05 最小 snap 传统规划

原文件：`Minimum Snap Trajectory Generation and Control for Quadrotors.docx`

单列“以往不足”；技术路线使用坐标系／机体原理图，没有双语总框架图；实验覆盖走廊、时间分配、误差、时间缩放和穿环。

### 06 特权信息导航

原文件：`Quadrotor Navigation using Reinforcement Learning with Privileged Information.docx`

单列“以前方法”；原文框架＋中文译图；技术路线内有训练方法、ToA图及解释；平台中包含训练场景图；实验含姿态控制与重力随机化消融。圈号有重复，生成时重排。

### 07 B 样条传统规划

原文件：`Robust and Efficient Quadrotor Trajectory Generation for Fast Autonomous Flight.docx`

单列“以往不足”；技术路线用B样条凸包和优化原理图，没有双语总框架图；包含搜索、后端优化、有限感知和目标突变。

### 08 SWIFT 多机引导学习

原文件：`SWIFT A Distributed One-Stage Planner for Efficient Multi-Quadrotor Trajectory Optimization.docx`

行内“解决问题：／以前方法：／技术路线：”等标签；技术路线表格内含文字与原图、中文译图；包含单机、多机、规模、时延、VIO与室内外实飞，部分组号混入图注，生成时清理。

### 09 YOPOv2 跟踪导航

原文件：`YOPOv2-Tracker An End-to-End Agile Tracking and Navigation Framework.docx`

分类行后追加括号澄清检测与轨迹学习信号；单列“以前方法”；原文框架＋中文译图；实验组内多次补实验方法／训练条件，覆盖跟踪、导航、扰动补偿和训练泛化。

### 10 YOPO 引导学习

原文件：`You Only Plan Once A Learning-Based One-Stage Planner With Guidance Learning.docx`

不单列前人方法；“解决的问题／主要创新点”标题变体；技术路线排版表格中放原图和中文译图；另有学习范式图与简要成本表达；实验明确保留不占优的速度条件。


## 最接近样例的选择依据

先按用户点名的模板；未点名时，以方法流程和实验结构选择：传统优化看05或07；动态感知看02；可微优化看01或03；强化学习与特权信息看04或06；单机引导学习看10；多机看08；跟踪与控制接口看09。混合方法可参考多个内容组织，但成品只采用一套连贯章节结构，不能把所有样例的条件项简单叠加。

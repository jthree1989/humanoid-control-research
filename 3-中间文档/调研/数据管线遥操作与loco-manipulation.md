# 数据管线、遥操作与 loco-manipulation 调研

> 调研日期：2026-12-13（检索覆盖 2024–2026）。读者：4 人研究小组（惯性 + OptiTrack 光惯融合动捕/遥操作平台，处于初始状态；约 13 小时动作数据；基于 GMR 重定向到自研 27DoF 机器人；目前只会平地行走）。
> 近 1–2 年目标：数据管线 + 遥操作 → 带载的低阶 loco-manipulation，面向危险/人不愿干的工作；遥操作和半自主是最现实的第一种落地形态。

## 0. 阅读约定

**证据状态**（固定措辞，只用以下四种；方括号 [n] 是文末参考编号，〔证据：…〕是状态标注）：

| 状态 | 本文判定规则 |
|---|---|
| 他人已验证 | 论文含实机实验，且代码/数据公开，或被其他团队的工具/论文采用 |
| 仅仿真已验证 | 只有仿真结果 |
| 仅论文或视频展示 | 有论文/项目页的实机或视频展示，但未查到公开可复现件或第三方使用 |
| 仅厂商宣称 | 只有公司博客、新闻稿、数据卡等，无同行评议论文或可复现件 |

说明：
- 本团队尚无任何已完成的验证，所以不使用“我们已验证”；文中凡标“建议”的内容是调研员的判断，其依据条目另行标注证据状态。
- 查不到的写“未查到”。部分数字来自第三方摘要页，已在正文注明。
- SONIC 的 arXiv 页面已修订到 v4（2026-08-13）[14]，下文引用的部分数字来自第三方摘要 [15]，版本差异未逐条核对。

---

## 1. 核心结论速览

1. **管线的瓶颈在“重定向后的物理可行性”和“真实遥操作分布与离线数据分布的差距”，不在动作小时数本身。** TWIST 发现只加入约 0.5 小时（150 clips）与真实遥操作条件一致的在线重定向数据，就显著降低未见动作的跟踪误差 [1]。〔证据：他人已验证〕
2. **13 小时对“通用跟踪器”偏少，对“窄任务”够用。** 公开工作里通用跟踪器的训练集是 33–42 小时（GMT、TWIST）到 700 小时（SONIC）[1][14][18]；而交互类任务（OmniRetarget、HDMI）常用几小时甚至单条示范生成数据 [7][48]。建议用公开数据打底、自有 13 小时做分布对齐与任务微调（见第 2 节）。
3. **遥操作作为首个落地形态可行，但应先做“指令式 + 上肢镜像”的半自主形态，再逐步走全身镜像。** 全身镜像（TWIST）实测遥操作延迟约 0.9 秒（视频粗测）[1]；解耦方案（HOMIE、Mobile-TeleVision、AMO）对稳定性更友好 [35][39][45]。〔证据：他人已验证〕
4. **带载 loco-manipulation 的公开实机结果仍然很轻、很窄。** FALCON 在 G1 上每手 1.2 kg 载荷行走 [46]；2026 年 HULK 报告 G1 单手/双手携带到 12.25 kg、拉车到 300 kg [51]；跨场景泛化仍很差（Humanoid World：未见场景下推车 50 次中仅 9 次成功）[52]。
5. **1 年内合理目标：** 平地、遥操作（指令式）带 1–3 kg 箱体行走与放置，推/拉轻载手推车，推式开门；之后在其上叠加上肢 ACT/Diffusion Policy 做半自主（第 5 节）。

---

## 2. 数据管线全景

```
动作来源（光学/惯性/融合动捕｜视频人体姿态估计｜公开数据集）
   → 重定向（GMR / PHC / ProtoMotions(PyRoki) / OmniRetarget / PhySINK …）
   → 物理可行性过滤与清洗（运动学指标 + 仿真跟踪器 sim-to-data）
   → 训练（RL 跟踪 / RL+BC 蒸馏 / 残差 / 扩散先验）
   → 实机反馈闭环（sim2sim → 实机 → 日志回灌/残差动力学）
```

### 2.1 动作数据来源

**做法与特点**

| 来源 | 代表 | 关键质量问题 | 常见失败模式 | 开源工具/数据 |
|---|---|---|---|---|
| 光学动捕（marker-based） | AMASS 由 15 个光学 marker 数据集统一到 SMPL，约 40+ 小时、300+ 受试者、11000+ 动作 [26]；OptiTrack 实时流用于 TWIST（120 Hz 采集、50 Hz 重定向）[1] | 遮挡、标定漂移、marker 掉点；数据集本身含楼梯等机器人难以复现的动作 [1] | 离线数据平滑，而实时流噪声大，造成分布偏移 [1] | AMASS https://amass.is.tue.mpg.de/ ；LAFAN1 https://github.com/ubisoft/ubisoft-laforge-animation-dataset（5 受试者、77 序列、496,672 帧@30fps，约 4.6 小时）[27]；OMOMO（人-物交互）[29] |
| 惯性动捕（IMU suit） | GMR 已支持 Xsens BVH 离线数据（2026-01-21）[3]；2026 年有论文用 Virdyn IMU 衣直接遥操作 G1，纯运动学、无学习 [53] | 积累噪声、漂移；步态事件时间误差：IMU 方法最优约 50 ms，光学约 15 ms（运动生物力学研究，非机器人）[62] | 脚部接触判定不准 → 脚滑、浮空；根位置漂移 | GMR（Xsens BVH 输入）https://github.com/YanjieZe/GMR |
| 光惯融合 | 本团队路线；公开文献中未查到专门针对人形机器人数据管线的光惯融合系统论文 | — | — | 未查到 |
| 视频估计人体姿态 | GVHMR（重力-视角坐标系，避免自回归累计误差）[30]；WHAM（全局坐标、减少脚滑、用 SLAM 相机角速度）[31]；TRAM（SLAM 恢复度量尺度）[32] | 相机系下无固定地面 → 浮空/穿地；根轨迹尺度；脚滑 [21] | PHUMA 指出视频直接转换的 Humanoid-X 存在浮空、穿透和关节越限，物理过滤后仅保留 27.1% [21] | GVHMR https://github.com/zju3dv/GVHMR ；WHAM https://github.com/yohanshin/WHAM ；TRAM https://github.com/yufu-wang/tram |
| 公开/商业数据集 | AMASS（约 40 h）；LAFAN1（4.6 h）；OMOMO；PHUMA（73 h 物理可靠语料）[21]；Humanoid-X（2000 万+ 机器人姿态，视频挖掘）[22]；BONES-SEED（142,220 条、约 288 小时，含 G1 重定向）[25] | 来源异构、许可不同；大规模集合质量参差 | 直接用未过滤集合训练 → 跟踪策略学到不可行动作 | PHUMA（论文 [21]，数据链接未单独核验）；BONES-SEED https://huggingface.co/datasets/bones-studio/seed |

证据状态：
- AMASS / LAFAN1 / OMOMO 数据与统计 〔证据：他人已验证〕（被 H2O、TWIST、OmniRetarget、GMT 等广泛使用 [1][6][7][18]）。
- GVHMR 接入机器人重定向（GMR README，2025-09-16）〔证据：他人已验证〕[3]；WHAM、TRAM 本次只查到视觉基准结果，未查到其接入人形实机闭环的公开验证 〔证据：仅论文或视频展示〕[31][32]。
- IMU 衣直接遥操作 G1（2026）〔证据：仅论文或视频展示〕[53]。
- BONES-SEED 的规模来自 Hugging Face 数据卡 〔证据：仅厂商宣称〕[25]。
- 视频类数据在机器人上的有效性：VideoMimic（视频 → 环境+人体重建 → 策略，实机上楼梯、坐椅）〔证据：仅论文或视频展示〕[20]；HDMI（单目视频 → 6 个实机交互任务、连续 67 次过门）〔证据：他人已验证〕[48]。

### 2.2 重定向

**共同做法：** 把人体（SMPL/BVH/FBX）关键点/姿态映射到机器人，同时满足骨长差异、关节限位、脚-地接触。

**各方法对“物理可行性”的处理对比**

| 方法 | 处理方式 | 对物理可行性的覆盖 | 已知局限 | 链接 |
|---|---|---|---|---|
| GMR | 基于 IK 的实时 CPU 重定向；README 称“为 RL 跟踪策略调优”；默认启用关节速度限制（3π rad/s）[3]；论文用 BeyondMimic 在 LAFAN1 子集上与 PHC、ProtoMotions 及一份 Unitree 高质量闭源数据比较，GMR 在跟踪性能与动作忠实度上优于开源基线、接近闭源基线 [2] | 运动学层面：关节/速度限位、减少脚滑与自穿透 [2][3]；README 未列动力学或接触约束（调研员读法） | 论文指出重定向伪影会降低策略鲁棒性，尤其动态/长序列 [2]；不显式建模人-物/人-地交互 | https://github.com/YanjieZe/GMR |
| PHC 式重定向 | 优化关键身体位置；TWIST 的离线重定向“类似 PHC”并额外优化时间平滑 [1] | 平滑 + 关键点；H2O 另加 sim-to-data：13k AMASS 序列 → 10k 重定向 → 约 8.5k 被特权模仿器判为可行 [6] | 仍需仿真后过滤 | https://github.com/ZhengyiLuo/PHC |
| ProtoMotions v3（PyRoki） | 轨迹优化重定向；代价项含局部/全局对齐、根与关节平滑、关节限位、关节速度限位、脚接触（接触时惩罚脚移动并保持踝-趾高度一致）、脚倾斜；提取脚接触标签 [24] | 运动学 + 接触代价（软约束） | 仍属软约束，需下游过滤 | https://github.com/NVlabs/ProtoMotions |
| OmniRetarget | interaction mesh：最小化人/机器人网格 Laplacian 形变，同时施加硬运动学约束；保持人-物-地形空间关系；可由一条示范扩增到不同地形、物体、机器人 [7] | 最强：保持接触与交互。第三方摘要给出的数值：robot-object（OMOMO）最大穿透深度 1.34 cm vs PHC/GMR/VideoMimic 的 5.11–8.50 cm，脚滑为 0；下游 RL 成功率 82.20% vs PHC 71.28%、GMR 50.83%、VideoMimic 3.85% [8]（二手来源，原文数值请以 [7] 为准） | 需要场景/物体网格；论文说明生成了 8 小时以上轨迹，公开数据集 4.0 小时 [7][9] | 代码并入 https://github.com/amazon-far/holosoma ；数据 https://huggingface.co/datasets/omniretarget/OmniRetarget_Dataset |
| PHUMA / PhySINK | 物理约束重定向：关节可行性损失、接地损失、脚滑损失；多数指标 > 96%，非脚滑约 90% [21] | 关节、接地、脚滑 | 仿真评测为主，实机验证未核实 | https://arxiv.org/abs/2510.26236 （代码未查到） |
| Unitree LAFAN1 重定向集 | Interaction Mesh + IK，含脚滑相关约束；数据卡明确“只考虑运动学约束，不含动力学或执行器限制”[28] | 仅运动学 | 需要下游过滤 | https://huggingface.co/datasets/unitreerobotics/LAFAN1_Retargeting_Dataset |
| VideoMimic 重定向 | 使用软碰撞与接触惩罚（据 [8]）[20] | 软约束，对调参敏感 | 在 OmniRetarget 对比中穿透较多 [8] | 仓库未查到 |

证据状态：GMR 〔他人已验证〕；PHC 控制器本身为仿真虚拟人 〔仅仿真已验证〕，其重定向思路被 TWIST 采用；ProtoMotions 的 PyRoki 流程与 AMASS 训练 〔仅论文或视频展示〕（README 级说明）；OmniRetarget 〔他人已验证〕；PHUMA 〔仅论文或视频展示〕；Unitree LAFAN1 重定向集 〔仅厂商宣称〕。

**关键质量问题：** 脚滑、自穿透/物体穿透、关节与速度越限、接触丢失（手-物、脚-地形）、根高度漂移。
**常见失败模式：** 重定向伪影交给 RL 去“修”，导致需要大量 reward engineering 与 domain randomization [2]；动态或长序列最先失败 [2]。

### 2.3 物理可行性过滤与清洗

两类手段，应同时使用：

1. **运动学/几何指标过滤**（廉价、可批量）：PHUMA 的过滤顺序为 root jerk < 50 m/s³ → 脚接触得分 > 0.6 → 骨盆高度 0.6–1.5 m → 支撑面（BoS）距离（骨盆 < 6 cm、spine1 < 11 cm）[21]。〔证据：仅论文或视频展示〕
2. **仿真跟踪器 sim-to-data**：H2O 用特权模仿器筛出可行动作（10k 中约 8.5k）[6]；ExBody2 用 teacher 策略生成更符合机器人运动学的中间数据并自动过滤不可行全身动作 [44]；KungfuBot 的流水线包含提取、过滤、修正、重定向 [19]。〔证据：他人已验证（H2O，代码 https://github.com/LeCAR-Lab/human2humanoid）；ExBody2 〔仅论文或视频展示〕；KungfuBot 〔他人已验证，https://github.com/TeleHuman/PBHC〕〕

**常见失败模式：** 过滤阈值太松，不可行动作进入训练；太紧，丢失长尾动作（PHUMA 过滤后只剩 27.1% [21]）。

#### 2.3.1 建议的团队「数据质量标准」（调研员建议，阈值为起点，需用自有数据校准）

阈值的文献来源列在“依据”列；“起点建议”是对 27DoF 机器人的初始值，不是已验证标准。

| 类别 | 检测指标 | 依据（文献阈值） | 起点建议 | 处置 |
|---|---|---|---|---|
| 脚滑 | 接触相脚水平速度 < 阈值的帧占比；接触段内脚水平累计位移 | PHUMA：接触时水平速度 < 10 cm/s 为非脚滑 [21]；holosoma 提供 foot-sticking-tolerance 参数（示例 0.02）[10] | 帧占比 ≥ 95% 通过；单次接触段累计位移 < 2 cm | 不通过 → 重新重定向或剪裁 |
| 浮空/穿地 | 接触相脚到地面高度 | PHUMA：接触时脚在地面上方 1 cm 内为非浮空，地面下 1 cm 内为非穿透 [21] | ±1 cm，帧占比 ≥ 95% | 估计地面高度（PHUMA 用脚网格顶点多数投票）后重算 [21] |
| 自穿透/物体穿透 | 最大穿透深度；穿透持续帧占比 | OmniRetarget 报告穿透持续与最大穿透深度作为指标 [7][8] | 最大深度 < 1 cm（OmniRetarget 报告 1.34 cm 级别 [8]）；持续帧占比 ≈ 0 | 硬约束重定向 |
| 关节限位 | 关节位置/速度在限位 98% 内的帧占比 | PHUMA Joint Feasibility：位置与速度在机械限位 98% 内 [21]；GMR 默认速度限幅 3π rad/s [3] | 以自研机器人**实测**限位与电机速度/力矩包络为准（具体值未查到，需团队提供） | 越限帧 → 重定向限幅或丢弃 |
| 接触一致性 | 动捕/视觉推断的接触标签 vs 重定向后脚高度/速度是否一致；手-物接触是否在重定向后保持 | OmniRetarget “contact preservation”指标（地形任务 0.72 vs 基线 0.45–0.67 [8]）；PHUMA 接触得分 > 0.6 [21] | 接触标签与脚高/速度一致率 ≥ 95%；搬运任务手-物接触保持率逐 clip 统计 | 低于线 → 人工复核 |
| 平滑性 | root jerk；关节加速度/jerk | PHUMA：root jerk < 50 m/s³ [21]；TWIST 奖励含动作变化率惩罚、关节速度惩罚 [1] | root jerk < 50 m/s³ 起步 | 滤波或剪裁 |
| 平衡可行性 | 骨盆/躯干在支撑面内的距离；骨盆高度范围 | PHUMA BoS 过滤、骨盆高度 0.6–1.5 m（人体尺度，需按机器人尺寸缩放）[21] | 按自研机器人身高缩放；搬运动作要把物体质量纳入质心 | 超出 → 过滤 |
| 仿真可跟踪性 | 特权跟踪器在仿真中的完成率、跟踪误差（MPJPE）、是否跌倒 | H2O sim-to-data（约 85% 通过）[6]；SONIC 报告仿真 MPJPE-L 22.3 mm，实机 25.7 mm（第三方摘要）[15] | 每条 clip 必须通过 sim2sim（Isaac → MuJoCo）无跌倒 | 不通过 → 丢弃或进入修复队列 |
| 采集层 QC | 时间戳同步误差、掉帧/遮挡间隔、标定漂移、IMU 漂移 | IMU 步态事件误差约 50 ms，光学约 15 ms [62]；TWIST 在线数据存在标定漂移与遮挡 [1] | 每次采集前后各做一次静态标定；用 OptiTrack 作为 IMU 的参考真值，记录漂移 | 超限 → 标记“需重采” |
| 元数据 | 操作员、任务、物体质量/尺寸、地面类型、设备版本、重定向版本 | — | 必填，缺失不入库 | 不入库 |

处置使用“通过 / 需修复 / 丢弃”三档，不做打分。〔证据：阈值来自 PHUMA、OmniRetarget、H2O 等，均为 仅论文或视频展示 或 他人已验证 的各自条目；组合成标准属调研员建议〕

### 2.4 训练（模仿/跟踪）

| 要点 | 内容 | 证据状态 |
|---|---|---|
| RL+BC 优于单纯 RL 或 DAgger | TWIST：特权 teacher 看未来 2 秒参考帧，student 只看当前帧并用 RL+BC（PPO 损失 + KL 到 teacher）；单纯 RL 常出现脚滑，DAgger 对未见动作不稳 [1] | 他人已验证 [1] |
| 末端扰动训练 | 无末端力扰动时站立漂移、不稳；加入后接触类任务（如举箱）更稳 [1] | 他人已验证 [1] |
| 局部坐标系跟踪 | 在机器人局部系跟踪关节位置与根速度，减少累计误差和重定向误差影响 [1] | 他人已验证 [1] |
| 自适应采样 + MoE | GMT：统一策略，Adaptive Sampling 平衡难易动作，Motion MoE 增强专精；训练集为 AMASS+LAFAN1 子集，8925 clips、33.12 小时 [18] | 仅论文或视频展示 [18] |
| 单任务高动态 | BeyondMimic：紧凑跟踪形式 + 共享超参，覆盖翻滚、旋踢、冲刺等；并给出基于引导扩散的任务组合 [11] | 他人已验证（代码 https://github.com/HybridRobotics/whole_body_tracking）[11] |
| 缩放 | SONIC：1.2M→42M 参数、100M+ 帧/700 小时动捕、21k GPU 小时；性能随算力与数据多样性稳步提升 [14] | 他人已验证（NVIDIA 开源 GR00T-WholeBodyControl）[14][16] |
| 交互类 | OmniRetarget：5 个 reward 项 + 简单域随机化，无课程，实机 G1 上完成最长 30 秒 parkour 与 loco-manipulation [7]；ResMimic：通用跟踪器（GMT）为基座 + 任务残差策略 [47] | OmniRetarget 他人已验证；ResMimic 仅论文或视频展示（代码未查到） |

**常见失败模式：** 跟踪策略在训练分布外动作上抖动；力任务（举箱）因“只做位置跟踪”而出现 OOD [1]；动作过长或过动态时由重定向伪影引起失败 [2]。

### 2.5 实机反馈闭环

- **sim2sim 先行：** TWIST 在 MuJoCo 中评测 IsaacGym 训练的控制器，并在 Booster T1 上做 sim2sim [1]；IMU 遥操作论文先 sim2sim 再 sim2real [53]。〔证据：他人已验证 / 仅论文或视频展示〕
- **残差动力学：** ASAP 在实机收集数据训练 delta action 模型，再回到仿真微调策略，在 G1 上缩小误差 [13]（代码 https://github.com/LeCAR-Lab/ASAP）。〔证据：他人已验证〕
- **在线数据回灌：** TWIST 把在线 MoCap 数据混入训练（15K 离线 + 150 在线）[1]。〔证据：他人已验证〕
- **未查到：** 面向“实机日志自动回流到数据质量标准并触发重定向/过滤修复”的公开系统论文，本次检索未查到。

---

## 3. 数据规模判断：13 小时够不够？

### 3.1 已发表工作的数据规模（具体数字）

| 工作 | 训练/采集规模 | 用途 | 来源 |
|---|---|---|---|
| AMASS | 约 40+ 小时、300+ 受试者、11000+ 动作 | 公开基础集 | [26] |
| LAFAN1 | 4.6 小时、77 序列、5 受试者 | 公开小集，常用于高质量动作 | [27] |
| H2O | AMASS 13k 序列 → 10k 重定向 → 约 8.5k 可行 | 实时全身遥操作的模仿器 | [6] |
| OmniH2O | 重定向并增广的 AMASS，14k 序列；真实遥操作数据 OmniH2O-6 共约 40 分钟（六个任务，每个 5–10 分钟） | 全身遥操作 + 学习 | [4]（数字来自摘录页） |
| HumanPlus | 40 小时人体动作数据训练低层策略；技能策略最多 40 条示范，成功率 60–100% | 影子跟随 + 模仿 | [5] |
| TWIST | 公开集 15,000+ clips、约 42 小时（AMASS+OMOMO，滤掉爬楼梯等）+ 自采 150 clips、约 0.5 小时；评测集 50 clips | 全身遥操作控制器 | [1] |
| GMT | AMASS+LAFAN1 子集：8925 clips、33.12 小时 | 通用动作跟踪 | [18] |
| PHUMA | 73 小时物理可靠语料；Humanoid-X 过滤后保留 27.1% | 视频+动捕数据集 | [21] |
| OmniRetarget | 生成 8 小时以上轨迹；公开 4.0 小时（OMOMO 3.0 + 自采 0.5 + 0.5） | 交互类任务 | [7][9] |
| SONIC | 700 小时、1 亿帧以上动捕；21k GPU 小时 | 通用跟踪基础模型 | [14] |
| BONES-SEED | 142,220 条、约 288 小时（含镜像） | 公开数据集 | [25] |
| TWIST2 | 1 名操作员 15 分钟采 100 条示范，成功率接近 100% | 遥操作数据采集效率 | [34] |
| Mobile ALOHA | 每任务 50 条示范；与静态 ALOHA 数据联合训练可使成功率最多提升 90% | 移动操作模仿学习 | [40] |
| SONIC + GR00T N1.5（第三方摘要） | 物体拾取 3,900 条轨迹（13 种物体各 300）：胡萝卜 75%、刷子 95%；200 条轨迹的任务 70%；五个任务平均 75% | VLA 全身 loco-manipulation | [15] |
| Helix（厂商） | 约 500 小时遥操作数据（上肢） | 上肢 VLA | [58] |
| Helix 02 S0（厂商） | “1000+ 小时人体动作与仿真训练”（第三方转述） | 全身运动先验 | [59] |
| ProtoMotions（README） | 称 AMASS 全集（40+ 小时）4 张 A100 约 12 小时训完 | 仿真跟踪 | [24] |

### 3.2 判断（调研员分析）

1. **与规模对比：** 13 小时约为 AMASS 的 1/3，约为 TWIST（42 小时）的 1/3，约为 GMT 数据集（33 小时）的 40%，约为 SONIC（700 小时）的 2%。
2. **通用跟踪/通用控制：** 不够。现有通用策略的最小规模也在 30 小时量级 [1][18]，且来自多受试者、多风格的公开集；单人单场景的 13 小时多样性大概率有限（具体构成团队需自查，未查到本团队数据的分布）。
3. **窄任务（带载行走、搬箱、推车、开门）：** 够，前提是质量过关。交互类工作靠“少量示范 + 重定向扩增”：OmniRetarget 从少量示范扩增到不同物体/地形 [7]；HDMI 用单目视频构造结构化参考数据集 [48]；ResMimic 用通用基座 + 残差 [47]。
4. **关键不是小时数，而是分布对齐与质量：** TWIST 的 0.5 小时在线数据显著降低未见动作误差 [1]；H2O 中约 15% 的重定向动作对机器人不可行 [6]；PHUMA 过滤后只剩 27.1% [21]。13 小时里有多少通过第 2.3.1 节的标准，才是有效规模。
5. **建议配方：** 公开数据（AMASS/LAFAN1/OMOMO，经相同过滤）做基础跟踪器 + 自有 13 小时（尤其与目标任务相关的搬运/推拉/开门动作与在线遥操作分布）做混合训练或残差微调。〔证据：他人已验证（TWIST 配方）〕

---

## 4. 遥操作

### 4.1 全身遥操作系统与方案对比

| 系统 | 输入设备 | 控制方式 | 要点（含公开数字） | 证据状态 |
|---|---|---|---|---|
| H2O（2024）[6] | 单个 RGB 摄像头 | 学习式全身模仿器 | 首个学习式实时全身遥操作；sim-to-data 清洗 | 他人已验证 |
| HumanPlus（2024）[5] | RGB 摄像头（姿态估计） | 低层跟踪 + 影子跟随；采集后做 BC | 33DoF 自研机器人；最多 40 条示范，成功率 60–100%；TWIST 指出相机估计的根位置精度较差 [1] | 他人已验证 |
| OmniH2O（2024）[4] | VR 头显、语音、RGB | kinematic pose 为通用接口 | 学生由特权 teacher 蒸馏；可由 GPT-4 驱动；发布 OmniH2O-6；TWIST 称其 VR 关键点主要覆盖上半身 [1] | 仅论文或视频展示（独立仓库未查到） |
| Open-TeleVision（2024）[36] | 沉浸式立体视觉反馈 + 手臂/手镜像 | 上肢遥操作 + 模仿学习 | 四个长程精细任务、两种人形实机 | 他人已验证（https://github.com/OpenTeleVision/TeleVision） |
| AnyTeleop（2023）[37] | 摄像头视觉 | 多臂/多手统一遥操作 | 同一系统支持多种机械臂、手、相机配置 | 他人已验证（重定向库 https://github.com/dexsuite/dex-retargeting） |
| Mobile-TeleVision（2024）[39] | 上肢 IK/重定向 + 下肢 RL | 解耦：上肢精确、下肢鲁棒 | CVAE 上肢运动先验（PMP）；精确操作优于 RL 全身控制 | 仅论文或视频展示（仓库未查到） |
| HOMIE（2025）[35] | 同构外骨骼臂 + 15DoF 动作感应手套 + 脚踏板 | 踏板给速度/高度，关节直映上肢 | 硬件成本约 $0.5k；无需 IK，输出频率高 | 他人已验证（https://github.com/InternRobotics/OpenHomie） |
| TWIST（2025）[1] | OptiTrack 光学动捕 | 全身镜像；RL+BC 控制器 | G1；单一网络；遥操作延迟约 0.9 秒（视频粗测） | 他人已验证（https://github.com/YanjieZe/TWIST） |
| CLONE（2025）[38] | MR 头显（头+手） | MoE 闭环遥操作，位置反馈纠漂移 | 长程轨迹漂移小 | 仅论文或视频展示（仓库未查到） |
| TWIST2（2025）[34] | PICO4U VR（头显+手柄+双踝追踪器） | 全身镜像，免 MoCap | 自制 2DoF 颈部（约 $250）；100 条示范/15 分钟；数据集开源 | 他人已验证（https://github.com/amazon-far/TWIST2） |
| SONIC（2025–2026）[14][16] | PICO VR 全身、摄像头视频、VLA | 统一 token 空间；5 ms 内运动学规划器 | 开源于 GR00T-WholeBodyControl；第三方摘要报告 50 条实机轨迹成功率 100%（零样本）[15][17] | 他人已验证 |
| IMU 衣遥操作（2026）[53] | Virdyn IMU 动捕衣 | 纯运动学、无学习 | sim2sim → sim2real 在 G1 | 仅论文或视频展示 |
| Mobile ALOHA（2024）[40] | 全身遥操作（低成本） | 示范采集 + BC | 50 示范/任务，联合训练提升最多 90% | 他人已验证（https://github.com/MarkFzp/mobile-aloha） |

**方案维度对比（调研员归纳，依据上表引用）：**

| 维度 | 光学动捕（TWIST） | 惯性/光惯融合（本团队） | VR 全身（TWIST2/SONIC） | 外骨骼 + 踏板（HOMIE） | 摄像头（H2O/HumanPlus） |
|---|---|---|---|---|---|
| 全身协调 | 强 [1] | 取决于漂移与接触检测 [53][62] | 强，含踝部追踪 [34] | 弱（下肢由踏板指令，解耦）[35] | 中，根位置较差 [1] |
| 便携/单人 | 弱（场地、标定、遮挡）[1] | 中 | 强（单操作员、可在野外）[34] | 强 | 强 |
| 数据采集效率（公开数字） | 未查到 | 未查到 | 100 条/15 分钟 [34] | 未查到 | 未查到 |
| 主要风险 | 遮挡、标定漂移 [1] | 积累噪声、漂移 [53][62] | 追踪器漂移（未查到量化） | 仅适配同构机器人 | 精度与延迟 |

### 4.2 遥操作作为“危险环境首个落地形态”的可行性

- **检索结果：** 公开资料里未查到“人形机器人全身遥操作在核设施/灾害现场的实际部署”的可核验案例；仅查到遥操作用于危险环境的综述（强调需要对操作员的感官反馈）[61]。〔证据：仅论文或视频展示〕
- **支持因素（有证据）：** 单操作员完成全身遥操作已可行 [34][35]；遥操作数据可直接转为模仿学习数据 [5][34]；解耦指令接口更稳 [35][39][45]。
- **不利因素（有证据）：** 遥操作延迟约 0.9 秒（TWIST 粗测）[1]；带载能力受限：FALCON 称在默认姿态下每臂超过 2 kg 的载荷搬运受限 [46]；跨场景泛化弱（Humanoid World：G1 在未见场景下推车 50 次仅 9 次成功，跨场景最高成功率 14%，实机平均比仿真低 23.1 个百分点）[52]。
- **未查到：** 通信中断/带宽受限、摔倒后自恢复、触觉/力反馈对人形全身遥操作的量化收益等，在本次检索中缺少公开量化结果。
- **判断（调研员）：** 首个落地形态应是“指令式半自主遥操作”：操作员只给速度、身高、双手目标，平衡与步态由学习控制器负责。理由：对延迟与掉线更宽容，也不要求操作员全身动作稳定，契合团队当前“只会平地行走”的现状。〔证据：依据 他人已验证 的 HOMIE [35]、Mobile-TeleVision 〔仅论文或视频展示〕[39]、AMO〔仅论文或视频展示〕[45]〕

### 4.3 遥操作数据如何转化为训练数据

| 环节 | 做法 | 公开证据 | 证据状态 |
|---|---|---|---|
| 记录内容 | 头部相机 RGBD、头/手目标位姿（相对根）、关节目标，30 Hz | OmniH2O-6 [4] | 仅论文或视频展示 |
| 低层控制器蒸馏 | teacher→student：H2O/OmniH2O 用 DAgger；TWIST 的 RL+BC 优于 DAgger [1][4][6] | 同上 | 他人已验证 |
| 行为克隆策略 | ACT（Action Chunking Transformer）[41]；Diffusion Policy [42]；HumanPlus 用 egocentric 视觉 BC（≤40 示范）[5] | 见引用 | 他人已验证（ACT https://github.com/tonyzhaozh/act；DP https://github.com/real-stanford/diffusion_policy） |
| 全身视觉策略 | TWIST2：Diffusion Policy 直接预测全身关节位置，再喂给低层跟踪器；展示全身灵巧操作与踢球 [34] | [34] | 他人已验证 |
| VLA 接口 | SONIC：VLA 输出与遥操作同格式的控制信号（3 个上肢位姿、基座高度、导航指令），经运动学规划与统一 token 执行；90%（20 次）等结果 [15] | [14][15] | 他人已验证 |
| 联合训练 | Mobile ALOHA：与静态 ALOHA 数据联合训练，50 示范/任务最多提升 90% [40] | [40] | 他人已验证 |
| 采集效率 | TWIST2：100 条/15 分钟 [34] | [34] | 他人已验证 |
| 人在回路 DAgger（策略级） | 本次检索未查到专门针对人形 loco-manipulation 的验证；上述 DAgger 多用于 teacher→student 蒸馏而非人类纠错 | — | 未查到 |

**实践要点（建议）：** 同时存两层数据——“操作员指令层”（遥操作前的 mocap/VR 数据）和“机器人执行层”（实际关节目标与状态），以便后续既能训练策略输出“指令”（VLA/ACT 路线 [15][34]），也能训练输出“关节目标”的策略（OmniH2O 路线 [4]）。

---

## 5. loco-manipulation

### 5.1 主要路线

| 路线 | 思想 | 代表 | 证据状态 |
|---|---|---|---|
| A. 分层/解耦（上肢 IK 或模仿 + 下肢 RL） | 上肢精确、下肢鲁棒，减少耦合训练难度 | Mobile-TeleVision [39]；HOMIE [35]；AMO（轨迹优化 + RL，G1，29DoF 全身 + 每手 7DoF，含模仿学习自主执行）[45]；GR00T 解耦 WBC [16]；WholeBodyVLA 的 LMO RL 策略 [49] | HOMIE 他人已验证；其余 仅论文或视频展示（GR00T WBC 他人已验证） |
| B. 通用跟踪器 + 上层接口 | 全身运动模仿作为通用抽象 | HOVER 多模式蒸馏 [12]；TWIST [1]；GMT [18]；SONIC [14]；BeyondMimic [11] | HOVER 仅论文或视频展示（仓库 https://github.com/NVlabs/HOVER）；TWIST/SONIC/BeyondMimic 他人已验证 |
| C. 交互保持的参考动作 + RL 跟踪 | 人-物/人-环境交互作为参考数据 | OmniRetarget [7]；HDMI [48]；ResMimic [47] | OmniRetarget、HDMI 他人已验证（HDMI https://github.com/LeCAR-Lab/HDMI）；ResMimic 仅论文或视频展示 |
| D. 力自适应/带载 RL | 训练时显式引入末端力或载荷 | FALCON 双智能体（下肢稳定 + 上肢带隐式力补偿）[46]；HULK（MPC 引导 RL + 捕获点控制屏障函数 + 蒸馏）[51] | FALCON 他人已验证（https://github.com/LeCAR-Lab/FALCON）；HULK 仅论文或视频展示 |
| E. 端到端 VLA / Large Behavior Model | 视觉与语言直接到全身 | Helix 02（S2 语义 / S1 视觉运动 / S0 全身运动先验）[59]；Atlas LBM（450M 参数 Diffusion Transformer，单一策略控制手和脚）[60]；GR00T N1/N1.6 以 GR00T-WholeBodyControl 作低层 [54][55]；LeVERB（合成数据训练，分层潜变量 VLA + RL WBC）[50] | Helix 02、Atlas LBM 仅厂商宣称；GR00T N1 他人已验证；N1.6 仅论文或视频展示；LeVERB 仅论文或视频展示 |

**VLA 系对下半身的处理：**
- **Helix（2025-02）：** 官方描述为控制“整个上半身”的 35DoF 动作空间，200 Hz，约 500 小时遥操作数据 [58]；下半身未包含在该版本中。〔证据：仅厂商宣称〕
- **Helix 02（2026-01-27）：** 官方称单一神经系统直接从像素控制全身；S0 为约 10M 参数网络、在重定向人体动作上训练；展示 4 分钟自主洗碗机装卸，含 61 个 loco-manipulation 动作 [59]。〔证据：仅厂商宣称〕
- **GR00T N1.6：** 低层由 GR00T-WholeBodyControl（RL 训练的全身控制器）负责，导航策略通过速度指令接入；即“VLA 在上、RL 全身控制在下”[55]。〔证据：仅论文或视频展示〕
- **π0 / π0.5：** 公开成果针对单臂、双臂和轮式移动操作平台；π0.5 的平台为轮式全向底盘 + 躯干升降 + 双 6DoF 臂，18–19 维动作空间 [56][57]。未查到其对双足下半身的公开控制结果。〔证据：π0 他人已验证（https://github.com/Physical-Intelligence/openpi）；π0.5 仅论文或视频展示〕
- **Atlas LBM：** 单一模型直接控制整个机器人，“手脚几乎同等对待”（厂商/合作方说法）[60]。〔证据：仅厂商宣称〕
- **SONIC + GR00T N1.5：** VLA 输出遥操作格式信号，通过统一 token 接口驱动全身策略 [14][15]。〔证据：他人已验证〕

### 5.2 代表性实机结果（带载、推拉、开门、搬箱）

| 任务 | 工作 | 实机结果（原文数字） | 证据状态 |
|---|---|---|---|
| 带载行走 | FALCON [46] | G1 每手 1.2 kg 载荷，行走 0.5 m/s；载荷搬运 0–20N、拉车 0–100N（最多约 30% 体重的末端力范围）；默认姿态下每臂 >2 kg 受限 | 他人已验证 |
| 带载行走 | HULK（2026-10）[51] | G1 上：搬运载荷 AMO 与 HULK 均可到 12.25 kg；冰箱 7.0 kg、罐体 6.1 kg；推拉车 5/6 次（共同载荷）对比最佳基线 3/6；拉车最高 300 kg | 仅论文或视频展示 |
| 推/拉 | WholeBodyVLA [49] | 推车含 50 kg 以上载荷；VLA 约 10 Hz 解码双臂关节动作与移动指令，由 50 Hz LMO 策略执行 | 仅论文或视频展示 |
| 开门 | HDMI [48] | G1 连续 67 次双向过门（手推门、转身、脚踢门）；6 个实机 loco-manipulation 任务、仿真 14 个 | 他人已验证 |
| 开门 | FALCON [46] | 开门 0–40N | 他人已验证 |
| 搬箱/抬物 | TWIST [1] | G1 蹲下搬地面箱、搬运玩具、用脚运箱、脚踢门同时手持物体 | 他人已验证 |
| 搬箱/抬物 | ResMimic [47] | 单膝跪地抬箱、箱子背到背上、蹲下抬箱、抬椅子（真实 G1） | 仅论文或视频展示 |
| 长程交互 | OmniRetarget [7] | 最长 30 秒 parkour 与 loco-manipulation（G1） | 他人已验证 |
| 自主 VLA 全身 | SONIC + GR00T N1.5 [15] | 5 个任务平均 75%（每任务 10–20 次）；其他任务 90%（20 次）等 | 他人已验证 |
| 基准 | Humanoid World（2026-12）[52] | 实机 G1 与仿真 Pearson 相关 0.910；实机平均比仿真低 23.1 个百分点；GR00T N1.7、Ψ0 在柜门关闭实机 78%/70%、篮子搬运 60%/54%（未单独核验 N1.7 发布）；未见场景最多 14% | 仅论文或视频展示 |

### 5.3 难点与未解决问题

1. **载荷与力：** 载荷改变质心与关节力矩；FALCON 以 0–100N 末端力课程应对 [46]，HULK 用载荷动力学预测引导 RL [51]；但可重复的重载（>12 kg）实机结果仍稀缺，仅 HULK 的小规模试验（如 4/4、5/6）[51]。
2. **泛化：** 单任务强、跨场景弱 [52]。
3. **仿真-实机差距：** Humanoid World 实机平均低 23.1 个百分点 [52]。
4. **VLA 与低层接口：** 有的工作用速度命令（GR00T 路线 [55]），有的用统一 token（SONIC [14]），有的用潜变量（LeVERB [50]）；哪种在带载下最稳，未查到系统对比。
5. **数据：** 遥操作数据少；WholeBodyVLA 明确把“遥操作数据稀缺”和“决策-执行错位”作为动机 [49]。
6. **安全：** HULK 的成功判据包括“不触发关节力矩保护停机” [51]，说明力矩余量是实机瓶颈。
7. **灵巧手 + 载荷同时：** 未查到针对“带灵巧手的全身带载”的系统性结果。

---

## 6. 对本团队的启示

### 6.1 先做什么（顺序建议）

1. **先固化“数据质量标准 + 自动化 QC”**（第 2.3.1 节）：对现有 13 小时用 GMR 重定向 → 跑指标 → 统计通过率。该通过率决定后续一切。GMR 已支持 OptiTrack FBX 与 Xsens BVH 输入，并把 TWIST/TWIST2 作为下游 [3]。〔证据：他人已验证〕
2. **用公开数据打底训练基础跟踪器：** 以 AMASS/LAFAN1/OMOMO 过滤子集 + 自有数据，复用 TWIST/BeyondMimic 类训练栈 [1][11]；先 sim2sim（MuJoCo）再上机 [1]。〔证据：他人已验证〕
3. **实机先验证“平地跟踪 + 上肢遥操作”**，再做载荷。
4. **遥操作先做指令式：** 速度/身高（脚踏板或摇杆）+ 上肢镜像（动捕/VR），参照 HOMIE 与 Mobile-TeleVision [35][39]；全身镜像作为第二阶段。〔证据：HOMIE 他人已验证〕
5. **评估低摩擦采集方案：** TWIST2 路线（PICO + 追踪器）单人、可在野外，100 条/15 分钟 [34]，并且 GMR 已支持 TWIST2 的 XRoboToolkit [3]。建议保留 OptiTrack 作为“真值与标定参考”，不再作为日常采集主力。（建议）〔证据：他人已验证〕

### 6.2 提升采集效率：工具、流程、人员分工（建议）

**流程：** 采集前标定（静态姿态）→ 采集（每条自动记录元数据）→ 边采边做轻量 QC（掉帧、遮挡、时间戳）→ 夜间批处理（GMR 重定向 + 指标 + sim2sim 可跟踪性）→ 次日早晨看通过率报表 → 失败 clip 进入重采或修复队列。

**工具：** GMR [3]、holosoma 重定向（含 foot-sticking 参数与 OmniRetarget 数据转换）[10]、MuJoCo sim2sim [1]、MimicKit 可读 GMR 格式 [3]（https://github.com/xbpeng/MimicKit）、ACT/Diffusion Policy [41][42]。

**4 人分工：**

| 角色 | 职责 |
|---|---|
| A：采集与动捕运维 | 光惯设备标定、采集协议、操作员培训、元数据规范、数据版本管理 |
| B：重定向与数据 QC | GMR 配置、指标脚本、批处理流水线、自动报表 |
| C：控制与 sim2real | 跟踪器训练、sim2sim、实机部署、力矩/安全包络 |
| D：遥操作与策略学习 | 遥操作界面、ACT/Diffusion Policy、数据格式（指令层 + 执行层）、实机评测 |

### 6.3 1 年内合理的 loco-manipulation 目标（建议）

| 阶段 | 目标 | 关键性能指标 | 对照的公开基线 |
|---|---|---|---|
| 前 3 个月 | 基础跟踪器在平地实机稳定；数据质量标准上线 | 过滤后可用时长；sim2sim 通过率；实机跟踪误差（MPJPE） | TWIST [1]；SONIC 的实机/仿真误差对比 [15] |
| 4–6 个月 | 指令式遥操作 + 1–3 kg 箱体平地行走搬运与放置 | 成功次数/总次数；掉落与跌倒率；关节力矩保护停机次数 | FALCON 每手 1.2 kg [46] |
| 7–9 个月 | 推/拉轻载手推车；推式开门 | 连续成功次数；末端力范围 | FALCON 拉车 0–100N、开门 0–40N [46]；HDMI 67 次过门 [48] |
| 10–12 个月 | 半自主：操作员选目标，机器人自主执行“走到-抓取-搬运-放置”，上肢用 ACT/DP | 自主段成功率；人工接管次数 | TWIST2 视觉策略 [34]；SONIC+N1.5 5 任务平均 75% [15] |

说明：
- 载荷上限必须以自研机器人的力矩余量实测为准（机器人关节力矩规格未查到，需团队提供）；公开数据中 G1 的参考范围是每手 1.2 kg（FALCON）到 12.25 kg（HULK，条件不同）[46][51]。
- 带灵巧手的带载抓取暂不作为 1 年目标。
- 不建议在 1 年内追求端到端 VLA 全身控制：公开的强结果多来自厂商（Helix 02、Atlas LBM）〔仅厂商宣称〕[59][60]，学术侧即使 NVIDIA 路线也依赖独立的低层全身控制器 [14][55]。

---

## 7. 代表性工作清单

“开源链接”：已通过 HTTP 访问核验存在的仓库/页面；无法核验的写“未查到”。

| # | 名称 | 年份 | 核心贡献 | 开源链接 | 证据状态 |
|---|---|---|---|---|---|
| 1 | AMASS [26] | 2019 | 15 个光学 mocap 数据集统一为 SMPL，约 40+ 小时 | https://amass.is.tue.mpg.de/ | 他人已验证 |
| 2 | LAFAN1 [27] | 2020 | 5 人、77 序列、约 4.6 小时动捕 | https://github.com/ubisoft/ubisoft-laforge-animation-dataset | 他人已验证 |
| 3 | OMOMO [29] | 2023 | 物体运动引导的人体动作合成，含人-物交互动捕 | 未单独核验 | 他人已验证 |
| 4 | PHC [23] | 2023 | 渐进多重控制策略，万级 clip 的物理虚拟人跟踪；含失败恢复 | https://github.com/ZhengyiLuo/PHC | 仅仿真已验证 |
| 5 | WHAM [31] | 2023 | 世界坐标系视频人体动作恢复，减少脚滑 | https://github.com/yohanshin/WHAM | 仅论文或视频展示 |
| 6 | TRAM [32] | 2024 | SLAM 恢复相机与度量尺度的人体全局轨迹 | https://github.com/yufu-wang/tram | 仅论文或视频展示 |
| 7 | GVHMR [30] | 2024 | 重力-视角坐标系的全局人体运动恢复；已接入 GMR | https://github.com/zju3dv/GVHMR | 他人已验证 |
| 8 | H2O [6] | 2024 | 首个学习式实时全身遥操作；sim-to-data 清洗 | https://github.com/LeCAR-Lab/human2humanoid | 他人已验证 |
| 9 | OmniH2O [4] | 2024 | kinematic pose 通用接口、多种输入、OmniH2O-6 数据集 | 未查到独立仓库（项目页 https://omni.human2humanoid.com/） | 仅论文或视频展示 |
| 10 | HumanPlus [5] | 2024 | 40 小时动作数据训练低层策略 + 影子跟随 + egocentric BC | https://github.com/MarkFzp/humanplus | 他人已验证 |
| 11 | ExBody [43] | 2024 | 上肢模仿 + 下肢速度跟踪的表达性全身控制 | https://github.com/chengxuxin/expressive-humanoid | 他人已验证 |
| 12 | ExBody2 [44] | 2024 | teacher 生成并过滤不可行动作；解耦速度与关键点跟踪 | 未查到 | 仅论文或视频展示 |
| 13 | Open-TeleVision [36] | 2024 | 沉浸式立体主动视觉遥操作 + 模仿学习 | https://github.com/OpenTeleVision/TeleVision | 他人已验证 |
| 14 | AnyTeleop [37] | 2023 | 通用视觉手臂-手遥操作系统 | https://github.com/dexsuite/dex-retargeting（重定向库） | 他人已验证 |
| 15 | Mobile ALOHA [40] | 2024 | 低成本全身遥操作 + 联合训练（50 示范最多 +90%） | https://github.com/MarkFzp/mobile-aloha | 他人已验证 |
| 16 | ACT / ALOHA [41] | 2023 | 低成本双臂硬件 + Action Chunking Transformer | https://github.com/tonyzhaozh/act | 他人已验证 |
| 17 | Diffusion Policy [42] | 2023 | 动作扩散的视觉运动策略 | https://github.com/real-stanford/diffusion_policy | 他人已验证 |
| 18 | Mobile-TeleVision [39] | 2024 | 预测运动先验（PMP）；上肢 IK + 下肢 RL 解耦 | 未查到 | 仅论文或视频展示 |
| 19 | Humanoid-X / UH-1 [22] | 2024 | 视频挖掘 2000 万+ 机器人姿态；文本控制 | 未查到 | 仅论文或视频展示 |
| 20 | HOVER [12] | 2024 | 多模式蒸馏的统一全身控制器 | https://github.com/NVlabs/HOVER | 仅论文或视频展示 |
| 21 | GR00T N1 [54] | 2025 | 双系统 VLA 开源人形基础模型 | https://github.com/NVIDIA/Isaac-GR00T | 他人已验证 |
| 22 | π0 [56] | 2024 | 基于 VLM 的 flow matching VLA，多平台数据 | https://github.com/Physical-Intelligence/openpi | 他人已验证 |
| 23 | π0.5 [57] | 2025 | 异构数据联合训练，开放世界泛化（轮式移动操作） | 未单独核验 | 仅论文或视频展示 |
| 24 | ASAP [13] | 2025 | 实机数据训练 delta 动作模型对齐仿真-实机 | https://github.com/LeCAR-Lab/ASAP | 他人已验证 |
| 25 | TWIST [1] | 2025 | OptiTrack 全身遥操作；RL+BC；在线+离线数据 | https://github.com/YanjieZe/TWIST | 他人已验证 |
| 26 | AMO [45] | 2025 | 轨迹优化 + RL 的自适应全身控制；G1 | 未查到 | 仅论文或视频展示 |
| 27 | HOMIE [35] | 2025 | 同构外骨骼 + 手套 + 踏板遥操作座舱，约 $0.5k | https://github.com/InternRobotics/OpenHomie | 他人已验证 |
| 28 | FALCON [46] | 2025 | 双智能体力自适应 loco-manipulation | https://github.com/LeCAR-Lab/FALCON | 他人已验证 |
| 29 | VideoMimic [20] | 2025 | 视频 → 人+环境重建 → 全身控制策略 | 未查到 | 仅论文或视频展示 |
| 30 | KungfuBot / PBHC [19] | 2025 | 高动态动作处理管线 + 自适应跟踪课程 | https://github.com/TeleHuman/PBHC | 他人已验证 |
| 31 | GMT [18] | 2025 | 自适应采样 + Motion MoE 的通用跟踪 | 项目页 https://gmt-humanoid.github.io | 仅论文或视频展示 |
| 32 | CLONE [38] | 2025 | MoE 闭环全身遥操作，纠正漂移 | 未查到 | 仅论文或视频展示 |
| 33 | LeVERB [50] | 2025 | 潜变量视觉语言全身控制；合成数据训练 | 未查到 | 仅论文或视频展示 |
| 34 | BeyondMimic [11] | 2025 | 紧凑跟踪形式 + 引导扩散组合 | https://github.com/HybridRobotics/whole_body_tracking | 他人已验证 |
| 35 | GMR [2][3] | 2025 | 通用重定向；系统评估“重定向质量影响策略” | https://github.com/YanjieZe/GMR | 他人已验证 |
| 36 | HDMI [48] | 2025 | 单目视频 → 交互技能；67 次过门 | https://github.com/LeCAR-Lab/HDMI | 他人已验证 |
| 37 | OmniRetarget [7] | 2025 | interaction mesh 重定向，保持接触，数据扩增 | https://github.com/amazon-far/holosoma；https://huggingface.co/datasets/omniretarget/OmniRetarget_Dataset | 他人已验证 |
| 38 | ResMimic [47] | 2025 | GMT 基座 + 残差策略做全身 loco-manipulation | 未查到 | 仅论文或视频展示 |
| 39 | PHUMA [21] | 2025 | 物理可靠 73 小时语料；PhySINK 重定向 | 未查到 | 仅论文或视频展示 |
| 40 | WholeBodyVLA [49] | 2025 | 统一潜变量 VLA + LMO RL；推车、搬箱 | 未查到 | 仅论文或视频展示 |
| 41 | TWIST2 [34] | 2025 | PICO 免 MoCap 全身遥操作；100 条/15 分钟 | https://github.com/amazon-far/TWIST2 | 他人已验证 |
| 42 | SONIC / GR00T-WBC [14][16] | 2025–2026 | 700 小时动捕缩放的运动跟踪基础模型；VR/VLA 统一接口 | https://github.com/NVlabs/GR00T-WholeBodyControl | 他人已验证 |
| 43 | ProtoMotions v3 [24] | 2025–2026 | PyRoki 重定向 + GPU 仿真训练框架 | https://github.com/NVlabs/ProtoMotions | 仅论文或视频展示 |
| 44 | BONES-SEED [25] | 2026 | 142,220 条、约 288 小时，含 G1 重定向 | https://huggingface.co/datasets/bones-studio/seed | 仅厂商宣称 |
| 45 | 基于 IMU 动捕衣的 G1 遥操作 [53] | 2026 | 纯运动学、无学习的实时全身遥操作 | 未查到 | 仅论文或视频展示 |
| 46 | HULK [51] | 2026 | MPC 引导 RL + 控制屏障函数，带载/重载 loco-manipulation | 未查到 | 仅论文或视频展示 |
| 47 | Humanoid World [52] | 2026 | 100 任务 sim-to-real loco-manipulation 基准 | 未查到 | 仅论文或视频展示 |
| 48 | Helix / Helix 02 [58][59] | 2025/2026 | 上肢/全身 VLA；S0-S1-S2 层级 | 未查到 | 仅厂商宣称 |
| 49 | Atlas LBM（Boston Dynamics + TRI）[60] | 2025 | 单一 Large Behavior Model 控制 Atlas 全身 | 未查到 | 仅厂商宣称 |
| 50 | GR00T N1.6 [55] | 2025 | 改进的 VLA；以 GR00T-WBC 为低层 | https://research.nvidia.com/labs/gear/gr00t-n1_6/index.html | 仅论文或视频展示 |
| 51 | Unitree LAFAN1 重定向集 [28] | 2024 | LAFAN1 重定向到 H1/H1_2/G1（仅运动学约束） | https://huggingface.co/datasets/unitreerobotics/LAFAN1_Retargeting_Dataset | 仅厂商宣称 |
| 52 | EgoDex [33] | 2025 | 829 小时第一人称灵巧操作与手指追踪 | 未查到 | 仅论文或视频展示 |

---

## 8. 未查到 / 本次未覆盖

- 人形全身遥操作在核设施、灾害现场的实际部署案例：未查到。
- 针对人形光惯融合动捕数据管线的公开论文：未查到。
- 人在回路 DAgger 用于人形 loco-manipulation 的专门验证：未查到。
- 实机日志自动回流至数据质量标准的系统：未查到。
- 本团队 13 小时数据的构成与分布、27DoF 机器人的力矩/限位规格：未提供，无法评估。
- 厂商（Figure、Boston Dynamics/TRI）的实机数据均无独立复现。

---

## 参考来源

| 编号 | 标题 | URL |
|---|---|---|
| [1] | TWIST: Teleoperated Whole-Body Imitation System | https://arxiv.org/abs/2505.02833 （全文 https://arxiv.org/html/2505.02833v1） |
| [2] | Retargeting Matters: General Motion Retargeting for Humanoid Motion Tracking | https://arxiv.org/abs/2510.02252 |
| [3] | GMR: General Motion Retargeting（GitHub README） | https://github.com/YanjieZe/GMR |
| [4] | OmniH2O: Universal and Dexterous Human-to-Humanoid Whole-Body Teleoperation and Learning | https://arxiv.org/abs/2406.08858 （数字摘录 https://ar5iv.labs.arxiv.org/html/2406.08858） |
| [5] | HumanPlus: Humanoid Shadowing and Imitation from Humans | https://arxiv.org/abs/2406.10454 |
| [6] | Learning Human-to-Humanoid Real-Time Whole-Body Teleoperation (H2O) | https://arxiv.org/abs/2403.04436 （全文 https://arxiv.org/html/2403.04436v1） |
| [7] | OmniRetarget: Interaction-Preserving Data Generation for Humanoid Whole-Body Loco-Manipulation and Scene Interaction | https://arxiv.org/abs/2509.26633 |
| [8] | OmniRetarget 第三方摘要页（含对比数值） | https://robotics.growbotics.ai/research/papers/omniretarget-interaction-preserving-data-generation-for-humanoid-whole-body |
| [9] | OmniRetarget_Dataset（Hugging Face） | https://huggingface.co/datasets/omniretarget/OmniRetarget_Dataset |
| [10] | holosoma_retargeting（GitHub） | https://github.com/amazon-far/holosoma/tree/main/src/holosoma_retargeting |
| [11] | BeyondMimic: From Motion Tracking to Versatile Humanoid Control via Guided Diffusion | https://arxiv.org/abs/2508.08241 |
| [12] | HOVER: Versatile Neural Whole-Body Controller for Humanoid Robots | https://arxiv.org/abs/2410.21229 |
| [13] | ASAP: Aligning Simulation and Real-World Physics for Learning Agile Humanoid Whole-Body Skills | https://arxiv.org/abs/2502.01143 |
| [14] | SONIC: Supersizing Motion Tracking for Natural Humanoid Whole-Body Control | https://arxiv.org/abs/2511.07820 |
| [15] | SONIC 第三方摘要（含实机成功率与 VLA 数字） | https://tomesphere.com/paper/2511.07820 |
| [16] | GR00T-WholeBodyControl（GitHub） | https://github.com/NVlabs/GR00T-WholeBodyControl |
| [17] | NVIDIA Open-Sources SONIC（二手报道，2026-02-20 开源，50 条轨迹 100%） | http://rits.shanghai.nyu.edu/ai/nvidia-open-sources-sonic-a-foundation-model-for-humanoid-whole-body-control/ |
| [18] | GMT: General Motion Tracking for Humanoid Whole-Body Control | https://arxiv.org/abs/2506.14770 （数据集规模见 https://arxiv.org/html/2506.14770v2） |
| [19] | KungfuBot: Physics-Based Humanoid Whole-Body Control for Learning Highly-Dynamic Skills | https://arxiv.org/abs/2506.12851 |
| [20] | Visual Imitation Enables Contextual Humanoid Control (VideoMimic) | https://arxiv.org/abs/2505.03729 |
| [21] | PHUMA: Physically Reliable Humanoid Locomotion Dataset | https://arxiv.org/abs/2510.26236 |
| [22] | Learning from Massive Human Videos for Universal Humanoid Pose Control (Humanoid-X / UH-1) | https://arxiv.org/abs/2412.14172 |
| [23] | Perpetual Humanoid Control for Real-time Simulated Avatars (PHC) | https://arxiv.org/abs/2305.06456 |
| [24] | ProtoMotions（GitHub 与 PyRoki 重定向教程） | https://github.com/NVlabs/ProtoMotions ；https://nvlabs.github.io/ProtoMotions/tutorials/workflows/retargeting_pyroki.html |
| [25] | BONES-SEED 数据集卡（Hugging Face） | https://huggingface.co/datasets/bones-studio/seed |
| [26] | AMASS: Archive of Motion Capture as Surface Shapes | https://arxiv.org/abs/1904.03278 ；https://amass.is.tue.mpg.de/ |
| [27] | Ubisoft La Forge Animation Dataset（LAFAN1）README | https://github.com/ubisoft/ubisoft-laforge-animation-dataset |
| [28] | Unitree LAFAN1_Retargeting_Dataset（Hugging Face） | https://huggingface.co/datasets/unitreerobotics/LAFAN1_Retargeting_Dataset |
| [29] | Object Motion Guided Human Motion Synthesis (OMOMO) | https://arxiv.org/abs/2309.16237 |
| [30] | World-Grounded Human Motion Recovery via Gravity-View Coordinates (GVHMR) | https://arxiv.org/abs/2409.06662 |
| [31] | WHAM: Reconstructing World-grounded Humans with Accurate 3D Motion | https://arxiv.org/abs/2312.07531 |
| [32] | TRAM: Global Trajectory and Motion of 3D Humans from in-the-wild Videos | https://arxiv.org/abs/2403.17346 |
| [33] | EgoDex: Learning Dexterous Manipulation from Large-Scale Egocentric Video | https://arxiv.org/abs/2505.11709 |
| [34] | TWIST2: Scalable, Portable, and Holistic Humanoid Data Collection System | https://arxiv.org/abs/2511.02832 |
| [35] | HOMIE: Humanoid Loco-Manipulation with Isomorphic Exoskeleton Cockpit | https://arxiv.org/abs/2502.13013 ；https://github.com/InternRobotics/OpenHomie |
| [36] | Open-TeleVision: Teleoperation with Immersive Active Visual Feedback | https://arxiv.org/abs/2407.01512 |
| [37] | AnyTeleop: A General Vision-Based Dexterous Robot Arm-Hand Teleoperation System | https://arxiv.org/abs/2307.04577 |
| [38] | CLONE: Closed-Loop Whole-Body Humanoid Teleoperation for Long-Horizon Tasks | https://arxiv.org/abs/2506.08931 |
| [39] | Mobile-TeleVision: Predictive Motion Priors for Humanoid Whole-Body Control | https://arxiv.org/abs/2412.07773 |
| [40] | Mobile ALOHA: Learning Bimanual Mobile Manipulation with Low-Cost Whole-Body Teleoperation | https://arxiv.org/abs/2401.02117 |
| [41] | Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware (ACT/ALOHA) | https://arxiv.org/abs/2304.13705 |
| [42] | Diffusion Policy: Visuomotor Policy Learning via Action Diffusion | https://arxiv.org/abs/2303.04137 |
| [43] | Expressive Whole-Body Control for Humanoid Robots (ExBody) | https://arxiv.org/abs/2402.16796 |
| [44] | ExBody2: Advanced Expressive Humanoid Whole-Body Control | https://arxiv.org/abs/2412.13196 |
| [45] | AMO: Adaptive Motion Optimization for Hyper-Dexterous Humanoid Whole-Body Control | https://arxiv.org/abs/2505.03738 |
| [46] | FALCON: Learning Force-Adaptive Humanoid Loco-Manipulation | https://arxiv.org/abs/2505.06776 |
| [47] | ResMimic: From General Motion Tracking to Humanoid Whole-body Loco-Manipulation via Residual Learning | https://arxiv.org/abs/2510.05070 |
| [48] | HDMI: Learning Interactive Humanoid Whole-Body Control from Human Videos | https://arxiv.org/abs/2509.16757 |
| [49] | WholeBodyVLA: Towards Unified Latent VLA for Whole-Body Loco-Manipulation Control | https://arxiv.org/abs/2512.11047 |
| [50] | LeVERB: Humanoid Whole-Body Control with Latent Vision-Language Instruction | https://arxiv.org/abs/2506.13751 |
| [51] | HULK: Learning Whole-Body Forceful Loco-Manipulation for Humanoids | https://arxiv.org/abs/2610.08970 |
| [52] | Humanoid World: A Comprehensive Benchmark for Humanoid Loco-Manipulation from Simulation to the Real World | https://arxiv.org/abs/2612.11498 |
| [53] | Real-Time Whole-Body Teleoperation of a Humanoid Robot Using IMU-Based Motion Capture with Sim2Sim and Sim2Real Validation | https://arxiv.org/abs/2605.12347 |
| [54] | GR00T N1: An Open Foundation Model for Generalist Humanoid Robots | https://arxiv.org/abs/2503.14734 |
| [55] | GR00T N1.6（NVIDIA GEAR 页面）；Building Generalist Humanoid Capabilities with Isaac GR00T N1.6（NVIDIA 技术博客） | https://research.nvidia.com/labs/gear/gr00t-n1_6/index.html ；https://developer.nvidia.com/blog/building-generalist-humanoid-capabilities-with-nvidia-isaac-gr00t-n1-6-using-a-sim-to-real-workflow/ |
| [56] | π0: A Vision-Language-Action Flow Model for General Robot Control | https://arxiv.org/abs/2410.24164 |
| [57] | π0.5: a Vision-Language-Action Model with Open-World Generalization | https://arxiv.org/abs/2504.16054 |
| [58] | Helix: A Vision-Language-Action Model for Generalist Humanoid Control（Figure） | https://www.figure.ai/news/helix |
| [59] | Introducing Helix 02: Full-Body Autonomy（Figure） | https://www.figure.ai/news/helix-02 |
| [60] | Boston Dynamics 与 TRI：Atlas + Large Behavior Models（新闻稿与技术博客） | https://pressroom.toyota.com/ai-powered-robot-by-boston-dynamics-and-toyota-research-institute-takes-a-key-step-towards-general-purpose-humanoids/ ；https://www-bostondynamics.com/blog/large-behavior-models-atlas-find-new-footing/ |
| [61] | Teleoperation control for robotic systems in hazardous environments: overview and challenges | https://strathprints.strath.ac.uk/94854/ |
| [62] | Accuracy and Inter-Subject Variability of Gait Event Detection Methods Based on Optical and Inertial Motion Capture（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC12736683/ |

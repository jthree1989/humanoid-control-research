# 学习型人形运动控制与 sim2real / real2sim 调研

> 调研日期：2026-12-13。覆盖 2024–2026 的 arXiv、GitHub、项目主页。
> 面向对象：4 人研究小组（控制理论背景，熟悉视觉 SLAM），自研 27DoF 人形（含并联踝/腰），目前 0.8 m/s 平地行走，尚无楼梯、着陆能力，也没有系统的 sim2real / real2sim 方法论。

---

## 0. 阅读须知

### 0.1 证据状态的固定措辞与判定规则

本文每个条目只使用下列四种标签，措辞原样：

| 标签 | 本文中的判定规则 |
|---|---|
| 他人已验证 | 实机结果之外，另有独立于原作者的团队采用或复现的公开证据（如被其他开源框架纳入、第三方仓库做了实机部署），或同一做法在多个互不相关的团队中被各自报告有效 |
| 仅仿真已验证 | 只有仿真、sim-to-sim 或分析结果，未见实机数据 |
| 仅论文或视频展示 | 原作者在论文/项目页/视频中展示了实机结果，但本次检索未找到独立复现 |
| 仅厂商宣称 | 结论来自厂商文档或商业/媒体页面，没有可核对的实验细节 |

团队自行验证过的状态，本报告因没有做实机实验，一律不使用。标签是对"证据强度"的描述，不是对"方法好坏"的评分。

### 0.2 检索方法与已知局限（请先读）

- 论文存在性与标题用 arXiv API 逐个核对；GitHub 仓库用 GitHub 接口或直接访问核对；查不到的写"未查到"。
- 多数 2025–2026 论文**只读到摘要**（条目里写"依据：摘要"）。凡写到具体数字，均来自摘要、项目页、仓库 README 或我实际打开的正文页面，并给出引用。
- 2026-10 至 2026-12 的论文发表很新，大多未经同行评审，且 [75] 的数字来自一个自动生成的二手摘要页（我已用 arXiv 摘要和 cyclotron 仓库 README 交叉核对其定性结论，但表中数值未与 PDF 逐项核对）。
- 检索中出现的 "RECIWO Labs" 文章宣称 "actuator net 使户外存活率 38%→96%"，该页面无论文/代码/实验细节，疑似营销内容，**本文未采信**。
- 未查到的内容：腰部并联关节在 RL 中的专门文献；Isaac Lab/PhysX 中经实机验证的原生闭链并联建模做法；sim-to-sim 得分与实机成功率之间的定量相关性研究。

---

## 1. 技术地图

### 1.1 路线之间的关系

```
              ┌──────────── 仿真与训练底座（Isaac Lab / MJX·MJWarp / Genesis / ManiSkill）───────────┐
              │                                                                                    │
  速度跟踪 RL locomotion ──(加风格先验)──► AMP / 模仿式 RL ──(参考动作→逐帧跟踪)──► 运动跟踪 (DeepMimic 系)
   │  周期/对称奖励                          │                                         │
   │                                         │                                         ├─ 单动作专家：BeyondMimic、KungfuBot、HuB、ASAP 预训练
   │                                         │                                         ├─ 通用跟踪器：GMT、SONIC、TWIST、ExBody2、H2O/OmniH2O、HOVER
   │                                         │                                         └─ 交互/场景：HDMI、OmniRetarget、ResMimic、VideoMimic
   ├─ teacher-student（特权信息→可部署观测）贯穿所有路线
   ├─ 感知式 locomotion：height map / 深度 / LiDAR 体素 ──► 楼梯、崎岖地形、parkour
   ├─ 跌倒恢复/起身；高动态（跑、跳、翻滚、着陆）
   └─ 安全/约束 RL（CaT、拉格朗日、滤波器）
              │
              └── sim2real 方法论：域随机化、执行器模型、系统辨识、延迟、sim-to-sim、实机数据回流（第 2 节）
```

直观理解：**速度跟踪**给出"能走"，**AMP/模仿**给出"走得像人、少调奖励"，**运动跟踪**把"任意参考动作"变成统一接口（高动态技能、遥操作、上层规划都挂在它上面），**感知**让策略看到台阶/障碍，**teacher-student** 与 **sim2real** 是把前面各种能力落到实机的横向支撑。

### 1.2 各路线条目

每条按：解决什么问题 / 核心思想 / 关键前提 / 已知局限 / 代表工作与链接 / 实机验证 / 证据状态。

#### A. 速度跟踪式 RL locomotion（含对称、周期奖励）

- **解决什么问题**：从仿真中学到能响应 (vx, vy, ωz) 指令的鲁棒步态，是几乎所有人形实机落地的起点。
- **核心思想**：大规模并行 PPO + 奖励塑形（速度跟踪、足端离地时间、关节力矩/加速度/动作变化率惩罚等）+ 域随机化。Rudin 等证明在单 GPU 上数分钟可训练出四足行走 [2]；legged_gym / rsl_rl 成为事实上的基础代码 [16]。人形上的两类常用结构化先验：**周期（相位）奖励**——Siekmann 等的 periodic reward composition 以周期性奖励描述各种步态并在 Cassie 上实机验证 [20]，Humanoid-Gym 强调零样本 sim2real，并内置 Isaac Gym → MuJoCo 的 sim-to-sim [12]；**对称性**——Mittal 等系统讨论了任务对称策略（镜像损失/数据增广/对称网络）[21]。
- **关键前提**：仿真动力学与实机足够接近（见第 2 节）；足够的 history 或状态估计来补偿部分可观测。
- **已知局限**：纯奖励设计需要大量调参；步态不"像人"；单独做速度跟踪不涉及复杂地形。
- **代表与链接**：legged_gym/rsl_rl [16]；unitree_rl_gym（流程明确写为 Train → Play → Sim2Sim → Sim2Real，支持 Go2/H1/H1_2/G1）[14]；Humanoid-Gym [12]；Booster Gym（Booster T1 全向行走、抗扰、地形适应）[13]；Berkeley Humanoid（轻量自研机器人、"仿真复杂度低"、轻度域随机化即可户外行走）[19]；Radosavovic 等的 transformer 实机人形 locomotion [17][18]；Li 等 Cassie 的双历史（长/短 I/O history）架构 [22]。
- **实机验证**：多个平台、多个团队均有实机结果（XBot、Booster T1、Berkeley Humanoid、Cassie、G1 等）。
- **证据状态**：他人已验证（依据：Humanoid-Gym、Booster Gym、Berkeley Humanoid、unitree_rl_gym 在不同机器人上各自报告实机行走 [12][13][14][19]）。对称损失在人形上的单独增益：仅论文或视频展示 [21]。

#### B. AMP / 模仿式 RL

- **解决什么问题**：用少量参考动作代替繁琐的步态奖励，得到更自然、更稳定的风格。
- **核心思想**：AMP 用判别器判断"状态转移是否像参考数据"，把判别分数作为风格奖励，与任务奖励相加 [23]；DeepMimic 是更早的"逐帧模仿 + 任务奖励"范式 [24]；PHC 面向仿真人形的大规模模仿 [25]。
- **关键前提**：有可重定向到本机构型的参考动作（人类 mocap、生成、或自己的 MPC/规划步态）。
- **已知局限**：判别器训练可能不稳、风格与任务奖励的权重敏感；参考若与机器人不匹配，会限制性能。
- **代表与链接**：TienKung-Lab（Isaac Lab 上的 AMP 工作流，含 sim2sim 主题标签）[26]；cyclotron/Asimov 1 用 PPO+AMP，参考为 49 s 生成步走片段 [75]；Booster Lab 把动作数据整理、real-to-sim 模型适配、AMP 训练、sim2real 串成流水线（依据：摘要）[72]。
- **实机验证**：[75] 在 3 台独立组装的 Asimov 1 上实机行走；[72] 在 Booster T1 上验证、K1 上为初步验证。
- **证据状态**：他人已验证（依据：AMP 式人形步态在 TienKung、Asimov 1、Booster T1 等不同团队的机器人上各自出现 [26][72][75]）；AMP 对"并联踝"这类特定机构的收益：仅论文或视频展示 [75]。

#### C. 运动跟踪（Motion Tracking）

- **解决什么问题**：把"任意参考动作"变成统一控制接口，覆盖舞蹈、武术、遥操作、上层规划与 loco-manipulation。
- **核心思想**：参考动作 → 逐帧跟踪奖励（关节、根、关键点）→ 策略。差异主要在：单动作专家还是通用策略、是否蒸馏、参考的可行性处理、部署接口。

| 代表 | 要点 | 实机 |
|---|---|---|
| BeyondMimic [33] | 紧凑的跟踪形式，同一套超参覆盖空翻、旋踢、冲刺等；再蒸馏为潜在扩散模型做测试时引导（遥操作、避障）；**训练只用厂家标称参数，未做额外系统辨识**，部署框架为 C++ 低延迟实现 | G1 零样本 |
| ASAP [31] | 预训练跟踪策略 + 用实机数据训练 delta action 模型来对齐仿真，再微调 | G1，实机跟踪误差最多降 52.7% |
| GMT [32] | 单一统一策略跟踪多样动作 | 实机 |
| KungfuBot [34] | 面向高动态技能的物理可行性过滤与自适应跟踪 | G1 |
| HuB [38] | 参考动作修正 + 平衡感知学习 + sim2real 鲁棒训练；极端单腿平衡 | G1 |
| TWIST [35] | 遥操作全身模仿；利用未来参考帧与真实 mocap 数据改善跟踪 | 实机 |
| SONIC [36] | 把动作跟踪"规模化"，并接 kinematic planner、VR 遥操作、VLA 的统一 token 空间（依据：摘要） | 摘要未明确 |
| H2O / OmniH2O [27]、ExBody / ExBody2 [28][29]、HOVER [30] | 以"全身运动模仿"为通用抽象：特权 teacher → 稀疏观测 student；HOVER 多模式蒸馏；ExBody2 用 teacher 过滤不可行动作 | 实机 |
| HDMI、OmniRetarget、ResMimic、VideoMimic [37] | 交互保持重定向、残差学习、视频→场景交互 | 见各文 |

- **关键前提**：高质量、物理可行的参考；本体状态估计（BeyondMimic 论文自己指出扩散模型继承状态估计误差 [33]）；精确的机器人模型与低延迟部署。
- **已知局限**：BeyondMimic 的扩散控制器预测视野仅 0.64 s，起止动作易踉跄，且对细粒度目标引导较弱 [33]；通用多技能策略往往比单动作专家"不够锐"（BeyondMimic 论文对此类先前工作的评价是 RL 探索不足、动作不自然 [33]）；对"并联踝/腰"的力矩与限位不一致很敏感（见第 3 节）。
- **开源**：whole_body_tracking（BeyondMimic 训练，GitHub 接口显示该仓库已归档）[33]、holosoma [39]、mjlab/unitree_rl_lab 等纳入了 BeyondMimic 风格的跟踪任务 [8][15][33]、ASAP [31]、GMT [32]、PBHC [34]、TWIST [35]、human2humanoid [27]、HOVER [30]、GR00T-WholeBodyControl（含 GEAR-SONIC）[36]、ProtoMotions/HumanoidVerse [40]。
- **证据状态**：BeyondMimic——他人已验证（BeyondMimic 论文称其已被 MJLab 与 Unitree RL Lab 采纳 [33]；检索到第三方仓库 G1-MOTION 将其接入"视频→重定向→训练→真机部署"流程 [82]；cyclotron 也在致谢中引用 [75]）。ASAP、GMT、KungfuBot、HuB、TWIST、H2O/OmniH2O、ExBody/ExBody2、HOVER——仅论文或视频展示（本次未找到独立实机复现的明确证据）。SONIC——仅论文或视频展示（仅读摘要）。

#### D. 感知式 locomotion（楼梯/地形/parkour）：blind vs perceptive

- **解决什么问题**：楼梯、台阶、缝隙、障碍；盲走在大台阶、下行、边缘处易失败。
- **blind 路线**：[45] 先在平地轨迹上做序列模型预训练，再在不平地形上 RL 微调，实机跨越自然与人工复杂地形；DWL（Denoising World Model Learning）用去噪世界模型在真实复杂地形上取得结果（依据：摘要）[44]；Cassie 的双历史架构 [22]。
- **perceptive 路线**：
  - *height map / elevation map*：Cassie 上的 [46]："训练用局部 heightmap，再训练从深度图历史预测 heightmap 的预测器"，无显式位姿估计、实机零微调 [46]；PIM（Perceptive Internal Model）训练时用仿真真值高度，推理时用机载持续更新的 elevation map [42]；[43] 针对"地形估计不可靠"场景训练，并报告城市与野外 2 km 测试。
  - *深度端到端*：Humanoid Parkour Learning 的端到端深度 parkour 策略，实机跳上 0.42 m 平台、跨 0.8 m 缝隙，奔跑 1.8 m/s [41]；Hiking in the Wild：深度+本体直出关节动作，带脚点安全机制（Terrain Edge Detection + Foot Volume Points）与 Flat Patch Sampling [48]；PHP：运动匹配拼接技能、DAgger+RL 蒸馏为深度多技能 student，G1 上爬 1.25 m 障碍 [49]。
  - *LiDAR/体素*：Gallant（体素栅格 + 高保真 LiDAR 仿真，保证 sim2real 一致）[47]；稀疏 LiDAR 高程图 + EGAU 修复网络 + 稠密 unsafe-stepping 惩罚做全向上楼梯 [51]。
  - *显式几何条件*：Explicit Stair Geometry Conditioning 提取台阶高度、深度、相对航向角三个可解释参数直接条件化 PPO 策略，Unitree G1 实机室内外上楼，户外连续 33 级 [52]。
  - *规划器引导*：FastStair 在 RL 训练回路里并行放入基于模型的落脚点规划器，Oli 上最高 1.65 m/s，33 级螺旋楼梯 12 s [50]；Gait-adaptive 下视深度相机 + U-Net 重建 under-base 高度图 50 Hz，Oli 上楼梯/缝隙 [53]。
- **关键前提**：可靠的地形感知（含时延、遮挡、里程计漂移）；训练时的感知噪声/漂移随机化要覆盖实机；机器人踝关节行程要允许大俯仰角（见第 3 节"限位角点"）。
- **已知局限**：感知链路误差会直接传到策略；盲走在大/不规则台阶上无安全余量；LiDAR/深度的仿真保真度成本高；多数结果是单平台、少量试验。
- **证据状态**：
  - blind 盲走在中小地形：他人已验证（Radosavovic、Cassie、Berkeley Humanoid 等不同团队各自实机 [19][22][45]）。
  - 人形 elevation-map / 深度 / LiDAR 楼梯：仅论文或视频展示（上述 [41][42][43][47][48][49][50][51][52][53] 均为各自团队的实机展示，本次未找到跨团队复现）。
  - 以上各项中 [44][47][48][50][51][53] 仅读摘要或摘要级信息。

#### E. 跌倒恢复 / 起身

- **解决什么问题**：实机部署的前提——摔倒后能自救，且摔倒时不损坏硬件。
- **核心思想**：HoST 从零学习起身（multi-critic、多地形课程、平滑正则与隐式速度上限以保证可部署）[54]；HumanUP 两阶段学习，G1 从两类典型姿态起身 [55]；HiFAR 多阶段课程 [56]；FRASA [56]；FIRM 把稀疏示范 + RL + 扩散"记忆"整合为统一的防摔/减冲击/起身策略，G1 实机 [57]；Stubborn 用概率终止机制把跟踪与恢复合并训练（依据：摘要，仿真比较）[57]。
- **关键前提**：硬件抗摔、起身力矩足够；躯干/手臂碰撞模型准确；起身要求关节"慢而平滑"以避免力矩/速度饱和 [54]。
- **已知局限**：起身对质量/力矩/摩擦敏感；地形（斜坡、软地面）覆盖有限。
- **证据状态**：HoST、HumanUP、FIRM——仅论文或视频展示（G1 实机；HoST 有开源仓库 OpenRobotLab/HoST [54]）；HiFAR、FRASA、Stubborn——仅仿真已验证（依据：仅读摘要，未核对实机结果，FRASA 未单独核实）。

#### F. 高动态（跑、跳、翻滚、着陆）

- **解决什么问题**：跑跳与高冲击动作；这是 sim2real 差距最大、对执行器模型最敏感的区域。
- **核心思想与进展**：
  - *跟踪式*：BeyondMimic 的空翻/旋踢 [33]、ASAP 的跳跃与踢腿 [31]、KungfuBot [34]。
  - *控制理论引导的奖励*：CLF-RL 把控制 Lyapunov 函数与优化参考轨迹放进 RL 奖励，G1 带腾空相跑步 [58]；后续工作在 G1 上跑到最高 3.3 m/s 并走数百米（依据：摘要）[58]。
  - *以执行器对齐为关键*：Contact-UAN 用 6.5 分钟行走数据训练残差执行器模型，报告跑步力矩降低 20%、力跟踪误差降低 43%，并实现动态跳跃，且"不使用机器人专属域随机化"（G1 29DoF）[59]。
  - *带落地的复合技能*：monkey-bar 任务（跳上—臂荡—跳下）14/15 次实机成功，仿真中显式建模 LiDAR 噪声、电池电压跌落与电机热限（依据：摘要）[60]。
- **关键前提**：准确的力矩-速度包络、反射惯量、接触刚度与脚-地模型；足够的关节力矩余量（Zakka 与 Liao 指出踝部每电机 ±25 N·m，而串联近似给的是固定 ±50 N·m [76]）。
- **已知局限**：**纯"着陆"（落地缓冲）的独立实机研究，本次检索只找到跳下/跳跃类任务的一部分，未找到以"着陆冲击建模与评估"为主题、且被独立复现的人形工作**——写"未查到"。
- **证据状态**：仅论文或视频展示（[31][33][34][58][59][60] 均为各自团队实机展示）。

#### G. 安全 / 约束 RL

- **解决什么问题**：把"关节限位、力矩、速度、接触、能耗、平滑度"从奖励里的权重调参变成显式约束，降低调参成本并减少实机上的危险行为。
- **核心思想**：CaT 把约束转为"随机终止概率"，对现成 PPO 改动很小，Solo 四足实机越障 [61]；Kim 等"奖励 + 约束"框架 [62]；ECO 把能耗与参考动作写成不等式约束并用拉格朗日法，BRUCE 上 sim-to-sim 与 sim-to-real [63]；DeCap 把全身平滑度分解为上/下肢约束组并加有界障碍惩罚，真实人形全身控制任务上降低上肢动作变化率 2.50 倍（依据：摘要）[64]；CoFiT 针对"安全滤波器 + 跟踪策略"做微调，G1 实机违规时间降低 83%（TWIST2）[65]。
- **关键前提**：约束量可在仿真与实机上同口径度量；约束阈值要基于真实硬件包络（这与第 2 节的标定直接相关）。
- **已知局限**：约束 RL 的超参（拉格朗日乘子、容忍度）同样需要调；人形上多数是近 1 年的预印本。
- **证据状态**：CaT——仅论文或视频展示（四足实机，非人形）；ECO、DeCap、CoFiT——仅论文或视频展示（依据：摘要）。

#### H. Teacher-student 与特权信息

- **解决什么问题**：实机拿不到的信息（摩擦、质量、真值高度、接触、未来参考）在仿真里可用，用来加速学习并产生可部署的 student。
- **核心思想**：Lee 等 [3] 的四足 teacher-student；RMA（适应模块估计隐变量）[4]；人形上 H2O/OmniH2O 用特权模仿器当 teacher [27]、ExBody2 用 teacher 生成中间数据并过滤不可行动作 [29]、PIM 训练用真值高度推理用 elevation map [42]、PHP 用 DAgger+RL 蒸馏深度 student [49]、VIRAL 以大规模渲染蒸馏视觉 student 并发现"算力规模对 teacher/student 训练可靠性至关重要，最高用到 64 张 GPU"[80]。
- **关键前提**：student 的观测与实机传感器一致（含噪声、时延、漂移）；蒸馏数据分布覆盖部署分布。
- **已知局限**：student 性能上限受观测质量约束；蒸馏阶段的算力与渲染开销大。
- **证据状态**：他人已验证（依据：多个互不相关团队的人形/四足实机结果 [3][4][27][29][42][49]）。

#### I. 世代 sim 框架

| 框架 | 要点 | 与本团队相关性 | 证据状态 |
|---|---|---|---|
| Isaac Lab [5][6] | Isaac Gym 的后继，GPU 并行物理 + 渲染，内置执行器模型（Implicit/IdealPD/DCMotor/DelayedPD/RemotizedPD/ActuatorNetMLP/LSTM 等）与域随机化工具 | 团队已在用；执行器模型库正好承接第 2 节 | 他人已验证（大量第三方人形工作基于它，如 [26][33][75]） |
| MuJoCo Playground / MJX [7] | `pip install playground`，单 GPU 数分钟训练，支持人形、灵巧手等，状态/像素零样本 sim2real | 适合 sim-to-sim 与闭链并联（[77] 用 MJX 建三种并联机构） | 他人已验证（FastTD3 的 sim2real 指南基于定制 Playground，在 Booster T1 上部署 [73][81]） |
| MuJoCo Warp + mjlab [8][11] | "Isaac Lab API on MuJoCo-Warp"，轻量、可组合；BeyondMimic 风格任务已纳入 | 4090/A5000 可跑，且 MuJoCo 闭链/肌腱约束更自然 | 他人已验证（被 BeyondMimic 论文称为采纳方 [33]；cyclotron/holosoma 提供 MJWarp 后端 [39][75]） |
| Genesis（现称 Genesis World）[10] | 统一多物理引擎 + 渲染 + 编译器，2024-12 起为学术项目，现由 Genesis AI 支持；ASAP 将其用作 sim-to-sim 目标之一 [31] | 可做第二/第三个仿真器做交叉验证 | 仅仿真已验证（作为 sim-to-sim 测试平台，见 [31]） |
| ManiSkill3 [9] | 面向可泛化操作的 GPU 并行仿真+渲染 | 主要用于操作，人形 locomotion 价值有限 | 仅仿真已验证（本次未见人形 locomotion 实机） |
| 其他 | Newton（GPU 物理引擎）[11] 本次仅确认仓库存在，未评估，不下证据判断；humanoid 框架：holosoma（IsaacSim、MJWarp、MuJoCo；PPO/FastSAC；G1/T1；训练-推理-重定向）[39]、HumanoidVerse、ProtoMotions [40]、Humanoid-Gym [12]、Booster Gym [13] | 可直接参考其部署栈 | 他人已验证（holosoma 提供 sim-to-sim 与实机推理流程 [39]） |

---

## 2. sim2real 与 real2sim 的系统方法论（重点）

### 2.1 先区分：谁被多个团队验证过，谁只是单篇声称

| 实践 | 现状 | 证据状态 | 主要依据 |
|---|---|---|---|
| 域随机化（质量/COM、摩擦、PD 增益、推力、观测噪声） | 几乎所有零样本人形工作的标配 | 他人已验证 | [12][13][19][33][66][75] |
| 延迟建模/延迟随机化 | 被多处采用；[75] 实测 13–14 ms 并随机化 0–25 ms；[71] 在 sim-to-sim 中量化延迟裕度 | 他人已验证（作为实践）；具体裕度数值：仅仿真已验证 | [75][71] |
| 执行器模型（物理 DC 电机 → actuator net） | Hwangbo 在 ANYmal 上提出；Isaac Lab 内置；人形上有 UAN 系列 | 他人已验证（四足为主；人形独立复现较少） | [1][6][59][67] |
| 以厂家/CAD 参数 + 低延迟 C++ 部署、不做系统辨识 | BeyondMimic 采用，且被后续框架沿用 | 他人已验证（适用于 CAD/参数可信的 G1 类平台） | [33][82] |
| sim-to-sim（Isaac ↔ MuJoCo）作为放行门槛 | unitree_rl_gym、Humanoid-Gym、holosoma、TienKung-Lab、cyclotron 都内置 | 他人已验证（作为流程）；"sim-to-sim 分数能预测实机成功率"：未查到定量研究 | [12][14][26][39][75] |
| 并联踝：关节空间串联等效 + 固件换算（PR 模式） | Unitree 官方提供 PR 模式；多数 G1 部署沿用 | 他人已验证 | [79][33][39] |
| 并联踝：按线性化映射电机侧增益 J^T K_m J | Asimov 1 在 3 台机器上展示，踝滚转误差降低 5.0–5.6 倍 | 仅论文或视频展示 | [75] |
| 并联踝：显式闭链仿真（MJX 软等式约束） | BRUCE 实机零样本 | 仅论文或视频展示 | [77] |
| delta action 模型（用实机数据对齐仿真） | ASAP，需 mocap | 仅论文或视频展示 | [31] |
| 无监督执行器网络（不需要力矩传感） | UAN（四足操作机）、Contact-UAN（G1） | 仅论文或视频展示 | [67][59] |
| 可微仿真梯度辨识（MJX） | HALO，重载人形 | 仅论文或视频展示 | [68] |
| 多仿真器联合训练 | PolySim，G1 实机 | 仅论文或视频展示 | [70] |
| 关节力矩空间扰动注入替代参数 DR | 人形实机展示 | 仅论文或视频展示 | [69] |

### 2.2 可操作的流程框架（步骤 + 产出 + 判据）

> "判据"里引用文献的数字写明出处；**标注"建议"的是本报告基于文献提出的工程阈值，不是文献结论**，需要你们用自己的数据定标。

**步骤 0：冻结"部署契约"（interface contract）**
- 做什么：把控制频率（sim.dt × decimation）、关节顺序、动作缩放/偏置/裁剪、PD 增益、力矩限幅、观测项顺序写成一个随策略走的元数据文件；部署端启动时核对，不一致就拒绝运行。
- 参照：cyclotron 把这些写进 ONNX 元数据，并明确"运行时应核对自己的设置、不匹配就拒绝，而不是从文件里反向配置自己"；导出时要求 torch/ONNX/TorchScript 输出差异 ≤ 1e-4 [75]。BeyondMimic 把"精确的同步与低延迟 C++ 部署"视为 sim2real 的关键环节 [33]。
- 产出：`deploy_contract.yaml`（或 ONNX metadata）+ 导出一致性测试。
- 判据：导出一致性满足 [75] 的 1e-4；同一段实机日志在训练栈与部署栈重放，观测向量逐项一致（建议）。
- 证据状态：他人已验证（[33][75] 的流程；单项数值阈值为仓库实现）。

**步骤 1：几何与零位标定**
- 做什么：用机械限位对零；确认 IMU 的真实安装位置（[75] 把 IMU 读数取在躯干链接上，因为它实际位于腰偏航关节之上）；确认关节正方向、减速比；**并联机构的"电机角—关节角"映射**（查表或解析）。Zakka 与 Liao 的做法是把 G1 躺倒、手动在电机释放/阻尼模式下摆动脚踝记录俯仰/滚转，得到真实机械限位（俯仰中立附近滚转可达 16–18°，俯仰极端处滚转范围急剧收窄，矩形限位的角点是不可达的）[76]。
- 产出：关节零位表、限位多面体（对并联关节是多元不等式而不是矩形）、映射函数及其雅可比。
- 判据（建议）：关节位姿经正/逆映射往返误差远小于控制分辨率；仿真限位与手测限位吻合。
- 证据状态：仅论文或视频展示（[75][76]，另见 [77]）。

**步骤 2：质量/惯量/质心**
- 做什么：优先使用 CAD + 称重；对无法确认的负载或重载工况做辨识。HALO 用 MJX 可微仿真做两阶段梯度辨识（先校准机器人本体，再辨识未知负载质量分布），实现重载下的零样本迁移 [68]；BeyondMimic 则表明在参数可信时可以不做辨识 [33]。
- 产出：模型参数表及不确定度区间（供步骤 5 作随机化范围）。
- 判据（建议）：同一动作开环回放时，仿真与实机的躯干姿态/足端轨迹误差在不确定度区间内。
- 证据状态：他人已验证（"CAD+标称参数"）；梯度辨识——仅论文或视频展示 [68]。

**步骤 3：执行器与传动建模（real2sim 的核心）**
- 做什么（由简到繁，逐级升级，只有当上一级残差仍不可接受时才升级）：
  1. 理想 PD + 力矩限幅 + 速度相关饱和（DCMotor）+ 关节摩擦/armature；Isaac Lab 已提供 `DCMotor`、`DelayedPDActuator`、`RemotizedPDActuator`（角度相关力矩限）、`ActuatorNetMLP/LSTM` 等 [6]。
  2. 实机采集：chirp/阶跃/空载摆动 + 带载支撑，用以拟合 kp/kd、摩擦、armature、力矩-速度曲线。
  3. 学习型：Hwangbo 的 actuator net 用实机数据拟合电机动力学 [1]；若无力矩传感，用 UAN 以"仿真与实机关节编码器测量差异最小化"来学残差 [67]；Contact-UAN 进一步解决浮动基人形的**接触一致回放**问题（回放起点的接触力不一致会让残差学到"重置伪影"），仅用 6.5 分钟行走数据 [59]。
  4. 并联传动：见第 3 节。
- 产出：执行器模型 + 留出集误差报告（位置跟踪 RMSE、力矩/电流估计误差）。
- 判据（建议）：在未参与拟合的 chirp/步态数据上，仿真关节轨迹误差显著小于不做辨识时；并以下游指标（步骤 7）验证而非仅看拟合误差。
- 证据状态：actuator net——他人已验证（四足）[1][6]；UAN/Contact-UAN——仅论文或视频展示 [59][67]。

**步骤 4：延迟测量与建模**
- 做什么：测"指令发出 → 编码器响应"和"传感器 → 观测"的端到端延迟；对延迟敏感的硬件通道（USB-CAN 等）优先改硬件：[75] 用 SPI-CAN 替代 USB-CAN，实测 13–14 ms，随机化范围取 0–25 ms [75]。
- 延迟裕度：[71] 在 sim-to-sim 中证明，运动跟踪策略在 40 ms 常数延迟下平均存活率降到 15%，裕度仅 20–30 ms；训练时随机化 0–50 ms 后 40 ms 存活率升到平均 95%，裕度升到 50–70 ms，代价是跟踪略松 [71]。
- 产出：延迟分布（均值/抖动）、训练随机化范围、延迟裕度曲线。
- 判据：随机化范围覆盖实测上界并留余量（[75] 约为实测的 2 倍）；延迟裕度明显大于实测延迟（建议）。
- 证据状态：延迟随机化实践——他人已验证；裕度数值——仅仿真已验证 [71]。

**步骤 5：域随机化只覆盖"测量后剩余的不确定性"**
- 原则：[75] 的结论是"哪些失配必须显式建模，而不是靠随机化"，并在 MuJoCo 中比较了"宽随机化"与"硬件信息约束的随机化"，后者跟踪更好（线速度 RMSE 0.170 对 0.187 m/s，且基座滚转波动少 29%）[75]；ASAP 的动机也是"DR 容易过于保守、牺牲敏捷性"[31]。
- 产出：随机化参数表（每项的来源：测量值 ± 不确定度，或经验默认）。
- 判据（建议）：随机化范围全部有"测量/文献"出处；每一项做留一消融，确认没有项被设得"为了鲁棒而过宽"。
- 证据状态：DR 本身他人已验证；"测量约束式 DR 优于宽 DR"——仅论文或视频展示 [75]。

**步骤 6：sim-to-sim（Isaac ↔ MuJoCo/MJWarp）**
- 做什么：策略必须先在第二个仿真器里达标才允许上实机。unitree_rl_gym 明确的流程是 Train → Play → Sim2Sim → Sim2Real，sim2sim 的目的是确认策略"没有过拟合到 Gym 的特性" [14]；Humanoid-Gym 内置 Isaac Gym → MuJoCo 的 sim-to-sim [12]；holosoma 提供 MuJoCo 推理与 MJWarp 训练 [39]；cyclotron 的浏览器查看器用 MuJoCo + ONNX Runtime，"兼作快速 sim2sim 检查"，且对无法计算的观测项直接拒绝运行 [75]。进阶：PolySim 把多个引擎的环境同时放进一次训练（动力学级随机化），在 MuJoCo 上相比 IsaacSim 基线执行成功率提升 52.8（原文单位以摘要为准），并零样本部署到 G1 [70]。
- **注意 harness 自身的误差**：[71] 发现他们最初看到的 sim-to-sim 差距来自测试 harness（缺地面、时间步错误），而不是物理引擎；所以第二仿真器要先"自检"：用同一动作序列回放，对比两仿真器的状态轨迹，再用来评估策略 [71]。
- 产出：sim-to-sim 报告（成功率、跟踪误差、扰动恢复）。
- 判据（建议）：在第二仿真器里，默认随机化范围内的成功率与原仿真器相当，且延迟/摩擦扫描下退化曲线形状一致。
- 证据状态：作为流程——他人已验证；作为实机成功率的预测器——未查到定量研究。

**步骤 7：实机分级放行与评估**
- 阶梯：悬吊/龙门架 → 站立 → 低速踏步 → 平地行走 → 推/踢扰动 → 材质切换（[75] 用 10 次踢击与 4 种地面）。
- **关键性能指标**（建议同时记录，且"仿真与实机用同一口径"）：
  - 速度跟踪误差：纵向/侧向 RMSE（[75] 报告实机相对仿真 0.106 / 0.054 m/s）；
  - 关节级：并联踝滚转/俯仰幅值误差（[75] 的 0.0995→0.0200 rad 等）；
  - 跟踪类：MPJPE、关键点高度偏差；失败判据（Zakka 与 Liao 用躯干/足/手相对参考高度偏差 > 0.25 m 或重力投影偏差 > 0.8 判失败，并做 256 次配对回放 [76]）；
  - 力/力矩：跑步力矩、力跟踪误差（[59]）；
  - 鲁棒性：踢击/推力恢复率、延迟裕度 [71]；
  - 安全：约束违规时间 [65]。
- 产出：每个策略版本一份"仿真/实机对照"表；差异用于回流（步骤 8）。
- 证据状态：他人已验证（"配对对照 + 统一失败判据"作为方法）；具体阈值为建议。

**步骤 8：实机数据回流（real2sim 闭环）**
- 三条已见到的路径：
  1. *delta action*（ASAP）：用实机数据训练一个策略，输出对动作的修正量，使仿真重现实机轨迹，然后在被"校正"的仿真里微调；论文称 sim-to-real 跟踪误差最多降低 52.7%，并在 IsaacGym→IsaacSim、IsaacGym→Genesis 的 sim-to-sim 上也验证；代码里的实机数据采集示例依赖 mocap，仓库自己说"mocap 配置难以跨实验室迁移"[31]。
  2. *执行器残差（UAN/Contact-UAN）*：保留仿真器的刚体与接触物理，只学执行器通道的残差；下游策略在冻结的"UAN 增强仿真"中训练，不再用机器人专属 DR [59]。
  3. *参数辨识*：可微仿真辨识 [68]；以及 [75] 式的逐层测量对齐。
- 产出：校正后的仿真器版本号 + 校正前后实机/仿真轨迹差异。
- 判据：校正后的仿真对留出实机轨迹的预测误差下降，且下游任务（而非仅轨迹拟合）的实机指标提升。
- 证据状态：仅论文或视频展示（[31][59][68]）。

**步骤 9：回归与版本化**
- 任何硬件/固件/参数改动都要重跑步骤 6、7 的基准。cyclotron 提供了可复现的 benchmark 套件与代码状态记录（`code_state.yaml`）[75]，可借鉴"策略 + 机器人模型 commit + 配置"三元绑定。
- 证据状态：仅论文或视频展示（单一开源仓库的做法）。

### 2.3 一页版：这套流程里最该先做的三件事

1. **步骤 0 + 4**：部署契约与延迟测量（成本最低，且 [71][75] 都显示延迟/接口失配是首要风险）。
2. **步骤 3 的第 1–2 级 + 第 3 节的并联映射**：先让关节空间的力矩、增益、限位与实机一致，再谈学习型残差。
3. **步骤 6 + 7**：建立 MuJoCo 第二仿真器与统一指标表，让后续每个改动都能量化比较。

---

## 3. 并联关节（踝、腰）的建模与训练

### 3.1 已查证的事实

- **Unitree G1**：踝关节为并联机构，官方提供两种控制模式——PR 模式（控制俯仰 P/滚转 R，默认，对应 URDF）与 AB 模式（直接控制 A/B 电机，需自行做并联运动学）；硬件上 AB 关节主动、PR 被动，PR 模式由固件通过调节 AB 来间接控制；**腰部俯仰/滚转同样是并联机构，也有 PR/AB 两种模式** [79]（厂商文档，故该条为仅厂商宣称，但与 [76] 的实测一致）。
- **串联等效的近似**：常见 G1 仿真模型把每个踝视为独立驱动的俯仰、滚转两个关节；这忽略了电机到足的传动，并把踝的活动范围近似成矩形 [76]。
- **串联等效的"看不见"的失配**：
  - 限位：真实踝的可达区域在极端俯仰处滚转范围急剧收窄，矩形限位的角点（如脚尖上翘时仍允许 ±15° 滚转）实际不可达；在其 LAFAN1 重定向中，使用原矩形限位时 1.5% 的支撑足姿态超出机械限位 1° 以上 [76]。
  - 力矩：每个电机 ±25 N·m，踝部可输出的力矩是随姿态变化的平行四边形，而串联模型给固定 ±50 N·m；但在其所测的 LAFAN1 动作中，**需要超过单电机 25 N·m 的承重足样本不足 0.1%**，因此"带机械限位的串联模型可能足以用于重定向与初始训练，部署前再用闭链模型验证" [76]。
  - 增益：串联训练用的踝关节增益 28.5 N·m/rad（mjlab 对两个踝电机的合并增益）；如果在实机上把单电机增益 14.25 N·m/rad 直接各配给两个电机，则标称姿态下有效踝俯仰刚度约 62 N·m/rad（超过训练值 2 倍以上）、滚转刚度约 19 N·m/rad（约为训练值的 2/3）；对一个按串联训练的跟踪策略做 256 次配对回放，独立电机增益使失败率由 16% 升到 20%（均为仿真评估）[76]。
- **增益映射的两种实现**：
  - 在电机侧做增益映射：K_u = G^{-T} K_x G^{-1}（G 为传动雅可比，随踝姿态变化；即使 K_x 对角，K_u 也有非对角项，独立电机 PD 无法精确复现，缺失项可由前馈力矩补）[76]。
  - cyclotron 的实现：训练用串联虚拟俯仰/滚转关节，固件用预计算查找表转换关节/电机角并保持固定且相等的电机 PD 增益，仿真里则建模这些增益通过连杆产生的、随姿态变化的关节刚度 J(q)^T K_m J(q)；目标与误差仍在关节空间；README 把它作为单独任务 `…ParallelAnkle…` 提供 [75]。
  - 论文的实机数据：映射增益使踝滚转幅值误差由 0.0995 降到 0.0200 rad（前进）、0.0773 降到 0.0139 rad（后退），俯仰误差降 1.5–2.6 倍；同一策略在 3 台独立组装的机器人上无需逐台调参（数字来自二手摘要 [75]，arXiv 摘要仅确认了"单策略迁移到三台、抗踢、四种地面"）。
- **显式闭链**：
  - Mechanical Intelligence-Aware（BRUCE）用 GPU MuJoCo（MJX）的**软等式约束**对差动滑轮、五杆、四杆三类并联机构做闭链仿真，直接在硬件执行器空间训练；仿真中还建模了并联机构的间隙/柔顺，缺少该建模的策略在后仰倾倒时较脆（脚跟短、被动柔顺限制了脚跟发力）；该设置允许力矩/速度等非位置指令而无需显式逆动力学/雅可比；论文对比了简化串联、四杆、五杆、差动等逐步加入闭链的仿真变体；实机零样本、并与 MPC 对比 [77]。
  - Control of Humanoid Robots with Parallel Mechanisms using Differential Actuation Models：给出膝/踝两种标准机构的**紧凑解析模型**（精确的非线性传动、二阶可微、最小坐标），用于轨迹优化与 RL 的"表观传动阻抗"；对比"恒定减速比"简化，硬件实验显示精度与鲁棒性提升（依据：摘要）[78]。
  - Zakka 与 Liao 在 MuJoCo 中的具体做法：用**固定肌腱**编码机械限位的角点面；用**空间肌腱 + 等式约束**（"tendon"模型，每只脚踝多 4 个自由度）或**带刚体连杆的 connect 约束**（"rod body"模型，多 12 个自由度）重建闭链；重置时必须把电机角也放到闭链上（用几次 Gauss–Newton 迭代），否则会产生很大的纠正力；刚体连杆模型需要开启 `diagexact` 以避免约束行尺度失衡 [76]。
- **Isaac Lab**：内置 `RemotizedPDActuator`（"角度相关力矩限的理想 PD"）[6]，可近似表达并联/远程驱动导致的姿态相关力矩包络，但**本次未查到 Isaac Lab/PhysX 中经实机验证的原生闭链并联建模**，需要自行验证。
- **腰部并联**：**未查到**专门针对腰部并联关节的 RL 文献。推断（需自行验证）：腰与踝同属"两个电机经连杆驱动两个关节"的双自由度并联，可套用 3.2 的做法。

### 3.2 给 27DoF 自研机器人的决策树

1. **你们的驱动层暴露什么接口？**
   - 固件/下位机已做 PR（关节空间）换算并执行关节空间 PD（类似 Unitree PR 模式）：训练用串联等效关节，但必须核对三件事——**有效增益**、**力矩限幅**（是否按电机折算）、**限位多面体**（不是矩形）。
   - 你们直接做电机侧 PD：用 J^T K_m J（[75]）或"算关节力矩再经 G^{-T} 映射为电机力矩"（[76]）。
2. **动作是否高动态/需要用满力矩（楼梯、着陆）？** 是：加做闭链或带反射惯量/力矩包络的验证（MuJoCo 肌腱闭链 [76]、MJX [77]），至少用它**验证**串联训练的策略，再决定是否改训练。
3. **模型里是否有间隙、杆件质量与关节摩擦？** [77] 表明间隙/柔顺建模影响抗扰策略；杆件质量用 rod body 模型（[76]）。
4. **腰**：先测机械限位多面体与传动雅可比，其余同踝（未查到专门文献，属推断）。
5. **评估**：踝滚转/俯仰幅值误差 [75]、独立电机增益 vs 映射增益的配对失败率 [76] 可以直接作为你们的对照实验模板。

### 3.3 证据状态小结

| 做法 | 证据状态 |
|---|---|
| 串联等效 + 固件 PR 换算 | 他人已验证 |
| 电机侧增益映射 J^T K_m J / G^{-T}K G^{-1} | 仅论文或视频展示（[75]）；[76] 的结论——仅仿真已验证 |
| MJX / MuJoCo 显式闭链训练 | 仅论文或视频展示（[77]）；Zakka 与 Liao 的肌腱/刚体闭链——仅仿真已验证（[76]） |
| 解析差动传动模型（膝/踝） | 仅论文或视频展示（依据：摘要）[78] |
| Isaac Lab `RemotizedPDActuator` 表达姿态相关力矩限 | 仅仿真已验证（API 文档，未见并联实机案例）[6] |
| 腰部并联的 RL 专门做法 | 未查到 |
| G1 踝/腰并联的两种控制模式 | 仅厂商宣称 [79] |

---

## 4. 对本团队的启示

### 4.1 立即可复现（单卡 4090 / A5000 可行）

| 项目 | 做法 | 理由与依据 |
|---|---|---|
| 搭建统一的 sim2real 基础设施 | 部署契约、延迟测量、MuJoCo 第二仿真器、指标表（第 2.2 节步骤 0、4、6、7） | 不依赖大算力；[71][75] 的经验直接适用 |
| 并联踝/腰的增益与限位对齐 | 测限位多面体 + 传动雅可比，实现 J^T K J 映射，做"映射 vs 直配"的配对对照 | [75][76]，仿真评估即可 |
| 速度跟踪 + AMP 的基线复现 | cyclotron 在 RTX 4090 上测试过训练代码，Quick Test 约 10 分钟；基线用 4096 环境（A6000/PRO6000 上），显存不足可降低环境数 [75] | 已有 TienKung-Lab（AMP）经验 [26] |
| 脱离 PhysX 的验证 | 在 mjlab/MJWarp 或 holosoma 中复跑同一任务 [8][39] | 同时服务 sim-to-sim 与闭链实验 |
| 快速迭代算法 | FastSAC/FastTD3：论文称单张 RTX 4090 上 15 分钟可训出人形 locomotion（G1、T1，强域随机化）[73]；FastTD3 提供 sim2real 指南（BoosterGym）[81] | 仅论文或视频展示；适合做奖励/随机化消融，不适合替代最终流水线 |
| BeyondMimic 单动作跟踪 | whole_body_tracking 或 mjlab/unitree_rl_lab/holosoma 中的实现；先在小幅度动作上验证 | 他人已验证；本次未核实单卡训练时长，请先做小规模试跑 |
| 楼梯的显式几何条件化 | 只需检测台阶高度/深度/朝向三个参数 [52] | 感知门槛低，4090 够用 |
| 阶段一的盲走台阶基线 | 在 Isaac Lab 粗糙地形课程中加入台阶，teacher 用特权高度，盲 student 作对照 [3][4][45] | 先量化"盲走能做到多高的台阶" |

### 4.2 需要集群（8×H20 / 云端 A100、5090PRO）

- 通用跟踪器（GMT、SONIC 一类）与多动作蒸馏：数据量与训练量大；SONIC 的主题就是"把动作跟踪规模化" [36]。
- 视觉 student 的大规模蒸馏（深度渲染 + DAgger）：VIRAL 报告规模对可靠性至关重要，最高 64 张 GPU [80]；PHP 的深度 student 蒸馏同理 [49]。
- 多引擎联合训练（PolySim）[70] 与系统性的 DR 消融扫描。
- 对第 2 节的消融/扫描任务，可在 4090 上设计，在 H20 上批量跑。

### 4.3 楼梯 / 崎岖地形 / 着陆的最短技术路径

**楼梯（建议顺序，前一步不过判据不进入下一步）**

1. 先把第 2、3 节的基础打牢（并联踝限位对楼梯尤其关键：上楼需要较大的踝俯仰，而真实踝在极端俯仰处滚转范围收窄 [76]——这是对楼梯场景的推断）。
2. 盲走基线：Isaac Lab 台阶课程 + 特权高度的 teacher + history 的 student [3][4][45]；记录能稳定通过的台阶高度与失败模式。
3. 加感知（二选一，团队有 SLAM 基础可优先选 b）：
   - a. 显式台阶几何参数条件化 [52]：感知需求最小，G1 实机连续 33 级；
   - b. PIM 式 elevation map [42]：训练用真值高度，加入与你们 SLAM 里程计相匹配的漂移/延迟/空洞随机化；LiDAR 路线需要 LiDAR 仿真 [47][51]。
4. 落脚安全：稠密的 unsafe-stepping 惩罚 [51]、边缘检测脚点安全 [48]；上、下楼分开评估。
5. 速度提升再考虑规划器引导 [50]。

**崎岖地形**：同上，先 blind + 课程（[45] 的"平地预训练 + 不平地面 RL 微调"思路），再加 height map；注意延迟与感知噪声要进入随机化。

**着陆**（本次未查到专门的、被独立复现的人形着陆研究，以下为组合推断）：
1. 先把"下台阶/小落差"纳入地形课程，让冲击经由低风险路径进入训练；
2. 用运动跟踪管线（BeyondMimic 类 [33]）跟踪**很小的**跳/落参考，沿用其"标称参数 + 低延迟部署"思路，并先在仿真里核对膝/踝的力矩-速度余量（[76] 指出踝力矩包络随姿态变化）；
3. 对冲击敏感的执行器通道做 real2sim：UAN/Contact-UAN 路线（[59] 在 G1 上展示了动态跳跃，并且"用 UAN 微调更高的跳跃能迁移，不用则失败"）；
4. 加约束/滤波保护（CaT [61]、CoFiT [65]）与龙门架保护；
5. 把电池电压跌落、电机热限纳入随机化（[60] 的做法）。

### 4.4 未解决的问题（research gaps）

1. **sim-to-sim 分数与实机成功率的定量关系**：未查到；[71] 只证明了延迟条件下 sim-to-sim 的参考价值，并说明测试 harness 本身会引入错觉。
2. **并联机构的训练级对比**：[75] 与 [76] 分别给出实机/仿真证据，但"闭链训练 vs 串联等效训练 + 增益映射"在同一机器人上的实机对比未查到。
3. **腰部并联**：未查到专门文献。
4. **Isaac Lab/PhysX 的原生闭链并联建模**：未查到经实机验证的做法；已有证据主要来自 MuJoCo/MJX。
5. **着陆/高冲击的建模与评估标准**：缺少统一指标与独立复现。
6. **实机数据回流的门槛**：ASAP 需要 mocap；Contact-UAN 仅靠本体感知，但仍是 2026-10 的新预印本，缺少第三方复现。
7. **感知链路的系统误差**：SLAM 漂移、延迟、稀疏点云与策略鲁棒性的定量关系，不同团队的评估口径不统一。
8. **工程长期可靠性**：热限、电池压降、磨损与间隙演化对 sim2real 的影响，仅 [60][77] 零散涉及。
9. **控制理论接口（本团队的比较优势）**：延迟裕度 [71]、CLF 引导的奖励 [58]、约束 RL/滤波器 [61][65] 之间缺少统一的"稳定裕度 + 学习"框架，可作为研究方向（属本报告的判断）。

---

## 5. 代表性工作清单

> 年份取 arXiv 首次提交年份；"开源链接"仅列本次核实存在的；未核实写"未查到"。

| 名称 | 年份 | 核心贡献 | 开源链接 | 证据状态 |
|---|---|---|---|---|
| Learning agile and dynamic motor skills for legged robots（actuator net） | 2019 | 用实机数据训练执行器网络，提升仿真保真度 [1] | 未查到（arXiv: https://arxiv.org/abs/1901.08652） | 他人已验证 |
| Learning to Walk in Minutes（legged_gym） | 2021 | 单 GPU 大规模并行 PPO 训练行走 [2] | https://github.com/leggedrobotics/legged_gym | 他人已验证 |
| Learning Quadrupedal Locomotion over Challenging Terrain | 2020 | teacher-student 与特权信息 [3] | 未查到（https://arxiv.org/abs/2010.11251） | 他人已验证 |
| RMA | 2021 | 快速运动适应，估计隐变量 [4] | 未查到（https://arxiv.org/abs/2107.04034） | 他人已验证 |
| Isaac Lab | 2025 | GPU 仿真框架，含执行器模型与域随机化 [5] | https://github.com/isaac-sim/IsaacLab | 他人已验证 |
| MuJoCo Playground | 2025 | MJX 训练栈，零样本 sim2real [7] | https://github.com/google-deepmind/mujoco_playground | 他人已验证 |
| mjlab | 2026 | Isaac Lab API on MuJoCo-Warp [8] | https://github.com/mujocolab/mjlab | 他人已验证 |
| Humanoid-Gym | 2024 | 零样本 sim2real + Isaac→MuJoCo sim-to-sim [12] | https://github.com/roboterax/humanoid-gym | 他人已验证 |
| Booster Gym | 2025 | Booster T1 端到端 locomotion 框架 [13] | https://github.com/BoosterRobotics/booster_gym | 他人已验证 |
| unitree_rl_gym | 未查到首发年份 | Train→Play→Sim2Sim→Sim2Real 流程（Go2/H1/H1_2/G1）[14] | https://github.com/unitreerobotics/unitree_rl_gym | 他人已验证 |
| Berkeley Humanoid | 2024 | 低仿真复杂度机器人，轻度 DR 即可户外行走 [19] | https://github.com/HybridRobotics/berkeley-humanoid-lite（Lite 版代码库） | 他人已验证 |
| Real-World Humanoid Locomotion with RL | 2023 | transformer 策略，实机人形行走 [17] | 未查到（https://arxiv.org/abs/2303.03381） | 他人已验证 |
| Periodic Reward Composition | 2020 | 周期奖励描述步态，Cassie 实机 [20] | 未查到（https://arxiv.org/abs/2011.01387） | 他人已验证 |
| AMP | 2021 | 对抗运动先验，风格奖励 [23] | 未查到（https://arxiv.org/abs/2104.02180） | 他人已验证 |
| TienKung-Lab | 2025 | Isaac Lab 的 AMP/sim2sim 工作流 [26] | https://github.com/Open-X-Humanoid/TienKung-Lab | 他人已验证 |
| H2O / OmniH2O | 2024 | 全身遥操作，sim-to-data 过滤 + 特权 teacher [27] | https://github.com/LeCAR-Lab/human2humanoid | 仅论文或视频展示 |
| ExBody | 2024 | 表现力全身控制 [28] | https://github.com/chengxuxin/expressive-humanoid | 仅论文或视频展示 |
| ExBody2 | 2024 | teacher 过滤不可行动作 + student 部署 [29] | https://exbody2.github.io/（项目页；代码仓库未核实） | 仅论文或视频展示 |
| HOVER | 2024 | 多模式蒸馏的全身控制器 [30] | https://github.com/NVlabs/HOVER | 仅论文或视频展示 |
| ASAP | 2025 | delta action 模型对齐仿真与实机 [31] | https://github.com/LeCAR-Lab/ASAP | 仅论文或视频展示 |
| GMT | 2025 | 统一的通用动作跟踪策略 [32] | https://github.com/zixuan417/humanoid-general-motion-tracking | 仅论文或视频展示 |
| BeyondMimic | 2025 | 紧凑的运动跟踪 + 扩散引导；标称参数零样本 [33] | https://github.com/HybridRobotics/whole_body_tracking（已归档） | 他人已验证 |
| KungfuBot | 2025 | 高动态技能的物理可行跟踪 [34] | https://github.com/TeleHuman/PBHC | 仅论文或视频展示 |
| TWIST | 2025 | 遥操作全身模仿系统 [35] | https://github.com/YanjieZe/TWIST | 仅论文或视频展示 |
| SONIC | 2025 | 规模化运动跟踪 + planner/VR/VLA 接口 [36] | https://github.com/NVlabs/GR00T-WholeBodyControl | 仅论文或视频展示 |
| HuB | 2025 | 极端平衡：参考修正 + 平衡感知 + 鲁棒训练 [38] | 未查到（https://arxiv.org/abs/2505.07294） | 仅论文或视频展示 |
| holosoma | 2025 | G1/T1 的训练、推理、重定向一体框架（PPO/FastSAC）[39] | https://github.com/amazon-far/holosoma | 他人已验证 |
| Humanoid Parkour Learning | 2024 | 端到端深度 parkour，跳 0.42 m、跨 0.8 m [41] | https://humanoid4parkour.github.io/（项目页） | 仅论文或视频展示 |
| Perceptive Internal Model (PIM) | 2024 | 训练用真值高度、推理用 elevation map [42] | 未查到（https://arxiv.org/abs/2411.14386） | 仅论文或视频展示 |
| Learning Perceptive Humanoid Locomotion over Challenging Terrain | 2025 | 不可靠地形估计下的鲁棒感知，2 km 测试 [43] | 未查到（https://arxiv.org/abs/2503.00692） | 仅论文或视频展示 |
| Denoising World Model Learning (DWL) | 2024 | 去噪世界模型，复杂地形 [44] | 未查到（https://arxiv.org/abs/2408.14472） | 仅论文或视频展示 |
| Learning Humanoid Locomotion over Challenging Terrain | 2024 | 平地序列预训练 + 不平地 RL 微调的盲走 [45] | 未查到（https://arxiv.org/abs/2410.03654） | 他人已验证 |
| Gallant | 2025 | 体素栅格 LiDAR 感知，楼梯与 3D 受限地形 [47] | 未查到（https://arxiv.org/abs/2511.14625） | 仅论文或视频展示 |
| Hiking in the Wild | 2026 | 深度端到端 parkour + 脚点安全机制 [48] | 未查到（https://arxiv.org/abs/2601.07718） | 仅论文或视频展示 |
| Perceptive Humanoid Parkour (PHP) | 2026 | 运动匹配拼接 + 深度 student 蒸馏，G1 [49] | https://github.com/amazon-far/php_parkour | 仅论文或视频展示 |
| FastStair | 2026 | 规划器引导的 RL，快速上楼梯 [50] | 未查到（https://arxiv.org/abs/2601.10365） | 仅论文或视频展示 |
| Omnidirectional Humanoid Locomotion on Stairs | 2026 | 稀疏 LiDAR 高程图 + 稠密 unsafe-stepping 惩罚 [51] | 未查到（https://arxiv.org/abs/2603.07928） | 仅论文或视频展示 |
| Explicit Stair Geometry Conditioning | 2026 | 三个台阶几何参数条件化 PPO，G1 连续 33 级 [52] | 未查到（https://arxiv.org/abs/2605.09944） | 仅论文或视频展示 |
| HoST | 2025 | 从零学习起身，多姿态 [54] | https://github.com/OpenRobotLab/HoST | 仅论文或视频展示 |
| Learning Getting-Up Policies (HumanUP) | 2025 | 两阶段起身，G1 实机 [55] | 未查到（https://arxiv.org/abs/2502.12152） | 仅论文或视频展示 |
| Unified Humanoid Fall-Safety Policy (FIRM) | 2025 | 防摔 + 减冲击 + 起身统一策略 [57] | 项目页 https://firm2025.github.io/ | 仅论文或视频展示 |
| CaT: Constraints as Terminations | 2024 | 约束转随机终止的约束 RL [61] | https://constraints-as-terminations.github.io/（项目页） | 仅论文或视频展示 |
| FastSAC / FastTD3 | 2025 | 大规模并行下的快速 off-policy 人形训练 [73] | https://github.com/younggyoseo/FastTD3 | 仅论文或视频展示 |
| Unsupervised Actuator Net (UAN) | 2025 | 无需力矩传感的执行器残差校准 [67] | 未查到（https://arxiv.org/abs/2502.10894） | 仅论文或视频展示 |
| Contact-UAN | 2026 | 接触一致回放 + 执行器残差世界模型，G1 [59] | https://contact-uan.csail.mit.edu/（项目页） | 仅论文或视频展示 |
| HALO | 2026 | MJX 可微仿真的两阶段系统辨识，重载 [68] | https://mwondering.github.io/halo-humanoid/（项目页） | 仅论文或视频展示 |
| PolySim | 2025 | 多仿真器动力学随机化 [70] | 未查到（https://arxiv.org/abs/2510.01708） | 仅论文或视频展示 |
| Delay Randomization Widens the Delay Margin | 2026 | 延迟随机化的 sim-to-sim 量化 [71] | 未查到（https://arxiv.org/abs/2610.32277） | 仅仿真已验证 |
| What Matters for Sim-to-Real Locomotion on Your Newly Built Humanoid（Asimov 1） | 2026 | 新机器人的 sim2real 逐层对齐，并联踝增益映射 [75] | https://github.com/menloresearch/cyclotron | 仅论文或视频展示 |
| Closing the loop（G1 推杆踝的 MuJoCo 建模） | 2026 | 机械限位 + 闭链传动 + 增益映射 [76] | 未查到（博客文中提供 MuJoCo 片段） | 仅仿真已验证 |
| Mechanical Intelligence-Aware Curriculum RL（BRUCE） | 2025 | MJX 闭链并联仿真，实机零样本 [77] | https://github.com/alvister88/og_bruce | 仅论文或视频展示 |
| Differential Actuation Models | 2025 | 膝/踝并联的解析传动模型 [78] | 未查到（https://arxiv.org/abs/2503.22459） | 仅论文或视频展示 |
| CLF-RL | 2025 | 控制 Lyapunov 函数引导的 RL，G1 跑步 [58] | 未查到（https://arxiv.org/abs/2509.19573） | 仅论文或视频展示 |
| Genesis World | 2024 | 通用多物理仿真平台 [10] | https://github.com/Genesis-Embodied-AI/Genesis | 仅仿真已验证 |
| ManiSkill3 | 2024 | GPU 并行仿真与渲染 [9] | 未查到（https://arxiv.org/abs/2410.00425） | 仅仿真已验证 |
| Unitree G1 参数与 PR/AB 控制模式文档 | 2026 | 踝/腰并联的两种控制模式 [79] | https://support.unitree.com/home/en/G1_developer/basic_motion_routine | 仅厂商宣称 |

共 56 项，均已通过 arXiv 或 GitHub/项目页核实存在。

---

## 6. 参考来源

> 编号对应正文 [n]。仓库/项目页若本次直接访问或经 GitHub 接口核实存在，则列出；arXiv 条目均经 arXiv API 核对标题。

[1] Learning agile and dynamic motor skills for legged robots — https://arxiv.org/abs/1901.08652
[2] Learning to Walk in Minutes Using Massively Parallel Deep RL — https://arxiv.org/abs/2109.11978
[3] Learning Quadrupedal Locomotion over Challenging Terrain — https://arxiv.org/abs/2010.11251
[4] RMA: Rapid Motor Adaptation for Legged Robots — https://arxiv.org/abs/2107.04034
[5] Isaac Lab: A GPU-Accelerated Simulation Framework for Multi-Modal Robot Learning — https://arxiv.org/abs/2511.04831 ；仓库 https://github.com/isaac-sim/IsaacLab
[6] isaaclab.actuators（执行器模型文档） — https://isaac-sim.github.io/IsaacLab/main/source/api/lab/isaaclab.actuators.html
[7] MuJoCo Playground — https://arxiv.org/abs/2502.08844 ；https://github.com/google-deepmind/mujoco_playground
[8] mjlab: A Lightweight Framework for GPU-Accelerated Robot Learning — https://arxiv.org/abs/2601.22074 ；https://github.com/mujocolab/mjlab
[9] ManiSkill3 — https://arxiv.org/abs/2410.00425
[10] Genesis World（原 Genesis）README — https://github.com/Genesis-Embodied-AI/Genesis
[11] Newton — https://github.com/newton-physics/newton ；MuJoCo Warp — https://github.com/google-deepmind/mujoco_warp
[12] Humanoid-Gym — https://arxiv.org/abs/2404.05695 ；https://github.com/roboterax/humanoid-gym
[13] Booster Gym — https://arxiv.org/abs/2506.15132 ；https://github.com/BoosterRobotics/booster_gym
[14] unitree_rl_gym README — https://github.com/unitreerobotics/unitree_rl_gym
[15] unitree_rl_lab — https://github.com/unitreerobotics/unitree_rl_lab
[16] legged_gym — https://github.com/leggedrobotics/legged_gym ；rsl_rl — https://github.com/leggedrobotics/rsl_rl
[17] Real-World Humanoid Locomotion with Reinforcement Learning — https://arxiv.org/abs/2303.03381
[18] Humanoid Locomotion as Next Token Prediction — https://arxiv.org/abs/2402.19469
[19] Berkeley Humanoid — https://arxiv.org/abs/2407.21781 ；Berkeley Humanoid Lite 代码库 https://github.com/HybridRobotics/berkeley-humanoid-lite
[20] Sim-to-Real Learning of All Common Bipedal Gaits via Periodic Reward Composition — https://arxiv.org/abs/2011.01387
[21] Symmetry Considerations for Learning Task Symmetric Robot Policies — https://arxiv.org/abs/2403.04359
[22] Reinforcement Learning for Versatile, Dynamic, and Robust Bipedal Locomotion Control — https://arxiv.org/abs/2401.16889
[23] AMP: Adversarial Motion Priors — https://arxiv.org/abs/2104.02180
[24] DeepMimic — https://arxiv.org/abs/1804.02717
[25] Perpetual Humanoid Control (PHC) — https://arxiv.org/abs/2305.06456 ；https://github.com/ZhengyiLuo/PHC
[26] TienKung-Lab — https://github.com/Open-X-Humanoid/TienKung-Lab
[27] H2O — https://arxiv.org/abs/2403.04436 ；OmniH2O — https://arxiv.org/abs/2406.08858 ；https://github.com/LeCAR-Lab/human2humanoid
[28] ExBody — https://arxiv.org/abs/2402.16796 ；https://github.com/chengxuxin/expressive-humanoid
[29] ExBody2 — https://arxiv.org/abs/2412.13196 ；https://exbody2.github.io/
[30] HOVER — https://arxiv.org/abs/2410.21229 ；https://github.com/NVlabs/HOVER
[31] ASAP — https://arxiv.org/abs/2502.01143 ；https://github.com/LeCAR-Lab/ASAP
[32] GMT — https://arxiv.org/abs/2506.14770 ；https://github.com/zixuan417/humanoid-general-motion-tracking
[33] BeyondMimic — https://arxiv.org/abs/2508.08241 （正文 https://arxiv.org/html/2508.08241v4）；https://github.com/HybridRobotics/whole_body_tracking ；https://beyondmimic.github.io/
[34] KungfuBot — https://arxiv.org/abs/2506.12851 ；https://github.com/TeleHuman/PBHC
[35] TWIST — https://arxiv.org/abs/2505.02833 ；https://github.com/YanjieZe/TWIST
[36] SONIC — https://arxiv.org/abs/2511.07820 ；https://github.com/NVlabs/GR00T-WholeBodyControl
[37] HDMI https://arxiv.org/abs/2509.16757 ；OmniRetarget https://arxiv.org/abs/2509.26633 ；ResMimic https://arxiv.org/abs/2510.05070 ；VideoMimic https://arxiv.org/abs/2505.03729
[38] HuB — https://arxiv.org/abs/2505.07294
[39] holosoma — https://github.com/amazon-far/holosoma
[40] HumanoidVerse — https://github.com/LeCAR-Lab/HumanoidVerse ；ProtoMotions — https://github.com/NVlabs/ProtoMotions
[41] Humanoid Parkour Learning — https://arxiv.org/abs/2406.10759 ；https://humanoid4parkour.github.io/
[42] Learning Humanoid Locomotion with Perceptive Internal Model — https://arxiv.org/abs/2411.14386
[43] Learning Perceptive Humanoid Locomotion over Challenging Terrain — https://arxiv.org/abs/2503.00692
[44] Denoising World Model Learning (DWL) — https://arxiv.org/abs/2408.14472
[45] Learning Humanoid Locomotion over Challenging Terrain — https://arxiv.org/abs/2410.03654
[46] Learning Vision-Based Bipedal Locomotion for Challenging Terrain — https://arxiv.org/abs/2309.14594
[47] Gallant — https://arxiv.org/abs/2511.14625
[48] Hiking in the Wild — https://arxiv.org/abs/2601.07718
[49] Perceptive Humanoid Parkour — https://arxiv.org/abs/2602.15827 ；https://github.com/amazon-far/php_parkour ；Terrain-Indexed Motion Priors — https://arxiv.org/abs/2611.08056
[50] FastStair — https://arxiv.org/abs/2601.10365
[51] Omnidirectional Humanoid Locomotion on Stairs via Unsafe Stepping Penalty and Sparse LiDAR Elevation Mapping — https://arxiv.org/abs/2603.07928
[52] Explicit Stair Geometry Conditioning for Robust Humanoid Locomotion — https://arxiv.org/abs/2605.09944
[53] Gait-Adaptive Perceptive Humanoid Locomotion with Real-Time Under-Base Terrain Reconstruction — https://arxiv.org/abs/2512.07464
[54] HoST: Learning Humanoid Standing-up Control across Diverse Postures — https://arxiv.org/abs/2502.08378 ；https://github.com/OpenRobotLab/HoST
[55] Learning Getting-Up Policies for Real-World Humanoid Robots — https://arxiv.org/abs/2502.12152
[56] HiFAR — https://arxiv.org/abs/2502.20061 ；FRASA — https://arxiv.org/abs/2410.08655
[57] Unified Humanoid Fall-Safety Policy from a Few Demonstrations — https://arxiv.org/abs/2511.07407 ；https://firm2025.github.io/ ；Stubborn — https://arxiv.org/abs/2606.12814
[58] CLF-RL — https://arxiv.org/abs/2509.19573 ；Chasing Autonomy — https://arxiv.org/abs/2603.25902
[59] Contact-UAN — https://arxiv.org/abs/2610.18991 ；https://contact-uan.csail.mit.edu/
[60] Learning Agile Perceptive Traversal of Sparse 3D Structures for Humanoids — https://arxiv.org/abs/2608.29769
[61] CaT: Constraints as Terminations — https://arxiv.org/abs/2403.18765 ；https://constraints-as-terminations.github.io/
[62] Not Only Rewards But Also Constraints — https://arxiv.org/abs/2308.12517
[63] ECO — https://arxiv.org/abs/2602.06445
[64] DeCap（Smoothness as a Constraint for Stable Humanoid Locomotion） — https://arxiv.org/abs/2609.24552
[65] Filter-Aware Fine-Tuning for Safe Humanoid Whole-Body Tracking (CoFiT) — https://arxiv.org/abs/2610.02341
[66] Sim-to-Real Transfer of Robotic Control with Dynamics Randomization — https://arxiv.org/abs/1710.06537
[67] Bridging the Sim-to-Real Gap for Athletic Loco-Manipulation (UAN) — https://arxiv.org/abs/2502.10894
[68] HALO — https://arxiv.org/abs/2603.15084
[69] Sim-to-Real of Humanoid Locomotion Policies via Joint Torque Space Perturbation Injection — https://arxiv.org/abs/2504.06585 （扩展版 https://arxiv.org/abs/2603.21853）
[70] PolySim — https://arxiv.org/abs/2510.01708
[71] Delay Randomization Widens the Delay Margin of Learned Humanoid Motion Trackers — https://arxiv.org/abs/2610.32277
[72] Booster Lab — https://arxiv.org/abs/2606.27813
[73] Learning Sim-to-Real Humanoid Locomotion in 15 Minutes — https://arxiv.org/abs/2512.01996 ；https://younggyo.me/fastsac-humanoid ；FastTD3 — https://arxiv.org/abs/2505.22642
[74] Learning-based legged locomotion; state of the art and future perspectives — https://arxiv.org/abs/2406.01152
[75] What Matters for Sim-to-Real Locomotion on Your Newly Built Humanoid — https://arxiv.org/abs/2612.03747 ；二手摘要页 https://peasant98.github.io/digest/2612.03747/ ；仓库与 README https://github.com/menloresearch/cyclotron
[76] Zakka & Liao, Closing the loop: How to model the Unitree G1's push-rod ankle in MuJoCo (2026-11-16) — https://kzakka.com/closing-the-loop/
[77] Mechanical Intelligence-Aware Curriculum RL for Humanoids with Parallel Actuation — https://arxiv.org/abs/2507.00273 ；https://github.com/alvister88/og_bruce
[78] Control of Humanoid Robots with Parallel Mechanisms using Differential Actuation Models — https://arxiv.org/abs/2503.22459
[79] Unitree G1 开发者文档（踝/腰并联与 PR/AB 模式） — https://support.unitree.com/home/en/G1_developer/basic_motion_routine
[80] VIRAL: Visual Sim-to-Real at Scale for Humanoid Loco-Manipulation — https://arxiv.org/abs/2511.15200
[81] FastTD3 sim2real 指南 — https://github.com/younggyoseo/FastTD3
[82] G1-MOTION（第三方：视频→重定向→whole_body_tracking 训练→真机部署）— https://github.com/tangweixing/G1-MOTION（检索结果页所见，本次未逐项核对其实机结果）

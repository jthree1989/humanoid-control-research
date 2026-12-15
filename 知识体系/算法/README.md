# 算法

本领域覆盖：运动控制（强化学习与模型方法）、动作生成与重定向、状态估计与感知、sim2real 与 real2sim 方法。

## 当前进度

- 子主题草表、工作对照表、知识地图草稿：已完成（W51 周一至周三）；周五的决定已写入下方地图。
- 证据状态的逐项核对与定稿：待做（W51 周六）。

## 知识地图（草稿）

证据状态沿用调研文档的固定措辞。"他人已验证"指有他人复现；"仅论文或视频展示"指只有作者自报；"仅仿真已验证"指只在仿真中验证。

算法工作共 34 项，另加周四选定的 1 项（模型型控制）和 1 项备选（姿态估计）。

### 1. 状态估计与感知
- **姿态与速度估计**：暂无代表工作。备选：PINE（2026-12，仅论文或视频展示，待复现后再定）。
- **足底接触检测**：暂无代表工作。
- **地形感知与高程图**：
  - Perceptive Internal Model（2024）：仅论文或视频展示
  - Learning Perceptive Humanoid Locomotion over Challenging Terrain（2025）：仅论文或视频展示
  - DWL 去噪世界模型（2024）：仅论文或视频展示
  - Gallant 体素 LiDAR 感知（2025）：仅论文或视频展示
- **感知与控制延迟、失效**：Delay Randomization Widens the Delay Margin（2026）：仅仿真已验证

### 2. 运动控制

#### 2.1 学习型控制
- **速度跟踪式强化学习**：
  - Real-World Humanoid Locomotion with RL（2023）：他人已验证
  - Periodic Reward Composition（2020）：他人已验证
  - Learning Humanoid Locomotion over Challenging Terrain（2024，盲走）：他人已验证
- **模仿式强化学习**：AMP（2021）：他人已验证
- **运动跟踪**：
  - BeyondMimic（2025）：他人已验证
  - ExBody（2024）：仅论文或视频展示
  - GMT（2025）：仅论文或视频展示
  - SONIC（2025）：仅论文或视频展示
  - HuB（2025）：仅论文或视频展示
  - HOVER（2024）：仅论文或视频展示
  - KungfuBot（2025）：仅论文或视频展示
- **感知式运动（楼梯、跑酷）**：
  - Humanoid Parkour Learning（2024）：仅论文或视频展示
  - Hiking in the Wild（2026）：仅论文或视频展示
  - Omnidirectional Humanoid Locomotion on Stairs（2026）：仅论文或视频展示
  - Explicit Stair Geometry Conditioning（2026）：仅论文或视频展示
- **安全与约束强化学习**：
  - CaT（2024）：仅论文或视频展示
  - CLF-RL（2025）：仅论文或视频展示
- **教师-学生与特权信息**：
  - Learning Quadrupedal Locomotion over Challenging Terrain（2020）：他人已验证
  - RMA 快速适应（2021）：他人已验证（周五决定：归入此处，并在状态估计中加交叉引用）
  - ExBody2（2024）：仅论文或视频展示
- **通用训练算法**：
  - FastSAC / FastTD3（2025）：仅论文或视频展示
  - BRUCE 课程强化学习（2025）：仅论文或视频展示（结构侧交叉引用：闭链并联仿真）
- **高动态（跑、跳、着陆）**：暂无代表工作。作者自述的局限：2505.19540 不含飞行相。

#### 2.2 模型型控制
- **全身模型预测控制**：Real-time Whole-body MPC for Bipedal Locomotion（2505.19540，2025）：仅论文或视频展示。TOCABI 实机扰动实验 12 次；作者自述不适用于楼梯、陡坡，也不能跑跳。
- **全身控制（WBC）、DCM/ZMP**：暂无代表工作（上条论文中包含一个 ZMP 版 WBC，仅作交叉引用）。

#### 2.3 混合方法
- **规划器引导的强化学习**：FastStair（2026）：仅论文或视频展示
- 交叉引用：上条 2505.19540 的 MLP 初值加模型预测控制，同属混合思路。

### 3. 技能与运动生成
- **动作重定向**：
  - H2O / OmniH2O（2024）：仅论文或视频展示（以此为主归属，教师过滤部分在 2.1 交叉引用）
  - TWIST（2025）：仅论文或视频展示
- **动作库与技能切换**：Perceptive Humanoid Parkour（2026）：仅论文或视频展示（运动匹配拼接）
- **接触与步态规划**：暂无代表工作。
- **跌倒恢复与起身**：
  - HoST（2025）：仅论文或视频展示
  - HumanUP 两阶段起身（2025）：仅论文或视频展示
  - FIRM 防摔与起身统一策略（2025）：仅论文或视频展示

### 4. 横切：sim2real（不计入算法子主题，单独归档）
- **执行器建模**：actuator net（2019）：他人已验证；UAN 无力矩传感校准（2025）：仅论文或视频展示；Contact-UAN（2026）：仅论文或视频展示
- **系统辨识**：HALO（2026）：仅论文或视频展示
- **动力学随机化**：PolySim（2025）：仅论文或视频展示
- **delta action 对齐仿真与实机**：ASAP（2025）：仅论文或视频展示（周五决定：归此处，不归学习型控制）
- **并联踝建模与增益映射**（结构侧交叉引用）：Asimov 1（2026）：仅论文或视频展示；Closing the loop（2026）：仅仿真已验证

### 5. 非算法工作（仅作指引，不在本目录展开）
- **软件系统**：legged_gym、Isaac Lab、MuJoCo Playground、mjlab、Humanoid-Gym、Booster Gym、unitree_rl_gym、TienKung-Lab、holosoma、Genesis、ManiSkill3
- **结构**：Berkeley Humanoid（2024）：他人已验证；Differential Actuation Models（2025）：仅论文或视频展示；Unitree G1 参数文档：仅厂商宣称

## 现有相关材料

- [技术分类体系](../技术分类体系.md)：§3 状态估计与感知、§4 运动控制、§5 技能与运动生成
- [学习型运动控制与 sim2real](../../调研证据/学习型运动控制与sim2real.md)：技术地图与工作清单
- [数据管线、遥操作与 loco-manipulation](../../调研证据/数据管线遥操作与loco-manipulation.md)：动作数据与重定向
- [技术演进时间线](../技术演进时间线.md)：算法路线的时间顺序

子文档随知识深度逐步添加。

# 算法

覆盖：状态估计与感知、运动控制（学习型与模型型）、技能与运动生成，以及 sim2real 方法。

## 进度

学习型行走与动作跟踪已在实机落地（团队完成），原理推导待补；其他子方向待补。知识地图草稿已完成，2026-W51 周五简化定稿。

2027 年按路线图依次主攻：感知式运动与地形 → 动作跟踪与 loco-manipulation → sim2real（执行器建模与系统辨识）→ 状态估计与模型型控制；2028 年第 1 季度做高动态跑跳。

## 知识地图（草稿）

✅ 我已验证｜☑️ 他人已复现｜📄 未经复现。"暂无"表示还没有找到可核实的代表工作。

**1. 状态估计与感知**
- 姿态与速度估计：暂无（候选 PINE 2026 📄，复现后再定）
- 足底接触检测：暂无
- 地形感知与高程图：Perceptive Internal Model 2024 📄、Learning Perceptive Humanoid Locomotion over Challenging Terrain 2025 📄、DWL 2024 📄、Gallant 2025 📄
- 感知与控制的延迟和失效：Delay Randomization Widens the Delay Margin 2026 📄

**2. 运动控制：学习型**
- 速度跟踪式强化学习：Real-World Humanoid Locomotion with RL 2023 ☑️、Periodic Reward Composition 2020 ☑️、Learning Humanoid Locomotion over Challenging Terrain 2024 ☑️
- 模仿式强化学习：AMP 2021 ☑️
- 运动跟踪：BeyondMimic 2025 ☑️、ExBody 2024 📄、GMT 2025 📄、SONIC 2025 📄、HuB 2025 📄、HOVER 2024 📄、KungfuBot 2025 📄
- 感知式运动（楼梯、跑酷）：Humanoid Parkour Learning 2024 📄、Hiking in the Wild 2026 📄、Omnidirectional Humanoid Locomotion on Stairs 2026 📄、Explicit Stair Geometry Conditioning 2026 📄
- 安全与约束强化学习：CaT 2024 📄、CLF-RL 2025 📄
- 教师-学生与特权信息：Learning Quadrupedal Locomotion over Challenging Terrain 2020 ☑️、RMA 2021 ☑️、ExBody2 2024 📄
- 通用训练算法：FastSAC / FastTD3 2025 📄、BRUCE 课程强化学习 2025 📄
- 高动态（跑、跳、着陆）：暂无

**3. 运动控制：模型型与混合**
- 全身模型预测控制：Real-time Whole-body MPC for Bipedal Locomotion 2025 📄（arXiv 2505.19540；TOCABI 实机扰动实验 12 次；用 MLP 给初值，也属于混合方法；作者说明它不适用于楼梯、陡坡和跑跳）
- 全身控制、DCM/ZMP：暂无
- 规划器引导的强化学习：FastStair 2026 📄

**4. 技能与运动生成**
- 动作重定向：H2O / OmniH2O 2024 📄、TWIST 2025 📄
- 动作库与技能切换：Perceptive Humanoid Parkour 2026 📄
- 接触与步态规划：暂无
- 跌倒恢复与起身：HoST 2025 📄、HumanUP 2025 📄、FIRM 2025 📄

**5. sim2real 方法（单独列出）**
- 执行器建模：actuator net 2019 ☑️、UAN 2025 📄、Contact-UAN 2026 📄
- 系统辨识：HALO 2026 📄
- 动力学随机化：PolySim 2025 📄
- 用动作补偿对齐仿真与实机：ASAP 2025 📄
- 并联踝建模与增益映射：Asimov 1 2026 📄、Closing the loop 2026 📄

## 笔记

暂无。精读笔记放在本目录。

## 参考

- [技术分类体系](../技术分类体系.md)
- [调研：学习型运动控制与 sim2real](../../资料/调研/学习型运动控制与sim2real.md)：每项工作的出处与链接

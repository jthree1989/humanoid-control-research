# 跟踪：自动提醒与执行机制

目标：**不依赖记忆与自觉**。到点自动生成任务和资讯，手机收到推送，任务有清单可勾选。

## 机制一览

| 机制 | 内容 | 触发时间（北京时间） | 通知方式 |
|---|---|---|---|
| 周摘要与周任务 | 自动抓取 arXiv、关注仓库动态与公司动态，生成 `洞察/周报/YYYY-Www-摘要.md`，并创建带清单的 GitHub Issue 指派给你 | 每周五 18:00 | GitHub Mobile 推送 + 邮件 |
| 月度复现任务 | 创建「月度复现验证」Issue | 每月 1 日 09:00 | 同上 |
| 季度回顾任务 | 创建「季度回顾」Issue | 1/4/7/10 月 1 日 09:00 | 同上 |
| 日历提醒 | 周六输入、周日输出、每月第二个周日复现日、每季度第一个周日回顾日 | 见 `日历提醒.ics` | 手机系统日历提醒 |

分工：**GitHub 负责生成内容和任务，日历负责把时间块固定下来**。

## 一次性设置（约 15 分钟）

1. **把本目录作为独立仓库推送到 GitHub 私有仓库**
   - 本目录里的 `.github/` 必须位于仓库根目录，否则定时任务不会生效。
   - 例如：在本目录执行 `git init`，提交后用 `gh repo create <名称> --private --source . --push`。
2. **启用 Actions**：仓库 Settings → Actions → General，允许运行，并把 Workflow permissions 设为 Read and write。
3. **设置任务指派人（可选）**：Settings → Secrets and variables → Actions → Variables，新建 `TRACKING_ASSIGNEE`，值为你的 GitHub 用户名。不设置则指派给仓库所有者。
4. **手机端通知**：安装 GitHub Mobile，登录后在 Settings → Notifications 开启推送。你被指派的 Issue 会触发推送。
5. **导入日历**：把 `日历提醒.ics` 导入手机系统日历（iOS、Android 或 Outlook 均支持），并确认事件在北京时间。
6. **手动试跑一次**：Actions → 跟踪提醒与周摘要 → Run workflow → 选 weekly。确认生成了摘要文件和 Issue，并且手机收到推送。

## 即时通讯补充通知（可选，推荐飞书）

GitHub Mobile 推送在部分网络环境下可能延迟，建议再加一个即时通讯渠道。工作流已内置支持，三种机器人任选其一，配置方法基本一致：

| 工具 | 推荐度 | 做法 |
|---|---|---|
| 飞书 | 首选：自定义机器人创建最简单，个人也能建群 | 建一个只有你自己的群 → 群设置 → 机器人 → 添加自定义机器人，复制 Webhook 地址 |
| 企业微信 | 次选：需要企业账号 | 群聊 → 添加群机器人，复制 Webhook 地址 |
| 钉钉 | 备选 | 群设置 → 智能群助手 → 添加自定义机器人，复制 Webhook 地址 |

配置步骤：

1. 在仓库 Settings → Secrets and variables → Actions → **Secrets** 新建 `IM_WEBHOOK_URL`，值为 Webhook 地址。
2. 在 **Variables** 新建 `IM_KIND`，取值 `feishu`（默认）、`wecom` 或 `dingtalk`。
3. 机器人安全设置选"自定义关键词"（飞书、钉钉），关键词填 `技术跟踪`，消息正文里已包含该词。不要选"签名校验"，当前工作流未实现。
4. Actions 里手动运行一次 weekly 验证群里是否收到消息。

不配置 `IM_WEBHOOK_URL` 时这一步自动跳过，不影响其他机制。Webhook 地址等同于密码，只放在 Secrets 里，不要写进文件。

> 周摘要只使用公开数据（arXiv 和 GitHub）。如不想让私有仓库的 Issue 内容出现在邮件里，可在 GitHub 通知设置中关闭邮件、只保留推送。

## 每周实际要做的事

1. 周六：打开手机上的「周跟踪」Issue，按"输入"清单完成。
2. 周日：按"输出"清单完成，写周记，关闭 Issue。
3. 不用管周五是否记得——系统自动生成。

## 调整关注范围

- 想增删关键词或仓库：编辑 [scripts/watchlist.json](../工程体系/scripts/watchlist.json)。
- 想本地手动生成摘要：在仓库根目录运行 `python 工程体系/scripts/digest.py`（仅标准库，需联网）。

## 文件

- [看板.md](../研究/看板.md)：方向与差距看板，每周更新。
- [周报/](./周报/)：自动摘要与周记。
- [复现记录模板.md](../研究/实验/复现记录模板.md)：复现记录模板。
- [日历提醒.ics](./日历提醒.ics)：日历事件。

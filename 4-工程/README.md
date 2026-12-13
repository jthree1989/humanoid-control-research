# 4-工程：自动化脚本

你一般不需要打开这里。

| 文件 | 作用 |
|---|---|
| [scripts/digest.py](./scripts/digest.py) | 生成每周资讯摘要（arXiv 新论文 + 关注仓库的发布与提交），输出到 `2-执行/跟踪/周报/` |
| [scripts/watchlist.json](./scripts/watchlist.json) | 关注范围：arXiv 检索词和 GitHub 仓库清单，想增删就改这里 |

本地手动生成：在仓库根目录运行 `python 4-工程/scripts/digest.py`（仅标准库，需要联网）。

定时工作流在仓库根目录的 `.github/` 里，必须留在根目录才会生效。设置步骤见 [2-执行/跟踪/README.md](../2-执行/跟踪/README.md)。

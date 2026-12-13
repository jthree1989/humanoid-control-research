#!/usr/bin/env python3
"""生成每周资讯摘要：arXiv 新论文 + 关注的 GitHub 仓库近期发布与提交。

仅使用标准库。用法：python 4-工程/scripts/digest.py [--out 2-执行/跟踪/周报]
可选环境变量 GITHUB_TOKEN，用于提高 GitHub API 速率限制。
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent
ATOM = {"a": "http://www.w3.org/2005/Atom"}
UA = {"User-Agent": "humanoid-tracking-digest/1.0"}


def http_get(url, headers=None, retries=3):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(3 * (i + 1))
    raise last


def fetch_arxiv(query, max_results, since):
    params = urllib.parse.urlencode({
        "search_query": query,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": max_results,
    })
    root = ET.fromstring(http_get(f"https://export.arxiv.org/api/query?{params}"))
    items = []
    for e in root.findall("a:entry", ATOM):
        published = dt.datetime.fromisoformat(
            e.find("a:published", ATOM).text.replace("Z", "+00:00"))
        if published < since:
            continue
        items.append({
            "title": " ".join(e.find("a:title", ATOM).text.split()),
            "url": e.find("a:id", ATOM).text.strip(),
            "date": published.date().isoformat(),
            "authors": ", ".join(
                a.find("a:name", ATOM).text for a in e.findall("a:author", ATOM)[:3]),
            "summary": " ".join(e.find("a:summary", ATOM).text.split())[:280],
        })
    return items


def gh(path):
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return json.loads(http_get(f"https://api.github.com{path}", headers))


def fetch_repo(repo, since):
    out = {"repo": repo, "releases": [], "commits": [], "error": None}
    iso = since.strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        for r in gh(f"/repos/{repo}/releases?per_page=5"):
            pub = r.get("published_at")
            if pub and pub >= iso:
                out["releases"].append((r.get("name") or r["tag_name"], r["html_url"]))
        for c in gh(f"/repos/{repo}/commits?since={iso}&per_page=30"):
            msg = c["commit"]["message"].splitlines()[0][:100]
            out["commits"].append((msg, c["html_url"]))
    except Exception as e:  # 单个仓库失败不影响整体
        out["error"] = str(e)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "2-执行" / "跟踪" / "周报"))
    args = ap.parse_args()

    cfg = json.loads((ROOT / "scripts" / "watchlist.json").read_text(encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(days=cfg["lookback_days"])
    iso_year, iso_week, _ = now.isocalendar()
    name = f"{iso_year}-W{iso_week:02d}-摘要.md"

    lines = [
        f"# 周资讯摘要 {iso_year}-W{iso_week:02d}",
        "",
        f"统计区间：{since.date()} 至 {now.date()}（自动生成）。",
        "",
        "> 以下条目均未经核实，默认证据状态为「仅论文或视频展示」；精读与复现后再更新状态。",
        "",
        "## 一、arXiv 新论文",
        "",
    ]
    seen = set()
    for q in cfg["arxiv"]["queries"]:
        try:
            items = fetch_arxiv(q["q"], cfg["arxiv"]["max_results_per_query"], since)
        except Exception as e:
            lines += [f"### {q['name']}", "", f"检索失败：{e}", ""]
            continue
        items = [i for i in items if i["url"] not in seen]
        seen.update(i["url"] for i in items)
        lines += [f"### {q['name']}（{len(items)} 篇）", ""]
        for i in items:
            lines += [
                f"- [{i['title']}]({i['url']})（{i['date']}，{i['authors']}）",
                f"  - {i['summary']}…",
            ]
        lines.append("")
        time.sleep(3)  # arXiv API 建议的请求间隔

    lines += ["## 二、关注仓库动态", ""]
    for repo in cfg["github_repos"]:
        r = fetch_repo(repo, since)
        if r["error"]:
            lines += [f"### {repo}", "", f"读取失败：{r['error']}", ""]
            continue
        if not r["releases"] and not r["commits"]:
            continue
        lines += [f"### [{repo}](https://github.com/{repo})", ""]
        for t, u in r["releases"]:
            lines.append(f"- 发布：[{t}]({u})")
        for t, u in r["commits"][:8]:
            lines.append(f"- 提交：[{t}]({u})")
        if len(r["commits"]) > 8:
            lines.append(f"- …另有 {len(r['commits']) - 8} 条提交")
        lines.append("")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out_dir / name)


if __name__ == "__main__":
    sys.exit(main())

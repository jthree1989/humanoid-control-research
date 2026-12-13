#!/usr/bin/env python3
"""生成每周资讯摘要：arXiv 新论文 + 关注的 GitHub 仓库近期发布与提交 + 公司动态。

公司动态：GitHub 组织近期推送的仓库（无需密钥），以及博查（Bocha）Web Search API 的网页与新闻结果
（需要环境变量 NEWS_API_KEY，未设置时跳过新闻部分）。

仅使用标准库。用法：python 4-工程/scripts/digest.py [--out 2-执行/跟踪/周报]
可选环境变量 GITHUB_TOKEN，用于提高 GitHub API 速率限制；NEWS_API_KEY 用于新闻搜索。
"""
import argparse
import datetime as dt
import json
import os
import re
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
BOCHA_SEARCH_URL = "https://api.bocha.cn/v1/web-search"


def http_get(url, headers=None, retries=3, data=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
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


def fetch_org_repos(org, since):
    """GitHub 组织中在统计区间内有推送的公开仓库。"""
    iso = since.strftime("%Y-%m-%dT%H:%M:%SZ")
    repos = gh(f"/orgs/{org}/repos?type=public&sort=pushed&per_page=10")
    return [
        (r["full_name"], r["html_url"], (r.get("description") or "").strip())
        for r in repos if (r.get("pushed_at") or "") >= iso
    ]


def clean_text(s):
    """去掉搜索结果文本中的 HTML 高亮标签。"""
    return " ".join(re.sub(r"<[^>]+>", "", s or "").split())


def fetch_news(query, key, since):
    body = json.dumps({"query": query, "freshness": "oneWeek", "summary": True, "count": 10})
    data = json.loads(http_get(BOCHA_SEARCH_URL, {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }, data=body.encode("utf-8")))
    if data.get("code", 200) != 200:
        raise RuntimeError(data.get("msg") or f"code {data.get('code')}")
    items = []
    for r in (data.get("data") or {}).get("webPages", {}).get("value", []):
        date = "未知"
        try:
            ts = dt.datetime.fromisoformat((r.get("datePublished") or "").replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
            if ts < since:
                continue
            date = ts.date().isoformat()
        except ValueError:
            pass
        items.append({
            "title": clean_text(r.get("name")),
            "url": r["url"],
            "date": date,
            "source": r.get("siteName") or "",
            "summary": clean_text(r.get("summary") or r.get("snippet"))[:200],
        })
    return items


def company_queries(c, cfg):
    if c.get("catch_all"):
        return cfg.get("other_queries", [])
    if "大模型" in c["category"]:
        # 大模型公司只保留机器人相关动态
        return [f'"{c["en"]}" humanoid robot']
    return [f'"{c["en"]}" OR "{c["name"]}"']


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

    lines += ["## 三、公司动态", ""]
    news_key = os.environ.get("NEWS_API_KEY")
    if not news_key:
        lines += ["未配置 NEWS_API_KEY，本节仅含 GitHub 组织仓库动态。", ""]
    seen_news = set()
    for c in cfg.get("companies", []):
        org_repos, news, errors = [], [], []
        for org in c.get("github_orgs", []):
            try:
                org_repos += [(org, *r) for r in fetch_org_repos(org, since)]
            except Exception as e:
                errors.append(f"GitHub {org}：{e}")
        if news_key:
            for q in company_queries(c, cfg):
                try:
                    got = fetch_news(q, news_key, since)
                except Exception as e:
                    errors.append(f"新闻检索「{q}」：{e}")
                    got = []
                time.sleep(1.5)  # 避免触发搜索 API 限流
                news += [i for i in got if i["url"] not in seen_news]
                seen_news.update(i["url"] for i in got)
        if not org_repos and not news and not errors:
            continue
        lines += [f"### {c['name']}（{c['en']}，{c['category']}）", ""]
        for org, full, url, desc in org_repos:
            lines.append(f"- GitHub 推送：[{full}]({url})" + (f"，{desc}" if desc else ""))
        for i in news:
            lines += [
                f"- [{i['title']}]({i['url']})（{i['date']}，{i['source']}）",
                f"  - {i['summary']}",
            ]
        for e in errors:
            lines.append(f"- 读取失败：{e}")
        lines.append("")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out_dir / name)


if __name__ == "__main__":
    sys.exit(main())

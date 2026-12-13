#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取五大平台热榜快照（数据源：60s API），每个平台只保留一份 JSON 快照。

用法:
    python scripts/fetch_hot.py                          # 抓全部平台
    python scripts/fetch_hot.py --platform douyin        # 只抓一个平台
    python scripts/fetch_hot.py --platform zhihu --dry   # 只预览不落盘
    python scripts/fetch_hot.py --platform weibo --url <自定义URL>

约定:
- 输出 data/<key>_latest.json，每平台一份，覆盖写入。
- 抓取失败时不丢旧数据：保留已有 items，仅写入 status/fetchError/lastAttemptAtText。
  若从未成功过，则写一份 status=error 的占位快照，页面显示"暂无数据"。
- 页面不展示热度值；hotValue 仅保留在快照里供后续扩展。
- 只依赖 Python 标准库。
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
CST = timezone(timedelta(hours=8))
API_BASE = "https://60s.viki.moe/v2"

PLATFORMS = [
    {"key": "weibo", "name": "微博热搜", "endpoint": "weibo",
     "source": "微博官方热搜", "search": "https://s.weibo.com/weibo?q={q}"},
    {"key": "xiaohongshu", "name": "小红书热榜", "endpoint": "rednote",
     "source": "小红书", "search": "https://www.xiaohongshu.com/search_result?keyword={q}"},
    {"key": "douyin", "name": "抖音热榜", "endpoint": "douyin",
     "source": "抖音", "search": "https://www.douyin.com/search/{q}"},
    {"key": "toutiao", "name": "头条热榜", "endpoint": "toutiao",
     "source": "今日头条", "search": "https://so.toutiao.com/search?keyword={q}"},
    {"key": "zhihu", "name": "知乎热榜", "endpoint": "zhihu",
     "source": "知乎", "search": "https://www.zhihu.com/search?type=content&q={q}"},
]

PLATFORM_BY_KEY = {p["key"]: p for p in PLATFORMS}


def now_cst():
    return datetime.now(CST)


def api_url(platform):
    return "%s/%s" % (API_BASE, platform["endpoint"])


def fetch(url, timeout=20):
    """带一次退避重试，应对 60s API 偶发 429 限流。"""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; SheHuiReDian/2.0)",
        "Accept": "application/json",
    })
    last_err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                break
            time.sleep(4.0 * (attempt + 1))
        except Exception as e:
            last_err = e
            if attempt == 2:
                break
            time.sleep(2.0)
    raise last_err


def pick(item, keys):
    for k in keys:
        v = item.get(k)
        if v is not None and str(v).strip():
            return str(v).strip()
    return ""


def normalize(obj, platform, fetched_at, url):
    """把各平台略有差异的 API 返回规整成统一快照结构。"""
    if not isinstance(obj, dict) or obj.get("code") != 200:
        raise ValueError("API 返回异常: code=%r message=%r" % (
            obj.get("code") if isinstance(obj, dict) else None,
            obj.get("message") if isinstance(obj, dict) else None))
    data = obj.get("data")
    if isinstance(data, dict):
        for key in ("list", "items", "data", "hotList"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
    if not isinstance(data, list) or not data:
        raise ValueError("API 返回 data 为空或非数组")

    items = []
    for it in data:
        if not isinstance(it, dict):
            continue
        title = pick(it, ("title", "name", "word", "keyword"))
        if not title:
            continue
        link = pick(it, ("link", "url", "href", "targetUrl"))
        if not link:
            link = platform["search"].format(q=urllib.parse.quote(title))
        hot = it.get("hot_value", it.get("hot", it.get("score", it.get("heat"))))
        items.append({
            "rank": len(items) + 1,
            "title": title,
            "link": link,
            "hotValue": hot,
        })
    if not items:
        raise ValueError("没有有效条目")

    return {
        "key": platform["key"],
        "source": platform["name"],
        "sourceApi": url,
        "status": "ok",
        "fetchError": "",
        "fetchedAt": fetched_at.isoformat(timespec="seconds"),
        "fetchedAtText": fetched_at.strftime("%Y-%m-%d %H:%M"),
        "lastAttemptAtText": fetched_at.strftime("%Y-%m-%d %H:%M"),
        "count": len(items),
        "items": items,
    }


def snapshot_path(key):
    return os.path.join(DATA_DIR, "%s_latest.json" % key)


def load_existing(key):
    path = snapshot_path(key)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def failed_snapshot(platform, reason, attempted):
    """失败时保留旧快照的数据，只追加错误状态；没有旧快照则写占位。"""
    old = load_existing(platform["key"])
    if old and isinstance(old.get("items"), list) and old["items"]:
        old["status"] = "error"
        old["fetchError"] = reason
        old["lastAttemptAtText"] = attempted.strftime("%Y-%m-%d %H:%M")
        return old
    return {
        "key": platform["key"],
        "source": platform["name"],
        "sourceApi": api_url(platform),
        "status": "error",
        "fetchError": reason,
        "fetchedAt": "",
        "fetchedAtText": "",
        "lastAttemptAtText": attempted.strftime("%Y-%m-%d %H:%M"),
        "count": 0,
        "items": [],
    }


def save(snapshot):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = snapshot_path(snapshot["key"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", choices=[p["key"] for p in PLATFORMS],
                    help="只抓指定平台，默认抓全部")
    ap.add_argument("--dry", action="store_true", help="只抓不落盘")
    ap.add_argument("--url", help="覆盖默认 API URL（仅单平台时有效）")
    ap.add_argument("--delay", type=float, default=5.0, help="多平台连续抓取间隔秒数，默认 5（应对 60s API 限流）")
    args = ap.parse_args()

    targets = [PLATFORM_BY_KEY[args.platform]] if args.platform else PLATFORMS
    if args.url and len(targets) != 1:
        print("--url 只能配合 --platform 使用", file=sys.stderr)
        return 2

    failed = 0
    for idx, platform in enumerate(targets):
        url = args.url or api_url(platform)
        attempted = now_cst()
        try:
            snapshot = normalize(fetch(url), platform, attempted, url)
        except Exception as e:
            reason = "%s: %s" % (type(e).__name__, e)
            failed += 1
            print("FAIL %-12s %s" % (platform["key"], reason), file=sys.stderr)
            if args.dry:
                continue
            snapshot = failed_snapshot(platform, reason, attempted)
        else:
            print("OK   %-12s count=%d at=%s" % (
                platform["key"], snapshot["count"], snapshot["fetchedAtText"]))
            for it in snapshot["items"][:3]:
                print("       %2d. %s" % (it["rank"], it["title"]))

        if args.dry:
            print("     (dry run, not saved)")
            continue
        path = save(snapshot)
        print("     SAVED %s" % path)
        if idx < len(targets) - 1 and not args.dry:
            time.sleep(args.delay)

    if failed:
        print("注意：%d 个平台抓取失败（已记录状态，未丢弃旧数据）" % failed, file=sys.stderr)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())

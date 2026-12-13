#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取微博热搜榜单（数据源：60s API 聚合的微博官方热搜），保存为带时间戳的 JSON 快照。

用法:
    python fetch_weibo.py                    # 抓到 data/weibo_latest.json（唯一快照文件）
    python fetch_weibo.py --dry              # 只抓不落盘，打印预览
    python fetch_weibo.py --url <自定义URL>   # 覆盖默认端点

只依赖标准库。每次抓取直接覆盖 data/weibo_latest.json，不生成 raw/history 副本。
榜单条目保留原始 hot_value 供后续扩展，页面渲染时不展示。
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

BASE_URL = "https://60s.viki.moe/v2/weibo"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
LATEST_PATH = os.path.join(DATA_DIR, "weibo_latest.json")

CST = timezone(timedelta(hours=8))


def now_cst():
    return datetime.now(CST)


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; SheHuiReDian/1.0)",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw)


def normalize(obj, fetched_at):
    """把 60s API 返回规整成 {source, fetchedAt, count, items:[{rank,title,link,hotValue}]}。"""
    if not isinstance(obj, dict) or obj.get("code") != 200:
        raise ValueError("API 返回异常: code=%r message=%r" % (obj.get("code"), obj.get("message")))
    data = obj.get("data")
    if not isinstance(data, list) or not data:
        raise ValueError("API 返回 data 为空或非数组")

    items = []
    for i, it in enumerate(data, 1):
        title = str(it.get("title") or "").strip()
        link = str(it.get("link") or "").strip()
        if not title:
            continue
        items.append({
            "rank": len(items) + 1,
            "title": title,
            "link": link,
            "hotValue": it.get("hot_value"),  # 保留原值，页面不展示
        })
    if not items:
        raise ValueError("没有有效条目")

    return {
        "source": "微博热搜",
        "sourceApi": BASE_URL,
        "fetchedAt": fetched_at.isoformat(timespec="seconds"),
        "fetchedAtText": fetched_at.strftime("%Y-%m-%d %H:%M"),
        "count": len(items),
        "items": items,
    }


def save(snapshot):
    """只写一份规整快照，供 gen_page.py 读取；不再生成 raw/history 副本。"""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LATEST_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    return LATEST_PATH


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="只抓不落盘")
    ap.add_argument("--url", default=BASE_URL, help="覆盖默认 API URL")
    args = ap.parse_args()

    fetched_at = now_cst()
    try:
        raw_obj = fetch(args.url)
        snapshot = normalize(raw_obj, fetched_at)
    except Exception as e:
        print("FETCH_FAILED: %s" % e, file=sys.stderr)
        return 1

    print("OK source=%s count=%d fetchedAt=%s" % (
        snapshot["source"], snapshot["count"], snapshot["fetchedAtText"]))
    for it in snapshot["items"][:10]:
        print("  %2d. %s" % (it["rank"], it["title"]))

    if args.dry:
        print("(dry run, not saved)")
        return 0

    latest_path = save(snapshot)
    print("SAVED latest=%s" % latest_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

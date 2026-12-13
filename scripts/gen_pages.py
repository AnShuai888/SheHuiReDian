#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/<key>_latest.json 渲染成 5 个平台榜单页 + 1 个聚合首页。

输出:
    index.html                # 聚合首页：5 平台卡片 + 各榜 Top5 摘要
    weibo/index.html          # 微博热搜榜
    xiaohongshu/index.html    # 小红书热榜
    douyin/index.html         # 抖音热榜
    toutiao/index.html        # 头条热榜
    zhihu/index.html          # 知乎热榜

沿用既有口径：只显示排名（不渲染热度值）、默认 20 条 + 展开全部、
单文件内联零外链、来源署名 + 免责声明、白底响应式、点击区域 ≥44px。
"""
import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from fetch_hot import PLATFORMS, DATA_DIR, ROOT, CST

DISPLAY_COUNT = 20
TOP_N_HOME = 5

ACCENTS = {
    "weibo": "#b23a2b",
    "xiaohongshu": "#c2316b",
    "douyin": "#1f2d3d",
    "toutiao": "#b45309",
    "zhihu": "#2b6cb0",
}


def esc(s):
    return html.escape(str(s), quote=True)


def load_data(platform):
    path = os.path.join(DATA_DIR, "%s_latest.json" % platform["key"])
    if not os.path.exists(path):
        return {
            "key": platform["key"], "source": platform["name"], "status": "error",
            "fetchError": "快照文件不存在（先运行 fetch_hot.py）",
            "fetchedAtText": "", "count": 0, "items": [],
        }
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {
            "key": platform["key"], "source": platform["name"], "status": "error",
            "fetchError": "快照读取失败：%s" % e,
            "fetchedAtText": "", "count": 0, "items": [],
        }


def is_ok(data):
    return data.get("status") == "ok" and bool(data.get("items"))


def build_notice(data):
    if data.get("status") != "error":
        return ""
    reason = esc(data.get("fetchError") or "未知错误")
    if data.get("items"):
        return ('      <div class="notice">\n'
                '        最近一次抓取失败：%s。以下为 %s 的上次成功快照。\n'
                '      </div>\n' % (reason, esc(data.get("fetchedAtText") or "未知时间")))
    return ('      <div class="notice notice-error">\n'
            '        暂无数据：最近一次抓取失败（%s）。API 恢复后重跑抓取脚本即可填充。\n'
            '      </div>\n' % reason)


COMMON_CSS = '''
  :root{
    --brand-1:#1c1c1a; --brand-2:#b23a2b; --brand-3:#9a6b3f;
    --bg:#ffffff; --panel:#ffffff; --ink:#1c1c1a; --muted:#6b6862;
    --line:#e5e7eb; --radius:10px;
  }
  *{{box-sizing:border-box}}
  html,body{{margin:0;padding:0}}
  body{{
    background:var(--bg); color:var(--ink);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;
    line-height:1.6; -webkit-font-smoothing:antialiased;
  }}
  .wrap{{max-width:860px;margin:0 auto;padding:0 16px 48px}}

  /* 顶部导航 */
  .site-nav{{display:flex;align-items:center;justify-content:space-between;
    padding:14px 0;border-bottom:1px solid var(--line)}}
  .site-nav .brand{{display:flex;align-items:center;gap:8px;font-weight:700;font-size:16px;color:var(--ink);text-decoration:none}}
  .site-nav .brand svg{{width:22px;height:22px}}
  .site-nav .links{{display:flex;align-items:center;gap:14px;flex-wrap:wrap}}
  .site-nav .links a{{font-size:13px;color:var(--muted);text-decoration:none}}
  .site-nav .links a:hover,.site-nav .links a.active{{color:var(--brand-2)}}
  .site-nav .meta{{font-size:13px;color:var(--muted)}}

  /* Hero */
  .hero{{padding:28px 0 22px;border-bottom:1px solid var(--line)}}
  .hero h1{{margin:0 0 8px;font-size:30px;line-height:1.25;
    font-family:"Noto Serif SC","Source Han Serif SC","Songti SC","STSong",serif;
    letter-spacing:.5px}}
  .hero h1::before{{content:"";display:block;width:48px;height:4px;background:var(--brand-2);margin-bottom:14px;border-radius:2px}}
  .hero .sub{{margin:0;color:var(--muted);font-size:14px}}
  .hero .sub b{{color:var(--brand-2)}}

  /* 抓取状态提示 */
  .notice{{margin-top:18px;padding:12px 16px;background:#fff8e6;border:1px solid #e8cf9a;
    border-radius:var(--radius);font-size:13px;color:#7a5a12}}
  .notice-error{{background:#fdf1f0;border-color:#e9bdb8;color:#93332a}}

  /* 来源与免责 */
  .note{{margin-top:22px;padding:16px 18px;background:#fafafa;border:1px solid var(--line);
    border-radius:var(--radius);font-size:13px;color:var(--muted)}}
  .note h3{{margin:0 0 8px;font-size:14px;color:var(--ink)}}
  .note p{{margin:6px 0}}
  .note a{{color:var(--brand-3);word-break:break-all}}
  .site-footer{{margin-top:24px;padding-top:16px;border-top:1px solid var(--line);
    font-size:12px;color:var(--muted);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}

  @media (max-width:640px){{
    .wrap{{padding:0 12px 32px}}
    .hero h1{{font-size:25px}}
    .site-nav .links{{gap:10px}}
    .site-nav .meta{{display:none}}
    .title a,.note a{{display:inline-block;padding:4px 0}}
  }}
'''

BOARD_CSS = '''
  /* 榜单 */
  .board{{margin-top:22px;background:var(--panel);border:1px solid var(--line);
    border-radius:var(--radius);overflow:hidden}}
  .board-hd{{display:flex;align-items:center;justify-content:space-between;
    padding:14px 18px;border-bottom:1px solid var(--line);background:#fafafa}}
  .board-hd h2{{margin:0;font-size:16px;display:flex;align-items:center;gap:8px}}
  .board-hd h2 svg{{width:18px;height:18px;color:var(--brand-2)}}
  .board-hd .cnt{{font-size:13px;color:var(--muted)}}
  ol.list{{list-style:none;margin:0;padding:0}}
  .row{{display:flex;align-items:flex-start;gap:14px;padding:13px 18px;
    border-bottom:1px solid var(--line);min-height:44px}}
  .row:last-child{{border-bottom:none}}
  .row:hover{{background:#f7f8fa}}
  .rank{{flex:0 0 34px;width:34px;height:34px;display:flex;align-items:center;justify-content:center;
    border-radius:8px;background:#f0f1f3;color:var(--muted);font-size:14px;font-weight:700;font-variant-numeric:tabular-nums}}
  .rank.top{{background:var(--brand-2);color:#fff}}
  .title{{flex:1;font-size:15px;word-break:break-word}}
  .title a{{color:var(--ink);text-decoration:none}}
  .title a:hover{{color:var(--brand-2);text-decoration:underline}}
  .row.extra-row{{display:none}}
  .board.expanded .row.extra-row{{display:flex}}
  .row.empty-row{{color:var(--muted);justify-content:center}}

  .expand-wrap{{padding:14px 18px;text-align:center;border-top:1px solid var(--line)}}
  .expand-btn{{min-height:44px;padding:0 22px;border:1px solid var(--brand-2);border-radius:8px;
    background:#fff;color:var(--brand-2);font-size:14px;font-weight:600;cursor:pointer}}
  .expand-btn:hover{{background:var(--brand-2);color:#fff}}

  @media (max-width:640px){{
    .board-hd{{padding:12px 14px}}
    .row{{padding:12px 14px;gap:10px}}
    .rank{{flex-basis:30px;width:30px;height:30px}}
    .title{{font-size:15px}}
  }}
'''

HOME_CSS = '''
  /* 聚合首页 */
  .overview{{margin-top:20px;padding:14px 18px;background:#fafafa;border:1px solid var(--line);
    border-radius:var(--radius);font-size:13px;color:var(--muted)}}
  .overview b{{color:var(--brand-2)}}
  .cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;margin-top:22px}}
  .card{{border:1px solid var(--line);border-radius:var(--radius);background:var(--panel);
    overflow:hidden;display:flex;flex-direction:column}}
  .card-hd{{padding:14px 16px;border-bottom:1px solid var(--line);
    display:flex;align-items:center;justify-content:space-between;gap:10px;
    border-top:3px solid var(--accent,var(--brand-2))}}
  .card-hd h2{{margin:0;font-size:16px}}
  .card-hd .stamp{{font-size:12px;color:var(--muted);text-align:right}}
  .card-body{{padding:6px 16px 12px;flex:1}}
  .mini-list{{list-style:none;margin:0;padding:0}}
  .mini-row{{display:flex;align-items:flex-start;gap:10px;padding:9px 0;
    border-bottom:1px solid #f0f1f3;min-height:44px}}
  .mini-row:last-child{{border-bottom:none}}
  .mini-rank{{flex:0 0 24px;height:24px;display:flex;align-items:center;justify-content:center;
    border-radius:6px;background:#f0f1f3;color:var(--muted);font-size:12px;font-weight:700}}
  .mini-rank.top{{background:var(--accent,var(--brand-2));color:#fff}}
  .mini-title{{flex:1;font-size:14px;word-break:break-word}}
  .mini-title a{{color:var(--ink);text-decoration:none}}
  .mini-title a:hover{{color:var(--accent,var(--brand-2));text-decoration:underline}}
  .card-empty{{margin:0;padding:22px 0;color:var(--muted);font-size:13px}}
  .card-ft{{padding:10px 16px 14px;border-top:1px solid var(--line)}}
  .card-ft a{{display:inline-flex;align-items:center;min-height:44px;color:var(--brand-2);
    font-size:13px;font-weight:600;text-decoration:none}}
  .card-ft a:hover{{text-decoration:underline}}
'''


def render_template(tpl, mapping):
    """先还原 CSS 中转义的双花括号，再逐个替换占位符，避开 format 转义坑。"""
    out = tpl.replace("{{", "{").replace("}}", "}")
    for key, value in mapping.items():
        if key == "css":  # CSS 是后插入的，需单独还原转义的双花括号
            value = str(value).replace("{{", "{").replace("}}", "}")
        out = out.replace("{%s}" % key, str(value))
    return out


def build_rows(items, extra_cls=""):
    rows = []
    for it in items:
        rank = int(it.get("rank") or 0)
        title = esc(it.get("title") or "")
        link = esc(it.get("link") or "")
        rank_cls = " top" if rank <= 3 else ""
        cls = ("row " + extra_cls).strip()
        title_html = ('<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (link, title)
                      if link else title)
        rows.append(
            '        <li class="%s" id="rank-%d">\n'
            '          <span class="rank%s">%d</span>\n'
            '          <span class="title">%s</span>\n'
            '        </li>' % (cls, rank, rank_cls, rank, title_html)
        )
    return "\n".join(rows)


def nav_html(current_key=None, subdir=False):
    """subdir=True 表示当前页在平台子目录内，所有链接需加 ../ 前缀。"""
    prefix = "../" if subdir else ""
    links = ['<a class="%s" href="%sindex.html">总榜首页</a>' %
             ("" if current_key else "active", prefix)]
    for p in PLATFORMS:
        active = "active" if p["key"] == current_key else ""
        href = "index.html" if p["key"] == current_key else "%s%s/index.html" % (prefix, p["key"])
        label = p["name"].replace("热搜", "").replace("热榜", "")
        links.append('<a class="%s" href="%s">%s</a>' % (active, href, esc(label)))
    return links


BOARD_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{title}榜单快照，仅显示排名，标注数据来源与免责声明。">
<title>社会热点 · {title} {day}</title>
<style>
{css}
</style>
</head>
<body>
<div class="wrap">

  <nav class="site-nav">
    <a class="brand" href="{home}">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M4 19V9M10 19V5M16 19v-7M22 19H2"/>
      </svg>
      社会热点
    </a>
    <div class="links">{nav_links}</div>
    <span class="meta">榜单快照</span>
  </nav>

  <header class="hero">
    <h1>{title}</h1>
    <p class="sub">快照时间 <b>{fetched}</b> · 共 <b>{count}</b> 条 · 仅显示排名，点击标题查看原文</p>
  </header>
{notice}
  <section class="board" id="board">
    <div class="board-hd">
      <h2>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 20V10M18 20V4M6 20v-4"/>
        </svg>
        热榜排名
      </h2>
      <span class="cnt">Top {count}</span>
    </div>
    <ol class="list">
{rows}
{rows_hidden}
    </ol>
{expand_html}
  </section>

  <section class="note">
    <h3>数据来源与免责声明</h3>
    <p>数据来源：<a href="{api}" target="_blank" rel="noopener noreferrer">60s API</a>（聚合自{source}）。榜单为某一时刻的快照，非实时数据，排名随时间变化。</p>
    <p>本站为个人非商业项目，仅作信息聚合与整理。热榜条目内容、文字及衍生权利归原平台及原作者所有；本站不对条目内容负责。如需商业使用、转载或数据再分发，请联系原平台获得授权；如有侵权或下架诉求，请联系维护者处理。</p>
  </section>

  <footer class="site-footer">
    <span>社会热点 · {title}快照</span>
    <span>更新于 {fetched}</span>
  </footer>

</div>
<script>
(function(){{
  var btn=document.getElementById("expandBtn");
  var board=document.getElementById("board");
  if(btn && board){{
    btn.onclick=function(){{
      var on=board.classList.toggle("expanded");
      btn.textContent = on ? "收起（仅看前 {display} 条）" : "展开全部 {count} 条（再看 {hidden_count} 条）";
    }};
  }}
}})();
</script>
</body>
</html>
'''


def render_board(platform, data):
    items = data.get("items") or []
    count = len(items)
    day = esc((data.get("fetchedAt") or "")[:10] or datetime.now(CST).strftime("%Y-%m-%d"))
    fetched = esc(data.get("fetchedAtText") or "暂无")
    if items:
        rows = build_rows(items[:DISPLAY_COUNT])
        hidden = items[DISPLAY_COUNT:]
        rows_hidden = build_rows(hidden, extra_cls="extra-row") if hidden else ""
        expand_html = ('    <div class="expand-wrap">\n'
                       '      <button type="button" class="expand-btn" id="expandBtn">展开全部 %d 条（再看 %d 条）</button>\n'
                       '    </div>\n' % (count, len(hidden))) if hidden else ""
    else:
        rows = '        <li class="row empty-row">暂无榜单数据</li>'
        rows_hidden = ""
        expand_html = ""
    links = nav_html(platform["key"], subdir=True)
    return render_template(BOARD_TEMPLATE, {
        "css": COMMON_CSS + BOARD_CSS,
        "home": "../index.html",
        "title": esc(platform["name"]),
        "day": day,
        "fetched": fetched,
        "count": count,
        "display": DISPLAY_COUNT,
        "hidden_count": max(0, count - DISPLAY_COUNT),
        "api": esc(data.get("sourceApi") or "https://60s.viki.moe/"),
        "source": esc(platform["source"]),
        "notice": build_notice(data),
        "nav_links": "\n".join(links),
        "rows": rows,
        "rows_hidden": rows_hidden,
        "expand_html": expand_html,
    })


HOME_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="微博、小红书、抖音、头条、知乎五大数据分析榜单快照总入口。">
<title>社会热点 · 五大平台热榜 {day}</title>
<style>
{css}
</style>
</head>
<body>
<div class="wrap">

  <nav class="site-nav">
    <a class="brand" href="index.html">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M4 19V9M10 19V5M16 19v-7M22 19H2"/>
      </svg>
      社会热点
    </a>
    <div class="links">{nav_links}</div>
    <span class="meta">总榜首页</span>
  </nav>

  <header class="hero">
    <h1>社会热点 · 五大平台热榜</h1>
    <p class="sub">微博 / 小红书 / 抖音 / 头条 / 知乎 · 快照时间 <b>{updated}</b> · 共 <b>{total}</b> 条 · 点击卡片进入完整榜单</p>
  </header>

  <section class="overview">
    当前 <b>{ok_count}</b> / {all_count} 个平台抓取成功。每张卡片展示该榜前 {top_n} 条，点击标题可直达榜单对应条目；榜单页仅显示排名，点击标题查看原文。
  </section>

  <section class="cards">
{cards}
  </section>

  <section class="note">
    <h3>数据来源与免责声明</h3>
    <p>数据来源：<a href="https://60s.viki.moe/" target="_blank" rel="noopener noreferrer">60s API</a>，分别聚合微博、小红书、抖音、今日头条、知乎的平台热榜。榜单为某一时刻的快照，非实时数据，排名随时间变化。</p>
    <p>本站为个人非商业项目，仅作信息聚合与整理。热榜条目内容、文字及衍生权利归原平台及原作者所有；本站不对条目内容负责。如需商业使用、转载或数据再分发，请联系原平台获得授权；如有侵权或下架诉求，请联系维护者处理。</p>
  </section>

  <footer class="site-footer">
    <span>社会热点 · 五大平台热榜快照</span>
    <span>更新于 {updated}</span>
  </footer>

</div>
</body>
</html>
'''


def render_card(platform, data):
    items = data.get("items") or []
    ok = is_ok(data)
    stamp = esc(data.get("fetchedAtText") or "") + " · %d 条" % len(items) if ok else "暂无数据"
    if ok:
        rows = []
        for it in items[:TOP_N_HOME]:
            rank = int(it.get("rank") or 0)
            title = esc(it.get("title") or "")
            rank_cls = " top" if rank <= 3 else ""
            rows.append(
                '          <li class="mini-row">\n'
                '            <span class="mini-rank%s">%d</span>\n'
                '            <span class="mini-title"><a href="%s/index.html#rank-%d">%s</a></span>\n'
                '          </li>' % (rank_cls, rank, platform["key"], rank, title)
            )
        body = '        <ul class="mini-list">\n%s\n        </ul>\n' % "\n".join(rows)
    else:
        reason = esc(data.get("fetchError") or "快照暂不可用")
        body = '        <p class="card-empty">抓取失败：%s</p>\n' % reason
    return (
        '      <article class="card" style="--accent:%s">\n'
        '        <div class="card-hd">\n'
        '          <h2>%s</h2>\n'
        '          <span class="stamp">%s</span>\n'
        '        </div>\n'
        '        <div class="card-body">\n'
        '%s'
        '        </div>\n'
        '        <div class="card-ft">\n'
        '          <a href="%s/index.html">查看完整榜单 →</a>\n'
        '        </div>\n'
        '      </article>' % (
            ACCENTS.get(platform["key"], "#b23a2b"),
            esc(platform["name"]), stamp, body, platform["key"],
        )
    )


def render_home(all_data):
    links = nav_html()
    ok_list = [d for d in all_data if is_ok(d)]
    total = sum(len(d.get("items") or []) for d in ok_list)
    stamps = sorted([d.get("fetchedAtText") or "" for d in ok_list])
    updated = stamps[-1] if stamps else datetime.now(CST).strftime("%Y-%m-%d %H:%M")
    day = datetime.now(CST).strftime("%Y-%m-%d")
    cards = "\n".join(render_card(p, all_data[i]) for i, p in enumerate(PLATFORMS))
    return render_template(HOME_TEMPLATE, {
        "css": COMMON_CSS + HOME_CSS,
        "day": day,
        "nav_links": "\n".join(links),
        "updated": esc(updated),
        "total": total,
        "ok_count": len(ok_list),
        "all_count": len(PLATFORMS),
        "top_n": TOP_N_HOME,
        "cards": cards,
    })


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("GEN_OK %s (%d bytes)" % (path, len(content.encode("utf-8"))))


def main():
    all_data = []
    for platform in PLATFORMS:
        data = load_data(platform)
        all_data.append(data)
        out = os.path.join(ROOT, platform["key"], "index.html")
        write(out, render_board(platform, data))
    write(os.path.join(ROOT, "index.html"), render_home(all_data))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/weibo_latest.json 渲染成单文件静态 HTML 热榜页。

输出: <root>/index.html
- 只展示排名 + 标题（hotValue 不渲染，仅在数据快照里保留）
- 每条带原文链接，target=_blank rel=noopener noreferrer
- 标注数据来源 + 免责声明
- 全内联零外链：无任何 CDN / 外部字体 / 外部图片 / 图表库
- 响应式：窄屏单列、点击区域 ≥44px
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "weibo_latest.json")
OUT_PATH = os.path.join(ROOT, "index.html")

DISPLAY_COUNT = 20  # 页面默认展示条数（榜单原始数据仍保留全部）


def esc(s):
    return html.escape(str(s), quote=True)


def load():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def build_rows(items, extra_cls=""):
    rows = []
    for it in items:
        rank = int(it.get("rank") or 0)
        title = esc(it.get("title") or "")
        link = esc(it.get("link") or "")
        rank_cls = " top" if rank <= 3 else ""
        cls = ("row " + extra_cls).strip()
        if link:
            title_html = '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (link, title)
        else:
            title_html = title
        rows.append(
            '        <li class="%s">\n'
            '          <span class="rank%s">%d</span>\n'
            '          <span class="title">%s</span>\n'
            '        </li>' % (cls, rank_cls, rank, title_html)
        )
    return "\n".join(rows)


def render(data):
    fetched = esc(data.get("fetchedAtText") or "")
    count = int(data.get("count") or 0)
    api = esc(data.get("sourceApi") or "")
    items = data.get("items") or []
    rows_visible = build_rows(items[:DISPLAY_COUNT])
    hidden_items = items[DISPLAY_COUNT:]
    rows_hidden = build_rows(hidden_items, extra_cls="extra-row") if hidden_items else ""
    hidden_count = len(hidden_items)
    day = esc(data.get("fetchedAt", "")[:10])

    # 先把 CSS 里为 format 转义的双花括号还原，再用占位符逐个替换，
    # 避免 .format() 对单花括号（如 :root{）报 KeyError。
    t = TEMPLATE.replace("{{", "{").replace("}}", "}")
    t = t.replace("{day}", day)
    t = t.replace("{fetched}", fetched)
    t = t.replace("{count}", str(count))
    t = t.replace("{display}", str(DISPLAY_COUNT))
    t = t.replace("{api}", api)
    t = t.replace("{rows}", rows_visible)
    t = t.replace("{rows_hidden}", rows_hidden)
    t = t.replace("{hidden_count}", str(hidden_count))
    return t


TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="微博热搜榜单快照，仅显示排名，标注数据来源与免责声明。">
<title>社会热点 · 微博热搜 {day}</title>
<style>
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
  .site-nav .meta{{font-size:13px;color:var(--muted)}}

  /* Hero */
  .hero{{padding:28px 0 22px;border-bottom:1px solid var(--line)}}
  .hero h1{{margin:0 0 8px;font-size:30px;line-height:1.25;
    font-family:"Noto Serif SC","Source Han Serif SC","Songti SC","STSong",serif;
    letter-spacing:.5px}}
  .hero h1::before{{content:"";display:block;width:48px;height:4px;background:var(--brand-2);margin-bottom:14px;border-radius:2px}}
  .hero .sub{{margin:0;color:var(--muted);font-size:14px}}
  .hero .sub b{{color:var(--brand-2)}}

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

  .expand-wrap{{padding:14px 18px;text-align:center;border-top:1px solid var(--line)}}
  .expand-btn{{min-height:44px;padding:0 22px;border:1px solid var(--brand-2);border-radius:8px;
    background:#fff;color:var(--brand-2);font-size:14px;font-weight:600;cursor:pointer}}
  .expand-btn:hover{{background:var(--brand-2);color:#fff}}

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
    .board-hd{{padding:12px 14px}}
    .row{{padding:12px 14px;gap:10px}}
    .rank{{flex-basis:30px;width:30px;height:30px}}
    .title{{font-size:15px}}
    .title a,.note a{{display:inline-block;padding:4px 0}}
  }}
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
    <span class="meta">榜单快照</span>
  </nav>

  <header class="hero">
    <h1>微博热搜榜</h1>
    <p class="sub">快照时间 <b>{fetched}</b> · 共 <b>{count}</b> 条 · 仅显示排名，点击标题查看原文</p>
  </header>

  <section class="board">
    <div class="board-hd">
      <h2>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 20V10M18 20V4M6 20v-4"/>
        </svg>
        热搜排名
      </h2>
      <span class="cnt">Top {count}</span>
    </div>
    <ol class="list">
{rows}
{rows_hidden}
    </ol>
    <div class="expand-wrap">
      <button type="button" class="expand-btn" id="expandBtn">展开全部 {count} 条（再看 {hidden_count} 条）</button>
    </div>
  </section>

  <section class="note">
    <h3>数据来源与免责声明</h3>
    <p>数据来源：<a href="{api}" target="_blank" rel="noopener noreferrer">60s API</a>（聚合自微博官方热搜）。榜单为某一时刻的快照，非实时数据，排名随时间变化。</p>
    <p>本站为个人非商业项目，仅作信息聚合与整理。热搜条目内容、文字及衍生权利归原平台及原作者所有；本站不对条目内容负责。如需商业使用、转载或数据再分发，请联系原平台获得授权；如有侵权或下架诉求，请联系维护者处理。</p>
  </section>

  <footer class="site-footer">
    <span>社会热点 · 微博热搜快照</span>
    <span>更新于 {fetched}</span>
  </footer>

</div>
<script>
(function(){{
  var btn=document.getElementById("expandBtn");
  var board=document.querySelector(".board");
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


def main():
    if not os.path.exists(DATA_PATH):
        print("DATA_MISSING: %s (先运行 fetch_weibo.py)" % DATA_PATH, file=sys.stderr)
        return 1
    data = load()
    html_out = render(data)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(html_out)
    print("GEN_OK %s" % OUT_PATH)
    print("  fetchedAt=%s count=%s bytes=%d" % (
        data.get("fetchedAtText"), data.get("count"), len(html_out.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())

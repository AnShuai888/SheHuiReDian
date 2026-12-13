# 社会热点（SheHuiReDian）

一个静态社会热点榜单站：聚合**微博、小红书、抖音、头条、知乎**五大平台热榜。采用定时快照（非实时），页面只显示排名。

> 线上地址：<https://anshuai888.github.io/SheHuiReDian/>（GitHub Pages）
> 注意：本地 commit 后需显式 `git push` 才会同步到线上。

## 目录结构

```
SheHuiReDian/
├── index.html              # 聚合首页：5 平台卡片 + 各榜 Top5 摘要，可跳转完整榜单
├── weibo/index.html        # 微博热搜榜
├── xiaohongshu/index.html  # 小红书热榜
├── douyin/index.html       # 抖音热榜
├── toutiao/index.html      # 头条热榜
├── zhihu/index.html        # 知乎热榜
├── data/                   # 本地数据目录，已被 .gitignore 忽略、不上传仓库
│   ├── weibo_latest.json
│   ├── xiaohongshu_latest.json
│   ├── douyin_latest.json
│   ├── toutiao_latest.json
│   └── zhihu_latest.json
├── .gitignore              # 忽略 data/、scripts/、.workbuddy/ 与 Python 缓存
├── .workbuddy/             # 本地项目记忆，不上传仓库
└── scripts/                # 仅本地保留，不上传仓库（仓库只发布页面）
    ├── fetch_hot.py        # 抓 60s API → 每平台一份 JSON 快照
    └── gen_pages.py        # JSON → 5 个榜单页 + 1 个聚合首页
```

> 仓库只发布部署所需内容（6 个 HTML + 本说明 + .gitignore）。`data/`、`scripts/`、`.workbuddy/` 均只在本地，clone 仓库后需自行保留或重建脚本才能重新生成页面。

## 手动运行

以下步骤仅在本地脚本存在时可用：

```bash
PY="C:/Users/16595/.workbuddy/binaries/python/versions/3.13.12/python.exe"

# 1. 抓取全部平台（含限流退避；每平台只覆盖自己的那份快照）
"$PY" scripts/fetch_hot.py

# 只补抓某个平台（例如小红书 API 恢复后单独补抓）
"$PY" scripts/fetch_hot.py --platform xiaohongshu

# 只看抓取预览、不落盘
"$PY" scripts/fetch_hot.py --dry

# 2. 生成 6 个页面
"$PY" scripts/gen_pages.py
```

生成后打开根目录 `index.html` 即为总入口。各平台页顶部的导航可回到首页或跳到其他榜单。

## 数据源与口径

- 数据源：60s API（`https://60s.viki.moe/v2/{端点}`），端点映射：
  | 平台 | 目录 | 端点 | 字段特点 |
  |---|---|---|---|
  | 微博 | `weibo/` | `weibo` | `hot_value` 数字，官方搜索链接 |
  | 小红书 | `xiaohongshu/` | `rednote` | `score` 字符串（如 `947.5w`），常无原文链接 |
  | 抖音 | `douyin/` | `douyin` | `hot_value` 数字，带封面与搜索链接 |
  | 头条 | `toutiao/` | `toutiao` | `hot_value` 数字，带封面与搜索链接 |
  | 知乎 | `zhihu/` | `zhihu` | 条目较多为问答长标题 |
- 页面只显示排名；`hotValue` 原始值仅存于 JSON 快照，不在页面展示
- 默认显示前 20 条 + “展开全部”按钮；聚合首页显示各榜前 5 条
- 每条带原文链接（`target=_blank rel=noopener noreferrer`）；API 未给链接时按标题生成平台内搜索链接
- 抓取失败时**不丢旧快照**：保留已有条目，只追加 `status=error` / `fetchError` / `lastAttemptAtText`，页面顶部显示提示；从未成功过时页面显示“暂无数据”，API 恢复后重跑对应平台即可填充
- 更新方式：手动运行脚本生成快照，非实时；页面标注快照时间；来源与免责声明见每页底部

## 已知限制

- 60s API 是免费公共服务，无 SLA：高频请求会触发 `429` 限流，脚本已加退避重试与平台间隔（可用 `--delay` 调整）；端点偶发 `500`（2026-12-13 实测 `rednote` 持续 500，`zhihu` 曾 1015/429 后恢复）
- 无原文链接的条目（主要是小红书）跳的是平台内搜索结果页，不是原笔记
- 数据再分发的合规性需自行评估（见页面免责声明）

## 后续扩展（未做）

- 小红书 API 恢复后单独补抓：`fetch_hot.py --platform xiaohongshu` → `gen_pages.py`
- 自动定时：可选 WorkBuddy 定时任务 / GitHub Actions / 手动三选一（待定）
- 上线同步：本地 commit 后需显式 push，GitHub Pages 自动重建

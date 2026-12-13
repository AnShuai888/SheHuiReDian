# 社会热点（SheHuiReDian）

一个静态社会热点榜单站。当前只包含**微博热搜**，采用定时快照（非实时），页面只显示排名。

> 状态：**本地预览阶段，尚未上线**。部署仓库 `https://github.com/AnShuai888/SheHuiReDian`（当前为空）。

## 目录结构

```
SheHuiReDian/
├── index.html              # 生成的静态页面（单文件、全内联、零外链）
├── data/                   # 本地数据目录，已被 .gitignore 忽略、不上传仓库
│   ├── weibo_raw.json      # 60s API 原始响应（含 hot_value，备查）
│   ├── weibo_latest.json   # 规整后的最新快照（生成脚本读这个）
│   └── history/            # 每次抓取的时间戳快照，便于将来做趋势
│       └── weibo_YYYYMMDD_HHMM.json
├── .gitignore              # 忽略 data/ 与 Python 缓存
└── scripts/
    ├── fetch_weibo.py      # 抓取微博热搜 → JSON 快照
    └── gen_page.py         # JSON → index.html
```

## 手动运行（当前方式）

```bash
PY="C:/Users/16595/.workbuddy/binaries/python/versions/3.13.12/python.exe"

# 1. 抓取（保存快照）
"$PY" scripts/fetch_weibo.py

# 2. 生成页面
"$PY" scripts/gen_page.py

# 只看抓取预览、不落盘：
"$PY" scripts/fetch_weibo.py --dry
```

跑完打开 `index.html` 即可。

## 数据源与口径

- 数据源：`https://60s.viki.moe/v2/weibo`（60s 开源项目，聚合微博**官方热搜**）
- 页面只显示排名；`hot_value` 原始数字仅存于 JSON 快照，不在页面展示
- 更新方式：手动运行脚本生成快照，非实时；页面标注快照时间
- 每条热搜带原文链接（`target=_blank rel=noopener noreferrer`），来源与免责声明见页面底部

## 已知限制

- 60s API 是免费公共服务，无 SLA，可能限流或变更字段；抓取脚本有容错，失败时会报错退出但**不覆盖**已有快照
- 目前只有微博；知乎端点实测曾返回限流（`error code: 1015`），后续接入需加退避重试
- 上线前需自行评估数据再分发的合规性（见页面免责声明）

## 后续扩展（未做）

- 接入其他平台：小红书（`rednote`，字段是 `score` 字符串如 `"947.5w"`）、抖音、头条、知乎
- 自动定时：可选 WorkBuddy 定时任务 / GitHub Actions / 手动三选一（待用户决定）
- 上线：`SheHuiReDian` 仓库 push 后由 Cloudflare Pages 自动构建（待用户决定域名与上线时机）

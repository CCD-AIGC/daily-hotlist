# CCD-AIGC daily-hotlist — 给 agent 的订阅与调用说明

> 每天的原创筛选，不是转载聚合：AI 商业情报 TOP7、GitHub 24h 快涨仓库、海外先火国内未火的 AI 视频格式、新爆款 AI 独立站、上市公司高管追踪。
> 全部内容由 CCD-AIGC/daily-hotlist 每天定时生成，托管在 GitHub Pages 上。

## 订阅（RSS 2.0）

主源（三个主力系列混合，按发布时间倒序，近 30 天、最多 50 条）：

```
https://ccd-aigc.github.io/daily-hotlist/feed.xml
```

分类源：

```
https://ccd-aigc.github.io/daily-hotlist/feed/ai-intel.xml      # AI 商业情报，每天 08:30
https://ccd-aigc.github.io/daily-hotlist/feed/ai-intel-daily.xml # AI 商业情报日报推送文案，每天 08:30，一天一条
https://ccd-aigc.github.io/daily-hotlist/feed/repo-radar.xml    # GitHub 早期爆款雷达，每天 08:30
https://ccd-aigc.github.io/daily-hotlist/feed/content-radar.xml # AI 内容雷达（只含“值得低成本试”），每天 12:00
https://ccd-aigc.github.io/daily-hotlist/feed/indie-sites.xml   # 新爆款 AI 独立站，每天 0–5 个首次发现
https://ccd-aigc.github.io/daily-hotlist/feed/executives.xml    # 上市公司高管追踪，每天约 09:31
https://ccd-aigc.github.io/daily-hotlist/feed/daily.xml         # 一天一条，各系列条数汇总
https://ccd-aigc.github.io/daily-hotlist/feed/bilibili.xml      # B站AI监控专用，每天一条近7天汇总（不在主源里）
```

展示页（给人看的订阅入口）：https://ccd-aigc.github.io/daily-hotlist/feed.html

## JSON API（静态文件，不是动态服务器）

```
https://ccd-aigc.github.io/daily-hotlist/api/v1/latest.json            # 近 7 天全部条目，最多 100 条，按时间倒序
https://ccd-aigc.github.io/daily-hotlist/api/v1/hot.json               # 当天评分最高的前 10 条
https://ccd-aigc.github.io/daily-hotlist/api/v1/daily/2026-11-19.json  # 按天拆分，一天一个文件
https://ccd-aigc.github.io/daily-hotlist/api/v1/search.json            # 全量索引：id / title / summary / category / date
https://ccd-aigc.github.io/daily-hotlist/api/v1/ai-news.json           # 最新一期 AI 创业信息流：标题 + 原文链接
https://ccd-aigc.github.io/daily-hotlist/api/v1/executives.json        # 上市公司高管追踪：近 30 天条目
https://ccd-aigc.github.io/daily-hotlist/api/v1/ai-intel-daily.json    # AI 商业情报日报推送文案：近 30 天，一天一条
https://ccd-aigc.github.io/daily-hotlist/api/v1/index.json             # 端点目录 + 各系列最新数据文件链接
https://ccd-aigc.github.io/daily-hotlist/api/v1/bilibili-7d.json       # B站AI监控近7天精简包（Top50，约23KB，agent读这个）
```

**诚实说明：这是静态文件托管，没有服务器。** `?limit=` / `?window=` / `?q=` 不是服务器端参数——
客户端拿到 `latest.json` 或 `search.json` 后自己按 `limit` / `window` / `category` 过滤。
机器可读的接口定义见 `https://ccd-aigc.github.io/daily-hotlist/openapi.json`（OpenAPI 3.1）。

## 刷新频率

建议 30 分钟刷一次，不要每分钟刷。GitHub Pages 的静态文件没有精细的
Cache-Control / ETag 控制。每天的新内容在北京时间 08:30（情报、雷达）、09:31（高管追踪）、
09:51（信息流）、12:00（内容雷达）、21:10（跟踪器）前后陆续上线。

## 字段含义（统一条目模型）

| 字段 | 含义 |
|---|---|
| id | 稳定编号，格式 `{source}-{YYYYMMDD}-{序号}`，重复生成不变 |
| title | 标题；ai-intel 是 `公司：事件` 前 60 字；雷达是 `[GitHub雷达 89分] 仓库 — 一句话做什么`；内容雷达是 `[内容雷达 87分] 格式名 — 值得低成本试` |
| summary | 摘要，不超过 300 字；ai-intel 用 commercial_value 原文，雷达用 `星数★ · 增速依据 · 上手：做法` |
| link | 链回我们自己的存档页（`archive/...-YYYY-MM-DD.html`），不要直接当原文链接用；高管追踪没有存档页，link 是原文链接，无原文链接时链到当日 data 文件 |
| source_url | 外部原文链接，有就填，没有为空 |
| category | AI商业情报 / GitHub早期爆款 / AI内容格式 / AI独立站 / 上市公司高管 |
| source | ai-intel / repo-radar / content-radar / indie / executives |
| score | 评分（有就填）；ai-intel TOP7 本身没有评分，填 null，不要自己编一个 |
| verdict | 结论，如“值得低成本试”；高管追踪填 type（言论 / 公司动作 / 投资动作）；没有就不填 |
| published_at | 发布时间，`YYYY-MM-DDTHH:MM:SS+08:00`，取各 JSON 的 fetched_at_cst / generated_at_cst / published_at，没有就用当天档期时间（08:30 / 09:31 / 12:00），不是生成脚本的运行时间 |
| date | 所属日期 `YYYY-MM-DD` |

## 示例

```bash
# 取最近 7 天的全部条目
curl -s https://ccd-aigc.github.io/daily-hotlist/api/v1/latest.json | head -c 1000

# 取当天评分最高的 10 条
curl -s https://ccd-aigc.github.io/daily-hotlist/api/v1/hot.json

# 取高管追踪近 30 天的条目
curl -s https://ccd-aigc.github.io/daily-hotlist/api/v1/executives.json | head -c 1000

# 按天取
curl -s https://ccd-aigc.github.io/daily-hotlist/api/v1/daily/2026-11-19.json

# 全量索引用客户端自己搜（示例：找标题含“Agent”的条目）
curl -s https://ccd-aigc.github.io/daily-hotlist/api/v1/search.json | python3 -c "import json,sys; d=json.load(sys.stdin); print([x for x in d['items'] if 'Agent' in x['title']][:3])"

# 订阅主源
curl -s https://ccd-aigc.github.io/daily-hotlist/feed.xml | head -20
```

## B站 AI 监控近7天（给 agent 的读法）

单人3A/AI账号监控（每2小时粉丝快照）不在主源 feed.xml 里，单独给一个近7天精简包，
别的 agent 只读这一个文件就够，不要抓全量索引或逐日大文件：

```
https://ccd-aigc.github.io/daily-hotlist/api/v1/bilibili-7d.json
```

字段：generated_at、window（from/to/rounds/accounts）、layer_counts（<1k / 1k-10k / 10k-100k / 100k+，
按窗口末粉丝分层）、special（ours=CCD-AI女团工作室、laigaojun=来搞君、makerjackie=MakerJackie）、
layer_top5（每层涨幅前5）、top50_by_window_delta（近7天涨幅前50）。
每行含 name/uid/first_time/first_followers/last_followers/max_2h_delta/rounds/window_delta/window_pct/layer/url。
中途入池账号基线较短，看 first_time/rounds，不要当完整7天。每天约 08:30 更新。
全量版（全部监控账号）：https://ccd-aigc.github.io/daily-hotlist/data/bilibili-monitor-7d-full.json
RSS（每天一条汇总）：https://ccd-aigc.github.io/daily-hotlist/feed/bilibili.xml

## 原始数据（只链，不复制内容）

热榜与跟踪器是原始榜单，不是分析，不进主源；需要原始数据直接取：

- 每日热榜：`https://ccd-aigc.github.io/daily-hotlist/data/YYYY-MM-DD.json`
- B站跟踪器：`https://ccd-aigc.github.io/daily-hotlist/data/tracker-YYYY-MM-DD.json`
- 各系列最新数据文件链接见 `https://ccd-aigc.github.io/daily-hotlist/api/v1/index.json` 的 `series` 一节。

## 注意

- 没有的数据写“未核实”，创始人自述的会写明“创始人自述，未独立核实”；不要把这里的“未核实”当成“已核实”用。
- ai-news 只给标题 + 原文链接，不写我们没核实的摘要；不要把标题包装成我们自己的分析。
- 内容来自 CCD-AIGC/daily-hotlist 的原创筛选；如需转载或商用，请先联系仓库维护者。

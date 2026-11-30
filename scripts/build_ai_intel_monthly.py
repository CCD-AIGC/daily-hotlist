#!/usr/bin/env python3
"""从 data/ai-intel-monthly-YYYY-MM-DD.json 渲染 AI 商业化月度研究报告。

样式与结构沿用 scripts/build_ai_intel.py（日报）的 CSS 与版式，只改月报部分：
最新一期为 ai-intel-monthly.html，往期只新增、不覆盖。
"""
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ai_intel import CSS  # noqa: E402  复用日报 CSS

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ARCHIVE = ROOT / "archive"


def esc(s):
    return html.escape(str(s), quote=True)


def load_monthlies():
    days = []
    for p in sorted(DATA.glob("ai-intel-monthly-????-??-??.json")):
        days.append(json.loads(p.read_text(encoding="utf-8")))
    days.sort(key=lambda d: d["date"])
    return days


def company_table(m):
    rows = []
    for c in m.get("key_companies", []):
        rows.append(
            f'<tr><td><strong>{esc(c["company"])}</strong><br>{esc(c.get("daily_ref", ""))}</td>'
            f'<td>{esc(c["what"])}</td><td>{esc(c["key_data"])}</td>'
            f'<td><a href="{esc(c["source_url"])}">原文</a></td></tr>'
        )
    return ("<section><h2>02 重点公司：本月真实商业进展<small>只收有收入 / 定价 / 付费客户 / 合同额 / 并购 / 融资证据的公司；数字只写来源给出的</small></h2>"
            '<div style="overflow-x:auto"><table><tr><th>公司</th><th>本月进展</th><th>关键数据</th><th>原文链接</th></tr>'
            + "\n".join(rows) + "</table></div></section>")


def industry_section(m):
    ind = m.get("industry_changes", {})
    val = "\n".join(f"<li>{esc(x)}</li>" for x in ind.get("validated", []))
    fal = "\n".join(f"<li>{esc(x)}</li>" for x in ind.get("falsified", []))
    return f"""<section><h2>03 行业变化：商业模式、定价、成本与竞争格局<small>逐项对照本月 24 期日报与 4 期周报，不凭记忆</small></h2>
<div class="card"><p><strong>定价模式：</strong>{esc(ind.get("pricing_model", ""))}</p>
<p><strong>成本结构：</strong>{esc(ind.get("cost_structure", ""))}</p>
<p><strong>竞争格局：</strong>{esc(ind.get("competition", ""))}</p></div>
<h3 style="margin-top:18px">本月被验证的模式</h3>
<div class="note-box"><ul>
{val}
</ul></div>
<h3 style="margin-top:18px">本月被证伪的模式</h3>
<div class="note-box"><ul>
{fal}
</ul></div></section>"""


def opp_section(m):
    opps = m.get("opportunities", {})
    rows = []
    for o in opps.get("score_changes", []):
        rows.append(
            f'<tr><td><strong>{esc(o["title"])}</strong></td>'
            f'<td>{esc(o["first"])}（{esc(o["first_date"])}）→ {esc(o["last"])}（{esc(o["last_date"])}）</td>'
            f'<td>{esc(o["change"])} · {esc(o["direction"])}</td>'
            f'<td>{esc(o["reason"])}</td></tr>'
        )
    new_items = "\n".join(f"<li>{esc(x)}</li>" for x in opps.get("new_this_month", []))
    top3 = []
    for t in opps.get("top3_next_month", []):
        top3.append(
            f'<article class="card"><div class="card-top"><span class="tag">机会评分 {esc(t["score"])} / 100</span></div>'
            f'<h3>{esc(t["title"])}</h3><p>{esc(t["why"])}</p></article>'
        )
    return f"""<section><h2>04 创业机会观察清单<small>{esc(opps.get("note", ""))}</small></h2>
<p><strong>本月评分变化最大：</strong>{esc(opps.get("biggest_move", ""))}</p>
<div style="overflow-x:auto"><table><tr><th>机会</th><th>评分变化</th><th>幅度</th><th>理由</th></tr>
{"\n".join(rows)}</table></div>
<h3 style="margin-top:18px">本月新出现的机会</h3>
<div class="note-box"><ul>
{new_items}
</ul></div>
<p style="margin-top:14px"><strong>消失与暂缓：</strong>{esc(opps.get("disappeared_or_rotated_out", ""))}</p>
<h3 style="margin-top:18px">下月最值得跟踪的 3 个机会</h3>
<div class="grid">
{"\n".join(top3)}
</div></section>"""


def money_section(m):
    rows = []
    for mc in m.get("money_cases_month", []):
        rows.append(
            f'<tr><td>{esc(mc["date"])}</td><td><strong>{esc(mc["company"])}</strong></td>'
            f'<td>{esc(mc["line"])}</td></tr>'
        )
    gh = "\n".join(f"<li>{esc(x)}</li>" for x in m.get("github_month", {}).get("highlights", []))
    return f"""<section><h2>05 本月每日赚钱案例一览<small>24 期日报的每日案例各一行，详情见各期日报原文</small></h2>
<div style="overflow-x:auto"><table><tr><th>日期</th><th>案例</th><th>一句话</th></tr>
{"\n".join(rows)}</table></div>
<h3 style="margin-top:18px">GitHub 开源侧本月要点</h3>
<div class="note-box"><ul>
{gh}
</ul><p>{esc(m.get("github_month", {}).get("note", ""))}</p></div></section>"""


def quality_section(m):
    dq = m.get("data_quality", {})
    an = "\n".join(f"<li>{esc(x)}</li>" for x in dq.get("anomalies", []))
    gaps = "\n".join(f"<li>{esc(x)}</li>" for x in dq.get("gaps", []))
    cov = m.get("coverage", {})
    return f"""<section><h2>06 数据质量：来源覆盖与缺口<small>数字只写来源给出的，不编造收入、定价、用户数</small></h2>
<div class="card"><p><strong>覆盖：</strong>{esc(dq.get("coverage", ""))}</p>
<p>{esc(cov.get("note", ""))}</p>
<p><strong>规则：</strong>{esc(dq.get("rule", ""))}</p></div>
<h3 style="margin-top:18px">重要源连续多日无法访问的情况</h3>
<div class="note-box"><ul>
{an}
</ul></div>
<h3 style="margin-top:18px">本月缺口与口径说明</h3>
<div class="note-box"><ul>
{gaps}
</ul></div></section>"""


def render(m, all_dates):
    changes = "\n".join(
        f'<li><strong>{esc(c["title"])}</strong><br>{esc(c["body"])}</li>'
        for c in m.get("top3_changes", [])
    )
    archive_links = "\n".join(
        f'<a href="./archive/ai-intel-monthly-{d}.html">{d}</a>' for d in all_dates
    )
    cov = m.get("coverage", {})
    srcs = m.get("sources", {})
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(m.get("title", "AI 商业化月度研究报告"))} · {esc(m["date"])}</title>
<style>{CSS}</style>
</head>
<body>
<header class="hero"><div class="wrap" style="padding-bottom:0">
<span class="date-pill">{esc(m["date"])} · {esc(m.get("month", ""))}</span>
<h1>{esc(m.get("title", "AI 商业化月度研究报告"))}</h1>
<p>对照本月全部日报数据文件与周报逐项比对：{esc(cov.get("daily_count", ""))} 期日报（{esc("、".join(cov.get("daily_editions", [])[:1]))} 至 {esc(cov.get("daily_editions", [""])[-1])}）+ {len(cov.get("weekly_editions", []))} 期周报</p>
<p>来源：{esc(srcs.get("daily_editions", ""))}；{esc(srcs.get("weekly_editions", ""))}</p>
</div></header>
<div class="wrap">
<section><h2>01 本月最重要的 3 个变化<small>说人话：变了什么、有什么新机会、竞争格局怎么变</small></h2>
<div class="note-box"><ol>
{changes}
</ol></div></section>
{company_table(m)}
{industry_section(m)}
{opp_section(m)}
{money_section(m)}
{quality_section(m)}
<section><h2>往期月报存档<small>只新增、不覆盖</small></h2>
<div class="chips">
{archive_links}
</div></section>
<footer><a href="./hub.html">汇总入口</a> · AI 商业化月度研究报告 · {esc(m.get("sources", {}).get("note", ""))}</footer>
</div>
</body>
</html>
"""


def main():
    monthlies = load_monthlies()
    if not monthlies:
        raise SystemExit("data/ 下没有 ai-intel-monthly-YYYY-MM-DD.json")
    ARCHIVE.mkdir(exist_ok=True)
    dates = [d["date"] for d in monthlies]
    for m in monthlies:
        (ARCHIVE / f"ai-intel-monthly-{m['date']}.html").write_text(
            render(m, dates), encoding="utf-8"
        )
    (ROOT / "ai-intel-monthly.html").write_text(
        render(monthlies[-1], dates), encoding="utf-8"
    )
    print(f"rendered {len(monthlies)} ai-intel monthly(ies), latest={dates[-1]}")


if __name__ == "__main__":
    main()

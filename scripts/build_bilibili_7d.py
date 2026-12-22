#!/usr/bin/env python3
"""Build the Bilibili AI monitor 7-day slim pack + dedicated RSS.

Inputs are local monitor snapshots (not in this repo); pass their paths:
  python3 scripts/build_bilibili_7d.py --snapshots <snapshots.jsonl> --accounts <accounts.json>
Outputs (in this repo):
  api/v1/bilibili-7d.json            Top50 slim pack for agents (<30KB target)
  data/bilibili-monitor-7d-full.json all monitored accounts in window
  feed/bilibili.xml                  RSS 2.0, one item per day, last 14 kept
Idempotent: rerunning on the same day replaces that day's RSS item.
Window: last 7 calendar days (Asia/Shanghai) ending at the latest snapshot.
Accounts added mid-window keep first_time/rounds so a short baseline is visible.
"""
import argparse, json, os, sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

CST = timezone(timedelta(hours=8))
BASE = "https://ccd-aigc.github.io/daily-hotlist"
SPECIAL = {43813737: "ours", 3537107702253893: "laigaojun", 39823137: "makerjackie"}
NAME_OVERRIDE = {5551432: "胖蟹工坊"}  # renamed from 胖蟹的小号

def layer(n):
    return "<1k" if n < 1000 else "1k-10k" if n < 10000 else "10k-100k" if n < 100000 else "100k+"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshots", default=os.environ.get("BILIBILI_SNAPSHOTS", ""))
    ap.add_argument("--accounts", default=os.environ.get("BILIBILI_ACCOUNTS", ""))
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    if not a.snapshots or not Path(a.snapshots).exists():
        sys.exit("missing --snapshots path (local monitor snapshots.jsonl)")
    repo = Path(a.repo)
    names = {}
    if a.accounts and Path(a.accounts).exists():
        for x in json.loads(Path(a.accounts).read_text(encoding="utf-8")):
            names[x["uid"]] = NAME_OVERRIDE.get(x["uid"], x["name"])
    snaps = []
    for line in Path(a.snapshots).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            snaps.append(json.loads(line))
    if not snaps:
        sys.exit("no snapshots")
    snaps.sort(key=lambda s: s["time"])
    last_time = datetime.fromisoformat(snaps[-1]["time"])
    start = (last_time - timedelta(days=a.days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    win = [s for s in snaps if datetime.fromisoformat(s["time"]) >= start]
    if not win:
        sys.exit("no snapshots in window")
    per = {}
    for s in win:
        for acc in s["accounts"]:
            uid, fol = acc["uid"], acc["followers"]
            r = per.get(uid)
            if r is None:
                per[uid] = {"name": names.get(uid, acc.get("name", str(uid))), "uid": uid,
                            "first_time": s["time"], "first_followers": fol,
                            "last_time": s["time"], "last_followers": fol,
                            "prev": fol, "max_2h_delta": 0, "rounds": 1}
            else:
                r["max_2h_delta"] = max(r["max_2h_delta"], fol - r["prev"])
                r["prev"] = fol; r["last_time"] = s["time"]; r["last_followers"] = fol
                r["rounds"] += 1
                if uid in names: r["name"] = names[uid]
    rows = []
    for r in per.values():
        d = r["last_followers"] - r["first_followers"]
        rows.append({"name": r["name"], "uid": r["uid"], "first_time": r["first_time"],
                     "first_followers": r["first_followers"], "last_time": r["last_time"],
                     "last_followers": r["last_followers"], "max_2h_delta": r["max_2h_delta"],
                     "rounds": r["rounds"], "window_delta": d,
                     "window_pct": round(d / r["first_followers"] * 100, 2) if r["first_followers"] else None,
                     "layer": layer(r["last_followers"]),
                     "url": f"https://space.bilibili.com/{r['uid']}"})
    rows.sort(key=lambda x: -x["window_delta"])
    now = datetime.now(CST)
    gen = now.isoformat(timespec="seconds")
    layers = Counter(x["layer"] for x in rows)
    special = {v: next((x for x in rows if x["uid"] == k), None) for k, v in SPECIAL.items()}
    layer_top5 = {L: [x for x in rows if x["layer"] == L][:5] for L in ["<1k", "1k-10k", "10k-100k", "100k+"]}
    note = ("近7个自然日窗口（Asia/Shanghai），数据源为单人3A/AI账号监控每2小时粉丝快照。"
            "中途入池账号基线较短，看 first_time/rounds，不要当完整7天。"
            "layer 按窗口末粉丝分层。window_delta=窗口末-窗口内首次记录粉丝。")
    slim = {"generated_at": gen,
            "window": {"from": win[0]["time"], "to": win[-1]["time"], "days": a.days,
                       "rounds": len(win), "accounts": len(rows)},
            "layer_counts": dict(layers), "special": special,
            "layer_top5": layer_top5, "top50_by_window_delta": rows[:50], "note": note}
    full = {"generated_at": gen, "window": slim["window"], "layer_counts": dict(layers),
            "special": special, "accounts": rows, "note": note}
    (repo / "api/v1").mkdir(parents=True, exist_ok=True)
    (repo / "data").mkdir(parents=True, exist_ok=True)
    (repo / "feed").mkdir(parents=True, exist_ok=True)
    (repo / "api/v1/bilibili-7d.json").write_text(
        json.dumps(slim, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (repo / "data/bilibili-monitor-7d-full.json").write_text(
        json.dumps(full, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # RSS: one item per day, merge with existing items, keep 14
    today = now.strftime("%Y-%m-%d"); guid = f"bilibili-{now.strftime('%Y%m%d')}"
    top = rows[:5]; ours = special.get("ours")
    desc = (f"近7天窗口 {win[0]['time'][:10]} 至 {win[-1]['time'][:10]}，监控 {len(rows)} 个账号"
            f"（1k-10k层 {layers.get('1k-10k',0)}、10k-100k层 {layers.get('10k-100k',0)}）。"
            "涨幅前5：" + "；".join(f"{x['name']} +{x['window_delta']}（{x['last_followers']}粉）" for x in top) + "。")
    if ours:
        desc += f" 我们账号 {ours['name']} {ours['last_followers']}粉，窗口 +{ours['window_delta']}。"
    desc += f" 精简包（Top50，agent读这个）：{BASE}/api/v1/bilibili-7d.json"
    title = f"B站AI监控近7天 {today}：{top[0]['name']} +{top[0]['window_delta']}" + (f"，我们账号 {ours['last_followers']}粉" if ours else "")
    item = (f"<item>\n<title>{escape(title)}</title>\n"
            f"<link>{BASE}/api/v1/bilibili-7d.json</link>\n"
            f"<guid isPermaLink=\"false\">{guid}</guid>\n"
            f"<pubDate>{format_datetime(now.astimezone(timezone.utc))}</pubDate>\n"
            f"<category>B站AI监控</category>\n<description>{escape(desc)}</description>\n</item>")
    old_items = []
    feed_path = repo / "feed/bilibili.xml"
    if feed_path.exists():
        try:
            root = ET.parse(feed_path).getroot()
            for it in root.iter("item"):
                g = it.findtext("guid") or ""
                if g != guid:
                    old_items.append(ET.tostring(it, encoding="unicode"))
        except ET.ParseError:
            old_items = []
    items = [item] + old_items[:13]
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
           "<title>CCD-AIGC B站AI监控 — 近7天精简包</title>\n"
           f"<link>{BASE}/api/v1/bilibili-7d.json</link>\n"
           "<description>单人3A/AI账号监控（每2小时快照）每日汇总：近7天涨幅Top、我们账号粉丝；精简包JSON供agent直接读。</description>\n"
           "<language>zh-CN</language>\n"
           f'<atom:link href="{BASE}/feed/bilibili.xml" rel="self" type="application/rss+xml" />\n'
           f"<lastBuildDate>{format_datetime(now.astimezone(timezone.utc))}</lastBuildDate>\n"
           + "\n".join(items) + "\n</channel>\n</rss>\n")
    feed_path.write_text(xml, encoding="utf-8")
    print(json.dumps({"generated_at": gen, "window": slim["window"], "layer_counts": dict(layers),
                      "ours": ours, "top1": top[0]}, ensure_ascii=False))

if __name__ == "__main__":
    main()

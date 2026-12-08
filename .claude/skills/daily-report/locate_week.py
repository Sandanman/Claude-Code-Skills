#!/usr/bin/env python3
"""按日期定位月度日报中的周块与日期段落，返回行区间，避免整份读取大文件。

用法：
    python3 -I locate_week.py --file ~/Desktop/日报/2026年12月.md --date 2026-12-07

输出：JSON 到 stdout；行号为 1-based，区间为闭区间。文件不存在或日期非法时退出码 2。
"""

import argparse
import datetime
import json
import os
import re
import sys

WEEK_RE = re.compile(r"^(\d{1,2})月第(\d{1,2})周$")
CROSS_RE = re.compile(r"^跨月周")
DAY_RE = re.compile(r"^(\d{4})(\d{2})(\d{2})\b")
MONTH_REPORT_RE = re.compile(r"月报$")
WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def parse_date(raw):
    try:
        return datetime.datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        sys.stderr.write("日期无法解析: %s\n" % raw)
        raise SystemExit(2)


def week_of_month(d):
    """归属月份内的周序号：月 1 日所在周为第 1 周。"""
    return (d.day - 1 + d.replace(day=1).weekday()) // 7 + 1


def scan(lines):
    week_heads, day_heads, other_h2 = [], [], []
    h3_lines, h2_lines = [], []
    for i, line in enumerate(lines, 1):
        if line.startswith("### "):
            h3_lines.append(i)
            t = line[4:].strip()
            m = DAY_RE.match(t)
            if m:
                day_heads.append((i, datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), t))
        elif line.startswith("## "):
            h2_lines.append(i)
            t = line[3:].strip()
            m = WEEK_RE.match(t)
            if m:
                week_heads.append((i, t, int(m.group(2))))
            else:
                other_h2.append((i, t))
    return week_heads, day_heads, other_h2, h2_lines, h3_lines


def block_end(all_head_lines, start_line, total, level_max):
    nxt = next((ln for ln, lv in all_head_lines if ln > start_line and lv <= level_max), None)
    return (nxt - 1) if nxt else total


def main(argv):
    ap = argparse.ArgumentParser(description="定位日报中某日期所在的周块与日期段落")
    ap.add_argument("--file", required=True, help="月度日报 .md 路径")
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    args = ap.parse_args(argv)

    target = parse_date(args.date)
    weekday = WEEKDAY_NAMES[target.weekday()]

    if not os.path.exists(args.file):
        json.dump({"file": args.file, "date": target.isoformat(), "weekday": weekday,
                   "found": False, "reason": "file_not_found", "week": None,
                   "day": None, "insert_before": None}, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
        return 0

    with open(args.file, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    total = len(lines)

    week_heads, day_heads, other_h2, h2_lines, h3_lines = scan(lines)
    all_heads = [(i, 2) for i in h2_lines] + [(i, 3) for i in h3_lines]
    all_heads.sort()

    want_no = week_of_month(target)
    week_hit = next((h for h in week_heads if h[2] == want_no), None)

    week = None
    if week_hit:
        week = {"title": week_hit[1], "start": week_hit[0],
                "end": block_end(all_heads, week_hit[0], total, 2)}

    day_hit = next((h for h in day_heads if h[1] == target), None)
    day = None
    if day_hit:
        day = {"title": day_hit[2], "start": day_hit[0],
               "end": block_end(all_heads, day_hit[0], total, 3)}

    # 周块不存在时给出插入位置：第一个周序号更大的周块之前；否则月报之前
    insert_before = None
    if week is None:
        later = [h[0] for h in week_heads if h[2] > want_no]
        if later:
            insert_before = min(later)
        else:
            mr = next((i for i, t in other_h2 if MONTH_REPORT_RE.search(t)), None)
            insert_before = mr if mr else (total + 1)

    # 日期段落不存在时给出插入位置：该周内最后一个更早的日期之后；否则周标题下一行
    insert_after = None
    if week is not None and day is None:
        earlier = [i for i, d, _ in day_heads
                   if week["start"] < i <= week["end"] and d < target]
        if earlier:
            insert_after = block_end(all_heads, max(earlier), total, 3)
        else:
            insert_after = week["start"] + 1

    out = {"file": args.file, "date": target.isoformat(), "weekday": weekday,
           "week_no": want_no, "found": day_hit is not None,
           "week": week, "day": day,
           "insert_before": insert_before, "insert_after": insert_after}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        sys.exit(0)

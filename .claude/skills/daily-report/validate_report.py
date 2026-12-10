#!/usr/bin/env python3
"""校验月度日报的 Markdown 结构，输出问题清单与判定。

用法：
    python3 -I validate_report.py --file ~/Desktop/日报/2026年12月.md [--strict]

退出码：0 表示无 error（可能有 warn）；1 表示存在 error；2 表示文件不可读。
"""

import argparse
import datetime
import json
import os
import re
import sys

WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
MONTH_TITLE_RE = re.compile(r"^# (\d{4})年(\d{2})月 日报$")
WEEK_HEAD_RE = re.compile(r"^## (\d{1,2})月第(\d{1,2})周$")
CROSS_HEAD_RE = re.compile(r"^## 跨月周（(\d{2})\.(\d{2}) - (\d{2})\.(\d{2})，归入 (\d{4})年(\d{2})月）$")
MONTH_REPORT_RE = re.compile(r"^## (\d{4})年(\d{2})月 月报$")
DAY_HEAD_RE = re.compile(r"^### (\d{4})(\d{2})(\d{2}) (周[一二三四五六日])$")
WEEK_REPORT_RE = re.compile(r"^### (\d{1,2})月第(\d{1,2})周（\d{2}\.\d{2} - \d{2}\.\d{2}）周报$")
POINT_RE = re.compile(r"^\d+\.\s*\S")


class Result:
    def __init__(self):
        self.items = []

    def add(self, level, check, line, msg):
        self.items.append({"level": level, "check": check, "line": line, "message": msg})

    def has_error(self):
        return any(i["level"] == "error" for i in self.items)


def char_count(point):
    """每点字数：去掉序号前缀与首尾空白后计字符。"""
    return len(re.sub(r"^\d+\.\s*", "", point).strip())


def points_of(cell):
    return [p.strip() for p in cell.split("<br>") if p.strip()]


def main(argv):
    ap = argparse.ArgumentParser(description="校验月度日报结构")
    ap.add_argument("--file", required=True)
    ap.add_argument("--strict", action="store_true", help="把 warn 也视为失败")
    args = ap.parse_args(argv)

    if not os.path.exists(args.file):
        sys.stderr.write("文件不存在: %s\n" % args.file)
        return 2
    lines = open(args.file, encoding="utf-8").read().splitlines()
    total = len(lines)
    r = Result()

    if not lines:
        r.add("error", "structure", 0, "文件为空")
        json.dump({"file": args.file, "status": "failed", "issues": r.items}, sys.stdout,
                  ensure_ascii=False, indent=1); sys.stdout.write("\n"); return 1

    # ---------- 标题与层级 ----------
    if not MONTH_TITLE_RE.match(lines[0]):
        r.add("error", "month_title", 1, "首行应为 `# YYYY年MM月 日报`")

    seen_week = seen_month_report = False
    week_no_seq = []
    day_in_week = []
    cur_week = None

    for i, line in enumerate(lines, 1):
        if line.startswith("#### "):
            r.add("error", "heading_level", i, "不支持四级标题")
        elif line.startswith("### "):
            m = DAY_HEAD_RE.match(line)
            wm = WEEK_REPORT_RE.match(line)
            if not m and not wm:
                r.add("error", "heading_format", i, "### 标题不符合日期或周报格式: %s" % line)
            if m and cur_week is not None:
                y, mo, d, wd = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
                try:
                    dt = datetime.date(y, mo, d)
                except ValueError:
                    r.add("error", "day_invalid", i, "非法日期: %s" % m.group(0)); continue
                if WEEKDAY_NAMES[dt.weekday()] != wd:
                    r.add("error", "weekday", i, "星期与日期不符: %s 实际为 %s"
                          % (dt.strftime("%Y%m%d"), WEEKDAY_NAMES[dt.weekday()]))
                day_in_week.append((i, dt))
        elif line.startswith("## "):
            if CROSS_HEAD_RE.match(line):
                pass
            elif WEEK_HEAD_RE.match(line):
                seen_week = True
                if cur_week is not None:
                    check_day_order(r, cur_week, day_in_week)
                cur_week = i
                day_in_week = []
                week_no_seq.append(int(WEEK_HEAD_RE.match(line).group(2)))
            elif MONTH_REPORT_RE.match(line):
                if cur_week is not None:
                    check_day_order(r, cur_week, day_in_week)
                cur_week = None
                day_in_week = []
                seen_month_report = True
            else:
                r.add("error", "heading_format", i, "## 标题无法识别: %s" % line)

    if cur_week is not None:
        check_day_order(r, cur_week, day_in_week)

    if not seen_week:
        r.add("error", "structure", 0, "没有找到任何周块")
    if not seen_month_report:
        r.add("warn", "structure", 0, "没有月报（整月仅无记录时可接受）")
    if week_no_seq != sorted(set(week_no_seq)):
        r.add("error", "week_order", 0, "周序号未按升序或存在重复: %s" % week_no_seq)

    # ---------- 空行 ----------
    for i, line in enumerate(lines):
        if line.startswith("#") and i > 0 and lines[i - 1].strip() != "":
            r.add("error", "blank_line", i + 1, "标题前缺少空行")
        if i > 0 and line.strip() == "" and lines[i - 1].strip() == "":
            r.add("error", "blank_line", i + 1, "存在连续空行")

    # ---------- 日报条目字数 ----------
    in_day = False
    group = None
    for i, line in enumerate(lines, 1):
        if line.startswith("### "):
            in_day = bool(DAY_HEAD_RE.match(line))
            group = None
            continue
        if line.startswith("## ") or line.startswith("# "):
            in_day = False
            group = None
            continue
        if not in_day:
            continue
        if line.startswith("**【") and line.endswith("】**"):
            group = line[3:-3].strip()
            continue
        if group and group != "无记录" and POINT_RE.match(line):
            n = char_count(line)
            if not (20 <= n <= 120):
                r.add("warn", "day_point_length", i,
                      "条目字数 %d 超出 20～120: %s" % (n, line[:20]))

    # ---------- 表格 ----------
    table_ctx = None  # 'week' | 'month'
    for i, line in enumerate(lines, 1):
        if WEEK_REPORT_RE.match(line):
            table_ctx = "week"
            continue
        if MONTH_REPORT_RE.match(line):
            table_ctx = "month"
            continue
        if line.startswith("## ") or (line.startswith("### ") and not WEEK_REPORT_RE.match(line)):
            table_ctx = None
            continue
        if not line.startswith("|"):
            continue
        if not line.rstrip().endswith("|"):
            r.add("error", "table_format", i, "表格行未以 `|` 结尾")
        if set(line.replace("|", "").strip()) <= set("- "):
            continue  # 分隔行

        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if table_ctx in ("week", "month") and len(cells) >= 2:
            key, content = cells[0], " | ".join(cells[1:])
            if key == "项目":
                continue
            if not (key.startswith("**") and key.endswith("**")):
                r.add("error", "table_key", i, "首列应为 `**分组键**`: %s" % key)
            if "无记录" in key:
                r.add("error", "no_record_in_table", i, "`【无记录】` 不应进入周报/月报")
            pts = points_of(content)
            if not pts:
                r.add("error", "table_points", i, "概述为空")
            lo, hi = (20, 100)
            for p in pts:
                if not POINT_RE.match(p):
                    r.add("error", "table_point_format", i, "分点未以 `N.` 开头: %s" % p[:20])
                n = char_count(p)
                if not (lo <= n <= hi):
                    r.add("warn", "table_point_length", i,
                          "分点字数 %d 超出 %d～%d: %s" % (n, lo, hi, p[:20]))

    # ---------- 判定 ----------
    failed = r.has_error() or (args.strict and any(i["level"] == "warn" for i in r.items))
    out = {"file": args.file, "lines": total,
           "status": "failed" if failed else "passed",
           "errors": sum(1 for i in r.items if i["level"] == "error"),
           "warnings": sum(1 for i in r.items if i["level"] == "warn"),
           "issues": r.items}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")
    return 1 if failed else 0


def check_day_order(r, week_line, days):
    """周内日期必须升序且不重复。"""
    prev = None
    for line_no, dt in days:
        if prev is not None and dt <= prev:
            r.add("error", "day_order", line_no,
                  "周内日期未升序或重复: %s 出现在 %s 之后"
                  % (dt.isoformat(), prev.isoformat()))
        prev = dt


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        sys.exit(0)

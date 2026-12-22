#!/usr/bin/env python3
"""日报读写脚本：按区间读取、加锁原子写入，避免模型整份读取月度文件。

子命令：
    read   --file F --date D --scope {day,week,week-report,month-weeklies,month-report}
    apply  --plan -          从 stdin 或文件读取 plan JSON，在锁内合并并原子写入
    sync-cross --file NEW --from OLD --date D
           只读取 OLD 中该跨月周属于 NEW 月份的日期段落，写入/替换 NEW 的跨月同步区

行号与区间仅用于内部定位；stdout 统一输出 JSON。
退出码：0 成功；2 参数或输入错误。
"""

import argparse
import datetime
import json
import os
import re
import sys
import time

WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
WEEK_HEAD_RE = re.compile(r"^(\d{1,2})月第(\d{1,2})周$")
CROSS_HEAD_RE = re.compile(r"^跨月周（(\d{2})\.(\d{2}) - (\d{2})\.(\d{2})，归入 (\d{4})年(\d{2})月）$")
MONTH_TITLE_RE = re.compile(r"^# (\d{4})年(\d{2})月 日报$")
MONTH_REPORT_RE = re.compile(r"^(\d{4})年(\d{2})月 月报$")
DAY_HEAD_RE = re.compile(r"^(\d{4})(\d{2})(\d{2}) (周[一二三四五六日])$")
WEEK_REPORT_RE = re.compile(r"^(\d{1,2})月第(\d{1,2})周（(\d{2})\.(\d{2}) - (\d{2})\.(\d{2})）周报$")
ITEM_RE = re.compile(r"^\d+\.\s*(.*)$")

PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~，。、；：！？（）【】《》“”‘’·…—～　")


# ---------- 日期与文件 ----------

def parse_date(raw):
    try:
        return datetime.datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        sys.stderr.write("日期无法解析: %s\n" % raw)
        raise SystemExit(2)


def week_monday(d):
    return d - datetime.timedelta(days=d.weekday())


def week_of_month(d):
    """归属月份内的周序号：月 1 日所在周为第 1 周。"""
    return (d.day - 1 + d.replace(day=1).weekday()) // 7 + 1


def file_ym(path):
    m = re.search(r"(\d{4})年(\d{2})月\.md$", os.path.basename(path))
    if not m:
        sys.stderr.write("文件名需为 YYYY年MM月.md: %s\n" % path)
        raise SystemExit(2)
    return int(m.group(1)), int(m.group(2))


# ---------- 文档结构 ----------

def scan_heads(lines):
    out = []
    for i, line in enumerate(lines):
        if line.startswith("### "):
            out.append((i, 3, line[4:].strip()))
        elif line.startswith("## "):
            out.append((i, 2, line[3:].strip()))
        elif line.startswith("# "):
            out.append((i, 1, line[2:].strip()))
    return out


def block_end(heads, idx, level, total):
    for i, lv, _ in heads:
        if i > idx and lv <= level:
            return i - 1
    return total - 1


def trim_end(lines, start, end):
    while end > start and lines[end].strip() in ("", "---"):
        end -= 1
    return end


def find_week(heads, lines, week_no, file_month_no):
    """按归属月份周序号找周块。返回 (idx, end) 或 None。"""
    for i, lv, t in heads:
        if lv != 2:
            continue
        m = WEEK_HEAD_RE.match(t)
        if m and int(m.group(1)) == file_month_no and int(m.group(2)) == week_no:
            return i, trim_end(lines, i, block_end(heads, i, 2, len(lines)))
    return None


def find_day(heads, lines, target, within=None):
    lo, hi = (within if within else (0, len(lines) - 1))
    for i, lv, t in heads:
        if lv != 3 or not (lo < i <= hi):
            continue
        m = DAY_HEAD_RE.match(t)
        if not m:
            continue
        d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if d == target:
            return i, trim_end(lines, i, block_end(heads, i, 3, len(lines)))
    return None


def find_week_report(heads, lines, week_start, week_end):
    for i, lv, t in heads:
        if lv == 3 and week_start < i <= week_end and WEEK_REPORT_RE.match(t):
            return i, trim_end(lines, i, block_end(heads, i, 3, len(lines)))
    return None


def find_month_report(heads, lines):
    for i, lv, t in heads:
        if lv == 2 and MONTH_REPORT_RE.match(t):
            return i, trim_end(lines, i, len(lines) - 1)
    return None


def find_cross(heads, lines):
    for i, lv, t in heads:
        if lv == 2 and CROSS_HEAD_RE.match(t):
            return i, trim_end(lines, i, block_end(heads, i, 2, len(lines)))
    return None


def parse_day_groups(block):
    groups = []
    cur = None
    for line in block[1:]:
        s = line.strip()
        if not s:
            continue
        if s.startswith("**【") and s.endswith("】**"):
            cur = {"key": s[3:-3], "items": []}
            groups.append(cur)
        elif cur is not None:
            m = ITEM_RE.match(s)
            if m:
                cur["items"].append(m.group(1).strip())
    return [g for g in groups if g["items"]]


def render_day(target, groups):
    out = ["### %s %s" % (target.strftime("%Y%m%d"), WEEKDAY_NAMES[target.weekday()])]
    for g in groups:
        out.append("")
        out.append("**【%s】**" % g["key"])
        out.append("")
        for n, item in enumerate(g["items"], 1):
            out.append("%d. %s" % (n, item))
    return out


def render_week_report(monday, week_no, rows):
    sunday = monday + datetime.timedelta(days=6)
    out = ["### %d月第%d周（%02d.%02d - %02d.%02d）周报" % (
        monday.month, week_no, monday.month, monday.day, sunday.month, sunday.day),
        "", "| 项目 | 本周概述 |", "|------|---------|"]
    out.extend(rows)
    return out


def render_month_report(year, month, rows):
    out = ["## %04d年%02d月 月报" % (year, month), "", "| 项目 | 本月概述 |", "|------|---------|"]
    out.extend(rows)
    return out


# ---------- 去重 ----------

def norm_text(text, key=None):
    t = re.sub(r"^\s*\d+[.、]\s*", "", text).strip()
    if key and t.startswith(key):
        rest = t[len(key):]
        if rest[:1] in ("：", ":", "、", "-", "—", " ", "\t"):
            t = rest
    return "".join(ch for ch in t if not ch.isspace() and ch not in PUNCT)


# ---------- 编辑操作 ----------

def replace_block(lines, start, end, new_block):
    return lines[:start] + new_block + lines[end + 1:]


def insert_lines(lines, idx, new_block):
    return lines[:idx] + new_block + lines[idx:]


def insert_block(lines, pos, block):
    """在 pos 处插入块，自动保证与前后内容之间恰好一个空行。"""
    seg = []
    if pos > 0 and lines[pos - 1].strip() != "":
        seg.append("")
    seg.extend(block)
    if pos < len(lines) and lines[pos].strip() != "":
        seg.append("")
    return lines[:pos] + seg + lines[pos:]


def set_day(lines, target, plan_groups):
    """合并日报条目。返回 (lines, result)。"""
    heads = scan_heads(lines)
    result = {"added": [], "skipped": [], "day_created": False}
    hit = find_day(heads, lines, target)
    existing = parse_day_groups(lines[hit[0]:hit[1] + 1]) if hit else []

    by_key = {g["key"]: g for g in existing}
    seen = set()
    for g in existing:
        for it in g["items"]:
            seen.add(norm_text(it, g["key"]))

    for ng in plan_groups:
        key = (ng.get("key") or "").strip()
        items = ng.get("items") or []
        if not key or not items:
            continue
        g = by_key.get(key)
        for raw in items:
            text = re.sub(r"^\s*\d+[.、]\s*", "", str(raw)).strip()
            key_norm = norm_text(text, key)
            if not key_norm or key_norm in seen:
                result["skipped"].append({"group": key, "text": text})
                continue
            seen.add(key_norm)
            if g is None:
                g = {"key": key, "items": []}
                existing.append(g)
                by_key[key] = g
            g["items"].append(text)
            result["added"].append({"group": key, "text": text})

    if not result["added"] and hit is None:
        return lines, result

    # 有真实条目后移除【无记录】分组
    if any(g["key"] != "无记录" for g in existing):
        existing = [g for g in existing if g["key"] != "无记录"]

    if not existing:
        return lines, result

    block = render_day(target, existing)
    if hit:
        return replace_block(lines, hit[0], hit[1], block), result

    result["day_created"] = True
    week_no = week_of_month(target)
    monday = week_monday(target)
    week = find_week(heads, lines, week_no, monday.month)
    if week:
        # 插入到该周内日期升序位置，否则追加到最后一天之后
        later, last = None, None
        for i, lv, t in heads:
            if lv != 3 or not (week[0] < i <= week[1]):
                continue
            m = DAY_HEAD_RE.match(t)
            if not m:
                continue
            d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            e = trim_end(lines, i, block_end(heads, i, 3, len(lines)))
            if d > target and (later is None or i < later):
                later = i
            if d < target and (last is None or e > last):
                last = e
        if later is not None:
            return insert_block(lines, later, block), result
        pos = (last + 1) if last is not None else week[0] + 1
        return insert_block(lines, pos, block), result

    # 新建周块
    new_block = ["## %d月第%d周" % (monday.month, week_no), ""] + block + ["", "---"]
    later = None
    for i, lv, t in heads:
        if lv == 2:
            m = WEEK_HEAD_RE.match(t)
            if m and int(m.group(1)) == monday.month and int(m.group(2)) > week_no:
                later = i
                break
    if later is None:
        mr = find_month_report(heads, lines)
        later = mr[0] if mr else None
    if later is not None:
        return insert_block(lines, later, new_block), result
    return insert_block(lines, len(lines), new_block), result


def set_week_report(lines, target, rows):
    """替换或插入目标周的周报表格。返回 (lines, updated)。"""
    if not rows:
        return lines, False
    heads = scan_heads(lines)
    monday = week_monday(target)
    week_no = week_of_month(monday)
    week = find_week(heads, lines, week_no, monday.month)
    if not week:
        return lines, False
    block = render_week_report(monday, week_no, rows)
    hit = find_week_report(heads, lines, week[0], week[1])
    if hit:
        return replace_block(lines, hit[0], hit[1], block), True
    pos = week[1] + 1
    return insert_block(lines, pos, block), True


def set_month_report(lines, year, month, rows):
    if not rows:
        return lines, False
    heads = scan_heads(lines)
    block = render_month_report(year, month, rows)
    hit = find_month_report(heads, lines)
    if hit:
        return lines[:hit[0]] + block, True
    while lines and lines[-1] == "":
        lines = lines[:-1]
    if lines and lines[-1].strip() != "":
        lines = lines + [""]
    return lines + block, True


# ---------- 锁与原子写入 ----------

def acquire_lock(dirpath):
    lock = os.path.join(dirpath, ".lock")
    os.makedirs(dirpath, exist_ok=True)
    for _ in range(20):
        try:
            os.mkdir(lock)
            return lock
        except FileExistsError:
            try:
                age = time.time() - os.stat(lock).st_mtime
                if age > 60:
                    os.rmdir(lock)
                    continue
            except OSError:
                continue
            time.sleep(0.5)
    sys.stderr.write("获取锁失败: %s\n" % lock)
    raise SystemExit(2)


def release_lock(lock):
    try:
        os.rmdir(lock)
    except OSError:
        pass


def atomic_write(path, lines):
    text = "\n".join(lines).rstrip("\n") + "\n"
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def read_lines(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read().splitlines()


def month_file_skeleton(path):
    year, month = file_ym(path)
    return ["# %04d年%02d月 日报" % (year, month), ""]


# ---------- read ----------

def cmd_read(args):
    target = parse_date(args.date)
    lines = read_lines(args.file)
    out = {"file": args.file, "date": target.isoformat(),
           "weekday": WEEKDAY_NAMES[target.weekday()], "found": False}
    if lines is None:
        out["reason"] = "file_not_found"
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0

    heads = scan_heads(lines)
    monday = week_monday(target)
    week_no = week_of_month(monday)
    week = find_week(heads, lines, week_no, monday.month)
    out["week_no"] = week_no
    out["week_monday"] = monday.isoformat()

    if args.scope == "day":
        hit = find_day(heads, lines, target, within=week)
        if hit:
            out["found"] = True
            out["text"] = "\n".join(lines[hit[0]:hit[1] + 1])
        else:
            out["text"] = ""
    elif args.scope == "week-report":
        hit = find_week_report(heads, lines, week[0], week[1]) if week else None
        out["found"] = hit is not None
        out["text"] = "\n".join(lines[hit[0]:hit[1] + 1]) if hit else ""
    elif args.scope == "week":
        if week:
            parts = []
            for i, lv, t in heads:
                if lv == 3 and week[0] < i <= week[1] and DAY_HEAD_RE.match(t):
                    e = trim_end(lines, i, block_end(heads, i, 3, len(lines)))
                    parts.append("\n".join(lines[i:e + 1]))
            out["found"] = bool(parts)
            out["text"] = "\n\n".join(parts)
        else:
            out["text"] = ""
    elif args.scope == "month-weeklies":
        parts = []
        for i, lv, t in heads:
            if lv == 3 and WEEK_REPORT_RE.match(t):
                e = trim_end(lines, i, block_end(heads, i, 3, len(lines)))
                parts.append("\n".join(lines[i:e + 1]))
        out["found"] = bool(parts)
        out["text"] = "\n\n".join(parts)
    elif args.scope == "month-report":
        hit = find_month_report(heads, lines)
        out["found"] = hit is not None
        out["text"] = "\n".join(lines[hit[0]:hit[1] + 1]) if hit else ""
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


# ---------- apply ----------

def cmd_apply(args):
    raw = sys.stdin.read() if args.plan == "-" else open(args.plan, encoding="utf-8").read()
    try:
        plan = json.loads(raw)
        path = plan["file"]
        target = parse_date(plan["date"])
    except Exception as exc:
        sys.stderr.write("plan 无法解析: %s\n" % exc)
        return 2

    lock = acquire_lock(os.path.dirname(path) or ".")
    try:
        lines = read_lines(path)
        created = lines is None
        if created:
            lines = month_file_skeleton(path)
        year, month = file_ym(path)

        lines, day_res = set_day(lines, target, plan.get("groups") or [])
        lines, week_updated = set_week_report(lines, target, plan.get("week_report") or [])
        lines, month_updated = set_month_report(lines, year, month, plan.get("month_report") or [])

        before = read_lines(path) if not created else None
        changed = created or before != lines
        if changed:
            atomic_write(path, lines)
        out = {"file": path, "date": target.isoformat(), "changed": changed,
               "file_created": created, "added": day_res["added"],
               "skipped": day_res["skipped"], "day_created": day_res["day_created"],
               "week_report_updated": week_updated, "month_report_updated": month_updated,
               "lines": len(lines)}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    finally:
        release_lock(lock)


# ---------- sync-cross ----------

def cmd_sync_cross(args):
    target = parse_date(args.date)
    new_path, old_path = args.file, args.source
    new_year, new_month = file_ym(new_path)
    monday = week_monday(target)
    sunday = monday + datetime.timedelta(days=6)

    old_lines = read_lines(old_path)
    day_texts = []
    if old_lines is not None:
        old_heads = scan_heads(old_lines)
        week_no = week_of_month(monday)
        week = find_week(old_heads, old_lines, week_no, monday.month)
        if week:
            for i, lv, t in old_heads:
                if lv != 3 or not (week[0] < i <= week[1]):
                    continue
                m = DAY_HEAD_RE.match(t)
                if not m:
                    continue
                d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                if d.year == new_year and d.month == new_month:
                    e = trim_end(old_lines, i, block_end(old_heads, i, 3, len(old_lines)))
                    day_texts.append("\n".join(old_lines[i:e + 1]))

    cross_head = "## 跨月周（%02d.%02d - %02d.%02d，归入 %04d年%02d月）" % (
        monday.month, monday.day, sunday.month, sunday.day, monday.year, monday.month)

    lock = acquire_lock(os.path.dirname(new_path) or ".")
    try:
        lines = read_lines(new_path)
        created = lines is None
        if created:
            lines = month_file_skeleton(new_path)
        heads = scan_heads(lines)
        existing = find_cross(heads, lines)
        if day_texts:
            body = [cross_head, ""] + "\n\n".join(day_texts).split("\n")
            if existing:
                # 已有跨月区：只替换标题到最后一个日期段落，保留原有分隔线
                lines = replace_block(lines, existing[0], existing[1], body)
            else:
                # 插到月标题之后、首个 ## 标题之前；带独立的 --- 分隔线
                pos = next((i for i, lv, _ in heads if lv == 2), len(lines))
                while pos > 0 and lines[pos - 1].strip() == "":
                    pos -= 1
                lines = insert_block(lines, pos, body + ["", "---"])
        elif existing and not day_texts:
            # 归属文件已无该周内容：移除同步区
            end = existing[1]
            while end + 1 < len(lines) and lines[end + 1].strip() in ("", "---"):
                end += 1
            lines = lines[:existing[0]] + lines[end + 1:]

        if created or read_lines(new_path) != lines:
            atomic_write(new_path, lines)
        out = {"file": new_path, "from": old_path, "date": target.isoformat(),
               "cross_head": cross_head, "days": len(day_texts),
               "file_created": created, "changed": True}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    finally:
        release_lock(lock)


def main(argv):
    ap = argparse.ArgumentParser(description="日报读写脚本")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("read")
    r.add_argument("--file", required=True)
    r.add_argument("--date", required=True)
    r.add_argument("--scope", required=True,
                   choices=["day", "week", "week-report", "month-weeklies", "month-report"])
    r.set_defaults(func=cmd_read)

    a = sub.add_parser("apply")
    a.add_argument("--plan", required=True, help="plan JSON 文件路径，- 表示 stdin")
    a.set_defaults(func=cmd_apply)

    s = sub.add_parser("sync-cross")
    s.add_argument("--file", required=True, help="新月份文件")
    s.add_argument("--from", dest="source", required=True, help="归属月份文件（上个月）")
    s.add_argument("--date", required=True, help="跨月周内任意日期")
    s.set_defaults(func=cmd_sync_cross)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        sys.exit(0)

#!/usr/bin/env python3
"""扫描本机 Claude Code 会话记录，输出指定日期的用户请求（增量索引版）。

用法：
    python3 -I scan_sessions.py --date 2026-12-07
输出：JSON 到 stdout（含 items 与统计），错误写 stderr，退出码 2 表示参数错误。

索引：默认 ~/Desktop/日报/.cache/session-index.json，按文件记录「已解析到的字节位置」
与「各本地日期对应的字节区间」。同一日期重复查询只读这些区间，不再全文解析；
文件只追加时只解析新增字节。索引缺失或损坏时自动全量重建。
"""

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys

INDEX_VERSION = 2
PREFIX_BYTES = 65536
TAIL_BYTES = 512
SKIP_PREFIXES = ("<", "Base directory for this skill")


def parse_args(argv):
    ap = argparse.ArgumentParser(description="扫描会话记录，抽取指定日期的用户请求")
    ap.add_argument("--date", required=True, help="YYYY-MM-DD（也接受 today / yesterday）")
    ap.add_argument("--projects", default=os.path.expanduser("~/.claude/projects"),
                    help="会话记录根目录")
    ap.add_argument("--index", default=os.path.expanduser("~/Desktop/日报/.cache/session-index.json"),
                    help="索引文件路径")
    ap.add_argument("--max-text", type=int, default=300, help="单条请求文本截断长度，0 表示不截断")
    ap.add_argument("--min-chars", type=int, default=0,
                    help="过滤掉少于该字符数的请求（噪声过滤），0 表示不过滤；建议 4")
    ap.add_argument("--groups-only", action="store_true",
                    help="只输出 groups（不输出扁平 items），避免每条请求重复出现两次，减少进入上下文的 token")
    ap.add_argument("--prune-days", type=int, default=120, help="索引中超过该天数未更新的记录清理掉")
    ap.add_argument("--no-index", action="store_true", help="不读不写索引，全量扫描")
    ap.add_argument("--rebuild", action="store_true", help="丢弃已有索引后重建")
    return ap.parse_args(argv)


def resolve_date(raw):
    today = datetime.date.today()
    if raw == "today":
        return today
    if raw == "yesterday":
        return today - datetime.timedelta(days=1)
    try:
        return datetime.datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        sys.stderr.write("日期无法解析: %s\n" % raw)
        raise SystemExit(2)


def local_parts(ts):
    try:
        dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None, None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    local = dt.astimezone()
    return local.strftime("%Y-%m-%d"), local.strftime("%H:%M")


def message_text(rec):
    msg = rec.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        text = " ".join(x.get("text", "") for x in content
                        if isinstance(x, dict) and x.get("type") == "text")
    else:
        text = ""
    return text.strip()


def is_request(rec):
    if rec.get("type") != "user":
        return False
    text = message_text(rec)
    if not text:
        return False
    for pre in SKIP_PREFIXES:
        if text.startswith(pre):
            return False
    return True


def scan_bytes(path, start):
    """从 start 起解析完整行，返回 ({date: [(s,e)]}, scanned_upto)。"""
    dates = {}
    pos = start
    with open(path, "rb") as fh:
        fh.seek(start)
        while True:
            line = fh.readline()
            if not line:
                break
            if not line.endswith(b"\n"):
                break  # 末尾半行，下次再解析
            line_start = pos
            pos += len(line)
            try:
                rec = json.loads(line.decode("utf-8", "replace"))
            except Exception:
                continue
            if not isinstance(rec, dict) or not is_request(rec):
                continue
            day, _ = local_parts(rec.get("timestamp") or "")
            if not day:
                continue
            dates.setdefault(day, []).append([line_start, pos])
    return dates, pos


def read_ranges(path, ranges, target, max_text, min_chars=0):
    items = []
    with open(path, "rb") as fh:
        for start, end in ranges:
            fh.seek(start)
            data = fh.read(end - start)
            for raw in data.splitlines():
                try:
                    rec = json.loads(raw.decode("utf-8", "replace"))
                except Exception:
                    continue
                if not isinstance(rec, dict) or not is_request(rec):
                    continue
                day, hhmm = local_parts(rec.get("timestamp") or "")
                if day != target:
                    continue
                text = message_text(rec)
                if min_chars and len(text) < min_chars:
                    continue
                if max_text and len(text) > max_text:
                    text = text[:max_text]
                items.append({
                    "time": hhmm,
                    "cwd": rec.get("cwd") or "",
                    "session": rec.get("sessionId") or "",
                    "file": path,
                    "text": text,
                })
    return items


def load_index(path, rebuild):
    if rebuild or not os.path.exists(path):
        return {"version": INDEX_VERSION, "files": {}}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if data.get("version") != INDEX_VERSION or not isinstance(data.get("files"), dict):
            raise ValueError("version mismatch")
        return data
    except Exception:
        sys.stderr.write("索引不可读，改为全量重建\n")
        return {"version": INDEX_VERSION, "files": {}}


def save_index(path, index, prune_days):
    cutoff = datetime.datetime.now().timestamp() - prune_days * 86400
    files = {}
    for p, ent in index["files"].items():
        if not os.path.exists(p):
            continue
        if ent.get("mtime", 0) < cutoff:
            continue
        files[p] = ent
    index["files"] = files
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(index, fh, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as exc:  # 索引只是缓存，写不了不影响结果
        sys.stderr.write("索引写入失败: %s\n" % exc)


def prefix_hash(path):
    """文件前 PREFIX_BYTES 字节的指纹，用于区分「追加」和「截断/改写」。"""
    try:
        with open(path, "rb") as fh:
            return hashlib.sha1(fh.read(PREFIX_BYTES)).hexdigest()
    except OSError:
        return None


def tail_hash(path, upto):
    """已解析区段末尾 TAIL_BYTES 字节的指纹。

    仅校验前缀无法识别「前缀之外被原地重写」的情况；再校验已解析区段的尾部，
    可避免把改写误判为追加，导致字节区间错位。
    """
    try:
        start = max(0, upto - TAIL_BYTES)
        with open(path, "rb") as fh:
            fh.seek(start)
            return hashlib.sha1(fh.read(max(0, upto - start))).hexdigest()
    except OSError:
        return None


_REPO_CACHE = {}


def repo_root(cwd):
    """返回 cwd 所在 git 仓库根目录；不是仓库或解析失败时返回空串。结果按 cwd 缓存。"""
    if not cwd:
        return ""
    if cwd in _REPO_CACHE:
        return _REPO_CACHE[cwd]
    root = ""
    try:
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, timeout=3)
        if r.returncode == 0:
            root = r.stdout.strip()
    except Exception:
        root = ""
    _REPO_CACHE[cwd] = root
    return root


def build_groups(items):
    """按 git 仓库根聚合；无法解析的按工作目录名聚合。

    分组键优先取仓库名，避免同一仓库的不同子目录被拆成多组。
    """
    buckets = {}
    for it in items:
        root = repo_root(it["cwd"])
        if root:
            key, kind = os.path.basename(root), "repo"
        else:
            key, kind = (os.path.basename(it["cwd"].rstrip("/")) or it["cwd"]), "dir"
        slot = (key, kind, root)
        g = buckets.get(slot)
        if g is None:
            g = {"key": key, "kind": kind, "repo": root, "cwd": it["cwd"],
                 "count": 0, "first_time": it["time"], "last_time": it["time"],
                 "items": []}
            buckets[slot] = g
        g["count"] += 1
        if it["time"] < g["first_time"]:
            g["first_time"] = it["time"]
        if it["time"] > g["last_time"]:
            g["last_time"] = it["time"]
        g["items"].append(it)
    return sorted(buckets.values(), key=lambda g: (-g["count"], g["key"]))


def discover(projects, since_ts):
    found = []
    if not os.path.isdir(projects):
        return found
    for proj in sorted(os.listdir(projects)):
        pdir = os.path.join(projects, proj)
        if not os.path.isdir(pdir):
            continue
        for name in sorted(os.listdir(pdir)):
            if not name.endswith(".jsonl"):
                continue
            path = os.path.join(pdir, name)
            try:
                st = os.stat(path)
            except OSError:
                continue
            if st.st_mtime < since_ts:
                continue  # 严格 mtime 预筛：不打开明显不可能含目标日期的文件
            found.append((path, st))
    return found


def main(argv):
    args = parse_args(argv)
    target = resolve_date(args.date).isoformat()
    day_start = datetime.datetime.strptime(target, "%Y-%m-%d").timestamp()

    index = {"version": INDEX_VERSION, "files": {}} if args.no_index \
        else load_index(args.index, args.rebuild)

    stats = {"files_total": 0, "files_opened": 0, "files_skipped_fresh": 0,
             "scanned_bytes": 0, "index_hit": not args.no_index}
    items = []

    for path, st in discover(args.projects, day_start):
        stats["files_total"] += 1
        ent = index["files"].get(path)
        unknown = ent is None

        if ent is not None:
            unchanged = (st.st_size == ent.get("size") and st.st_mtime == ent.get("mtime"))
            if unchanged and target not in ent.get("dates", {}):
                stats["files_skipped_fresh"] += 1
                continue
            if unchanged:
                ranges = ent["dates"][target]
                stats["files_opened"] += 1
                items.extend(read_ranges(path, ranges, target, args.max_text, args.min_chars))
                continue
            prefix_ok = prefix_hash(path) == ent.get("prefix")
            tail_ok = tail_hash(path, ent.get("scanned_upto", 0)) == ent.get("tail")
            if st.st_size > ent.get("size", 0) and prefix_ok and tail_ok:
                start = ent["scanned_upto"]           # 追加：只解析新增字节
                dates = {k: list(v) for k, v in ent.get("dates", {}).items()}
            else:
                start = 0                             # 截断、改写或旧索引：全量重扫
                dates = {}
        else:
            start = 0
            dates = {}

        try:
            new_dates, upto = scan_bytes(path, start)
        except OSError as exc:  # 文件在扫描期间被删除或不可读，跳过即可
            sys.stderr.write("跳过无法读取的会话文件: %s (%s)\n" % (path, exc))
            continue
        stats["files_opened"] += 1
        stats["scanned_bytes"] += max(0, upto - start)
        for day, spans in new_dates.items():
            bucket = dates.setdefault(day, [])
            for span in spans:
                if span not in bucket:
                    bucket.append(span)

        index["files"][path] = {
            "size": st.st_size,
            "mtime": st.st_mtime,
            "scanned_upto": upto,
            "prefix": prefix_hash(path),
            "tail": tail_hash(path, upto),
            "dates": dates,
        }
        if target in dates:
            items.extend(read_ranges(path, dates[target], target, args.max_text, args.min_chars))

    items.sort(key=lambda i: (i["time"], i["file"], i["cwd"]))
    groups = build_groups(items)
    for it in items:
        it.pop("file", None)

    if not args.no_index:
        save_index(args.index, index, args.prune_days)

    stats["items_total"] = len(items)
    out = {"date": target, "stats": stats, "groups": groups}
    if not args.groups_only:
        out["items"] = items
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        sys.exit(0)

#!/usr/bin/env python3
"""Build a work-map page from a JSON data file.

    python3 build.py data.json out.html

Validates the data, lints the words for the chosen language level, and writes one
self-contained HTML file from template.html. Prints `error:` lines (exit 1) for data
that would break the page, and `lint:` lines (exit 0) for words the reader may not know.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATUSES = {"live", "built", "wip", "dropped"}
LEVELS = {"plain", "mixed", "technical"}

# Words a non-engineer stumbles on, with what to say instead. Plain level only.
JARGON = {
    "migration": "database change",
    "schema": "data layout",
    "refactor": "reorganised the code (no change for people)",
    "endpoint": "web address the app calls",
    "api": "connection other software uses",
    "race condition": "two actions at the same moment clashing",
    "race": "two actions at the same moment clashing",
    "transaction": "all-or-nothing save",
    "constraint": "rule the database enforces",
    "foreign key": "link between records",
    "namespace": "separate storage area",
    "token": "one-time confirmation code",
    "regex": "text pattern",
    "deploy": "put live",
    "deployed": "live",
    "merge": "combined",
    "merged": "combined",
    "commit": "saved change",
    "commits": "saved changes",
    "branch": "work-in-progress copy",
    "repo": "codebase",
    "backend": "server side",
    "frontend": "screens",
    "payload": "data sent",
    "null": "empty",
    "enum": "fixed list of values",
    "idempotent": "safe to run twice",
    "cache": "saved copy",
    "query": "data lookup",
    "sql": "database language",
    "orm": "database layer",
    "webhook": "automatic message from another service",
    "sse": "live updates",
    "cron": "schedule",
    "async": "in the background",
    "mock": "stand-in",
    "lint": "automatic style check",
    "tsc": "type check",
    "ci": "automatic checks on every change",
    "pr": "proposed change for review",
    "env": "server setting",
    "config": "settings",
}

SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
PATH = re.compile(r"(?:\b[\w.-]+/)+[\w.-]+|\b[\w-]+\.(?:ts|tsx|js|py|sql|json|yaml|yml|md|sh|go|rs|rb|java|css|html)\b")
CODEY = re.compile(r"`|\b[a-z]+[A-Z]\w*\b|\b[a-z]+_[a-z_]+\b|\w+\(\)|__\w+__")


def texts(value, level):
    """Yield the strings a reader sees at `level` for a text field."""
    if isinstance(value, dict):
        if level == "technical":
            yield from ()
        else:
            v = value.get("plain")
            if isinstance(v, str):
                yield v
    elif isinstance(value, str):
        yield value


def lint_text(where, s, level):
    out = []
    if level == "technical":
        return out
    for m in SHA.finditer(s):
        if re.search(r"[a-f]", m.group()) and re.search(r"\d", m.group()):
            out.append(f"lint: {where}: commit id '{m.group()}' in reader text; put it in the phase 'ref'")
    for m in PATH.finditer(s):
        out.append(f"lint: {where}: file path '{m.group()}'; say what it does instead")
    if level == "plain":
        for m in CODEY.finditer(s):
            out.append(f"lint: {where}: code-like word '{m.group()}'; use everyday words")
        low = s.lower()
        for word, instead in JARGON.items():
            if re.search(rf"(?<![\w-]){re.escape(word)}(?:s|es|d|ed|ing)?(?![\w-])", low):
                out.append(f"lint: {where}: '{word}' -> say '{instead}' (or explain it in brackets)")
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip())
        return 2
    src, dst = Path(argv[1]), Path(argv[2])
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: cannot read {src}: {e}")
        return 1

    errors, lints = [], []
    level = data.get("language", "plain")
    if level not in LEVELS:
        errors.append(f"error: language must be one of {sorted(LEVELS)}, got {level!r}")
        level = "plain"
    for key in ("title", "summary", "lanes", "phases"):
        if not data.get(key):
            errors.append(f"error: missing '{key}'")
    lanes = {l.get("key") for l in data.get("lanes", []) if isinstance(l, dict)}
    ids = [p.get("id") for p in data.get("phases", []) if isinstance(p, dict)]
    if len(ids) != len(set(ids)):
        errors.append("error: phase ids must be unique")
    dates = [str(p.get("date", "")) for p in data.get("phases", []) if isinstance(p, dict)]
    if dates != sorted(dates):
        errors.append("error: phases must be listed oldest first (by date)")
    for i, p in enumerate(data.get("phases", []), 1):
        where = f"phase {i} ({p.get('id', '?')})"
        for key in ("id", "lane", "date", "status", "title", "what"):
            if not p.get(key):
                errors.append(f"error: {where}: missing '{key}'")
        if p.get("lane") and p["lane"] not in lanes:
            errors.append(f"error: {where}: lane '{p['lane']}' is not in lanes")
        if p.get("status") and p["status"] not in STATUSES:
            errors.append(f"error: {where}: status must be one of {sorted(STATUSES)}")
        if p.get("date") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(p["date"])):
            errors.append(f"error: {where}: date must be YYYY-MM-DD")
        for d in p.get("deps", []) or []:
            if d not in ids:
                errors.append(f"error: {where}: deps names unknown phase '{d}'")
        for key in ("title", "what", "proof"):
            for s in texts(p.get(key), level):
                lints += lint_text(f"{where} {key}", s, level)
        for key in ("built", "fixed"):
            for j, item in enumerate(p.get(key) or [], 1):
                for s in texts(item, level):
                    lints += lint_text(f"{where} {key}[{j}]", s, level)
        if not p.get("proof"):
            lints.append(f"lint: {where}: no proof; write what was checked, or 'Not checked.'")
    for key in ("title", "summary"):
        for s in texts(data.get(key), level):
            lints += lint_text(key, s, level)
    for k, items in (data.get("attention") or {}).items():
        for j, item in enumerate(items or [], 1):
            for s in texts(item, level):
                lints += lint_text(f"attention.{k}[{j}]", s, level)

    for line in errors + lints:
        print(line)
    if errors:
        return 1

    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    title = data["title"]["plain"] if isinstance(data["title"], dict) else data["title"]
    title = title.replace("&", "&amp;").replace("<", "&lt;")
    page = (HERE / "template.html").read_text(encoding="utf-8")
    page = page.replace("__TITLE__", title).replace("__DATA__", blob)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    print(f"wrote {dst} ({len(data['phases'])} phases, {len(lints)} lint)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

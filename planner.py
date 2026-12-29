"""Read public Maxroll builds or local snapshots. No credentials or JS execution."""

import json
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

GAME = "https://assets-ng.maxroll.gg/d4-tools/game/data.min.json?97bdaa07"


def fetch(url):
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ParagonOptimizer/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=20) as res:
            return res.read().decode()
    except OSError:
        return subprocess.check_output(
            ["curl", "-fsSL", "--max-time", "30", "--proto", "=https", url]
        ).decode()


def game_data(file=None):
    if file:
        return json.loads(Path(file).read_text(encoding="utf8"))
    cache = Path(".cache/game-97bdaa07.json")
    if not cache.exists():
        text = fetch(GAME)
        if not json.loads(text).get("paragonBoards"):
            raise ValueError("Invalid game data")
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(text, encoding="utf8")
    return json.loads(cache.read_text(encoding="utf8"))


def decode(text):
    if text.lstrip().startswith("{"):
        obj = json.loads(text)
    else:
        match = re.search(
            r'"d4planner-by-id"\s*:\s*\{\s*"profile"\s*:\s*|"plannerProfile"\s*:\s*(?=\{)',
            text,
        )
        if not match:
            raise ValueError(
                "No embedded profile. Use a public Maxroll D4Planner URL or a local JSON export."
            )
        obj = json.JSONDecoder().raw_decode(text[match.end() :].lstrip())[0]
    if "profiles" not in obj:
        obj = obj.get("data", {})
        if isinstance(obj, str):
            obj = json.loads(obj)
    if not obj.get("profiles"):
        raise ValueError("No profiles in source")
    return obj


def source(value):
    u = urllib.parse.urlsplit(value)
    if not u.scheme or len(u.scheme) == 1:
        return decode(Path(value).read_text(encoding="utf8")), None
    if (
        u.scheme != "https"
        or u.hostname not in ("maxroll.gg", "www.maxroll.gg")
        or not re.fullmatch("/d4/(planner|build-guides)/[a-zA-Z0-9_-]+/?", u.path)
    ):
        raise ValueError(
            "Use https://maxroll.gg/d4/planner/... or /d4/build-guides/..."
        )
    text = fetch("https://maxroll.gg" + u.path)
    idx = int(u.fragment) if u.fragment.isdigit() else None
    if "/build-guides/" in u.path:
        links = list(
            dict.fromkeys(
                re.findall(r"maxroll\.gg/d4/planner/([a-zA-Z0-9]+)(?:#(\d+))?", text)
            )
        )
        if len({k for k, _ in links}) > 1:
            raise ValueError("Multiple builds. Use one planner URL: " + str(links))
        if links:
            if idx is None:
                idx = next((int(i) for _, i in links if i), None)
            if '"plannerProfile":{' not in text:
                text = fetch("https://maxroll.gg/d4/planner/" + links[0][0])
    return decode(text), idx


def select(data, index, step):
    if index is None:
        index = data.get("activeProfile", 0)
    if not 0 <= index < len(data["profiles"]):
        raise ValueError("Invalid profile. See --list")
    p = data["profiles"][index]
    steps = p["paragon"]["steps"]
    if not steps or not -1 <= step < len(steps):
        raise ValueError("No such Paragon step. See --list")
    raw = steps[step]["data"]
    boards = raw if isinstance(raw, list) else raw["boards"]
    if not boards:
        raise ValueError("Empty step. Choose a later profile or step.")
    print(f"Profile #{index} {p['name']} / {steps[step].get('name', '')}")
    return p, boards

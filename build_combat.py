"""Regenerate browser scenarios from verified routes. No network needed."""

import json
from dataclasses import replace
from pathlib import Path
from mechanics import Combat, optimize, has_exploit


def build():
    out = {}
    for interval in (4, 5, 6, 8):
        end = interval == 8
        m = Combat(
            cry_interval=interval,
            wrath_uptime=1 if interval == 4 else 0.8,
            crit=1 if interval == 4 else 0.9,
            charge=1 if interval == 4 else 0.5,
            vulnerable_mod=not end,
        )
        out[interval] = []
        for name in ("safe", "balanced", "attack"):
            r = optimize(m, name, endgame=end)
            print(
                interval,
                name,
                round(r["gains"]["Maxroll"], 4),
                round(r["gains"]["InfinityTools"], 4),
                has_exploit(r["rows"]),
                [r["delta"][i] for i in [79, 142, 483]],
            )
            low = optimize(replace(m, vulnerable_factor=1.2), name, endgame=end)
            r["baseOnly"] = {
                "gain": low["gains"]["Maxroll"],
                "exploit": has_exploit(low["rows"]),
            }
            out[interval].append(r)
    return out


if __name__ == "__main__":
    path = Path(__file__).parent / "web/app/presets.json"
    path.write_text(
        json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf8"
    )

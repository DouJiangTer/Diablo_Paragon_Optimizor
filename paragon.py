"""Class-independent optimization of an existing Maxroll Paragon build."""

import argparse
import json
from html import escape
from pathlib import Path

import optimizer as ww
from planner import game_data, select, source

DEFENSE = {79: "resistance", 142: "life", 483: "armor"}
STATS = {9: "Strength", 10: "Intelligence", 11: "Willpower", 12: "Dexterity"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def graph_of(nodes):
    return {
        i: [
            w
            for w in (i - 1, i + 1, i - 21, i + 21)
            if w in nodes and ww.dist(i, w) == 1
        ]
        for i in nodes
    }


def tree(graph, root, selected):
    parent = {root: None}
    depth = {root: 0}
    queue = [root]
    for i in queue:
        for w in graph[i]:
            if w in selected and w not in parent:
                parent[w] = i
                depth[w] = depth[i] + 1
                queue.append(w)
    require(
        set(parent) == selected,
        "Disconnected board or missing socket. Check data version and Paragon step.",
    )
    return parent, depth


class Board:
    def __init__(self, b, game):
        self.id = b["id"]
        self.glyph = b.get("glyph")
        self.level = b.get("glyphLevel", 0)
        require(
            self.glyph in game["paragonGlyphs"] and self.level >= 46,
            "Use boards with socketed level 46+ glyphs (radius 5).",
        )
        n = game["paragonBoards"][self.id]
        require(n["width"] == 21, "Unsupported board width")
        self.nodes = {i: t for i, t in enumerate(n["nodes"]) if t}
        self.graph = graph_of(self.nodes)
        self.socket = n["nodes"].index("Generic_Socket")
        self.y = set(map(int, b["nodes"]))
        self.location = (b["position"]["x"], b["position"]["y"], b["rotation"])
        self.parent, self.depth = tree(self.graph, self.socket, self.y)
        self.main = None
        self.stats = {}
        self.eligible = set()
        self.defense = {}
        for i, t in self.nodes.items():
            v = game["paragonNodes"][t]
            if (
                i in self.y
                and t.startswith("Generic_Magic")
                and ww.dist(i, self.socket) > 5
                and len(v["attributes"]) == 1
            ):
                field = v["attributes"][0]
                if field["id"] in DEFENSE and "param" not in field:
                    val = (
                        game["attributeFormulas"][field["formula"]][0]["formula"]
                        if "formula" in field
                        else field["value"]
                    )
                    self.defense[i] = (field["id"], round(float(val) * 1000000))
                    self.eligible.add(i)
            a = {}
            for field in v["attributes"]:
                q = field["id"]
                if q not in STATS:
                    continue
                value = field.get("value")
                if "formula" in field:
                    value = game["attributeFormulas"][field["formula"]][0]["formula"]
                a[q] = int(float(value))
            self.stats[i] = a
            if t.startswith("Generic_Normal") or t == "Generic_Gate":
                self.eligible.add(i)
            if t.startswith("StartNode"):
                self.main = game["paragonNodes"][n["nodes"][283]]["attributes"][0]["id"]
        aff = [
            game["paragonGlyphAffixes"][k]
            for k in game["paragonGlyphs"][self.glyph]["affixes"]
        ]
        self.scaling = {
            c["from"]["id"]
            for a in aff
            for c in a.get("convertedAttributes", [])
            if c["from"]["id"] in STATS
        }
        self.movable = bool(self.scaling) and not any(
            a.get("affectedRarity") for a in aff
        )
        self.boost = 1
        for a in aff:
            if a.get("affectedRarity") == 1:
                require(
                    a["formula"] == "ParagonGlyphAdditive_Rare_BonusToNodes",
                    "Unknown glyph formula",
                )
                self.boost = 1 + 0.001 * (a["base"] + (self.level - 1) * a["perLevel"])
        self.radius = {i for i in self.nodes if ww.dist(i, self.socket) <= 5}
        # A fixed glyph keeps at least its original activation and scaling stats.
        self.protect = set(self.scaling)
        for a in aff:
            for f in a.get("thresholds", []):
                self.protect.update(q for q, name in STATS.items() if name in f)
        if not self.protect:
            self.protect = set(STATS)

    def coeff(self, i, q):
        return round(
            1e6
            * self.stats[i].get(q, 0)
            * (
                self.boost
                if i in self.radius and self.nodes[i].startswith("Generic_Normal")
                else 1
            )
        )

    def covered(self, selected, q):
        return sum(self.stats[i].get(q, 0) for i in selected & self.radius)


def totals(boards, sets):
    return {
        q: sum(b.coeff(i, q) for b, y in zip(boards, sets) for i in y) for q in STATS
    }


def defense_loss(boards, sets):
    return {
        q: sum(
            cost
            for b, y in zip(boards, sets)
            for i, (attr, cost) in b.defense.items()
            if i not in y and q == attr
        )
        for q in DEFENSE
    }


def verify(boards, sets, locations, trade, defense=0, assignment=None):
    if assignment is None:
        assignment = boards
    require(
        set(assignment) == set(boards) and len(assignment) == len(boards),
        "Invalid glyph assignment",
    )
    require(
        max(defense_loss(boards, sets).values()) <= round(defense * 10000),
        "Defense floor violated",
    )
    require(len(sets) == len(locations) == len(boards), "Board count changed")
    require(sum(map(len, sets)) == sum(len(b.y) for b in boards), "Budget mismatch")
    edges = set()
    for b, y, (x, z, r), g in zip(boards, sets, locations, assignment):
        require(b is g or (b.movable and g.movable), "Unsafe glyph swap")
        tree(b.graph, b.socket, y)
        require((b.y ^ y) <= b.eligible, "Special nodes changed")
        require(
            all(b.covered(y, q) >= g.covered(g.y, q) for q in g.protect),
            "Glyph coverage lost",
        )
        if b.main:
            require((x, z, r) == (0, 0, 0) and 283 in y, "Invalid starting board")
        for gate in y.intersection(ww.gates):
            dx, dz = ww.dirs[(ww.gates.index(gate) + r) % 4]
            edges.add(((x, z), (x + dx, z + dz)))
    require(
        len(edges) == 2 * (len(boards) - 1) and all((v, u) in edges for u, v in edges),
        "Gates do not match. Check the data version.",
    )
    reach = {(0, 0)}
    for _ in boards:
        reach |= {v for u, v in edges if u in reach}
    require(
        len(reach) == len(boards) and reach == {tuple(p[:2]) for p in locations},
        "Overlapping or disconnected boards",
    )
    before = totals(boards, [b.y for b in boards])
    after = totals(boards, sets)
    for q in STATS:
        require(
            after[q] >= before[q] - (0 if q == boards[0].main else trade * 10**6),
            "Stat floor violated",
        )
    return {STATS[q]: (after[q] - before[q]) / 1e6 for q in STATS}


def search(boards, seconds, trade, weight, lock, defense=0):
    from ortools.sat.python import cp_model as cp

    m = cp.CpModel()
    xs = []
    changes = []
    bonus = []
    ports = []
    choices = []
    for b in boards:
        x = {i: m.new_bool_var("") for i in b.nodes}
        xs.append(x)
        depth = {i: m.new_int_var(0, len(x), "") for i in x}
        for i, v in x.items():
            m.add_hint(v, int(i in b.y))
            m.add_hint(depth[i], b.depth.get(i, 0))
            if i not in b.eligible or (b.main and i == 283) or (lock and i in ww.gates):
                m.add(v == int(i in b.y))
            if i in b.y:
                changes.append(1 - v)
            if i == b.socket:
                continue
            # Each chosen node needs a path of strictly decreasing depths to its socket.
            links = []
            for w in b.graph[i]:
                p = m.new_bool_var("")
                links.append(p)
                m.add_hint(p, int(b.parent.get(i) == w))
                m.add(p <= x[w])
                m.add(depth[i] > depth[w]).only_enforce_if(p)
            m.add(sum(links) == v)
        ports.append(sum(x[i] for i in ww.gates if i in x))
        if len(boards) > 1:
            m.add(ports[-1] >= 1)
        options = {}
        for g in boards:
            if g is not b and not (b.movable and g.movable):
                continue
            pick = m.new_bool_var("")
            options[g] = pick
            m.add_hint(pick, int(g is b))
            if g is not b:
                changes.append(pick)
            for q in g.protect:
                delta = sum(x[i] * b.stats[i].get(q, 0) for i in b.radius) - g.covered(
                    g.y, q
                )
                m.add(delta >= 0).only_enforce_if(pick)
                if q in g.scaling:
                    extra = m.new_int_var(0, 1000, "")
                    m.add(extra == delta).only_enforce_if(pick)
                    m.add(extra == 0).only_enforce_if(pick.Not())
                    bonus.append(extra)
        m.add_exactly_one(options.values())
        choices.append(options)
    for g in boards:
        m.add_exactly_one(row[g] for row in choices if g in row)
    m.add(sum(ports) == 2 * (len(boards) - 1))
    m.add(sum(sum(x.values()) for x in xs) == sum(len(b.y) for b in boards))
    for q in DEFENSE:
        m.add(
            sum(
                cost * (1 - x[i])
                for b, x in zip(boards, xs)
                for i, (attr, cost) in b.defense.items()
                if q == attr
            )
            <= round(defense * 10000)
        )
    before = totals(boards, [b.y for b in boards])
    main = boards[0].main
    for q in STATS:
        delta = (
            sum(v * b.coeff(i, q) for x, b in zip(xs, boards) for i, v in x.items())
            - before[q]
        )
        m.add(delta >= (-trade * 10**6 if q != main else 0))
        if q == main:
            gain = delta
    m.maximize(gain + round(weight * 1e6) * sum(bonus) - sum(changes))
    solver = cp.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_workers = 4
    status = solver.solve(m)
    print("CP-SAT", solver.status_name(status))
    if status == cp.UNKNOWN:
        return (
            [b.y for b in boards],
            [b.location for b in boards],
            "timeout_original",
            boards,
        )
    require(status in [cp.FEASIBLE, cp.OPTIMAL], "Model failed: " + m.validate())
    sets = [{i for i, v in x.items() if solver.value(v)} for x in xs]
    if all(
        y.intersection(ww.gates) == b.y.intersection(ww.gates)
        for b, y in zip(boards, sets)
    ):
        locations = [b.location for b in boards]
    else:
        # Use the same geometric embedding as the specialized solver.
        keys = ww.base[: len(boards)]
        geo = ww.embed({k: ww.code(y) for k, y in zip(keys, sets)})
        require(geo, "Cannot embed selected gates. Retry --lock-layout.")
        locations = [geo[k] for k in keys]
    return (
        sets,
        locations,
        solver.status_name(status),
        [next(g for g, pick in opts.items() if solver.value(pick)) for opts in choices],
    )


def main():
    p = argparse.ArgumentParser(
        description="Maxroll D4 Paragon optimizer / 导入公开配装并优化巅峰盘"
    )
    p.add_argument(
        "url", help="Maxroll planner / guide URL or local planner JSON / HTML"
    )
    p.add_argument("--list", action="store_true", help="List profiles and steps")
    p.add_argument("--profile", type=int)
    p.add_argument("--step", type=int, default=-1)
    p.add_argument("--game", help="Local Maxroll game data JSON")
    p.add_argument("--seconds", type=int, default=20)
    p.add_argument(
        "--trade", type=int, default=0, help="Max points lost per secondary stat"
    )
    p.add_argument(
        "--glyph-weight",
        type=float,
        default=1,
        help="Main stat equivalent per scaling glyph point",
    )
    p.add_argument(
        "--defense-pp",
        type=float,
        default=0,
        help="Allowed loss per life, armor and resistance bonus, in percentage points",
    )
    p.add_argument("--lock-layout", action="store_true")
    p.add_argument("--out", type=Path, default=Path("results/run"))
    p.add_argument("--mode", choices=["auto", "general", "whirlwind"], default="auto")
    p.add_argument(
        "--preset", choices=["balanced", "safe", "attack"], default="balanced"
    )
    import mechanics

    mechanics.arguments(p)
    p.add_argument("--charge", type=float)
    args = p.parse_args()
    require(__debug__, "Run without -O")
    require(
        args.seconds >= 0
        and 0 <= args.defense_pp <= 10
        and 0 <= args.trade <= 100
        and 0 <= args.glyph_weight <= 100
        and (args.charge is None or 0 <= args.charge <= 1),
        "Invalid numeric option",
    )
    data, idx = source(args.url)
    if args.list:
        for n, profile in enumerate(data["profiles"]):
            print(
                n,
                profile["name"],
                [
                    s.get("name", i)
                    for i, s in enumerate(profile.get("paragon", {}).get("steps", []))
                ],
            )
        return
    profile, raw = select(
        data, args.profile if args.profile is not None else idx, args.step
    )
    game = game_data(args.game)
    hero = game["classes"][str(profile["class"])]["name"]
    boards = [Board(b, game) for b in raw]
    require(
        1 <= len(boards) <= 5
        and boards[0].main
        and len({b.id for b in boards}) == len(boards),
        "Expected a starting board followed by up to four distinct boards",
    )
    original = [b.y for b in boards]
    loc = [b.location for b in boards]
    verify(boards, original, loc, 0)
    print(
        hero, game["version"], STATS[boards[0].main], sum(map(len, original)), "cells"
    )
    result = dict(hero=hero, version=game["version"], profile=profile["name"])
    exact = (
        hero == "Barbarian"
        and game["version"] == "3.3.0.74415"
        and original == ww.orig
        and [b.id for b in boards] == [f"Paragon_Barb_{j:02}" for j in ww.base]
        and [b.glyph for b in boards]
        == [
            "Rare_025_Strength_Main",
            "Rare_030_Dexterity_Side",
            "Rare_028_Strength_Main",
            "Rare_080_Strength_Main",
            "Rare_Str_Generic",
        ]
        and all(b.level == 150 for b in boards)
    )
    end = ww.load("endgame")
    endgame = (
        hero == "Barbarian"
        and game["version"] == "3.3.0.74415"
        and [b.id for b in boards] == [f"Paragon_Barb_{j:02}" for j in ww.base]
        and original == [set(r["nodes"]) for r in end]
        and [b.glyph for b in boards]
        == [
            "Rare_Str_Generic",
            "Rare_030_Dexterity_Side",
            "Rare_028_Strength_Main",
            "Rare_080_Strength_Main",
            "Rare_016_Dexterity_Side",
        ]
        and all(b.level == 150 for b in boards)
    )
    exact = (
        (exact or endgame)
        and profile.get("arsenal", {}).get("Barbarian_Whirlwind") == "blunt"
        and "Barbarian_Whirlwind" in profile.get("skillBar", [])
    )
    if args.mode == "whirlwind":
        require(
            exact,
            "Specialized model requires the matching Whirlwind Push or Endgame snapshot",
        )
    if (
        exact
        and args.mode != "general"
        and not args.lock_layout
        and not args.defense_pp
        and not args.trade
        and args.glyph_weight == 1
    ):
        sources = mechanics.detect(data, profile)
        combat = mechanics.scenario(args, endgame, sources)
        report = mechanics.optimize(combat, args.preset, args.seconds, endgame)
        svg = ww.diagram(report["rows"])
        result.update(
            mode="whirlwind",
            sources=sources,
            charge=combat.charge,
            estimated_gain_pct=report["gains"],
            preset=args.preset,
            **report,
        )
        print(
            "Whirlwind",
            sources,
            report["before"],
            "→",
            report["after"],
            report["gains"],
        )
    else:
        require(
            args.mode != "whirlwind"
            and args.preset == "balanced"
            and args.charge is None
            and args.crit is None
            and args.cry_interval is None
            and args.wrath_uptime is None
            and args.min_vulnerable == 0
            and args.exploit_interval == 5
            and args.crit_factor == mechanics.Combat.crit_factor
            and args.vulnerable_factor == mechanics.Combat.vulnerable_factor,
            "Check mode. --preset and --charge require Whirlwind, --trade, --lock-layout and --glyph-weight require general.",
        )
        sets, locations, status, assignment = (
            search(
                boards,
                args.seconds,
                args.trade,
                args.glyph_weight,
                args.lock_layout,
                args.defense_pp,
            )
            if args.seconds
            else (original, loc, "baseline", boards)
        )
        delta = verify(boards, sets, locations, args.trade, args.defense_pp, assignment)
        losses = {DEFENSE[q]: v / 10000 for q, v in defense_loss(boards, sets).items()}
        print("Defense cost (pp)", losses)
        rows = []
        glyph_gain = 0
        for j, (b, y, pos) in enumerate(zip(boards, sets, locations)):
            g = assignment[j]
            coverage = {
                STATS[q]: b.covered(y, q) - g.covered(g.y, q) for q in g.protect
            }
            glyph_gain += sum(coverage[STATS[q]] for q in g.scaling)
            rows.append(
                dict(
                    j=j,
                    id=b.id,
                    nodes=sorted(y),
                    location=pos,
                    glyph=g.glyph,
                    level=g.level,
                    coverage_delta=coverage,
                )
            )
        svg = ww.diagram(
            [dict(t, glyph=escape(t["glyph"].split("_")[1])) for t in rows],
            {i: b.graph for i, b in enumerate(boards)},
            {i: b.socket for i, b in enumerate(boards)},
            [escape(b.id.replace("Paragon_", "")) for b in boards],
        )
        result.update(
            mode="general",
            status=status,
            rows=rows,
            stat_delta=delta,
            defense_loss_pp=losses,
            scaling_glyph_points=glyph_gain,
            trade=args.trade,
            glyph_weight=args.glyph_weight,
        )
        print(
            "Core stat change", delta, "/ scaling glyph points", glyph_gain, "(not DPS)"
        )
    for b, t in zip(boards, result["rows"]):
        t.update(
            board=b.id,
            added=sorted(set(t["nodes"]) - b.y),
            removed=sorted(b.y - set(t["nodes"])),
            original_location=b.location,
            original_glyph=b.glyph,
        )
    args.out.parent.mkdir(exist_ok=True, parents=True)
    Path(str(args.out) + ".json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    Path(str(args.out) + ".svg").write_text(svg, encoding="utf8")
    print("Saved", str(args.out) + ".json / .svg")


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        RuntimeError,
        OSError,
        ImportError,
    ) as e:
        raise SystemExit(
            f"Import/search failed: {e}. Check --list, game version, and requirements.txt."
        )

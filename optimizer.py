"""Level 150 glyphs, Push profile, game data 3.3.0.74415."""

import itertools
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


data = load("model")
base = [0, 7, 10, 3, 6]
ids = list(map(int, data["nodes"]))
N = {int(j): {int(i): v[0] for i, v in ns.items()} for j, ns in data["nodes"].items()}
values = {
    (int(j), int(i)): Counter({int(q): w for q, w in v[1].items()})
    for j, ns in data["nodes"].items()
    for i, v in ns.items()
}
S = {j: next(i for i, t in ns.items() if t == "Socket") for j, ns in N.items()}
gates = [10, 230, 430, 210]


def dist(a, b):
    return abs(a // 21 - b // 21) + abs(a % 21 - b % 21)


adj = {
    j: {
        i: [v for v in [i - 1, i + 1, i - 21, i + 21] if v in n and dist(i, v) == 1]
        for i in n
    }
    for j, n in N.items()
}


def norm(t):
    return t == "Normal"


def special(j, i):
    return dist(S[j], i) <= 5


gs = data["glyphs"]
gt = data["strength"]
orig = list(map(set, data["original"]))
fixed = ["碾压者", "愤怒", "统帅", "旋风", "挑战者"]


class R:
    K = 45 / 26
    L = 1 + 0.024 + 0.0028 * 149
    S = 1.2 * (2512.75 + 725.116625)
    W = 10.28656275 + 0.75


dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]


def embed(masks):
    def grow(placed, free, rest):
        if not rest:
            return placed if not free else None
        if not free:
            return
        xy, rev = free[0]
        left = free[1:]
        if xy in [a[:2] for a in placed.values()]:
            return
        for j in rest:
            for r in range(4):
                out = [(t + r) % 4 for t in range(4) if masks[j] >> t & 1]
                if rev not in out:
                    continue
                added = [
                    ((xy[0] + dirs[t][0], xy[1] + dirs[t][1]), (t + 2) % 4)
                    for t in out
                    if t != rev
                ]
                p = grow(
                    {**placed, j: xy + (r,)}, left + added, [w for w in rest if w != j]
                )
                if p:
                    return p

    return grow(
        {0: (0, 0, 0)},
        [((0, -1), 2)],
        [j for j in base[1:] + [1, 2, 4, 5, 8] if j in masks],
    )


def code(x):
    return sum(1 << t for t, i in enumerate(gates) if i in x)


Q = [79, 142, 483, 161, 221, 275, 390, 1041, 65, 650, 10, 11, 12]
A = [252, 254, 288, 737, 749, 954, 969, 1106]


def screen(loss, reference=None):
    reference = B if reference is None else reference
    mx = {
        j: {
            q: sum(
                values[j, i][q]
                * (4.975 if special(j, i) and ("Magic" in t or "Rare" in t) else 1)
                for i, t in N[j].items()
            )
            for q in Q[:10]
        }
        for j in ids
    }
    sets = [
        js
        for js in itertools.combinations(ids[1:], 4)
        if all(
            sum(mx[j][q] for j in (0,) + js)
            >= reference[q] - (loss if q in Q[:3] else 0) - 1e-7
            for q in Q[:10]
        )
    ]
    assert sets == [(3, 6, 7, 10)], sets


def attr(h):
    return gs[h]["stat"]


def mult(h, charge=1, healthy=0.2):
    v = gs[h]["legendary"]
    return (
        1
        + v
        * ({"勇力": healthy, "旋风": 0, "轰鸣": 0, "搏斗": 0, "武器大师": 0}.get(h, 1))
    ) * (
        1
        + {"碾压者": 0.15 * charge, "挑战者": 0.18, "旋风": 0.13, "勇力": 0.08}.get(
            h, 0
        )
    )


def calc(j, i, h):
    t = N[j][i]
    a = values[j, i].copy()
    if not special(j, i):
        return a
    f = gs[h]
    v = f["value"]
    if f["boost"]:
        if (
            ("Magic" in t and h in ["勇力", "统帅", "灵巧"])
            or ("Rare" in t and h in ["武器大师", "复仇", "搏斗"])
            or (norm(t) and h == "挑战者")
        ):
            for q in a:
                a[q] *= 1 + v
    elif h in [
        "碾压者",
        "旋风",
        "愤怒",
        "怒火",
        "领地",
        "利用",
        "无惧",
        "吸收者",
        "鲜血喂食者",
    ]:
        a[{"碾压者": 5001, "旋风": 985}.get(h, 5000)] += v * a[attr(h)]
    return a


def stats(rows):
    a = Counter()
    for t in rows:
        for i in t["nodes"]:
            a.update(calc(t["j"], i, t["glyph"]))
    return a


def parts(a):
    return sum(a[q] for q in A) + a[5000], a[5001], a[985]


ref = stats([dict(j=j, glyph=h, nodes=o) for j, h, o in zip(base, fixed, orig)])
B = ref


def scores(rows, charge=1, healthy=0.2, k=0.5, inherit=1):
    a = stats(rows)
    hs = [t["glyph"] for t in rows]
    C, M, D = parts(a)
    c, m, d = parts(ref)
    x = R.K * k
    w = R.W + C - c + M - m
    dd = R.W + C - c + inherit * M - m + D
    mul = math.prod(mult(h, charge, healthy) for h in hs) / math.prod(
        mult(h, charge, healthy) for h in fixed
    )
    ratio = (
        mul
        * (w + x * (R.L if "旋风" in hs else 1) * dd)
        / (R.W + x * R.L * (R.W + d - (1 - inherit) * m))
    )
    return {
        key: 100 * (ratio * (1 + 1.2 * (a[9] - B[9]) / (1 / v + R.S)) - 1)
        for key, v in gt.items()
    }


def solve(loss, seed, secs, charge=1, healthy=0.2, wide=True, branch=None):
    from ortools.sat.python import cp_model as cp

    hs = branch.hs if branch else list(gs)
    if branch:
        from mechanics import conditional
    reference = branch.reference if branch else B
    screen(loss, reference)
    m = cp.CpModel()
    d = Counter()
    ys = defaultdict(list)
    xx = {}
    gg = {}
    seedmap = {t["j"]: t for t in seed}
    changes = []
    for j in base:
        o = orig[base.index(j)]
        s = seedmap[j]
        y = set(s["nodes"])
        n = N[j]
        choices = {h: m.new_bool_var("") for h in hs}
        m.add_exactly_one(choices.values())
        gg[j] = choices
        for h, b in choices.items():
            ys[h].append(b)
            m.add_hint(b, int(h == s["glyph"]))
        x = {i: m.new_bool_var("") for i in adj[j]}
        xx[j] = x
        for i, b in x.items():
            m.add_hint(b, int(i in y))
            if (
                "Rare" in n[i]
                or "Legendary" in n[i]
                or i == S[j]
                or (j == 0 and i in [283, 304])
            ):
                m.add(b == int(i in o))
            elif not wide and i not in y and not set(adj[j][i]) & y:
                m.add(b == 0)
            if i in y:
                changes.append(1 - b)
            raw = branch.adjust(values[j, i]) if branch else values[j, i]
            for q, w in raw.items():
                d[q] += round(w * 1000000) * b
            if special(j, i):
                by = defaultdict(list)
                for h, z in choices.items():
                    a = branch.adjust(conditional(j, i, h)) if branch else calc(j, i, h)
                    diff = tuple(
                        (q, round((w - raw[q]) * 1000000))
                        for q, w in a.items()
                        if w != raw[q]
                    )
                    if diff:
                        by[diff].append(z)
                for diff, zs in by.items():
                    p = m.new_bool_var("")
                    m.add(p <= b)
                    m.add(p <= sum(zs))
                    m.add(p >= b + sum(zs) - 1)
                    for q, w in diff:
                        d[q] += w * p
        for h, z in choices.items():
            q = attr(h)
            m.add(
                sum(int(values[j, i][q]) * b for i, b in x.items() if special(j, i))
                >= (40 if q == 9 else 25)
            ).only_enforce_if(z)
        dep = {i: m.new_int_var(0, 120, "") for i in x}
        parent = {S[j]: None}
        queue = [S[j]]
        depth = {S[j]: 0}
        for u in queue:
            for w in adj[j][u]:
                if w in y and w not in parent:
                    parent[w] = u
                    queue.append(w)
                    depth[w] = depth[u] + 1
        for i, b in x.items():
            m.add_hint(dep[i], depth.get(i, 0))
            if i == S[j]:
                continue
            edges = []
            for w in adj[j][i]:
                p = m.new_bool_var("")
                edges.append(p)
                m.add_hint(p, int(parent.get(i) == w))
                m.add(p <= x[w])
                m.add(dep[i] > dep[w]).only_enforce_if(p)
            m.add(sum(edges) == b)
        m.add(sum(x[i] for i in gates if i in x) >= 1)
    m.add(sum(x[i] for x in xx.values() for i in gates if i in x) == 8)
    m.add(sum(sum(x.values()) for x in xx.values()) == 346)
    for h, z in ys.items():
        m.add(sum(z) <= 1)
    if branch:
        branch.constrain(m, ys)
    for q in Q:
        m.add(d[q] >= round((reference[q] - (loss if q in Q[:3] else 0)) * 1e6) - 5)
    if not wide:
        m.add(sum(changes) <= 16)
    C, M, D = parts(d)
    c, mm, dd = parts(ref)
    x = 0.5 * R.K
    offset = 1 + 0.75 * branch.weights[288] if branch else R.W - c - mm
    w = round(offset * 1e6) + C + M
    tw = sum(ys["旋风"])
    extra = m.new_int_var(0, 100000000, "")
    m.add(extra <= w + D)
    m.add(extra <= 100000000 * tw)
    total = (
        10000 * w + round(10000 * x) * (w + D) + round(10000 * x * (R.L - 1)) * extra
    )

    # outer approximation log
    def logterm(val, scale, pts):
        u = m.new_int_var(-100000000, 100000000, "")
        for v in pts:
            m.add(
                100000 * u
                <= round(1e12 * (math.log(v) - 1)) + round(1e12 / scale / v) * val
            )
        return u

    # rescale to avoid coefficient rounding error
    small = m.new_int_var(1, 100000000, "")
    m.add(small * 10000 <= total)
    u = logterm(small, 1e6, [25 + i * 0.25 for i in range(85)])
    st = m.new_int_var(0, 10000000, "")
    m.add(st * 1000 <= d[9] + round(((1250 + R.S) / 1.2 - B[9]) * 1e6))
    v = logterm(st, 1000, [3900 + 10 * i for i in range(100)])
    m.maximize(
        u
        + v
        + sum(
            round(
                1e7 * math.log(branch.mult(h) if branch else mult(h, charge, healthy))
            )
            * sum(z)
            for h, z in ys.items()
        )
    )
    solver = cp.CpSolver()
    solver.parameters.num_workers = 4
    solver.parameters.cp_model_presolve = True
    solver.parameters.log_search_progress = False
    solver.parameters.max_time_in_seconds = secs
    status = solver.solve(m)
    print("CP-SAT", solver.status_name(status), flush=True)
    if status not in (cp.OPTIMAL, cp.FEASIBLE):
        raise RuntimeError("No solution returned. Increase --seconds. " + m.validate())
    rows = [
        dict(
            j=j,
            glyph=next(h for h, z in gg[j].items() if solver.value(z)),
            nodes=sorted(i for i, b in xx[j].items() if solver.value(b)),
        )
        for j in base
    ]
    geo = embed({t["j"]: code(t["nodes"]) for t in rows})
    assert geo
    for t in rows:
        t["location"] = geo[t["j"]]
    if branch:
        if not branch.valid(rows):
            raise ValueError("Invalid combat branch")
        if (
            branch.valid(seed)
            and branch.combat.score(seed)["Maxroll"]
            > branch.combat.score(rows)["Maxroll"]
        ):
            return seed
        return rows
    if (
        scores(rows, charge, healthy)["Maxroll"]
        < scores(seed, charge, healthy)["Maxroll"]
    ):
        rows = seed
    return rows


def rot(i, r):
    for _ in range(r):
        i = (i % 21) * 21 + 20 - i // 21
    return i


def linked(j, y):
    seen = {S[j]}
    q = list(seen)
    while q:
        for w in adj[j][q.pop()]:
            if w in y and w not in seen:
                seen.add(w)
                q.append(w)
    return seen == y and (j != 0 or 283 in y)


def check(rows, l, reference=None):
    reference = B if reference is None else reference
    assert len(rows) == 5
    assert (
        len(set(t["glyph"] for t in rows)) == 5
        and sum(len(t["nodes"]) for t in rows) == 346
    )
    a = stats(rows)
    e = set()
    for q in Q:
        assert a[q] >= reference[q] - (l if q in Q[:3] else 0) - 1e-6
    for j, t, o in zip(base, rows, orig):
        y = set(t["nodes"])
        assert linked(j, y) and j == t["j"] and len(y) == len(t["nodes"])
        assert not any("Rare" in N[j][i] or "Legendary" in N[j][i] for i in y ^ o)
        q = attr(t["glyph"])
        assert sum(values[j, i][q] for i in y if special(j, i)) >= (
            40 if q == 9 else 25
        )
        x, y0, r = t["location"]
        for i in y & set(gates):
            dx, dy = dirs[gates.index(rot(i, r))]
            e.add(((x, y0), (x + dx, y0 + dy)))
    assert len(e) == 8 and all((b, a) in e for a, b in e)
    seen = {(0, 0)}
    for _ in range(4):
        seen |= {b for a, b in e if a in seen}
    assert len(seen) == 5


def diagram(rows, graph=adj, sockets=S, labels=None):
    """Full allocation in final orientation, including every connecting gate."""
    names = labels or ["起始盘", "战争使者", "自然之力", "屠戮者", "无瑕技法"]
    xs, ys, _ = zip(*(t["location"] for t in rows))
    w, h = 400 * (max(xs) - min(xs) + 1), 420 * (max(ys) - min(ys) + 1)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><rect width="100%" height="100%" fill="#121a20"/>'
    ]
    for t, name in zip(rows, names):
        j = t["j"]
        x, y, r = t["location"]
        chosen = set(t["nodes"])
        svg.append(
            f'<g transform="translate({400 * (x - min(xs))} {420 * (y - min(ys))})"><text x="200" y="24" text-anchor="middle" fill="#ffe1a1" font-family="sans-serif" font-size="17">{name} · {t["glyph"]} · {r * 90}° · {len(chosen)}</text>'
        )

        def pos(i):
            p = rot(i, r)
            return 20 + 18 * (p % 21), 48 + 18 * (p // 21)

        for i, links in graph[j].items():
            a, b = pos(i)
            for v in links:
                if v <= i:
                    continue
                c, d = pos(v)
                color = "#d1ab66" if i in chosen and v in chosen else "#35434b"
                svg.append(
                    f'<path stroke="{color}" stroke-width="2" d="M{a} {b}L{c} {d}"/>'
                )
        for i in graph[j]:
            a, b = pos(i)
            color = (
                "#c695ff"
                if i == sockets[j]
                else "#5be4c3"
                if i in gates and i in chosen
                else "#ffda8e"
                if i in chosen
                else "#485c68"
            )
            svg.append(
                f'<circle cx="{a}" cy="{b}" r="{7 if i == sockets[j] else 5.5 if i in chosen else 3}" fill="{color}"/>'
            )
        svg.append("</g>")
    return "\n".join(svg + ["</svg>"])


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Whirlwind Push · 巅峰盘搜索与复核")
    import mechanics

    mechanics.arguments(parser)
    parser.add_argument("--endgame", action="store_true")
    presets = load("examples")
    parser.add_argument("--preset", choices=presets, default="balanced")
    parser.add_argument(
        "--charge", type=float, default=None, help="压制充能有效覆盖率 0–1"
    )
    parser.add_argument("--seconds", type=int, default=0, help="搜索秒数，0 只复算示例")
    parser.add_argument("--out", type=Path, help="输出文件名前缀，生成 JSON 和 SVG")
    args = parser.parse_args()
    if args.seconds < 0:
        parser.error("Require 0 <= charge <= 1 and seconds >= 0")
    if not __debug__:
        parser.error("Run without -O to enable validation")
    preset = presets[args.preset]
    loss = preset["loss"]
    try:
        combat = mechanics.scenario(args, args.endgame)
        result = mechanics.optimize(combat, args.preset, args.seconds, args.endgame)
    except (ValueError, RuntimeError) as error:
        parser.error(str(error))
    score = result["gains"]
    rows = result["rows"]
    result.update(
        scores=score,
        loss=loss,
        charge=combat.charge,
        defense_pp={
            name: round(result["delta"][q] * 100, 3)
            for name, q in zip(["resistance", "life", "armor"], Q)
        },
    )
    print("Uptime", result["before"], "→", result["after"])
    print(" / ".join(f"{k} {v:+.3f}%" for k, v in score.items()))
    print("防御加成变化（百分点）", result["defense_pp"])
    print(" · ".join(t["glyph"] for t in rows))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        Path(str(args.out) + ".json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
        Path(str(args.out) + ".svg").write_text(diagram(rows), encoding="utf8")


if __name__ == "__main__":
    main()

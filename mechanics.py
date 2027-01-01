"""Conditional damage for the 3.3.0.74415 two-handed mace Push and Endgame snapshots."""

from dataclasses import dataclass, asdict
from itertools import product
from math import prod, isfinite
from collections import Counter
import optimizer as w

# Preserve Fury generation and cooldown support. Only enable effects modeled here.
pool = set(w.fixed) | {"利用", "领地", "勇力", "怒火", "无惧"}
required = {"愤怒", "统帅"}


def detect(data, profile):
    ids = set(
        profile["skillTree"]["steps"][profile["skillTree"].get("position", -1)]["data"]
    )
    bar = set(profile["skillBar"])
    sockets = [
        item.get("sockets", [])
        for i in profile["items"].values()
        if (item := data["items"].get(str(i)))
    ]
    ohm = any(
        "Rune_Effect_Barbarian_WarCry" in s
        and any(k.startswith("Rune_Condition_") for k in s)
        for s in sockets
    )
    cry = "Barbarian_WarCry" in bar and 474 in ids
    wrath = "Barbarian_WrathoftheBerserker" in bar and 471 in ids
    return dict(
        ohm=ohm,
        vulnerable=cry and 706 in ids,
        berserk=cry and 399 in ids,
        wrath=wrath,
        overpower=wrath and 796 in ids,
    )


@dataclass(frozen=True)
class Combat:
    cry_interval: float = 4
    wrath_uptime: float = 1
    crit: float = 1
    charge: float = 1
    vulnerable_mod: bool = True
    berserk_mod: bool = True
    overpower_mod: bool = True
    exploit_interval: float = 5
    min_vulnerable: float = 0
    # Effective conditional damage factors, configurable for gear/scenario testing.
    vulnerable_factor: float = 1.2 * (1 + 1.47)
    crit_factor: float = 1.5 * (1 + 4.5) * 1.25

    def __post_init__(self):
        if (
            not all(isfinite(x) for x in asdict(self).values())
            or not all(
                0 <= x <= 1
                for x in (
                    self.crit,
                    self.charge,
                    self.wrath_uptime,
                    self.min_vulnerable,
                )
            )
            or self.cry_interval <= 0
            or self.exploit_interval < 5
            or min(self.vulnerable_factor, self.crit_factor) < 1
        ):
            raise ValueError("Invalid combat inputs")

    def states(self, exploit):
        # War Cry grants both effects together. Independent phases for Wrath
        # and Exploit, repeated hits on one target. Marginalize only once.
        rates = [
            min(1, 4 / self.cry_interval),
            self.wrath_uptime,
            3 / self.exploit_interval if exploit else 0,
            self.crit,
        ]
        for bits in product((False, True), repeat=4):
            p = prod(r if bit else 1 - r for bit, r in zip(bits, rates))
            if not p:
                continue
            cry, wrath, e, c = bits
            yield (
                p,
                e or (cry and self.vulnerable_mod),
                wrath or (cry and self.berserk_mod),
                c,
                self.charge if wrath and self.overpower_mod else 0,
            )

    def report(self, exploit):
        return {
            name: sum(t[0] * t[i] for t in self.states(exploit))
            for i, name in enumerate(
                ["", "vulnerable", "berserk", "crit", "crusher_charge"]
            )
            if i
        }

    def legal(self, exploit):
        v = self.report(exploit)["vulnerable"]
        return v > 0 and v + 1e-9 >= self.min_vulnerable

    def factors(self, hs, exploit):
        # Return the expected multiplier and damage-weighted conditional fractions.
        sums = Counter()
        for p, v, b, c, charge in self.states(exploit):
            f = (
                p
                * (self.vulnerable_factor if v else 1)
                * (self.crit_factor if c else 1)
                * (1.25 if b else 1)
            )
            for h in hs:
                if (h in ("领地", "利用") and not v) or (h == "愤怒" and not c):
                    continue
                f *= w.mult(h, charge)
            for q, enabled in [(0, True), (737, v), (288, c), (969, b)]:
                if enabled:
                    sums[q] += f
        return sums[0], {q: sums[q] / sums[0] for q in (737, 288, 969)}

    def score(self, rows):
        hs = {t["glyph"] for t in rows}
        if not required <= hs <= pool:
            raise ValueError("Unsupported glyph or missing Fury/cooldown support")
        a = Counter()
        for t in rows:
            j, h = t["j"], t["glyph"]
            q = w.attr(h)
            if sum(w.values[j, i][q] for i in t["nodes"] if w.special(j, i)) < (
                40 if q == 9 else 25
            ):
                raise ValueError("Inactive glyph bonus")
            for i in t["nodes"]:
                a.update(conditional(j, i, h))
        factor, weights = self.factors(hs, "利用" in hs)
        # 1 + 0.75 tempered crit damage + actual Paragon buckets.
        common = (
            1
            + 0.75 * weights[288]
            + sum(a[q] * weights.get(q, 1) for q in w.A + [5000, 5001])
        )
        dust = common + a[985]
        damage = factor * (common + 0.5 * w.R.K * (w.R.L if "旋风" in hs else 1) * dust)
        return {
            k: damage * (1 + v * (w.R.S + 1.2 * (a[9] - w.B[9])))
            for k, v in w.gt.items()
        }

    def gains(self, rows, baseline=None):
        ref = self.score(original() if baseline is None else baseline)
        return {k: 100 * (v / ref[k] - 1) for k, v in self.score(rows).items()}


def original():
    return [
        dict(j=j, glyph=h, nodes=sorted(y)) for j, h, y in zip(w.base, w.fixed, w.orig)
    ]


def conditional(j, i, h):
    a = w.calc(j, i, h)
    if h in ("愤怒", "利用", "怒火"):
        a[{"愤怒": 288, "利用": 737, "怒火": 969}[h]] += a.pop(5000, 0)
    return a


class Branch:
    def __init__(self, combat, exploit, reference=None):
        self.reference = w.B if reference is None else reference
        self.combat, self.exploit = combat, exploit
        if not combat.legal(exploit):
            raise ValueError("Insufficient Vulnerable coverage")
        self.hs = sorted(pool)
        self.weights = combat.factors(
            required | ({"利用"} if exploit else set()), exploit
        )[1]

    def adjust(self, a):
        return Counter({q: x * self.weights.get(q, 1) for q, x in a.items()})

    def mult(self, h):
        base = required | ({"利用"} if self.exploit else set())
        return (
            self.combat.factors(base | {h}, self.exploit)[0]
            / self.combat.factors(base, self.exploit)[0]
        )

    def constrain(self, m, ys):
        for h in required:
            m.add(sum(ys[h]) == 1)
        m.add(sum(ys["利用"]) == int(self.exploit))

    def valid(self, rows):
        hs = {r["glyph"] for r in rows}
        return required <= hs <= pool and ("利用" in hs) == self.exploit


def has_exploit(rows):
    return any(t["glyph"] == "利用" for t in rows)


def optimize(combat, preset, seconds=0, endgame=False):
    """Compare identical combat states. Search both legal source configurations."""
    settings = w.load("examples")[preset]
    loss = settings["loss"]
    baseline = w.load("endgame") if endgame else original()
    ref = w.stats(baseline)
    candidates = []
    if endgame:
        candidates.append(baseline)
    else:
        candidates.append(settings["rows"])
    saved = w.load("combat_routes")
    candidates.extend(saved["endgame" if endgame else "push"][preset])
    # The reference may rely exclusively on Exploit. Do not reduce its coverage.
    before = combat.report(has_exploit(baseline))

    def eligible(e):
        return (
            combat.legal(e)
            and combat.report(e)["vulnerable"] + 1e-9 >= before["vulnerable"]
        )

    results = []
    for e in [False, True]:
        if not eligible(e):
            continue
        branch = Branch(combat, e, ref)
        valid = [r for r in candidates if branch.valid(r)]
        for r in valid:
            w.check(r, loss, ref)
        if not valid and not seconds:
            continue
        key = lambda r: combat.score(r)["Maxroll"]
        seed = max(valid, key=key) if valid else candidates[0]
        if seconds:
            seed = w.solve(loss, seed, seconds, branch=branch)
            if seconds >= 10:
                seed = w.solve(
                    loss, seed, max(5, seconds // 3), wide=False, branch=branch
                )
        w.check(seed, loss, ref)
        results.append(seed)
    if not results:
        raise ValueError("No route meets minimum Vulnerable uptime")
    rows = max(results, key=lambda r: combat.score(r)["Maxroll"])
    a = w.stats(rows)
    return dict(
        rows=rows,
        assumptions=asdict(combat),
        before=before,
        after=combat.report(has_exploit(rows)),
        gains=combat.gains(rows, baseline),
        alternatives=[
            dict(exploit=has_exploit(r), gains=combat.gains(r, baseline))
            for r in results
        ],
        delta={q: round(a[q] - ref[q], 7) for q in w.Q + [9]},
    )


def arguments(parser):
    parser.add_argument(
        "--cry-interval",
        type=float,
        help="Seconds between effective War Cries (4s duration)",
    )
    parser.add_argument(
        "--crit", type=float, help="Effective critical hit probability, 0..1"
    )
    parser.add_argument(
        "--wrath-uptime", type=float, help="Wrath of the Berserker uptime, 0..1"
    )
    parser.add_argument(
        "--exploit-interval",
        type=float,
        default=5,
        help="Seconds between Exploit applications per target, minimum 5",
    )
    parser.add_argument("--crit-factor", type=float, default=Combat.crit_factor)
    parser.add_argument("--min-vulnerable", type=float, default=0)
    parser.add_argument(
        "--vulnerable-factor", type=float, default=Combat.vulnerable_factor
    )


def scenario(args, endgame=False, sources=None):
    src = sources or dict(
        vulnerable=not endgame,
        ohm=not endgame,
        berserk=True,
        overpower=True,
        wrath=True,
    )

    def default(value, fallback):
        return fallback if value is None else value

    return Combat(
        cry_interval=default(args.cry_interval, 4 if src["ohm"] else 8),
        wrath_uptime=default(args.wrath_uptime, 0.8 if endgame else 1)
        if src["wrath"]
        else 0,
        crit=default(args.crit, 0.9 if endgame else 1),
        charge=default(args.charge, 0.5 if endgame else 1),
        vulnerable_mod=src["vulnerable"],
        berserk_mod=src["berserk"],
        overpower_mod=src["overpower"],
        exploit_interval=args.exploit_interval,
        min_vulnerable=args.min_vulnerable,
        vulnerable_factor=args.vulnerable_factor,
        crit_factor=args.crit_factor,
    )

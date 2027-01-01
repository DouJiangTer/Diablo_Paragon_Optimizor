"use client";
import BoardOverview from "./BoardOverview";
import { nodeDetails } from "./nodeDetails";
import english from "./enNames.json";
import { translate } from "./translate";
import { useState, useRef, useEffect, useLayoutEffect } from "react";
import {
  BookOpen,
  ChevronDown,
  Link2,
  Download,
  ChartNoAxesCombined,
  Info,
  Settings2,
  X,
  Swords,
  Check,
  Shield,
  Layers3,
  Plus,
  Minus,
  RotateCcw,
  LoaderCircle,
  Flame,
  ExternalLink,
} from "lucide-react";
import {
  type Board,
  game,
  samples,
  names,
  goals,
  stat,
  rotate,
  distance,
  tile,
  glyph,
  optimize,
} from "./engine";
const demo = "https://maxroll.gg/d4/planner/n42m2s0u#3";
const links: any = {
  "whirlwind-barbarian-guide": "n42m2s0u",
  "chain-lightning-sorcerer-guide": "ch90md06",
  "lightning-spear-sorcerer-guide": "brbo0yn9",
};
const ex = [
  ["旋风斩", "n42m2s0u"],
  ["连锁闪电", "ch90md06"],
  ["闪电长矛", "brbo0yn9"],
];
const pct = (v: number) => Number((v * 100).toFixed(1)) + "%";
const fmt = (v: number) => v.toFixed(2);
const labels: any = {
  normal: "普通",
  magic: "魔法",
  rare: "稀有",
  legend: "传奇",
  gate: "连接门",
  socket: "雕文孔",
  start: "起点",
};
function Grid({
  zh,
  b,
  add,
  del,
  view,
}: {
  zh: boolean;
  b: Board;
  add: number[];
  del: number[];
  view: number;
}) {
  const tr = translate(zh);
  const [zoom, Z] = useState(1),
    [tip, T] = useState<{ i: number; anchor: SVGGElement } | null>(null);
  const bubble = useRef<HTMLDivElement>(null);
  const active = tip && nodeDetails(b, tip.i, zh);
  const selected = tip && b.nodes.includes(tip.i);
  const state =
    tip &&
    (view === 2 && add.includes(tip.i)
      ? tr("新增")
      : view === 2 && del.includes(tip.i)
        ? tr("退回")
        : selected
          ? tr("已选")
          : zh
            ? "未选"
            : "Unselected");
  useLayoutEffect(() => {
    if (!tip || !bubble.current) return;
    const el = bubble.current,
      rect = tip.anchor.getBoundingClientRect();
    const w = el.offsetWidth,
      h = el.offsetHeight;
    const clamp = (v: number, max: number) => Math.max(8, Math.min(v, max - 8));
    const narrow = window.innerWidth < 620;
    const left = narrow
      ? rect.left + rect.width / 2 - w / 2
      : rect.right + w + 22 <= window.innerWidth
        ? rect.right + 14
        : rect.left - w - 14;
    const top = narrow
      ? rect.top > h + 22
        ? rect.top - h - 14
        : rect.bottom + 14
      : rect.top + rect.height / 2 - h / 2;
    el.style.left = clamp(left, window.innerWidth - w) + "px";
    el.style.top = clamp(top, window.innerHeight - h) + "px";
    const close = () => T(null);
    const outside = (e: Event) => {
      if (!tip.anchor.contains(e.target as Node)) close();
    };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    window.addEventListener("pointerdown", outside, true);
    window.addEventListener("keydown", key);
    return () => {
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
      window.removeEventListener("pointerdown", outside, true);
      window.removeEventListener("keydown", key);
    };
  }, [tip, zh, zoom]);
  const cells = Object.keys(game.boards[b.id][1]).map(Number),
    y = new Set(b.nodes);
  const pos = (i: number) => {
    let n = rotate(i, b.loc[2]);
    return [20 + 20 * (n % 21), 20 + 20 * Math.floor(n / 21)];
  };
  return (
    <div className="gridwrap">
      <div className="tools">
        <button
          aria-label={tr("缩小")}
          onClick={() => Z(Math.max(1, zoom - 0.5))}
        >
          <Minus />
        </button>
        <button aria-label={tr("还原")} onClick={() => Z(1)}>
          <RotateCcw />
        </button>
        <button
          aria-label={tr("放大")}
          onClick={() => Z(Math.min(3, zoom + 0.5))}
        >
          <Plus />
        </button>
      </div>
      <div className="scroll">
        <svg
          style={{ width: zoom * 100 + "%", height: zoom * 100 + "%" }}
          viewBox="0 0 440 440"
          role="img"
          aria-label={tr("巅峰盘节点图")}
        >
          {cells.map((i) =>
            [i + 1, i + 21].map((w) => {
              if (!cells.includes(w) || distance(i, w) !== 1) return null;
              const [x, z] = pos(i),
                [a, c] = pos(w);
              return (
                <path
                  key={i + "-" + w}
                  d={"M" + x + " " + z + "L" + a + " " + c}
                  stroke={y.has(i) && y.has(w) ? "#b48a4f" : "#3a3941"}
                  strokeWidth={y.has(i) && y.has(w) ? 2 : 1.3}
                />
              );
            }),
          )}
          {cells.map((i) => {
            const [x, z] = pos(i),
              k = tile(b, i)[0],
              on = y.has(i),
              a = view === 2 && add.includes(i),
              d = view === 2 && del.includes(i),
              c = a
                ? "#5de2b4"
                : d
                  ? "#ff7768"
                  : k === "socket"
                    ? "#c8a2ff"
                    : on
                      ? "#eac181"
                      : "#595962",
              r =
                a || d || k === "socket"
                  ? 8
                  : k === "rare" || k === "legend"
                    ? 6
                    : 4;
            return (
              <g
                key={i}
                transform={"translate(" + x + " " + z + ")"}
                data-node={i}
                onPointerEnter={(e) => {
                  if (e.pointerType !== "touch")
                    T({ i, anchor: e.currentTarget });
                }}
                onPointerLeave={(e) => {
                  if (e.pointerType !== "touch") T(null);
                }}
                onClick={(e) => T({ i, anchor: e.currentTarget })}
                style={{ cursor: "pointer" }}
              >
                {tip?.i === i && (
                  <circle
                    r="9.5"
                    fill="none"
                    stroke="#fff0cb"
                    strokeWidth="1.3"
                  />
                )}
                <circle r="10" fill="transparent" />
                {k === "normal" || a || d ? (
                  <circle r={r} fill={c} />
                ) : (
                  <rect
                    x={-r * 0.8}
                    y={-r * 0.8}
                    width={r * 1.6}
                    height={r * 1.6}
                    transform="rotate(45)"
                    stroke={c}
                    strokeWidth="1.5"
                    fill={on ? c : "#24252b"}
                  />
                )}
                {(a || d) && (
                  <path
                    stroke="#151a1b"
                    strokeWidth="1.9"
                    d={a ? "M-4 0h8M0 -4v8" : "M-4 0h8"}
                  />
                )}
              </g>
            );
          })}
        </svg>
      </div>
      {tip && active && (
        <div className="node-pop" ref={bubble} role="tooltip">
          <div className="node-meta">
            <span>{tr(labels[tile(b, tip.i)[0]])}</span>
            <span>{active.coord}</span>
          </div>
          {active.name && <strong>{active.name}</strong>}
          {active.lines.map((v, k) => (
            <div key={k}>{v}</div>
          ))}
          {active.boost && (
            <div className="node-boost">
              {zh ? "已计入雕文" : "Includes glyph"} · {active.boost}
            </div>
          )}
          {active.bonus.length > 0 && (
            <div className="node-extra">
              <small>
                {zh ? "条件奖励" : "Conditional bonus"}
                {active.req ? " · " + active.req : ""}
              </small>
              {active.bonus.map((v, k) => (
                <div key={k}>{v}</div>
              ))}
            </div>
          )}
          <div
            className="node-state"
            style={{
              color:
                state === tr("新增")
                  ? "var(--green)"
                  : state === tr("退回")
                    ? "var(--red)"
                    : undefined,
            }}
          >
            {state}
          </div>
        </div>
      )}
      <div className="tip">
        {zh
          ? "悬停或点按节点查看属性"
          : "Hover over or tap a node to see its stats"}
      </div>
    </div>
  );
}
export default function Home() {
  const [zh, setZh] = useState(false);
  const tr = translate(zh);
  const label = (id: string, fallback: string) =>
    zh ? fallback : (english as Record<string, string>)[id] || id;
  const glyphName = (b: Board) => label(b.glyph, glyph(b));
  useEffect(() => {
    try {
      setZh(localStorage.getItem("forge-language") === "zh");
    } catch {}
  }, []);
  useEffect(() => {
    document.documentElement.lang = zh ? "zh-CN" : "en";
    document.title = tr("巅峰盘优化器") + " · PARAGON FORGE";
  }, [zh]);
  function switchLanguage() {
    setZh(!zh);
    try {
      localStorage.setItem("forge-language", zh ? "en" : "zh");
    } catch {}
  }

  const [interval, setIntervalChoice] = useState<4 | 5 | 6>(4);
  const [url, U] = useState(demo),
    [goal, G] = useState(1),
    [base, B] = useState(3000),
    [advanced, A] = useState(false),
    [profiles, P] = useState<any>(samples.n42m2s0u),
    [idx, I] = useState("3"),
    [res, R] = useState(() => optimize(samples.n42m2s0u[3], 1, 3000)),
    [busy, L] = useState(false),
    [error, E] = useState(""),
    [note, N] = useState("示例方案"),
    [view, V] = useState(2),
    [board, J] = useState(0),
    [help, H] = useState(false),
    [saved, S] = useState(false),
    [source, Q] = useState(demo);
  const detail = useRef<HTMLElement>(null);
  const result = useRef<HTMLDivElement>(null);
  function submit(ps: any, id: string, note: string, link: string) {
    const x = optimize(ps[id], goal, base, interval);
    R(x);
    I(id);
    N(note);
    J(
      Math.max(
        0,
        x.diff.findIndex((d) => d.add.length + d.del.length > 0),
      ),
    );
    V(2);
    Q(link);
    S(false);
    E("");
    setTimeout(
      () =>
        result.current?.scrollIntoView({ behavior: "smooth", block: "start" }),
      60,
    );
  }
  async function run(link = url, forceSample = false) {
    E("");
    L(true);
    try {
      if (base < 1 || base > 99999)
        throw Error("请在参数设置中填写 1 到 99999 之间的主属性。");
      let u: URL;
      try {
        u = new URL(link.trim());
      } catch {
        throw Error("请粘贴完整的 Maxroll 链接。");
      }
      let path = u.pathname.replace(/\/$/, "").replace(/^\/d4\//, "");
      if (
        u.protocol !== "https:" ||
        !["maxroll.gg", "www.maxroll.gg"].includes(u.hostname) ||
        !/^\/d4\/(planner|build-guides)\/[\w-]+\/?$/.test(u.pathname)
      )
        throw Error(
          "请使用 maxroll.gg/d4/planner/ 或 /d4/build-guides/ 链接。",
        );
      const slug = path.split("/")[1],
        sid = path.startsWith("planner") ? slug : links[slug];
      let ps: any,
        active = 3,
        note = "在线导入";
      if (!forceSample)
        try {
          const r = await fetch("/api/plan?path=" + encodeURIComponent(path)),
            d: any = await r.json();
          if (!r.ok) throw Error(d.error);
          ps = d.profiles;
          active = d.active;
        } catch (e) {
          if (!samples[sid])
            throw Error(
              "无法获取这套配装。请确认方案公开，或更换为 D4Planner 直链。",
            );
        }
      if (!ps) {
        ps = samples[sid];
        note = forceSample ? "示例方案" : "离线快照 · 在线读取失败";
      }
      P(ps);
      const id = String(
        !forceSample && profiles && idx && link === source
          ? idx
          : u.hash.slice(1) || active,
      );
      const pick = ps[id] ? id : Object.keys(ps)[0];
      I(pick);
      if (u.hash && !ps[id])
        throw Error("这个编号没有可用的巅峰盘，请在参数设置中选择其他阶段。");
      submit(ps, pick, note, link);
    } catch (e) {
      E((e as Error).message);
      A(true);
    } finally {
      L(false);
    }
  }
  function download() {
    const blob = new Blob(
      [
        JSON.stringify(
          {
            source,
            model: res.exact
              ? "Whirlwind " + res.p.name
              : "main attribute only",
            ...res,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "paragon-" + res.p.name + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    S(true);
  }
  const before = res.p.boards,
    after = res.after,
    b = view === 0 ? before[board] : after[board],
    d = res.diff[board];
  return (
    <>
      <header>
        <div className="container nav">
          <div className="brand">
            <img src="/favicon.svg" width="36" height="36" alt="" />
            PARAGON FORGE
          </div>
          <nav>
            <button
              className="locale"
              onClick={switchLanguage}
              lang={zh ? "en" : "zh-CN"}
              aria-label={zh ? "Switch to English" : "切换到中文"}
            >
              {zh ? "English" : "中文"}
            </button>
            <button onClick={() => H(true)}>
              <BookOpen />
              {tr("使用说明")}
            </button>
            <i />
            <a
              href="https://github.com/DouJiangTer/Diablo_Paragon_Optimizor"
              target="_blank"
              rel="noreferrer"
            >
              GitHub <ExternalLink />
            </a>
          </nav>
        </div>
      </header>
      <main>
        <section className="hero">
          <div className="container">
            <div className="eyebrow">
              DIABLO IV <span /> {zh ? "PARAGON OPTIMIZER" : "BUILD TOOLS"}
            </div>
            <h1>{tr("巅峰盘优化器")}</h1>
            <p>{tr("导入 Maxroll 配装，比较伤害收益与每一个节点的变化。")}</p>
          </div>
        </section>
        <div className="container body">
          <section className="panel form">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                run();
              }}
            >
              <label>
                {tr("Maxroll 配装链接")}
                <div className="field">
                  <Link2 />
                  <input
                    aria-label={tr("Maxroll 配装链接")}
                    placeholder={tr("粘贴 Maxroll 攻略或 D4Planner 链接")}
                    value={url}
                    disabled={busy}
                    onChange={(e) => {
                      U(e.target.value);
                      P(null);
                      I("");
                      E("");
                    }}
                  />
                  {url && (
                    <button
                      type="button"
                      aria-label={tr("清空")}
                      disabled={busy}
                      onClick={() => {
                        U("");
                        P(null);
                        I("");
                      }}
                    >
                      <X />
                    </button>
                  )}
                </div>
              </label>
              <label>
                {tr("优化目标")}
                <div className="field select">
                  {goal === 2 ? (
                    <Swords />
                  ) : goal === 0 ? (
                    <Shield />
                  ) : (
                    <Layers3 />
                  )}
                  <select
                    disabled={busy}
                    aria-label={tr("优化目标")}
                    value={goal}
                    onChange={(e) => G(+e.target.value)}
                  >
                    {goals.map((s, i) => (
                      <option key={tr(s)} value={i}>
                        {tr(s)}
                      </option>
                    ))}
                  </select>
                  <ChevronDown />
                </div>
              </label>
              <button disabled={busy} className="primary">
                {busy ? <LoaderCircle className="spin" /> : <Flame />}
                {busy ? tr("正在优化…") : tr("开始优化")}
              </button>
            </form>
            <div className="bottom">
              <div className="examples">
                {tr("试用示例")}
                {ex.map(([n, k]) => (
                  <button
                    key={k}
                    disabled={busy}
                    onClick={() => {
                      const l = "https://maxroll.gg/d4/planner/" + k + "#3";
                      U(l);
                      run(l, true);
                    }}
                  >
                    {tr(n)}
                  </button>
                ))}
              </div>
              <button onClick={() => A(!advanced)}>
                <Settings2 />
                {tr("参数设置")}
                <ChevronDown className={advanced ? "flip" : ""} />
              </button>
            </div>
            {advanced && (
              <div className="advanced">
                {profiles && (
                  <label>
                    {tr("配装阶段")}
                    <select
                      value={idx}
                      onChange={(e) => {
                        I(e.target.value);
                        const link = url.split("#")[0] + "#" + e.target.value;
                        U(link);
                      }}
                    >
                      {Object.entries(profiles).map(([k, p]: any) => (
                        <option key={k} value={k}>
                          #{k} {p.name}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                <label>
                  {tr("通用模型 · 当前主属性")}
                  <input
                    type="number"
                    min="1"
                    max="99999"
                    value={base}
                    onChange={(e) => B(+e.target.value)}
                  />
                </label>
                <span>
                  {tr(
                    [
                      "保留原防御加成",
                      "生命、全抗和护甲加成各最多减少 1.5 个百分点",
                      "生命、全抗和护甲加成各最多减少 3 个百分点",
                    ][goal],
                  )}
                  {zh ? "。" : ". "}
                  {!profiles ? tr("首次导入后可切换配装阶段。") : ""}
                </span>
              </div>
            )}
            {error && (
              <p role="alert">
                {tr(error)} {tr("下方保留上一次成功结果。")}
              </p>
            )}
          </section>
          <div ref={result} className="heading">
            <div>
              <h2>
                {tr(names[res.p.hero])}
                <span> / </span>
                {res.p.name}
              </h2>
              <small>
                {tr(note)} · {tr(goals[res.goal])} · {res.total}{" "}
                {zh ? "格" : "nodes"}
              </small>
            </div>
            <button className="outline" onClick={download}>
              {saved ? <Check /> : <Download />}
              {saved ? tr("已导出") : tr("导出方案")}
            </button>
          </div>
          {res.combat && (
            <section className="panel combat">
              <div>
                <strong>{zh ? "战斗情景" : "Combat scenario"}</strong>
                {res.scenario !== 8 ? (
                  <select
                    aria-label={zh ? "战斗情景" : "Combat scenario"}
                    value={res.scenario}
                    onChange={(e) => {
                      const v = Number(e.target.value) as 4 | 5 | 6;
                      setIntervalChoice(v);
                      R(optimize(res.p, res.goal, res.base, v));
                      S(false);
                      V(2);
                    }}
                  >
                    <option value={4}>
                      {zh
                        ? "攻略假设 · 战吼常驻"
                        : "Guide · full War Cry uptime"}
                    </option>
                    <option value={5}>
                      {zh ? "每 5 秒战吼一次" : "War Cry every 5s"}
                    </option>
                    <option value={6}>
                      {zh ? "每 6 秒战吼一次" : "War Cry every 6s"}
                    </option>
                  </select>
                ) : (
                  <span>
                    {zh
                      ? "仅靠利用挂易伤"
                      : "Exploit is the only Vulnerable source"}
                  </span>
                )}
              </div>
              <div>
                <b>
                  {zh ? "易伤" : "Vulnerable"}{" "}
                  {pct(res.combat.before.vulnerable)} →{" "}
                  {pct(res.combat.after.vulnerable)}
                </b>
                <span>
                  {zh ? "狂暴" : "Berserking"} {pct(res.combat.after.berserk)}
                </span>
                <span>
                  {zh ? "暴击" : "Critical hit"} {pct(res.combat.after.crit)}
                </span>
                <span>
                  {zh ? "持有压制" : "Overpower charge"}{" "}
                  {pct(res.combat.after.crusher_charge)}
                </span>
              </div>
              <small>
                {zh
                  ? "同一目标持续作战，按各自情景下的原版计算。"
                  : "Compared with the original under the same sustained single-target assumptions. "}
                {res.after.some((b) => b.glyph === "Rare_016_Dexterity_Side")
                  ? zh
                    ? "已使用「利用」，每 5 秒触发 3 秒。"
                    : "Exploit active for 3s every 5s."
                  : zh
                    ? "战吼提供易伤，未使用「利用」。"
                    : "War Cry applies Vulnerable without Exploit."}
              </small>
              {res.scenario !== 8 && (
                <details>
                  <summary>
                    {zh
                      ? "易伤倍率会改变推荐吗？"
                      : "How does Vulnerable damage affect the choice?"}
                  </summary>
                  <small>
                    {zh
                      ? "按参考装备估算，易伤倍率为 2.964×。若仅计基础 1.2×，同一情景下推荐"
                      : "The reference gear estimate uses 2.964×. With only the base 1.2× multiplier, the same scenario favors "}
                    {res.combat.baseOnly.exploit
                      ? zh
                        ? "使用利用"
                        : "using Exploit"
                      : zh
                        ? "不带利用"
                        : "skipping Exploit"}{" "}
                    · +{fmt(res.combat.baseOnly.gain)}% (Maxroll)
                  </small>
                  {res.combat.alternatives.map((a) => (
                    <small key={String(a.exploit)}>
                      {a.exploit
                        ? zh
                          ? "带利用"
                          : "With Exploit"
                        : zh
                          ? "不带利用"
                          : "Without Exploit"}{" "}
                      · 2.964× · {a.gains.Maxroll >= 0 ? "+" : ""}
                      {fmt(a.gains.Maxroll)}%
                    </small>
                  ))}
                </details>
              )}
            </section>
          )}
          <section className="panel summary">
            <div className="gain">
              <div className="label">
                <ChartNoAxesCombined />
                {res.exact ? tr("预计伤害提升") : tr("主属性增伤估算")}
                <button aria-label={tr("估算说明")} onClick={() => H(true)}>
                  <Info />
                </button>
              </div>
              <strong>
                +{fmt(res.gain)}
                <em>%</em>
              </strong>
              <small>
                {res.exact
                  ? tr("旋风斩 + 尘魔 · 双系数估算")
                  : tr("仅计算主属性 · 基准 ") + res.base}
              </small>
            </div>
            <div className="compare">
              <div className="label">{tr("相对伤害指数")}</div>
              {[0, res.gain].map((n, i) => (
                <div key={i} className={"bar b" + i}>
                  <span>{tr(i ? "优化后" : "优化前")}</span>
                  <div>
                    <i
                      style={{
                        width: (100 * (100 + n)) / (100 + res.gain) + "%",
                      }}
                    />
                  </div>
                  <b>{fmt(100 + n)}</b>
                </div>
              ))}
              <small>
                {res.exact ? tr("InfinityTools 系数") : tr("备选系数")}
                {zh ? "估算为" : " estimate"} +{fmt(res.upper)}%
              </small>
            </div>
            <div className="stats">
              <div className="label">{tr("属性变化")}</div>
              <div>
                <span>{tr(stat[res.main])}</span>
                <b>+{+res.points.toFixed(2)}</b>
              </div>
              {["全抗", "生命", "护甲"].map((n, i) => (
                <div key={i}>
                  <span>
                    {tr(n)}
                    {zh ? "加成" : ""}
                  </span>
                  <b className={res.cost[i] ? "cost" : "same"}>
                    {res.cost[i] ? "−" + res.cost[i] + "%" : tr("不变")}
                  </b>
                </div>
              ))}
            </div>
          </section>
          <div className="heading boards">
            <div>
              <h2>{tr("巅峰盘对比")}</h2>
              <small>
                {res.count
                  ? zh
                    ? "共替换 " + res.count + " 个节点"
                    : res.count +
                      (res.count === 1 ? " node replaced" : " nodes replaced")
                  : tr("当前限制下未找到收益更高的替换")}
              </small>
            </div>
            <div className="tabs">
              {["优化前", "优化后", "差异"].map((s, i) => (
                <button aria-pressed={view === i} key={i} onClick={() => V(i)}>
                  {tr(s)}
                </button>
              ))}
            </div>
          </div>
          <BoardOverview
            boards={view === 0 ? before : after}
            selected={board}
            zh={zh}
            diff={view === 2 ? res.diff : undefined}
            name={(t, j) =>
              j === 0 ? tr("起始盘") : label(t.id, game.boards[t.id][0])
            }
            pick={(j) => {
              J(j);
              detail.current?.scrollIntoView({
                block: "start",
                behavior: "smooth",
              });
            }}
          />
          <section ref={detail} className="panel map">
            <aside>
              {(view === 0 ? before : after).map((t, j) => (
                <button
                  key={j}
                  className={j === board ? "chosen" : ""}
                  onClick={() => J(j)}
                >
                  <span className="diamond">
                    <span>{j + 1}</span>
                  </span>
                  <span>
                    {j === 0 ? tr("起始盘") : label(t.id, game.boards[t.id][0])}
                    <small>
                      {glyphName(before[j]) === glyphName(t)
                        ? glyphName(t)
                        : glyphName(before[j]) + " → " + glyphName(t)}
                    </small>
                  </span>
                  <span className="counts">
                    +{res.diff[j].add.length} <em>−{res.diff[j].del.length}</em>
                  </span>
                </button>
              ))}
            </aside>
            <div className="board">
              <a className="back-overview" href="#all-boards">
                ↑ {zh ? "全盘连接图" : "Board connections"}
              </a>
              <div className="boardtop">
                <strong>
                  {label(b.id, game.boards[b.id][0])} · {glyphName(b)}
                </strong>
                <small>
                  {b.nodes.length} {zh ? "格 · 顺时针" : "nodes · CW"}{" "}
                  {90 * b.loc[2]}°
                </small>
              </div>
              <Grid
                zh={zh}
                key={
                  board + ":" + view + ":" + source + ":" + res.goal + ":" + idx
                }
                b={b}
                add={d.add}
                del={d.del}
                view={view}
              />
              <div className="legend">
                <span>{tr("已选")}</span>
                <span>{tr("雕文孔")}</span>
                {view === 2 && (
                  <>
                    <span>{tr("新增")}</span>
                    <span>{tr("退回")}</span>
                  </>
                )}
              </div>
            </div>
            <section className="moves">
              <h3>{tr("改点清单")}</h3>
              <small>{tr("按优化后朝向，从左上角开始计数")}</small>
              {[d.del, d.add].map((arr, i) => (
                <div key={i}>
                  <h4>
                    {i ? tr("新增") : tr("退回")} · {arr.length}
                  </h4>
                  {arr.length === 0
                    ? tr("无")
                    : arr.map((k) => {
                        let n = rotate(k, after[board].loc[2]);
                        return (
                          <p key={k}>
                            {zh
                              ? `${Math.floor(n / 21) + 1} 行 ${(n % 21) + 1} 列`
                              : `R${Math.floor(n / 21) + 1} · C${(n % 21) + 1}`}{" "}
                            <span>{tr(labels[tile(b, k)[0]])}</span>
                          </p>
                        );
                      })}
                </div>
              ))}
              <small>
                {tr("盘面位置")} ({after[board].loc.slice(0, 2).join(", ")}) ·{" "}
                {zh ? "旋转" : "Rotation"} {after[board].loc[2] * 90}°
              </small>
            </section>
          </section>
          <footer>
            <span>
              PARAGON FORGE · {zh ? "数据版本" : "Game data"} 3.3.0.74415
            </span>
            <button onClick={() => H(true)}>{tr("模型与限制")}</button>
          </footer>
        </div>
      </main>
      {help && (
        <div className="back" onClick={() => H(false)}>
          <article
            role="dialog"
            aria-label={tr("使用说明")}
            onClick={(e) => e.stopPropagation()}
          >
            <button
              aria-label={zh ? "关闭" : "Close"}
              className="close"
              onClick={() => H(false)}
            >
              <X />
            </button>
            <h2>{tr("使用说明")}</h2>
            <p>
              {zh
                ? "粘贴公开的 Maxroll D4Planner 或攻略链接，选择目标后开始优化。首次导入后可在参数设置中切换阶段。支持 1–5 张树形连接的成型盘，每盘需要 46 级以上雕文。"
                : "Paste a public Maxroll guide or D4Planner URL and choose a goal. After import, switch profiles in Settings. Use 1–5 boards connected as a tree, each with a level 46+ glyph."}
            </p>
            <h3>{tr("如何读伤害指数")}</h3>
            <p>
              {zh
                ? "原方案记作 100。旋风斩 Push 和 Endgame 使用预计算路线。按近距精英、双手锤、尘魔继承锤伤、两只尘魔合计一次有效命中估算。战吼持续 4 秒，利用按持续命中且与战吼独立计算。常驻情景假设满暴、狂战士之怒和压制充能常驻。其余情景假设暴击率 90%、狂战士之怒覆盖 80%、期间持有压制的比例 50%。Endgame 假设每 8 秒战吼一次，不靠战吼挂易伤。均为情景估算。"
                : "Each scenario compares against the same original at 100. Precomputed Whirlwind Push and Endgame routes assume a close elite, two-handed mace, inherited mace damage and one effective hit per two Dust Devils. War Cry lasts 4s. Exploit procs independently on continuous hits. Guide mode assumes full critical, Wrath and charge uptime. Other scenarios use 90% crit and 80% Wrath uptime with a charge half that time. Endgame assumes War Cry every 8s without its Vulnerable upgrade. These are estimates."}
            </p>
            <p>
              {zh
                ? "其他配装在浏览器中搜索连通的节点替换，保留盘种、门、雕文和方向。仅估算主属性乘区变化，按 增加值 ÷（原主属性 + 1 ÷ 系数）计算，系数假设为 0.0008 与 0.001111。网页使用局部换点搜索，不会在线运行完整 CP-SAT。请在参数设置中填入角色面板原主属性，默认 3000。未模拟技能和装备触发，也不代表实测 DPS。"
                : "Other builds use a local search for connected node swaps. Boards, gates, glyphs and rotations stay fixed. The estimate only covers your main stat. Divide the stat gain by (original stat + 1 ÷ coefficient), using 0.0008 or 0.001111. Enter your actual main stat in Settings. The default is 3,000. The browser does not run the full CP-SAT solver or simulate skill and gear triggers. This is not measured DPS."}
            </p>
            <h3>{tr("怎么改点")}</h3>
            <p>
              {zh
                ? "选择巅峰盘，按优化后的方向查看差异。绿色加号为新增，红色减号为退回。防御变化表示巅峰加成的百分点变化。导出 JSON 供复核，不会修改 Maxroll 原方案。"
                : "Select a board and follow its optimized orientation. Green plus signs mark nodes to add. Red minus signs mark nodes to remove. Defense changes are in percentage points. Exporting JSON leaves your Maxroll build untouched."}
            </p>
          </article>
        </div>
      )}
    </>
  );
}

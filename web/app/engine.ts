import raw from "./game.json";
import saved from "./samples.json";
import options from "./presets.json";
export const game: any = raw,
  samples: any = saved;
export type Board = {
  id: string;
  level: number;
  loc: number[];
  glyph: string;
  nodes: number[];
};
export type Profile = {
  combat?: string;
  hero: number;
  name: string;
  boards: Board[];
};
export const names = [
  "巫师",
  "德鲁伊",
  "野蛮人",
  "游侠",
  "死灵法师",
  "灵巫",
  "圣骑士",
  "术士",
];
export const goals = ["保留防御", "攻防平衡", "伤害优先"];
export const def = [79, 142, 483];
export const stat: any = {
  9: "力量",
  10: "智力",
  11: "意力",
  12: "敏捷",
  79: "全抗",
  142: "生命",
  483: "护甲",
};
export function distance(i: number, j: number) {
  return (
    Math.abs((i % 21) - (j % 21)) +
    Math.abs(Math.floor(i / 21) - Math.floor(j / 21))
  );
}
export function rotate(i: number, r: number) {
  for (let k = 0; k < r; k++) i = (i % 21) * 21 + 20 - Math.floor(i / 21);
  return i;
}
export const gateDirections = [
  [0, -1],
  [1, 0],
  [0, 1],
  [-1, 0],
];
export const gateSide = (b: Board, i: number) =>
  [10, 230, 430, 210].indexOf(rotate(i, b.loc[2]));
export const tile = (b: Board, i: number) =>
  game.types[game.boards[b.id][1][i]];
export function socket(b: Board) {
  return Object.keys(game.boards[b.id][1])
    .map(Number)
    .find((i) => tile(b, i)[0] === "socket")!;
}
export function glyph(b: Board) {
  return game.glyphs[b.glyph]?.[0] || b.glyph;
}
function linked(y: Set<number>, root: number) {
  const q = [root],
    s = new Set(q);
  for (const i of q)
    for (const w of [i - 21, i + 21, i - 1, i + 1])
      if (y.has(w) && !s.has(w) && distance(i, w) === 1) {
        s.add(w);
        q.push(w);
      }
  return s.size === y.size && y.has(root);
}
function check(bs: Board[]) {
  if (!bs?.length || bs.length > 5) throw Error("请选择含巅峰盘的成型配装。");
  const edges = new Set<string>(),
    spots = new Set<string>();
  for (const b of bs) {
    if (
      !game.boards[b.id] ||
      b.nodes.some((i) => !tile(b, i)) ||
      !game.glyphs[b.glyph] ||
      !(b.level >= 46)
    )
      throw Error("数据版本不匹配，或雕文尚未达到 46 级。请切换成型方案。");
    const [x, y, r] = b.loc;
    if (
      ![x, y, r].every(Number.isInteger) ||
      Math.abs(x) > 5 ||
      Math.abs(y) > 5 ||
      r < 0 ||
      r > 3 ||
      !linked(new Set(b.nodes), socket(b)) ||
      new Set(b.nodes).size !== b.nodes.length
    )
      throw Error("原盘没有连通或缺少雕文孔，请选择其他阶段。");
    spots.add(x + "," + y);
    for (const i of b.nodes)
      if (tile(b, i)[0] === "gate") {
        const [dx, dy] = gateDirections[gateSide(b, i)];
        edges.add(x + "," + y + "|" + (x + dx) + "," + (y + dy));
      }
  }
  const reach = new Set(["0,0"]);
  for (const _ of bs)
    for (const e of edges) {
      let [a, b] = e.split("|");
      if (!edges.has(b + "|" + a)) throw Error("连接门不匹配");
      if (reach.has(a)) reach.add(b);
    }
  if (
    reach.size !== bs.length ||
    spots.size !== bs.length ||
    [...spots].some((s) => !reach.has(s)) ||
    edges.size !== 2 * (bs.length - 1) ||
    !bs[0].nodes.includes(283)
  )
    throw Error("暂不支持这套盘面连接。");
}
export function optimize(
  p: Profile,
  goal: number,
  base: number,
  interval: 4 | 5 | 6 = 4,
) {
  const bs = p.boards;
  check(bs);
  const main = Number(Object.keys(tile(bs[0], 283)[1])[0]);
  if (!stat[main]) throw Error("无法识别主属性");
  const endgame = bs.some((b) => b.glyph === "Rare_016_Dexterity_Side");
  const initial = samples.n42m2s0u[endgame ? 2 : 3];
  const scenario = endgame ? 8 : interval;
  const sol = options[scenario][goal];
  const exact =
    (p === initial || p.combat === (endgame ? "endgame" : "push")) &&
    p.hero === 2 &&
    bs.length === 5 &&
    bs.every((b, j) => {
      const o = initial.boards[j];
      return (
        b.id === o.id &&
        b.level === 150 &&
        b.glyph === o.glyph &&
        b.nodes.join() === o.nodes.join()
      );
    });
  let after = bs.map((b) => ({ ...b, nodes: [...b.nodes] })),
    cost = [0, 0, 0],
    gain = 0,
    upper = 0,
    points = 0;
  if (exact) {
    after = sol.rows.map((t, j) => ({
      ...bs[j],
      nodes: t.nodes,
      loc: t.location,
      glyph: Object.keys(game.glyphs).find(
        (k) =>
          game.glyphs[k][0] === t.glyph &&
          (initial.boards.some((b: Board) => b.glyph === k) ||
            k === "Rare_016_Dexterity_Side"),
      )!,
    }));
    gain = sol.gains.Maxroll;
    upper = sol.gains.InfinityTools;
    points = sol.delta[9];
    cost = def.map((q) => -(sol.delta as any)[q] * 100);
  } else {
    const cap = [0, 1.5, 3][goal];
    const state = bs.map((b, j) => {
      const y = new Set(b.nodes),
        root = socket(b),
        grid = Object.keys(game.boards[b.id][1]).map(Number);
      const [, protect, boost] = game.glyphs[b.glyph];
      const plus = (i: number) =>
        distance(i, root) <= 5 && boost
          ? 1 + 0.001 * (boost[0] + (b.level - 1) * boost[1])
          : 1;
      const removable = b.nodes.flatMap((i) => {
        if (
          distance(i, root) <= 5 ||
          tile(b, i)[0] !== "magic" ||
          !tile(b, i)[2]
        )
          return [];
        const d = def.findIndex((q) => tile(b, i)[1][q] > 0);
        return d < 0 ? [] : [{ i, d, c: tile(b, i)[1][def[d]] * 100 }];
      });
      return { b, j, y, root, grid, protect, plus, removable };
    });
    // Bounded one-for-one exchanges preserve the original gates and socket coverage.
    for (let k = 0; k < 24; k++) {
      let best: any = null;
      for (const a of state) {
        const { b, y, root, grid, plus } = a;
        const targets = grid.filter(
          (i) =>
            !y.has(i) &&
            tile(b, i)[0] === "normal" &&
            tile(b, i)[1][main] > 0 &&
            [i - 1, i + 1, i + 21, i - 21].some(
              (v) => y.has(v) && distance(i, v) === 1,
            ),
        );
        for (const i of targets) {
          for (const z of state) {
            const moves = z.removable.filter(
              (m) => z.y.has(m.i) && cost[m.d] + m.c <= cap + 1e-6,
            );
            if (z === a && plus(i) > 1)
              for (const w of y)
                if (
                  w !== 283 &&
                  distance(w, root) > 5 &&
                  tile(b, w)[0] === "normal" &&
                  tile(b, w)[1][main] > 0
                )
                  moves.push({ i: w, d: -1, c: 0 });
            for (const m of moves) {
              const val =
                tile(b, i)[1][main] * plus(i) -
                (m.d === -1 ? tile(b, m.i)[1][main] : 0);
              if (val <= 0 || (best && best.val >= val)) continue;
              const tmp = new Set(z.y);
              tmp.delete(m.i);
              if (z === a) tmp.add(i);
              if (linked(tmp, z.root)) best = { a, z, i, m, val };
            }
          }
        }
      }
      if (!best) break;
      const { a, z, i, m, val } = best;
      z.y.delete(m.i);
      a.y.add(i);
      points += val;
      if (m.d >= 0) cost[m.d] += m.c;
    }
    after = state.map((a) => ({
      ...a.b,
      nodes: [...a.y].sort((a, b) => a - b),
    }));
    gain = (100 * points) / (base + 1250);
    upper = (100 * points) / (base + 1 / 0.001111);
  }
  check(after);
  const diff = after.map((b, j) => ({
    add: b.nodes.filter((i) => !bs[j].nodes.includes(i)),
    del: bs[j].nodes.filter((i) => !b.nodes.includes(i)),
  }));
  const count = diff.reduce((s, x) => s + x.add.length, 0);
  if (count !== diff.reduce((s, x) => s + x.del.length, 0))
    throw Error("点数验证未通过");
  return {
    p,
    goal,
    base,
    after,
    cost,
    gain,
    upper,
    points,
    exact,
    scenario,
    combat: exact
      ? {
          baseOnly: sol.baseOnly,
          before: sol.before,
          after: sol.after,
          assumptions: sol.assumptions,
          alternatives: sol.alternatives,
        }
      : null,
    diff,
    count,
    main,
    total: bs.reduce((s, b) => s + b.nodes.length, 0),
  };
}

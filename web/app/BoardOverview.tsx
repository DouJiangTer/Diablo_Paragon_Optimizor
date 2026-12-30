import { useState } from "react";
import { Minus, Plus, Maximize2 } from "lucide-react";
import {
  type Board,
  game,
  rotate,
  tile,
  gateDirections,
  gateSide,
} from "./engine";

const stride = 276;
function connections(boards: Board[]) {
  const gates = boards.map(
    (b) =>
      new Set(
        b.nodes
          .filter((i) => tile(b, i)[0] === "gate")
          .map((i) => gateSide(b, i)),
      ),
  );
  const queue = [boards.findIndex((b) => b.loc[0] === 0 && b.loc[1] === 0)];
  const links = new Map<number, { parent: number; side: number }>();
  for (const parent of queue) {
    const [x, y] = boards[parent].loc;
    gateDirections.forEach(([dx, dy], side) => {
      if (!gates[parent].has(side)) return;
      const child = boards.findIndex(
        (b) => b.loc[0] === x + dx && b.loc[1] === y + dy,
      );
      if (
        child < 0 ||
        queue.includes(child) ||
        !gates[child].has((side + 2) % 4)
      )
        return;
      queue.push(child);
      links.set(child, { parent, side });
    });
  }
  return { queue, links };
}

export default function BoardOverview({
  boards,
  selected,
  zh,
  name,
  pick,
  diff,
}: {
  boards: Board[];
  selected: number;
  zh: boolean;
  name: (b: Board, j: number) => string;
  pick: (j: number) => void;
  diff?: { add: number[]; del: number[] }[];
}) {
  const [zoom, setZoom] = useState(1);
  const { queue, links } = connections(boards);
  const sides = zh
    ? ["上", "右", "下", "左"]
    : ["top", "right", "bottom", "left"];
  const xs = boards.map((b) => b.loc[0] * stride),
    ys = boards.map((b) => b.loc[1] * stride);
  const left = Math.min(...xs),
    top = Math.min(...ys);
  const width = Math.max(...xs) - left + stride,
    height = Math.max(...ys) - top + stride;
  return (
    <section className="panel overview" id="all-boards">
      <div className="overview-head">
        <div>
          <h3>{zh ? "全盘连接图" : "Board connections"}</h3>
          <small>
            {zh
              ? "绿色连线表示相接的门。点选任意盘查看节点。"
              : "Green lines join matching gates. Select a board to inspect its nodes."}
          </small>
        </div>
        <div className="overview-controls">
          <button
            aria-label={zh ? "缩小" : "Zoom out"}
            disabled={zoom <= 1}
            onClick={() => setZoom(zoom - 0.5)}
          >
            <Minus />
          </button>
          <button
            aria-label={zh ? "适应窗口" : "Fit all boards"}
            onClick={() => setZoom(1)}
          >
            <Maximize2 />
          </button>
          <button
            aria-label={zh ? "放大" : "Zoom in"}
            disabled={zoom >= 3}
            onClick={() => setZoom(zoom + 0.5)}
          >
            <Plus />
          </button>
        </div>
      </div>
      <div className="overview-body">
        <div className="overview-scroll">
          <svg
            aria-label={zh ? "巅峰盘布局" : "Paragon board layout"}
            viewBox={`${left - stride / 2} ${top - stride / 2} ${width} ${height}`}
            style={{ width: zoom * 100 + "%", height: zoom * 100 + "%" }}
          >
            {boards.map((b, j) => {
              const path = new Set(b.nodes);
              const changes = diff?.[j];
              const dots: Record<string, string> = {};
              let routes = "";
              for (const i of Object.keys(game.boards[b.id][1]).map(Number)) {
                const n = rotate(i, b.loc[2]),
                  x = ((n % 21) - 10) * 10,
                  y = (Math.floor(n / 21) - 10) * 10;
                const active = path.has(i),
                  kind = tile(b, i)[0];
                const color = changes?.add.includes(i)
                  ? "#72d9ae"
                  : changes?.del.includes(i)
                    ? "#f19381"
                    : !active
                      ? "#45464f"
                      : kind === "socket"
                        ? "#cba0ff"
                        : kind === "gate"
                          ? "#72d9ae"
                          : "#ebc489";
                const r =
                  active && ["socket", "gate", "start"].includes(kind)
                    ? 5
                    : active || changes?.del.includes(i)
                      ? 3.7
                      : 2.5;
                dots[color] =
                  (dots[color] || "") +
                  `M${x - r} ${y - r}h${2 * r}v${2 * r}h-${2 * r}Z`;
                if (active)
                  for (const k of [i + 1, i + 21]) {
                    if (!path.has(k) || (k === i + 1 && i % 21 === 20))
                      continue;
                    const m = rotate(k, b.loc[2]);
                    routes += `M${x} ${y}L${((m % 21) - 10) * 10} ${(Math.floor(m / 21) - 10) * 10}`;
                  }
              }
              return (
                <g
                  key={j}
                  className="overview-tile"
                  transform={`translate(${xs[j]} ${ys[j]})`}
                  role="button"
                  tabIndex={0}
                  aria-label={name(b, j)}
                  aria-pressed={selected === j}
                  onClick={() => pick(j)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      pick(j);
                    }
                  }}
                >
                  <title>{name(b, j)}</title>
                  <rect x="-116" y="-116" width="232" height="232" rx="13" />
                  <path d={routes} stroke="#bc945f" strokeWidth="4" />
                  {Object.entries(dots).map(([color, d]) => (
                    <path key={color} d={d} fill={color} />
                  ))}
                  <circle
                    cx="-96"
                    cy="-96"
                    r="23"
                    fill={selected === j ? "#efc58c" : "#e1ded8"}
                    stroke="#131419"
                    strokeWidth="4"
                  />
                  <text
                    x="-96"
                    y="-86"
                    textAnchor="middle"
                    fontSize="29"
                    fontWeight="700"
                    fill="#191a1e"
                  >
                    {j + 1}
                  </text>
                </g>
              );
            })}
            {Array.from(links, ([child, { parent, side }]) => {
              const [dx, dy] = gateDirections[side];
              const x = xs[parent] + dx * 100,
                y = ys[parent] + dy * 100,
                u = xs[child] - dx * 100,
                v = ys[child] - dy * 100;
              return (
                <g
                  key={child}
                  pointerEvents="none"
                  fill="#72d9ae"
                  stroke="#72d9ae"
                >
                  <path d={`M${x} ${y}L${u} ${v}`} strokeWidth="9" />
                  <circle cx={x} cy={y} r="9" />
                  <circle cx={u} cy={v} r="9" />
                </g>
              );
            })}
          </svg>
        </div>
        <div className="overview-list">
          {queue.map((j) => {
            const b = boards[j],
              link = links.get(j);
            return (
              <button
                key={j}
                aria-pressed={selected === j}
                onClick={() => pick(j)}
              >
                <b>{j + 1}</b>
                <span>
                  {name(b, j)}
                  <small>
                    {link
                      ? `#${link.parent + 1} ${sides[link.side]} → #${j + 1} ${sides[(link.side + 2) % 4]}`
                      : zh
                        ? "从这里开始"
                        : "Start here"}
                  </small>
                </span>
                <span title={zh ? "顺时针旋转" : "Clockwise rotation"}>
                  ↻ {90 * b.loc[2]}°
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}

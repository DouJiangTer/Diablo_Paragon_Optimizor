import raw from "./nodeInfo.json";
import english from "./enNames.json";
import {
  distance,
  socket,
  tile,
  glyph,
  rotate,
  stat,
  type Board,
} from "./engine";
import { translate } from "./translate";

type Attribute = [string, number, number];
type Entry = [string[], Attribute[], number[], string[]];
const data = raw as unknown as {
  boards: Record<string, Record<number, number>>;
  details: Entry[];
  defs: Record<string, string[]>;
  boost: Record<string, number[]>;
};
const rarity: Record<string, number> = { normal: 1, magic: 2, rare: 3 };

export function nodeDetails(b: Board, i: number, zh: boolean) {
  const tr = translate(zh),
    lang = Number(zh),
    kind = tile(b, i)[0];
  const [title, fields, requirements, description] =
    data.details[data.boards[b.id][i]];
  const glyphName = zh
    ? glyph(b)
    : (english as Record<string, string>)[b.glyph] || b.glyph;
  const boost = data.boost[b.glyph];
  const factor =
    boost && boost[0] === rarity[kind] && distance(i, socket(b)) <= 5
      ? 1 + (boost[1] + (b.level - 1) * boost[2]) / 1000
      : 1;
  const format = (key: string, value: number) => {
    const [en, cn, unit] = data.defs[key];
    const number = Number(value.toFixed(3));
    return (
      (number >= 0 ? "+" : "") +
      number +
      (unit === "s" && zh ? " 秒" : unit) +
      " " +
      (zh ? cn : en)
    );
  };
  const lines = fields.map(([key, value]) => format(key, value * factor));
  const bonus = fields
    .filter(([, , conditional]) => conditional)
    .map(([key, value]) => format(key, value * factor));
  const req = requirements.map((q) => tr(stat[q])).join(" + ");
  if (kind === "socket")
    lines.push(glyphName + " · " + (zh ? b.level + " 级" : "Lv. " + b.level));
  if (kind === "start")
    lines.push(zh ? "起始盘入口" : "Starting board entrance");
  if (description[lang]) lines.push(description[lang]);
  const n = rotate(i, b.loc[2]),
    row = Math.floor(n / 21) + 1,
    col = (n % 21) + 1;
  return {
    name: title[lang],
    lines,
    bonus,
    req,
    coord: zh ? `${row} 行 ${col} 列` : `Row ${row}, Col ${col}`,
    boost: factor > 1 ? `${glyphName} ×${+factor.toFixed(4)}` : "",
  };
}

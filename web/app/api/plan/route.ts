function parse(text: string) {
  const m =
    /"d4planner-by-id"\s*:\s*\{\s*"profile"\s*:\s*(?=\{)|"plannerProfile"\s*:\s*(?=\{)/.exec(
      text,
    );
  if (!m) return null;
  const start = m.index + m[0].length;
  let quote = false,
    depth = 0;
  for (let i = start; i < text.length; i++) {
    const c = text[i];
    if (quote && c === "\\") {
      i++;
      continue;
    }
    if (c === '"') quote = !quote;
    if (!quote && c === "{") depth++;
    if (!quote && c === "}" && !--depth) {
      const p = JSON.parse(text.slice(start, i + 1));
      return typeof p.data === "string" ? JSON.parse(p.data) : p.data;
    }
  }
}
async function read(path: string) {
  const r = await fetch("https://maxroll.gg/d4/" + path, {
    redirect: "manual",
    signal: AbortSignal.timeout(10000),
  });
  if (!r.ok) throw Error("upstream " + r.status);
  return r.text();
}
export async function GET(request: Request) {
  try {
    const path = new URL(request.url).searchParams.get("path") || "";
    if (!/^(planner|build-guides)\/[a-zA-Z0-9_-]{1,110}$/.test(path))
      return Response.json({ error: "链接格式无效" }, { status: 400 });
    const text = await read(path);
    const links = [
      ...text.matchAll(/maxroll\.gg\/d4\/planner\/([a-z0-9]+)(?:#(\d+))?/gi),
    ];
    if (
      path.startsWith("build-guides") &&
      new Set(links.map((l) => l[1])).size > 1
    )
      return Response.json(
        { error: "攻略包含多套方案，请复制其中一条 D4Planner 链接。" },
        { status: 422 },
      );
    const id = path.startsWith("planner/") ? path.split("/")[1] : links[0]?.[1];
    const data = parse(text) ?? (id && parse(await read("planner/" + id)));
    const profiles: Record<string, unknown> = {};
    data.profiles.forEach((p: any, i: number) => {
      const v = p.paragon?.steps?.at(-1)?.data,
        bs = Array.isArray(v) ? v : v?.boards;
      if (!bs?.length || bs.length > 5) return;
      const skills =
        p.skillTree?.steps?.[p.skillTree?.position ?? 0]?.data ?? [];
      const bar = p.skillBar ?? [];
      const ohm = Object.values(p.items ?? {}).some((id: any) => {
        const sockets = data.items?.[id]?.sockets ?? [];
        return (
          sockets.includes("Rune_Effect_Barbarian_WarCry") &&
          sockets.some((s: string) => s.startsWith("Rune_Condition_"))
        );
      });
      const ready =
        p.class === 2 &&
        p.arsenal?.Barbarian_Whirlwind === "blunt" &&
        [
          "Barbarian_WarCry",
          "Barbarian_Whirlwind",
          "Barbarian_WrathoftheBerserker",
        ].every((k) => bar.includes(k)) &&
        [399, 474, 471, 796].every((n) => skills.includes(n));
      profiles[i] = {
        combat:
          ready && skills.includes(706) && ohm
            ? "push"
            : ready && !skills.includes(706) && !ohm
              ? "endgame"
              : "other",
        name: String(p.name).slice(0, 70),
        hero: p.class,
        boards: bs.map((b: any) => ({
          id: b.id,
          glyph: b.glyph,
          level: b.glyphLevel,
          loc: [b.position.x, b.position.y, b.rotation],
          nodes: Object.keys(b.nodes)
            .map(Number)
            .sort((a, b) => a - b),
        })),
      };
    });
    if (!Object.keys(profiles).length) throw Error();
    return Response.json(
      {
        profiles,
        id,
        active: Number(
          path.startsWith("build-guides")
            ? (links.find((l) => l[2])?.[2] ?? data.activeProfile)
            : data.activeProfile,
        ),
      },
      { headers: { "Cache-Control": "public, max-age=300" } },
    );
  } catch (e) {
    console.warn(String(e));
    return Response.json(
      {
        error:
          "暂时无法读取 Maxroll。请检查链接是否公开，或改用 D4Planner 直链。",
      },
      { status: 422 },
    );
  }
}

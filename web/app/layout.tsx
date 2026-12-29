import "./globals.css";
export const metadata = {
  title: "巅峰盘优化器 · PARAGON FORGE",
  description:
    "导入暗黑破坏神 IV 的 Maxroll 配装，比较优化前后的伤害和巅峰节点。",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}

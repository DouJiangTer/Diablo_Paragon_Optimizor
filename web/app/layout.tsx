import "./globals.css";
export const metadata = {
  title: "Paragon Optimizer · PARAGON FORGE",
  description:
    "Import a Diablo IV build from Maxroll and compare damage and Paragon node changes.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

import type { Metadata } from "next";
import "./globals.css";
import Navbar from "@/components/ui/Navbar";

export const metadata: Metadata = {
  title: "ChartLines — 技术分析自动画线",
  description: "加密货币技术分析自动画线系统",
};

export const viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh">
      <body className="min-h-screen">
        <Navbar />
        <main className="max-w-[1600px] mx-auto px-3 py-3 md:px-4 md:py-4">{children}</main>
      </body>
    </html>
  );
}

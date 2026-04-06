"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "单币分析" },
  { href: "/scanner", label: "多币扫描" },
  { href: "/settings", label: "设置" },
];

export default function Navbar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <nav className="border-b border-[var(--border)] bg-[var(--bg-card)]">
      <div className="max-w-[1600px] mx-auto px-3 md:px-4 h-12 flex items-center justify-between">
        <span className="font-bold text-white tracking-wide text-sm md:text-base">ChartLines</span>

        {/* 桌面导航 */}
        <div className="hidden sm:flex items-center gap-6">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={cn(
                "text-sm transition-colors",
                pathname === l.href ? "text-white" : "text-[var(--text-muted)] hover:text-white"
              )}
            >
              {l.label}
            </Link>
          ))}
        </div>

        {/* 移动端汉堡按钮 */}
        <button
          className="sm:hidden flex flex-col gap-1.5 p-1"
          onClick={() => setOpen(!open)}
          aria-label="菜单"
        >
          <span className={cn("block w-5 h-0.5 bg-white transition-transform", open && "translate-y-2 rotate-45")} />
          <span className={cn("block w-5 h-0.5 bg-white transition-opacity", open && "opacity-0")} />
          <span className={cn("block w-5 h-0.5 bg-white transition-transform", open && "-translate-y-2 -rotate-45")} />
        </button>
      </div>

      {/* 移动端下拉菜单 */}
      {open && (
        <div className="sm:hidden border-t border-[var(--border)] px-3 py-2 flex flex-col gap-1">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              onClick={() => setOpen(false)}
              className={cn(
                "text-sm py-2 px-2 rounded transition-colors",
                pathname === l.href
                  ? "text-white bg-white/10"
                  : "text-[var(--text-muted)] hover:text-white hover:bg-white/5"
              )}
            >
              {l.label}
            </Link>
          ))}
        </div>
      )}
    </nav>
  );
}

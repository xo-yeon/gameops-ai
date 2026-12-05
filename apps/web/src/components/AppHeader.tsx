"use client";

import { Activity, GitCompare, History, LayoutDashboard, Server } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { fetchHealth } from "@/lib/api";
import type { HealthResponse } from "@/types/gameops";

const NAV_ITEMS = [
  { href: "/", label: "워크벤치", Icon: LayoutDashboard },
  { href: "/reports", label: "검토 이력", Icon: History },
  { href: "/compare", label: "리포트 비교", Icon: GitCompare },
] as const;

export function AppHeader() {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((h) => {
        if (active) setHealth(h);
      })
      .catch(() => {
        if (active) setHealth(null);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <header className="sticky top-0 z-20 border-b border-slate-800 bg-slate-950 text-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold tracking-tight">
                  GameOps AI
                </span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  v0.2
                </span>
              </div>
              <p className="hidden text-[11px] text-slate-400 sm:block">
                결정적 UTC 활동 · 재화 이상 검토 워크벤치
              </p>
            </div>
          </Link>

          <nav className="flex items-center gap-1">
            {NAV_ITEMS.map(({ href, label, Icon }) => {
              const isActive =
                href === "/"
                  ? pathname === "/"
                  : pathname === href || pathname.startsWith(`${href}/`);
              return (
                <Link
                  key={href}
                  href={href}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <div
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 ${
              health
                ? "border-emerald-700/60 bg-emerald-950/60 text-emerald-300"
                : "border-rose-700/60 bg-rose-950/60 text-rose-300"
            }`}
          >
            <Server className="h-3 w-3" />
            {health ? `API 연결됨 (${health.db_dialect})` : "API 오프라인"}
          </div>
        </div>
      </div>
    </header>
  );
}

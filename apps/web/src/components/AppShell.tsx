"use client";

import {
  Activity,
  ClipboardCheck,
  Coins,
  Database,
  FileText,
  GitCompare,
  LayoutDashboard,
  Lightbulb,
  Menu,
  ShieldAlert,
  TrendingUp,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { fetchAiStatus, fetchHealth } from "@/lib/api";
import type { AiStatusResponse, HealthResponse } from "@/types/gameops";

interface NavSection {
  title: string;
  items: {
    href: string;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
    matchPrefix?: string;
  }[];
}

const NAV_SECTIONS: NavSection[] = [
  {
    title: "운영 개요",
    items: [
      { href: "/", label: "대시보드", icon: LayoutDashboard },
      { href: "/data", label: "데이터 가져오기", icon: Database },
    ],
  },
  {
    title: "관측 분석 · 검토",
    items: [
      {
        href: "/reports",
        label: "리포트 이력",
        icon: FileText,
        matchPrefix: "/reports",
      },
      { href: "/rewards", label: "보상 중복 검토", icon: ShieldAlert },
      { href: "/compare", label: "리포트 비교", icon: GitCompare },
    ],
  },
  {
    title: "동향 · 라이브옵스",
    items: [
      { href: "/plan", label: "기획", icon: ClipboardCheck },
      { href: "/trends", label: "일일 동향 브리핑", icon: TrendingUp },
      { href: "/proposals", label: "이벤트 제안", icon: Lightbulb },
    ],
  },
  {
    title: "AI · 예산 관리",
    items: [{ href: "/ai-usage", label: "AI 사용량·원장", icon: Coins }],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [aiStatus, setAiStatus] = useState<AiStatusResponse | null>(null);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((h) => {
        if (active) setHealth(h);
      })
      .catch(() => {
        if (active) setHealth(null);
      });
    fetchAiStatus()
      .then((s) => {
        if (active) setAiStatus(s);
      })
      .catch(() => {
        if (active) setAiStatus(null);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  const isActive = (href: string, matchPrefix?: string) => {
    if (href === "/") return pathname === "/";
    if (matchPrefix) return pathname.startsWith(matchPrefix);
    return pathname === href || pathname.startsWith(`${href}/`);
  };

  const renderNav = () => (
    <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4" aria-label="주 메뉴">
      {NAV_SECTIONS.map((section) => (
        <div key={section.title}>
          <div className="mb-1.5 px-2.5 text-[11px] font-semibold tracking-wide text-slate-400">
            {section.title}
          </div>
          <ul className="space-y-0.5">
            {section.items.map(({ href, label, icon: Icon, matchPrefix }) => {
              const active = isActive(href, matchPrefix);
              return (
                <li key={href}>
                  <Link
                    href={href}
                    className={`flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs font-medium transition ${
                      active
                        ? "bg-blue-50 text-blue-700 ring-1 ring-inset ring-blue-200"
                        : "text-slate-700 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    <Icon
                      className={`h-4 w-4 shrink-0 ${
                        active ? "text-blue-600" : "text-slate-400"
                      }`}
                    />
                    <span>{label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );

  const renderFooterStatus = () => (
    <div className="space-y-2 border-t border-slate-200 bg-slate-50/80 p-3 text-[11px]">
      <div className="flex items-center justify-between">
        <span className="text-slate-500">분석 서버</span>
        {health ? (
          <span className="inline-flex items-center gap-1 font-medium text-emerald-700">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            연결됨
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 font-medium text-rose-700">
            <span className="h-1.5 w-1.5 rounded-full bg-rose-500" />
            미연결
          </span>
        )}
      </div>
      {aiStatus && (
        <Link
          href="/ai-usage"
          className="block rounded-lg border border-slate-200 bg-white p-2 transition hover:border-blue-300"
        >
          <div className="flex items-center justify-between">
            <span className="font-medium text-slate-700">AI 월 예산</span>
            <span
              className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                aiStatus.ready
                  ? "bg-indigo-100 text-indigo-800"
                  : "bg-slate-200 text-slate-600"
              }`}
            >
              {aiStatus.ready ? "활성" : "비활성"}
            </span>
          </div>
          <div className="mt-1 font-mono text-[11px] text-slate-600">
            {aiStatus.budget.month_spent_krw.toLocaleString()}원 /{" "}
            {aiStatus.budget.monthly_cap_krw.toLocaleString()}원
          </div>
        </Link>
      )}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Desktop Sidebar */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex h-14 items-center gap-2.5 border-b border-slate-200 px-4">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white">
            <Activity className="h-4 w-4" />
          </div>
          <Link href="/" className="leading-tight">
            <div className="text-sm font-bold text-slate-900">GameOps AI</div>
            <div className="text-[11px] text-slate-500">라이브옵스 운영 검토</div>
          </Link>
        </div>
        {renderNav()}
        {renderFooterStatus()}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <button
            type="button"
            aria-label="메뉴 닫기"
            onClick={() => setMobileOpen(false)}
            className="fixed inset-0 bg-slate-900/40"
          />
          <aside className="relative z-50 flex w-64 max-w-[80vw] flex-col bg-white shadow-xl">
            <div className="flex h-14 items-center justify-between border-b border-slate-200 px-4">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-slate-900 text-white">
                  <Activity className="h-3.5 w-3.5" />
                </div>
                <span className="text-sm font-bold text-slate-900">
                  GameOps AI
                </span>
              </div>
              <button
                type="button"
                aria-label="사이드바 닫기"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            {renderNav()}
            {renderFooterStatus()}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile Top Bar */}
        <header className="sticky top-0 z-20 flex h-13 items-center justify-between border-b border-slate-200 bg-white px-4 lg:hidden">
          <button
            type="button"
            aria-label="메뉴 열기"
            onClick={() => setMobileOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <Menu className="h-4 w-4" />
            메뉴
          </button>
          <Link href="/" className="text-sm font-bold text-slate-900">
            GameOps AI
          </Link>
          <Link
            href="/ai-usage"
            className="rounded bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-700"
          >
            {aiStatus
              ? `${aiStatus.budget.month_spent_krw.toLocaleString()}원`
              : "상태"}
          </Link>
        </header>

        <div className="flex-1">{children}</div>
      </div>
    </div>
  );
}

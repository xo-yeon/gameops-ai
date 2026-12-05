import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import "./globals.css";

export const metadata: Metadata = {
  title: "GameOps AI · 라이브옵스 운영 검토",
  description:
    "UTC 활동·재화 지표, 보상 중복 검토, 일일 동향 브리핑 및 이벤트 제안을 지원하는 운영 검토 도구",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <body className="min-h-screen bg-slate-50 antialiased">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}

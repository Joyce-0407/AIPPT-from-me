import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AIPPT · 你的 AI 演示合伙人",
  description: "输入文字，AI 理解你的意图，生成专业级 PPT",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
